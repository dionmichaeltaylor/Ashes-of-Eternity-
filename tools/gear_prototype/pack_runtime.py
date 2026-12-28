"""Deduplicate one real 1K gear atlas across male/female GLB meshes.
Only repack bufferViews + image references; mesh/accessor bytes unchanged.
Wardrobe local model assets remain independently rigged, external maps shared.
"""
import struct,json,io,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'output/runtime';M=OUT/'gear_textures';M.mkdir(parents=True,exist_ok=True)
def down(name):
 im=Image.open(ROOT/'atlas'/(name+'.png')).convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)
 if name=='normal':
  a=np.array(im,dtype=np.float32)/127.5-1.;a/=np.linalg.norm(a,axis=2,keepdims=True)+1e-9
  im=Image.fromarray(np.clip((a+1)*127.5,0,255).astype('uint8'))
 fn={'normal':'Gear_Normal.png','albedo':'Gear_Albedo.jpg','orm':'Gear_ORM.png'}[name];p=M/fn
 if name=='albedo':im.save(p,quality=95,subsampling=0,optimize=True)
 else:im.save(p,compress_level=6)
 return fn
names={n:down(n) for n in ('normal','albedo','orm')}
def transform(path,dest):
 d=path.read_bytes();n=struct.unpack_from('<I',d,12)[0];j=json.loads(d[20:20+n]);old=d[28+n:];new=bytearray()
 gear=next(m for m in j['materials'] if m['name']=='Greyhaven wearable loot PBR atlas')
 p=gear['pbrMetallicRoughness'];indices={nm:j['textures'][idx]['source'] for nm,idx in [('normal',gear['normalTexture']['index']),('albedo',p['baseColorTexture']['index']),('orm',p['metallicRoughnessTexture']['index'])]}
 imgs={im['bufferView']:(i,im) for i,im in enumerate(j['images'])};replaced={i:name for name,i in indices.items()}
 prior_data=[]
 for k,v in enumerate(j['bufferViews']):
  off=v.get('byteOffset',0);seg=old[off:off+v['byteLength']]
  if k in imgs:
   i,im=imgs[k]
   if i in replaced:
    nm=replaced[i];im.pop('bufferView');im.pop('mimeType');im['uri']='../gear_textures/'+names[nm];im['name']=names[nm].split('.')[0]
    seg=b'\0'*4
   else:
    # Only body map pixels repacked for self-contained body; geometry unchanged.
    pic=Image.open(io.BytesIO(seg)).convert('RGB');x=io.BytesIO();pic.save(x,format='JPEG',quality=97 if 'normal' in im.get('name','') else 95,subsampling=0,optimize=True)
    seg=x.getvalue();im['mimeType']='image/jpeg'
  else:prior_data.append((k,hashlib.sha256(seg).hexdigest()))
  while len(new)%4:new.append(0)
  v['byteOffset']=len(new);v['byteLength']=len(seg);new.extend(seg)
 while len(new)%4:new.append(0)
 for k,h in prior_data:
  v=j['bufferViews'][k];assert hashlib.sha256(new[v['byteOffset']:v['byteOffset']+v['byteLength']]).hexdigest()==h
 j['buffers'][0]['byteLength']=len(new);js=json.dumps(j,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
 packed=b'glTF'+struct.pack('<II',2,12+8+len(js)+8+len(new))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(new),b'BIN\0')+new
 dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(packed)
 return {'source_bytes':len(d),'runtime_bytes':len(packed),'sha256':hashlib.sha256(packed).hexdigest(),'unchanged_mesh_bufferViews':len(prior_data)}
report={}
for sex in ('male','female'):
 for p in sorted((ROOT/'output'/sex).glob('*.glb')):report[str(Path(sex)/p.name)]=transform(p,OUT/sex/p.name)
report['shared_textures']={p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in M.iterdir()}
(OUT/'packing_metrics.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
