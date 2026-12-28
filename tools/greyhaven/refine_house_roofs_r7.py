"""Extend the approved R7 thin overlapping roof language to measured existing gabled homes.
Preserves all source GLB positions/transforms/materials except the selected principal roof
islands, no collision changes. Retains smaller annex/chimney geometry. Original roof UVs
and geometry remain in the historical source file. NumPy/SciPy offline only."""
from pathlib import Path
import argparse,json,hashlib,numpy as np
import refine_tavern_roof_r7 as r

def fit(c,n,area,sign):
    mask=(n[:,2]*sign>.55)&(n[:,1]>.40)&(n[:,1]<.80)
    # Main gabled roof top faces dominate triangle area. Area-weighted robust plane fit
    # avoids allowing many tiny lower-edge triangles to move the original roof envelope.
    X=np.column_stack([c[:,0],c[:,2],np.ones(len(c))]);Y=c[:,1];assert area[mask].sum()>15
    for _ in range(5):
        w=np.sqrt(np.maximum(area[mask],1e-8));co=np.linalg.lstsq(X[mask]*w[:,None],Y[mask]*w,rcond=None)[0];res=Y-X@co;med=np.median(res[mask]);mask&=abs(res-med)<.11
    assert area[mask].sum()>10 and abs(co[1])>.45
    return co,mask

def run(src,out):
    j,bb=r.load(src);prims=j['meshes'][0]['primitives'];ix=max((i for i,p in enumerate(prims) if j['materials'][p['material']]['name'] in ('GH_Slate','GH_Shake')),key=lambda i:j['accessors'][prims[i]['indices']]['count']);old=prims[ix].copy();material=j['materials'][old['material']]['name'];wooden=material=='GH_Shake';attrs={k:r.accessor(j,bb,v) for k,v in old['attributes'].items()};tri=r.accessor(j,bb,old['indices']).reshape(-1,3).astype(np.int64);pos=attrs['POSITION'][tri];c=pos.mean(1);raw_n=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]);area=np.linalg.norm(raw_n,axis=1)/2;n=raw_n/np.maximum(area[:,None]*2,1e-8)
    p0=attrs['POSITION'];p_w,inv=np.unique(np.round(p0,5),axis=0,return_inverse=True);t=inv[tri];g=r.coo_matrix((np.ones(t.size),(t.flatten(),t[:,[1,2,0]].flatten())),shape=(len(p_w),len(p_w))).tocsr();nc,labels=r.connected_components(g,directed=False);group=labels[t[:,0]];centers=np.array([p_w[labels==k].mean(0) for k in range(nc)])
    fits=[fit(c,n,area,sign) for sign in (1,-1)];co1,_=fits[0];co2,_=fits[1];x=float(np.median(p0[:,0]));z=((co2[0]-co1[0])*x+co2[2]-co1[2])/(co1[1]-co2[1]);ridge=np.array([x,co1[0]*x+co1[1]*z+co1[2],z]);selected=np.zeros(len(tri),bool);sark=r.Mesh();slates=r.Mesh();planes=[]
    for i,(co,m) in enumerate(fits):
        gids=np.unique(group[m]);sel=np.isin(group,gids);fr=r.frame(co,ridge);o,u,v,nn=fr;actual=pos[sel].reshape(-1,3)-o;au=actual@u;av=actual@v;u0,u1=np.quantile(au,[.001,.999]);v0=0.;v1=float(np.quantile(av,.999));dc=centers-o;uu=dc@u;vv=dc@v;rr=dc@nn;neighbour=(uu>=u0-.1)&(uu<=u1+.1)&(vv>=v0-.15)&(vv<=v1+.10)&(abs(rr)<.28);gids=np.union1d(gids,np.where(neighbour)[0]);sel=np.isin(group,gids);selected|=sel
        assert (u1-u0)>4 and v1-v0>1.5,(src.name,u0,u1,v1)
        # Rectangularity sanity gate: top-plane projected area covers a reasonable fraction of
        # its fitted source envelope, avoiding accidental broad panels across irregular roofs.
        # Authored overlapping course top faces can legitimately sum > projected envelope area.
        fraction=float(area[m].sum()/((u1-u0)*(v1-v0)));assert .38<fraction<1.72,(src.name,fraction)
        before=len(slates.col);qa=r.add_surface(sark,slates,fr,(float(u0),float(u1),v0,v1),920+i+sum(src.stem.encode()),porch=wooden)
        if wooden:
            for k in range(before,len(slates.col)):
                q=np.array(slates.col[k]);q[:3]*=np.array([1.28,.92,.64]);slates.col[k]=q
        qa.update({'source_islands':int(len(gids)),'replaced_triangles':int(sel.sum()),'plane':i,'source_top_area_to_rect_ratio':round(fraction,4),'plane_fit':co.tolist()});planes.append(qa)
    assert selected.mean()>.66,(src.name,'too much principal roof remains',selected.mean())
    kept=tri[~selected];used,rev=np.unique(kept,return_inverse=True);sa,st=slates.arrays();merged={k:np.concatenate((attrs[k][used],sa[k]),axis=0) for k in attrs};mt=np.concatenate((rev.reshape(-1,3),st+len(used)),axis=0);prims[ix]=r.primitive(j,bb,merged,mt,old['material']);wa,wt=sark.arrays();wood=next(i for i,m in enumerate(j['materials']) if m['name']=='GH_Timber');prims.append(r.primitive(j,bb,wa,wt,wood));r.write(out,j,bb)
    qa={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'asset':src.stem,'roof_slot':material,'old_roof_triangles':len(tri),'replaced_triangles':int(selected.sum()),'new_roof_triangles':int(len(mt)+len(wt)),'triangle_delta':int(len(mt)+len(wt)-len(tri)),'planes':planes,'note':'Measured original gable envelopes; all non-principal-roof source primitives, nodes, materials and original binary bytes retained unchanged.'};print(json.dumps(qa,indent=2));out.with_suffix('.qa.json').write_text(json.dumps(qa,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.source,a.output)
