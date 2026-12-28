"""Offline source validation for the visual-only R7 actual production route. NumPy for exact
accessor/geometry verification; no runtime plugins or dependencies."""
import argparse,hashlib,json,numpy as np
from pathlib import Path
from PIL import Image
import refine_tavern_roof_r7 as r

def run(root):
 d=json.loads((root/'greyhaven.json').read_text());meta=d['town_r7_architecture'];count={'tavern':1}
 for p in d['town_r4']['homes']:a=p['asset'];count[a]=count.get(a,0)+1
 assert sum(count.values())==13 and set(count)==set(meta['asset_variants'])
 total0=total1=draw0=draw1=0;rows=[]
 for a,v in meta['asset_variants'].items():
  src=root/(a+'.glb');dst=root/(v+'.glb');assert hashlib.sha256(src.read_bytes()).hexdigest()==meta['source'][a]['source_sha256'];assert hashlib.sha256(dst.read_bytes()).hexdigest()==meta['source'][a]['active_sha256']
  j,b=r.load(src);k,c=r.load(dst);assert j['nodes']==k['nodes'] and j['materials']==k['materials'] and j.get('scenes')==k.get('scenes');old=j['meshes'][0]['primitives'];new=k['meshes'][0]['primitives'];roofix=max((i for i,p in enumerate(old) if j['materials'][p['material']]['name'] in ['GH_Slate','GH_Shake']),key=lambda i:j['accessors'][old[i]['indices']]['count'])
  for i,p in enumerate(old):
   if i==roofix:continue
   q=new[i];assert p['material']==q['material'];assert set(p['attributes'])==set(q['attributes']);assert np.array_equal(r.accessor(j,b,p['indices']),r.accessor(k,c,q['indices']))
   for key in p['attributes']:assert np.array_equal(r.accessor(j,b,p['attributes'][key]),r.accessor(k,c,q['attributes'][key])),(a,i,key)
  for p in [new[roofix]]+new[len(old):]:
   pts=r.accessor(k,c,p['attributes']['POSITION']);n=r.accessor(k,c,p['attributes']['NORMAL']);t=r.accessor(k,c,p['attributes']['TANGENT']);ix=r.accessor(k,c,p['indices']).reshape(-1,3).astype(int);assert ix.min()>=0 and ix.max()<len(pts) and np.isfinite(pts).all();assert np.max(abs(np.linalg.norm(n,axis=1)-1))<.002;assert np.max(abs(np.linalg.norm(t[:,:3],axis=1)-1))<.002
   face=pts[ix];ar=np.linalg.norm(np.cross(face[:,1]-face[:,0],face[:,2]-face[:,0]),axis=1)/2;assert ar.min()>1e-10,(a,'degenerate',float(ar.min()))
  t0=sum(j['accessors'][p['indices']]['count']//3 for p in old);t1=sum(k['accessors'][p['indices']]['count']//3 for p in new);N=count[a];total0+=N*t0;total1+=N*t1;draw0+=N*len(old);draw1+=N*len(new);rows.append({'asset':a,'count':N,'source_triangles':t0,'candidate_triangles':t1,'delta_weighted':N*(t1-t0),'source_surfaces':len(old),'candidate_surfaces':len(new),'active_variant_bytes':dst.stat().st_size,'nonroof_accessors_exact':True,'new_triangles_positive_area_and_unit_normals':True})
 a=np.asarray(Image.open(root/'town_r4/TownStreetMask.png'));b=np.asarray(Image.open(root/meta['mask']));assert a.shape==b.shape==(768,768,3) and np.array_equal(a[...,:2],b[...,:2]);glass=Image.open(root/meta['glass']);assert glass.size==(256,256)
 assert total1<=total0, (total0,total1)
 print(json.dumps({'result':'PASS','families':7,'placements':13,'source_triangles_weighted':total0,'candidate_triangles_weighted':total1,'net_triangles':total1-total0,'source_surfaces_weighted':draw0,'candidate_surfaces_weighted':draw1,'net_surfaces':draw1-draw0,'active_new_variant_source_bytes':sum(q['active_variant_bytes'] for q in rows),'street_mask_R_G_exact':True,'glass_texture':[256,256],'assets':rows,'note':'Primitive surface totals are not measured GPU draw calls; camera culling/LOD/renderer influence actual draw calls. No actual M2 performance claim.'},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args();run(a.root)
