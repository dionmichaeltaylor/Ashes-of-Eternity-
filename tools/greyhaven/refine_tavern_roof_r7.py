"""Separate R7 tavern roof experiment from the exact existing 0.3.4/R6.1 GLB.
Fit three authored roof plane envelopes, replace only their coarse slate islands
with continuous timber sarking and staggered thin overlapping chipped slates.
Retain every non-roof primitive and the source scene transform verbatim. No AI
or external geometry. Requires NumPy/SciPy (offline only). Not an approved replacement.
"""
from pathlib import Path
import argparse,struct,json,math,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

DT={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}
DIMS={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}

def norm(v):return v/max(1e-10,np.linalg.norm(v))

def load(path):
    raw=path.read_bytes();magic,version,total=struct.unpack_from('<4sII',raw);assert magic==b'glTF' and version==2 and total==len(raw)
    n,t=struct.unpack_from('<II',raw,12);assert t==0x4e4f534a;j=json.loads(raw[20:20+n]);n2,t2=struct.unpack_from('<II',raw,20+n);assert t2==0x004e4942
    return j,bytearray(raw[28+n:28+n+n2])

def accessor(j,bb,key):
    a=j['accessors'][key];v=j['bufferViews'][a['bufferView']];dims=DIMS[a['type']];dtype=np.dtype(DT[a['componentType']]);sz=dtype.itemsize
    return np.ndarray((a['count'],dims),dtype=dtype,buffer=bb,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',sz*dims),sz)).copy()

class Mesh:
    def __init__(self):self.pos=[];self.nrm=[];self.uv=[];self.tan=[];self.col=[];self.idx=[]
    def face(self,points,uv,colour,n=None,tangent=None):
        p=np.asarray(points,dtype=float);n=norm(np.cross(p[1]-p[0],p[2]-p[0])) if n is None else norm(n)
        if np.dot(np.cross(p[1]-p[0],p[2]-p[0]),n)<0:p=p[::-1];uv=uv[::-1]
        t=norm(p[1]-p[0]) if tangent is None else norm(tangent-n*np.dot(tangent,n));hand=1.0
        uv0=np.array(uv[1])-np.array(uv[0]);uv1=np.array(uv[2])-np.array(uv[0]);det=uv0[0]*uv1[1]-uv0[1]*uv1[0]
        if abs(det)>1e-8:
            vdir=(-uv1[0]*(p[1]-p[0])+uv0[0]*(p[2]-p[0]))/det
            hand=1.0 if np.dot(np.cross(n,t),vdir)>=0 else -1.0
        start=len(self.pos);self.pos.extend(p);self.nrm.extend([n]*len(p));self.uv.extend(uv);self.tan.extend([[*t,hand]]*len(p));self.col.extend([colour]*len(p));self.idx.extend([[start,start+i,start+i+1] for i in range(1,len(p)-1)])
    def arrays(self):return {'POSITION':np.asarray(self.pos,dtype='<f4'),'NORMAL':np.asarray(self.nrm,dtype='<f4'),'TEXCOORD_0':np.asarray(self.uv,dtype='<f4'),'TANGENT':np.asarray(self.tan,dtype='<f4'),'COLOR_0':np.rint(np.clip(self.col,0,1)*65535).astype('<u2')},np.asarray(self.idx,dtype=np.int64)

def fit_plane(c,n,sign,kind):
    if kind=='main': mask=(n[:,2]*sign>.65)&(n[:,1]>.6)&(c[:,1]>4.5)&(c[:,1]<8.4)&(sign*(c[:,2]-9)>-.55)
    else: mask=(n[:,2]<-.35)&(n[:,2]>-.57)&(n[:,1]>.8)&(c[:,1]>2.4)&(c[:,1]<3.65)&(c[:,2]<5.22)
    mat=np.column_stack([c[:,0],c[:,2],np.ones(len(c))]);y=c[:,1];assert mask.sum()>100
    for _ in range(4):
        coef=np.linalg.lstsq(mat[mask],y[mask],rcond=None)[0];r=y-mat@coef;med=np.median(r[mask]);mask&=np.abs(r-med)<(.10 if kind=='main' else .09)
    return coef,mask

def frame(co,origin):
    a,b,_=co;n=norm(np.array([-a,1,-b]));u=norm(np.array([1,0,-a/b]));v=norm(np.cross(n,u));v=v if v[1]<0 else -v
    return np.asarray(origin),u,v,n

def add_surface(sark,slate,fr,bounds,seed,porch=False):
    o,u,v,n=fr;u0,u1,v0,v1=bounds;point=lambda a,b,h:o+u*a+v*b+n*h
    def surf(coords,h):return [point(a,b,h) for a,b in coords]
    corners=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
    # Solid, continuous dark timber roof boarding. No exposed background through missing tiles.
    top=-.040;bot=-.083;wood=np.array([.31,.245,.18,1.]);sark.face(surf(corners,top),corners,wood,n,u)
    sark.face(surf(corners,bot),corners,wood,-n,u)
    for i in range(4):
        a,b=corners[i],corners[(i+1)%4];p=[point(*a,top),point(*b,top),point(*b,bot),point(*a,bot)];sark.face(p,[(a[0],0),(b[0],0),(b[0],.043),(a[0],.043)],wood*.90)
    # Regular horizontal rows from eave towards ridge, stagger joints. Slates are thin,
    # overlapping plates, not extruded cubes. Chipped lower corners are controlled and shallow.
    rng=np.random.default_rng(seed);target_w=.38 if not porch else .31;exposure=.280 if not porch else .245
    overlap=.12;thickness=.018;total=0;vlen=v1-v0;row_count=math.ceil(vlen/exposure)
    for r in range(row_count):
        low=v1-r*exposure; high=max(v0,low-exposure-overlap)
        if low-high<.03:continue
        off=target_w*.5*(r%2);x=u0-off
        while x<u1-1e-6:
            w=target_w*(1+rng.uniform(-.045,.045));left=max(u0,x+.008);right=min(u1,x+w-.008);x+=w
            if right-left<.035:continue
            # Slightly irregular river-worn/chipped corners, no random missing chunky slabs.
            ch=min(.036,(right-left)*.16)*rng.uniform(.25,1.0);ch2=ch*rng.uniform(.5,1.2)
            # Every slate has a coherent local texture phase and a shallow physical lip.
            # Keep variation natural and restrained, but retain course readability at game distance.
            palette=np.array([[.265,.275,.295],[.238,.252,.276],[.285,.287,.286],[.25,.262,.276]])
            tint=np.array([*palette[int(rng.integers(0,len(palette)))],1.]);tint[:3]*=rng.uniform(.91,1.10)
            phase=rng.uniform(0,4,2);uv_of=lambda coords:[(a+phase[0],b+phase[1]) for a,b in coords]
            band=max(high+.008,low-.038);h=lambda q:.010+.044*((q-high)/max(1e-6,low-high))
            upper=[(left,high),(right,high),(right,band),(left,band)]
            lower=[(left,band),(right,band),(right,low-ch2),(right-ch2,low),(left+ch,low),(left,low-ch)]
            topn=norm(n-v*(.044/max(.05,low-high)))
            slate.face([point(a,b,h(b)) for a,b in upper],uv_of(upper),tint,topn,u)
            lip=tint.copy();lip[:3]*=.77
            slate.face([point(a,b,h(b)) for a,b in lower],uv_of(lower),lip,topn,u)
            # Actual thin lower edge, dark contact against the underlying slate course.
            a,b=lower[3],lower[4];p0=point(*a,.054);p1=point(*b,.054);p2=point(*b,.054-thickness);p3=point(*a,.054-thickness)
            edge=tint.copy();edge[:3]*=.48
            slate.face([p0,p1,p2,p3],uv_of([(a[0],0),(b[0],0),(b[0],thickness),(a[0],thickness)]),edge,v,u)
            total+=1
    return {'slates':total,'rows':row_count,'plane_bounds_uv_m':np.round(bounds,4).tolist(),'exposure_m':exposure,'nominal_width_m':target_w,'thickness_m':thickness,'overlap_m':overlap,'sarking_thickness_m':top-bot}

def add_buffer(j,bb,arr,typ,component,normalized=False,target=34962):
    while len(bb)%4:bb.append(0)
    offset=len(bb);raw=np.ascontiguousarray(arr).tobytes();bb.extend(raw);view=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(raw),'target':target})
    a={'bufferView':view,'componentType':component,'count':int(len(arr)),'type':typ}
    if normalized:a['normalized']=True
    if typ=='VEC3' and target==34962 and component==5126 and arr.ndim==2:a.update({'min':arr.min(0).astype(float).tolist(),'max':arr.max(0).astype(float).tolist()})
    ai=len(j['accessors']);j['accessors'].append(a);return ai

