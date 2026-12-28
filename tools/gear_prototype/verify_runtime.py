"""Inspect real GLB structural data, shared texture URI resolution, geometry/weight integrity."""
import json,struct,hashlib,numpy as np
from pathlib import Path
R=Path(__file__).parent/'output/runtime'; result={}
for p in sorted(R.glob('*/*.glb')):
 d=p.read_bytes();n=struct.unpack_from('<I',d,12)[0];j=json.loads(d[20:20+n]);b=d[28+n:]
 def acc(i):
  a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}[a['componentType']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
  return np.frombuffer(b,dtype=t,count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape((-1,k))
 for im in j['images']:
  if 'uri' in im:assert (p.parent/im['uri']).is_file(),(p,im)
 assert len(j['skins'])==1 and len(j['skins'][0]['joints'])==28
 meshes={}
 for m in j['meshes']:
  t=0;v=0;deg=0;mi=0;err=0;has_tangents=True
  for pr in m['primitives']:
   a=pr['attributes'];P=acc(a['POSITION']);W=acc(a['WEIGHTS_0']).astype(float);J=acc(a['JOINTS_0']);I=acc(pr['indices']).reshape(-1,3);N=acc(a['NORMAL'])
   assert np.isfinite(P).all() and np.isfinite(W).all() and np.isfinite(N).all() and np.min(W)>=0 and np.max(abs(W.sum(1)-1))<1e-4
   assert J.max()<28 and I.max()<len(P);assert 'TANGENT' in a and np.isfinite(acc(a['TANGENT'])).all()
   area=np.linalg.norm(np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]),axis=1)*.5
   t+=len(I);v+=len(P);deg+=int((area<1e-12).sum());mi=max(mi,int((W>0).sum(1).max()));err=max(err,float(abs(W.sum(1)-1).max()))
  meshes[m.get('name','mesh')]={'triangles':t,'verts':v,'degenerate_triangles':deg,'max_influences':mi,'weight_sum_error':err,'tangents':has_tangents}
  assert deg==0,(p,m.get('name'),deg)
 result[str(p.relative_to(R))]={'bytes':len(d),'meshes':meshes,'skin_bones':28,'material_count':len(j['materials']),'shared_texture_paths':[im['uri'] for im in j['images'] if 'uri'in im],'sha256':hashlib.sha256(d).hexdigest()}
 print('PASS',p.name,len(j['meshes']),'meshes',sum(q['triangles'] for q in meshes.values()),'tris')
(R/'structural_metrics.json').write_text(json.dumps(result,indent=2))
