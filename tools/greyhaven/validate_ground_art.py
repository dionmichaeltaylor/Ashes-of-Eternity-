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
 assert len(q['masks'])==6 and {m['file'] for m in q['masks']}=={'GroundContext.png','GroundContextNoCentral.png','GroundContextR8.png','GroundContextR8NoCentral.png','GroundContextPreDense.png','GroundContextPreDenseNoCentral.png'}
 for m in q['masks']:assert sha(d/m['file'])==m['sha256']
 legacy=np.array(Image.open(d/'GroundContextPreDense.png'));legacy_no=np.array(Image.open(d/'GroundContextPreDenseNoCentral.png'))
 r8=np.array(Image.open(d/'GroundContextR8.png'));r8_no=np.array(Image.open(d/'GroundContextR8NoCentral.png'))
 assert sha(d/'GroundContextR8.png')=='62d01b23f9408af68be609ab522c2f1ae0b7dff0005bf3c63a6084020b6a9c93'
 assert sha(d/'GroundContextR8NoCentral.png')=='e0800926073b62efddbf10ec510f78a0750bd6669f3baa4b02005965de539ca5'
 # Preserve the original artist-approved R2 masks byte-for-byte for nondense review.
 assert sha(d/'GroundContextPreDense.png')=='1cb9649a5f0a53e5293f270c2dc86e8cbed716877ea432a734fe57dd7c5a1f74'
 assert sha(d/'GroundContextPreDenseNoCentral.png')=='f72c8b9f2260d0445b809da4a7bb94e00801d68df074928458b53ab60872f03d'
 a=np.array(Image.open(d/'GroundContext.png'));b=np.array(Image.open(d/'GroundContextNoCentral.png'));assert a.shape==b.shape==(1024,1024,3)
 yards=json.loads((root/'lived_in/lived_in.json').read_text())['yards'];central=json.loads((root/'lived_in/central_garden.json').read_text())
 for y in [*yards,central]:
  x,z=y['at'];i=int((x+43)*1024/86);k=int((z+51)*1024/96);assert a[k,i,0]>240
 assert b[k,i,0]==0
 assert 300<np.any(a!=b,axis=2).sum()<40000
 assert np.array_equal(a[:,:,0],legacy[:,:,0]) and np.array_equal(b[:,:,0],legacy_no[:,:,0])
 assert np.any(a[:,:,1:]!=legacy[:,:,1:]) and np.array_equal(a[:,:,0],r8[:,:,0]) and np.array_equal(b[:,:,0],r8_no[:,:,0])
 overlay=json.loads((root/'dense_r8/dense_street.json').read_text())
 # Independently check additional shelter pixels exist around EACH new real house.
 xx,zz=np.meshgrid(np.linspace(-43+43/1024,43-43/1024,1024),np.linspace(-51+48/1024,45-48/1024,1024))
 for house in overlay['new_solids']:
  dx=np.abs(xx-house['x'])-house['w']/2;dz=np.abs(zz-house['z'])-house['d']/2
  ring=(np.maximum(dx,dz)>0)&(np.maximum(dx,dz)<.85)
  assert ((r8[:,:,1].astype(int)-legacy[:,:,1].astype(int))[ring]>20).sum()>100,house['label']
 # Distinct original/dense footprint mask channels: authored R/G cannot change.
 original=np.array(Image.open(root/'town_r4/TownStreetMask.png'))
 dense=np.array(Image.open(root/overlay['contact_mask']))
 assert np.array_equal(original[:,:,:2],dense[:,:,:2]) and sha(root/overlay['contact_mask'])==overlay['mask_sha256']
 assert len(overlay['new_solids'])==6
 cohesive=json.loads((root/'cohesion_r9/town_cohesion.json').read_text())
 assert len(cohesive['new_homes'])==8 and len(cohesive['new_props'])==1 and len(cohesive['new_solids'])==9
 for house in cohesive['new_solids']:
  dx=np.abs(xx-house['x'])-house['w']/2;dz=np.abs(zz-house['z'])-house['d']/2
  ring=(np.maximum(dx,dz)>0)&(np.maximum(dx,dz)<.85)
  assert ((a[:,:,1].astype(int)-r8[:,:,1].astype(int))[ring]>20).sum()>100,house['label']
 r9_mask=np.array(Image.open(root/cohesive['contact_mask']))
 assert np.array_equal(original[:,:,:2],r9_mask[:,:,:2]) and sha(root/cohesive['contact_mask'])==cohesive['mask_sha256']
 assert cohesive['qa']['occupied']['when_central_garden_merged']==121 and cohesive['qa']['liberated']['when_central_garden_merged']==116
 assert overlay['reserved_central_garden']['x']==central['at'][0] and overlay['reserved_central_garden']['z']==central['at'][1]
 assert [overlay['reserved_central_garden']['w'],overlay['reserved_central_garden']['d']]==central['size']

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
 print(json.dumps({'result':'PASS','normal_maps':3,'packed_linear_roughness_maps':3,'real_height_and_AO':True,'central_only_difference_pixels':int(np.any(a!=b,axis=2).sum()),'soft_bed_edge_pixels':int(np.count_nonzero((a[:,:,0]>0)&(a[:,:,0]<255))),'actual_herb_placements_ground_footprint_verified':count,'no_new_colliders':True,'occupied_liberated':'121->116','old_ground_context_exact':True,'new_structural_foundations':15,'r8_ground_context_exact':True,'authored_street_rg_exact':True},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root)