def primitive(j,bb,arrays,tri,material):
    attrs={}
    for k,v in arrays.items():
        typ={2:'VEC2',3:'VEC3',4:'VEC4'}[v.shape[1]];attrs[k]=add_buffer(j,bb,v,typ,5123 if k=='COLOR_0' else 5126,k=='COLOR_0')
    t=tri.astype('<u2' if len(arrays['POSITION'])<65536 else '<u4').reshape(-1,1);idx=add_buffer(j,bb,t,'SCALAR',5123 if t.dtype.itemsize==2 else 5125,target=34963)
    return {'attributes':attrs,'indices':idx,'material':material}

def write(path,j,bb):
    while len(bb)%4:bb.append(0)
    j['buffers'][0]['byteLength']=len(bb);a=json.dumps(j,separators=(',',':')).encode();a+=b' '*((-len(a))%4);raw=struct.pack('<4sII',b'glTF',2,12+8+len(a)+8+len(bb))+struct.pack('<II',len(a),0x4e4f534a)+a+struct.pack('<II',len(bb),0x004e4942)+bb
    path.write_bytes(raw)

def run(src,out):
    j,bb=load(src);prims=j['meshes'][0]['primitives'];ix=next(i for i,p in enumerate(prims) if j['materials'][p['material']]['name']=='GH_Slate');old=prims[ix].copy();attrs={k:accessor(j,bb,v) for k,v in old['attributes'].items()};tri=accessor(j,bb,old['indices']).reshape(-1,3).astype(np.int64);pos=attrs['POSITION'][tri];c=pos.mean(1);raw_n=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]);area=np.linalg.norm(raw_n,axis=1);n=raw_n/np.maximum(area[:,None],1e-8)
    p0=attrs['POSITION'];p_w,inv=np.unique(np.round(p0,5),axis=0,return_inverse=True);t=inv[tri];graph=coo_matrix((np.ones(t.size),(t.flatten(),t[:,[1,2,0]].flatten())),shape=(len(p_w),len(p_w))).tocsr();nc,labels=connected_components(graph,directed=False);group=labels[t[:,0]]
    co1,m1=fit_plane(c,n,1,'main');co2,m2=fit_plane(c,n,-1,'main');co3,m3=fit_plane(c,n,-1,'porch');x=9.2;z=((co2[0]-co1[0])*x+co2[2]-co1[2])/(co1[1]-co2[1]);ridge=np.array([x,co1[0]*x+co1[1]*z+co1[2],z]);z3=5.16;x3=9.;porch_anchor=np.array([x3,co3[0]*x3+co3[1]*z3+co3[2],z3])
    centers=np.array([p_w[labels==k].mean(0) for k in range(nc)])
    selected=np.zeros(len(tri),dtype=bool);sark=Mesh();slate=Mesh();planes=[]
    for co,m,origin,seed,kind in [(co1,m1,ridge,271,'main-south'),(co2,m2,ridge,272,'main-north'),(co3,m3,porch_anchor,273,'porch')]:
        # Plane fit trusted only where top-face normals and spatial region agree.
        # Replace entire connected slate islands contributing to the fitted main surface;
        # original dormer and all other roof details remain exactly as authored.
        gids=np.unique(group[m]);sel=np.isin(group,gids);selected|=sel
        fr=frame(co,origin);o,u,v,nn=fr;actual=pos[sel].reshape(-1,3);d=actual-o;au=d@u;av=d@v
        u0,u1=np.quantile(au,[.001,.999]);v0=0.0 if kind.startswith('main') else float(np.quantile(av,.001));v1=float(np.quantile(av,.999));
        assert u1-u0>4 and v1-v0>1.5,(kind,u0,u1,v0,v1)
        # Include every adjacent intact source island in the fitted footprint and narrow normal-depth
        # band (not only triangles whose top face was sufficiently intact to fit the plane).
        dc=centers-o;uu=dc@u;vv=dc@v;rr=dc@nn;neighbour=(uu>=u0-.10)&(uu<=u1+.10)&(vv>=v0-.12)&(vv<=v1+.10)&(abs(rr)<.24)
        gids=np.union1d(gids,np.where(neighbour)[0]);sel=np.isin(group,gids);selected|=sel
        qa=add_surface(sark,slate,fr,(float(u0),float(u1),float(v0),float(v1)),seed,porch=kind=='porch');qa.update({'plane':kind,'regression_coeff_y_ax_bz_c':co.tolist(),'replaced_source_triangles':int(sel.sum()),'source_islands':int(len(gids))});planes.append(qa)
    # Keep exact attributes of all retained original roof vertices; only selected plane islands disappear.
    kept=tri[~selected];used,rev=np.unique(kept,return_inverse=True);keep_tri=rev.reshape(-1,3);sa,st=slate.arrays();merged={k:np.concatenate((attrs[k][used],sa[k]),axis=0) for k in attrs};mt=np.concatenate((keep_tri,st+len(used)),axis=0)
    prims[ix]=primitive(j,bb,merged,mt,old['material']);wa,wt=sark.arrays();wood=next(i for i,m in enumerate(j['materials']) if m['name']=='GH_Timber');prims.append(primitive(j,bb,wa,wt,wood));write(out,j,bb)
    qa={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'variant_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'old_slate_triangles':int(len(tri)),'replaced_triangles':int(selected.sum()),'retained_original_slate_triangles':int((~selected).sum()),'new_slate_triangles':int(len(st)),'new_roof_underlay_triangles':int(len(wt)),'new_combined_roof_triangles':int(len(mt)+len(wt)),'triangle_delta':int(len(mt)+len(wt)-len(tri)),'new_primitive_count':len(prims),'planes':planes,'note':'Roof art review only; source mesh transform, other primitives, material routing and collision untouched. Continuous closed sarking panel beneath three fitted slopes and thin staggered slate courses. Existing dormers remain. One additional shared timber draw surface; device budget requires testing.'}
    print(json.dumps(qa,indent=2));out.with_suffix('.qa.json').write_text(json.dumps(qa,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.source,a.output)
