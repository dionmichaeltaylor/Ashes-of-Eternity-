"""Complete the owner-reviewed R7 tavern roof by fitting the retained central cross-gable
and two side dormers, then clipping thin staggered slate courses to the original measured
source-plane convex envelopes. Preserve every approved primary-roof triangle, trim, nodes,
other primitives, source buffers and material definitions. Offline-only NumPy/SciPy."""
from pathlib import Path
import argparse,json,hashlib,math,numpy as np
from scipy.spatial import ConvexHull
import refine_tavern_roof_r7 as r

REGIONS={'cross_gable':([5.15,12.40],[3.9,12.8],[5.2,11.3],.36,.265),'west_dormer':([3.35,5.4],[5.9,8.5],[5.85,8.4],.23,.175),'east_dormer':([12.3,14.65],[5.45,8.1],[5.85,8.4],.23,.175)}

def fit(c,n,area,region,sign):
    xr,zr,yr,_,_=region;mask=(c[:,0]>=xr[0])&(c[:,0]<=xr[1])&(c[:,2]>=zr[0])&(c[:,2]<=zr[1])&(c[:,1]>=yr[0])&(c[:,1]<=yr[1])&(n[:,0]*sign>.53)&(n[:,1]>.36)&(n[:,1]<.93)
    X=np.column_stack([c[:,0],c[:,2],np.ones(len(c))]);Y=c[:,1];assert mask.sum()>8
    for _ in range(5):
        w=np.sqrt(np.maximum(area[mask],1e-8));co=np.linalg.lstsq(X[mask]*w[:,None],Y[mask]*w,rcond=None)[0];res=Y-X@co;mask&=abs(res-np.median(res[mask]))<.115
    assert mask.sum()>7 and abs(co[0])>.30,(region,mask.sum(),co)
    return co,mask

def frame(co,origin):
    a,b,_=co;nn=r.norm(np.array([-a,1,-b]));u=r.norm(np.array([b,0,-a]));vv=r.norm(np.cross(nn,u));vv=vv if vv[1]<0 else -vv
    return np.asarray(origin),u,vv,nn

def cross(a,b):return a[0]*b[1]-a[1]*b[0]

def clip(poly,hull):
    """Convex Sutherland-Hodgman clipping; all new tiles stay on measured source-plane envelope."""
    poly=[np.asarray(p,dtype=float) for p in poly]
    for i,a in enumerate(hull):
        b=hull[(i+1)%len(hull)];ev=b-a;old=poly;poly=[]
        if len(old)<3:return []
        prev=old[-1];dp=cross(ev,prev-a)
        for cur in old:
            dc=cross(ev,cur-a);pin=dp>=-1e-7;cin=dc>=-1e-7
            if pin != cin:
                d=dc-dp
                if abs(d)>1e-12:poly.append(prev+(cur-prev)*(-dp/d))
            if cin:poly.append(cur)
            prev=cur;dp=dc
    # Remove microscopic consecutive duplicate vertices from clipping edges; avoid tiny degenerate tris.
    out=[]
    for p in poly:
        if not out or np.linalg.norm(p-out[-1])>1e-5:out.append(p)
    if len(out)>2 and np.linalg.norm(out[0]-out[-1])<1e-5:out.pop()
    if len(out)<3:return []
    # Fan triangulation can still see perfectly collinear hull clipping points. Trim them.
    clean=[]
    for i,p in enumerate(out):
        prev=out[i-1];nxt=out[(i+1)%len(out)]
        if abs(cross(p-prev,nxt-p))>1e-7:clean.append(p)
    if len(clean)<3:return []
    area=abs(sum(cross(clean[i],clean[(i+1)%len(clean)]) for i in range(len(clean)))/2)
    return clean if area>5e-6 else []

