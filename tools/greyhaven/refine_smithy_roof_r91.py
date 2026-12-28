"""Focused optional follow-up, fit the actual single smithy lean-to roof plane.
Replace ONLY its coarse GH_Shake tile islands; continuous timber sarking + physically
thin slate strips and edge weatherboard, all original nonroof geometry unchanged.
"""
from pathlib import Path
import argparse,copy,json,hashlib
import numpy as np
import refine_tavern_roof_r7 as r
from refine_tavern_facade_r7 import extrusion,rect
from compact_architecture_glb_r7 import compact

def run(root,out):
 src=root/'smithy.glb';j,b=r.load(src);m=j['meshes'][0];before=copy.deepcopy(m['primitives']);i=next(i for i,p in enumerate(before) if j['materials'][p['material']]['name']=='GH_Shake');p=before[i];v=r.accessor(j,b,p['attributes']['POSITION']);tri=r.accessor(j,b,p['indices']).reshape(-1,3);pts=v[tri];c=pts.mean(1);rn=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]);area=np.linalg.norm(rn,axis=1);N=rn/np.maximum(area[:,None],1e-10);mask=N[:,1]>.72;X=np.c_[c[:,0],c[:,2],np.ones(len(c))];Y=c[:,1]
 for _ in range(4):
  w=np.sqrt(area[mask]);co=np.linalg.lstsq(X[mask]*w[:,None],Y[mask]*w,rcond=None)[0];res=Y-X@co;mask&=abs(res-np.median(res[mask]))<.10
 assert mask.sum()>550 and abs(co[0]-.36)<.04 and abs(co[1])<.02 and np.max(abs(res[mask]))<.05
 high=float(np.quantile(v[:,0],.998));z=float(np.median(v[:,2]));o=np.array([high,co[0]*high+co[1]*z+co[2],z]);n=r.norm(np.array([-co[0],1,-co[1]]));u=r.norm(np.array([0,co[1],1.]));vv=r.norm(np.cross(n,u));vv=vv if vv[1]<0 else -vv;au=(v-o)@u;av=(v-o)@vv;bounds=[float(np.quantile(au,.001)),float(np.quantile(au,.999)),0.,float(np.quantile(av,.999))];assert 4.4<bounds[1]-bounds[0]<5.0 and 2.1<bounds[3]<3.0
 slate=r.Mesh();timber=r.Mesh();q=r.add_surface(timber,slate,(o,u,vv,n),bounds,8174,porch=False);e=o+vv*bounds[3];extrusion(timber,e,u,n,vv,rect(bounds[0],-.15,bounds[1],-.032),-.030,.04,np.array([.24,.15,.095,1]),.009)
 # Shared slate material from exact original project asset; preserve every other smithy primitive.
 template,_=r.load(root/'homea_roof_r7.glb');ma=next(x for x in template['materials'] if x['name']=='GH_Slate');mid=len(j['materials']);j['materials'].append(copy.deepcopy(ma));a,t=slate.arrays();m['primitives'][i]=r.primitive(j,b,a,t,mid);a0,t0=timber.arrays();wi=next(k for k,x in enumerate(j['materials']) if x['name']=='GH_Timber');m['primitives'].append(r.primitive(j,b,a0,t0,wi));assert all(m['primitives'][k]==p for k,p in enumerate(before) if k!=i)
 temp=out.with_name('smithy_r91_temp.glb');r.write(temp,j,b);packing=compact(temp,out);temp.unlink();result={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'old_coarse_roof_triangles':len(tri),'new_slate_triangles':len(t),'new_sarking_and_eave_triangles':len(t0),'source_triangle_delta':len(t)+len(t0)-len(tri),'plane_fit':co.tolist(),'roof_geometry':q,'nonroof_primitives_exact':True,'packing':packing};out.with_suffix('.qa.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.root,a.out)
