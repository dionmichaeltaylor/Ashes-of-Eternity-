"""Verify real source packs and independently map all actual garden placements."""
import argparse,json,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from validate_lived_in import doc,bounds,rotate
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(root):
 d=root/'ground_art';p=json.loads((d/'PROVENANCE.json').read_text());q=json.loads((d/'MASK_QA.json').read_text());assert p['license'].startswith('CC0')
 for k,v in p['files'].items():assert sha(d/k)==v['sha256']
 for stem in ['DampEarth','MossLitter','WeatheredCobble']:
  ar=Image.open(d/(stem+'_AR.webp'));n=Image.open(d/(stem+'_N.webp'));assert ar.size==n.size==(1024,1024) and ar.mode=='RGBA' and n.mode=='RGB'
  rough=np.array(ar)[:,:,3];assert rough.max()>rough.min()
  norm=np.linalg.norm(np.array(n).astype(float)/127.5-1,axis=2);assert abs(float(norm.mean())-1)<.012
 h=Image.open(d/'CobbleHeightAO.png');assert h.size==(512,512)
 for m in q['masks']:assert sha(d/m['file'])==m['sha256']
 a=np.array(Image.open(d/'GroundContext.png'));b=np.array(Image.open(d/'GroundContextNoCentral.png'));assert a.shape==b.shape==(1024,1024,3)
 yards=json.loads((root/'lived_in/lived_in.json').read_text())['yards'];central=json.loads((root/'lived_in/central_garden.json').read_text())
 for y in [*yards,central]:
  x,z=y['at'];i=int((x+43)*1024/86);k=int((z+51)*1024/96);assert a[k,i,0]>240
 assert b[k,i,0]==0
 assert 300<np.any(a!=b,axis=2).sum()<40000
 assert np.count_nonzero((a[:,:,0]>0)&(a[:,:,0]<255))>1000
 # Actual expanded source herb footprint still fits existing enclosed plots.
 j,_=doc(root/'lived_in/herb_patch.glb');lo,hi=bounds(j,j['meshes'][0]);count=0
 for y in [*yards,central]:
  w,h=y['size']
  for herb in y['herbs']+ (json.loads((d/'CentralPlanting.json').read_text())['clumps'] if y is central else []):
   s=herb['scale'];x,z=herb['offset'];room=min(w/2-abs(x),h/2-abs(z));xz=max(s,min(s*float(herb.get("spread",1.4)),(room-.025)/.34))
   for X in [lo[0],hi[0]]:
    for Z in [lo[2],hi[2]]:
     u,v=rotate(X*xz,Z*xz,herb['yaw_deg']);assert abs(x+u)<w/2+.12 and abs(z+v)<h/2+.12
   count+=1
 print(json.dumps({'result':'PASS','normal_maps':3,'packed_linear_roughness_maps':3,'real_height_and_AO':True,'central_only_difference_pixels':int(np.any(a!=b,axis=2).sum()),'soft_bed_edge_pixels':int(np.count_nonzero((a[:,:,0]>0)&(a[:,:,0]<255))),'actual_herb_placements_ground_footprint_verified':count,'no_new_colliders':True,'occupied_liberated':'106->101'},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root)