def add_clipped(sark,slates,fr,hull,width,exposure,seed):
    o,u,v,nn=fr;point=lambda a,b,h:o+u*a+v*b+nn*h;top=-.04;bot=-.083;wood=np.array([.31,.245,.18,1.]);hull=np.asarray(hull)
    sark.face([point(*q,top) for q in hull],hull,wood,nn,u);sark.face([point(*q,bot) for q in hull],hull,wood,-nn,u)
    for i,a in enumerate(hull):
        b=hull[(i+1)%len(hull)];sark.face([point(*a,top),point(*b,top),point(*b,bot),point(*a,bot)],[(a[0],0),(b[0],0),(b[0],.043),(a[0],.043)],wood*.9)
    u0,v0=hull.min(0);u1,v1=hull.max(0);rows=math.ceil((v1-v0)/exposure);rng=np.random.default_rng(seed);total=0;overlap=.12 if width>.3 else .085;depth=.018;palette=np.array([[.265,.275,.295],[.238,.252,.276],[.285,.287,.286],[.25,.262,.276]])
    for row in range(rows):
        low=v1-row*exposure;high=max(v0,low-exposure-overlap)
        if low-high<.035:continue
        x=u0-width*.5*(row%2)
        while x<u1-1e-6:
            w=width*(1+rng.uniform(-.045,.045));left=max(u0,x+.008);right=min(u1,x+w-.008);x+=w
            if right-left<.03:continue
            ch=min(.035,(right-left)*.16)*rng.uniform(.35,1.);ch2=ch*rng.uniform(.5,1.1);tint=np.array([*palette[int(rng.integers(0,len(palette)))],1.]);tint[:3]*=rng.uniform(.91,1.10)
            phase=rng.uniform(0,4,2);uv=lambda coords:[(a+phase[0],b+phase[1]) for a,b in coords];height=lambda q:.010+.044*((q-high)/max(.05,low-high));topn=r.norm(nn-v*(.044/max(.05,low-high)));band=max(high+.008,low-.038);upper=clip([(left,high),(right,high),(right,band),(left,band)],hull);lower=clip([(left,band),(right,band),(right,low-ch2),(right-ch2,low),(left+ch,low),(left,low-ch)],hull)
            if not upper and not lower:continue
            if upper:slates.face([point(a,b,height(b)) for a,b in upper],uv(upper),tint,topn,u)
            if lower:
                lip=tint.copy();lip[:3]*=.77;slates.face([point(a,b,height(b)) for a,b in lower],uv(lower),lip,topn,u)
                # Thin visible lower lip only where clipping retains this row's edge.
                edge=tint.copy();edge[:3]*=.48
                for i,a in enumerate(lower):
                    b=lower[(i+1)%len(lower)]
                    if abs(a[1]-low)<1e-5 and abs(b[1]-low)<1e-5 and np.linalg.norm(a-b)>.015:
                        slates.face([point(*a,.054),point(*b,.054),point(*b,.054-depth),point(*a,.054-depth)],uv([(a[0],0),(b[0],0),(b[0],depth),(a[0],depth)]),edge,v,u)
            total+=1
    return {'slates':total,'rows':rows,'envelope_hull_uv':np.round(hull,4).tolist(),'projected_area_m2':round(float(ConvexHull(hull).volume),3),'width_m':width,'exposure_m':exposure}

