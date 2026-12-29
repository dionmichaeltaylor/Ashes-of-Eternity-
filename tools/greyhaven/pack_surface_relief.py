"""Convert the exact approved Blender R2 Poly Haven source maps to eight
1K Mobile texture resources (albedo+linear roughness; unit normal), plus
the actual 512px paving height+AO. Verify original downloaded files against
official manifest hashes before conversion. No external writes or model service."""
from pathlib import Path
from PIL import Image
import numpy as np
import hashlib,json,sys,urllib.request
SOURCE=Path(sys.argv[1]); OUT=Path(sys.argv[2]);OUT.mkdir(exist_ok=True,parents=True)
size=(1024,1024)
assets={'mud_forest':'Mud','grass_ground':'Grass','cobblestone_floor_001':'Stone','mossy_cobblestone':'MossStone'}
ua={'User-Agent':'GreyhavenSurfaceRelief/1.0 (Ashes of Eternity texture validation)'}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def img(p):return Image.open(p).convert('RGB')
manifest={"license":"CC0 https://polyhaven.com/license","input_maps":{},"output":{},"source_resolution":2048,"mobile_resolution":1024,"roughness":"source ARM green in alpha, linear","normal_convention":"OpenGL; area resample then renormalize"}
for asset,stem in assets.items():
 # exact provider metadata; no blind source substitution
 files=json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{asset}',headers=ua),timeout=30))
 maps={}
 for key in ('Diffuse','nor_gl','arm','Displacement'):
  p=SOURCE/asset/(key+'.jpg');meta=files[key]['2k']['jpg']
  assert p.stat().st_size==meta['size'] and hashlib.md5(p.read_bytes()).hexdigest()==meta['md5'],str(p)
  maps[key]={**meta,'sha256':digest(p)}
 manifest['input_maps'][asset]=maps
 root=SOURCE/asset
 a=img(root/'Diffuse.jpg').resize(size,Image.Resampling.LANCZOS)
 arm=img(root/'arm.jpg')
 r=arm.getchannel('G').resize(size,Image.Resampling.LANCZOS)
 a.putalpha(r);p=OUT/f'{stem}_AR.webp';a.save(p,quality=93,method=6,exact=True)
 q=img(root/'nor_gl.jpg').resize(size,Image.Resampling.BOX)
 n=np.array(q,dtype=np.float32)/127.5-1
 n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),.01)
 n=Image.fromarray(np.rint((n*.5+.5)*255).astype(np.uint8),'RGB')
 p=OUT/f'{stem}_N.webp';n.save(p,lossless=True,method=4,exact=True)
 # Confirm exact alpha and preserve angular fidelity of delivered normal map
 aa=np.array(Image.open(OUT/f'{stem}_AR.webp').convert('RGBA'))[:,:,3]
 assert np.array_equal(aa,np.array(r))
 v=np.asarray(Image.open(p).convert('RGB'),dtype=np.float32)/127.5-1
 v/=np.maximum(np.linalg.norm(v,axis=2,keepdims=True),.01)
 ref=np.array(n,dtype=np.float32)/127.5-1;ref/=np.maximum(np.linalg.norm(ref,axis=2,keepdims=True),.01)
 angles=np.rad2deg(np.arccos(np.clip(np.sum(v*ref,axis=2),-1,1)))
 manifest.setdefault("decoded_normal_angular_error_deg",{})[asset]={"mean":float(angles.mean()),"p95":float(np.percentile(angles,95))}
 assert float(np.percentile(angles,95))<6.0
 if stem=='Stone':
  h=img(root/'Displacement.jpg').getchannel('R').resize((512,512),Image.Resampling.LANCZOS)
  ao=arm.getchannel('R').resize((512,512),Image.Resampling.LANCZOS)
  Image.merge('RGB',(h,ao,Image.new('L',(512,512),0))).save(OUT/'StoneHeightAO.png')
for p in sorted(OUT.glob('*')):
 if p.suffix in ('.webp','.png'):manifest['output'][p.name]={"sha256":digest(p),"bytes":p.stat().st_size}
(OUT/'PROVENANCE.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest["decoded_normal_angular_error_deg"],indent=2));print("verified maps",len(manifest['output']),'bytes',sum(x['bytes'] for x in manifest['output'].values()))