def run(src,out,qa_path):
    j,bb=r.load(src);prims=j['meshes'][0]['primitives'];ix=next(i for i,p in enumerate(prims) if j['materials'][p['material']]['name']=='GH_Slate');old=prims[ix].copy();attrs={k:r.accessor(j,bb,v) for k,v in old['attributes'].items()};tri=r.accessor(j,bb,old['indices']).reshape(-1,3).astype(np.int64);retained=json.loads(qa_path.read_text())['retained_original_slate_triangles'];assert retained==5598 and len(tri)>retained
    source_tri=tri[:retained];pos=attrs['POSITION'][source_tri];c=pos.mean(1);raw_n=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]);area=np.linalg.norm(raw_n,axis=1)/2;n=raw_n/np.maximum(area[:,None]*2,1e-8)
    used0,rev0=np.unique(source_tri,return_inverse=True);p0=attrs['POSITION'][used0];p_w,inv=np.unique(np.round(p0,5),axis=0,return_inverse=True);t=inv[rev0.reshape(-1,3)];g=r.coo_matrix((np.ones(t.size),(t.flatten(),t[:,[1,2,0]].flatten())),shape=(len(p_w),len(p_w))).tocsr();nc,labels=r.connected_components(g,directed=False);group=labels[t[:,0]];centers=np.array([p_w[labels==k].mean(0) for k in range(nc)]);selected=np.zeros(retained,bool);sark=r.Mesh();slates=r.Mesh();planes=[]
    for regi,region in REGIONS.items():
        fits=[fit(c,n,area,region,sign) for sign in (1,-1)];co1,_=fits[0];co2,_=fits[1];z=float(np.median(c[fits[0][1]|fits[1][1],2]));x=((co2[1]-co1[1])*z+co2[2]-co1[2])/(co1[0]-co2[0]);ridge=np.array([x,co1[0]*x+co1[1]*z+co1[2],z]);xr,zr,yr,w,exp=region
        for i,(co,m) in enumerate(fits):
            gids=np.unique(group[m]);sel=np.isin(group,gids);fr=frame(co,ridge);o,u,v,nn=fr;actual=pos[sel].reshape(-1,3)-o;au=actual@u;av=actual@v;u0,u1=np.quantile(au,[.001,.999]);v0,v1=np.quantile(av,[.001,.999]);dc=centers-o;uu=dc@u;vv=dc@v;rr=dc@nn
            # Retained source components near this particular gable plane; prevent broad selection into other roofs.
            region_centers=(centers[:,0]>=xr[0]-.10)&(centers[:,0]<=xr[1]+.10)&(centers[:,2]>=zr[0]-.10)&(centers[:,2]<=zr[1]+.10)&(centers[:,1]>=yr[0]-.10)&(centers[:,1]<=yr[1]+.10)
            near=region_centers&(uu>=u0-.12)&(uu<=u1+.12)&(vv>=v0-.12)&(vv<=v1+.12)&(abs(rr)<.25);gids=np.union1d(gids,np.where(near)[0]);sel=np.isin(group,gids);sel&=~selected;assert sel.sum()>8,(regi,i);selected|=sel
            a=pos[sel].reshape(-1,3)-o;uv=np.column_stack([a@u,a@v]);qh=ConvexHull(np.unique(np.round(uv,4),axis=0));hull=qh.points[qh.vertices]
            qa=add_clipped(sark,slates,fr,hull,w,exp,1200+sum(regi.encode())+i);qa.update({'region':regi,'plane':i,'source_triangles':int(sel.sum()),'fit_y_ax_bz_c':co.tolist()});planes.append(qa)
    assert selected.sum()>.75*retained,(selected.sum(),retained)
    keep=np.r_[~selected,np.ones(len(tri)-retained,bool)];kept=tri[keep];used,rev=np.unique(kept,return_inverse=True);sa,st=slates.arrays();merged={k:np.concatenate((attrs[k][used],sa[k]),axis=0) for k in attrs};mt=np.concatenate((rev.reshape(-1,3),st+len(used)),axis=0)
    # The accepted R7 primary roof has exact positions/normals/UVs/tangents/colors in kept sequence.
    keep_approved=mt[len(kept)-(len(tri)-retained):len(kept)]
    for k in attrs:assert np.array_equal(merged[k][keep_approved],attrs[k][tri[retained:]]),(k,'approved primary roof changed')
    prims[ix]=r.primitive(j,bb,merged,mt,old['material']);wa,wt=sark.arrays();wood=next(i for i,m in enumerate(j['materials']) if m['name']=='GH_Timber');prims.append(r.primitive(j,bb,wa,wt,wood));r.write(out,j,bb)
    qa={'source_approved_variant_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'retained_source_triangles_input':retained,'retained_source_triangles_replaced':int(selected.sum()),'original_approved_primary_roof_triangles_preserved_exact':int(len(tri)-retained),'new_gable_slate_triangles':int(len(st)),'new_gable_underlay_triangles':int(len(wt)),'triangle_delta_vs_approved_variant':int(len(st)+len(wt)-selected.sum()),'roof_planes':planes,'note':'All accepted R7 primary roof vertex attributes, existing façade trim, other primitives and source byte prefix preserved. Newly authored cross-gable and dormer plates clipped to measured source plane convex envelopes.'};out.with_suffix('.qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('retained_qa',type=Path);a=p.parse_args();run(a.source,a.output,a.retained_qa)
