#!/usr/bin/env python3
"""Validate actual glTF geometry, weights, bounds, triangles and texture count."""
import json,struct,numpy as np,sys,hashlib
from pathlib import Path
p=Path(sys.argv[1]);d=p.read_bytes();n=struct.unpack_from('<I',d,12)[0];j=json.loads(d[20:20+n]);b=d[28+n:]
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}[a['componentType']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];off=v.get('byteOffset',0)+a.get('byteOffset',0);return np.frombuffer(b,dtype=t,count=a['count']*k,offset=off).reshape((-1,k))
prim=j['meshes'][0]['primitives'][0];attrs=prim['attributes'];W=acc(attrs['WEIGHTS_0']).astype(float);P=acc(attrs['POSITION']);J=acc(attrs['JOINTS_0']);I=acc(prim['indices'])
assert len(W)==len(P) and np.isfinite(W).all() and np.isfinite(P).all() and np.min(W)>=0 and np.max(abs(W.sum(1)-1))<1e-4
assert J.max()<len(j['skins'][0]['joints']);assert I.max()<len(P)
tri=I.reshape(-1,3);a,b0,c=P[tri[:,0]],P[tri[:,1]],P[tri[:,2]];areas=np.linalg.norm(np.cross(b0-a,c-a),axis=1)*.5
assert (areas<1e-11).sum()==0
assert len(j['meshes'][0]['primitives'])==1 and len(j['images'])==3
assert len(j['skins'][0]['joints'])==28
metrics={'mesh_primitives':len(j['meshes'][0]['primitives']),'triangle_count':len(tri),'exported_vertices':len(P),'bones':len(j['skins'][0]['joints']),'max_influences':int((W>0).sum(1).max()),'max_weight_sum_error':float(abs(W.sum(1)-1).max()),'degenerate_TRI_count':int((areas<1e-11).sum()),'min_sole_y_gltf':float(P[:,1].min()),'max_height_y_gltf':float(P[:,1].max()),'textures':len(j['images']),'bytes':p.stat().st_size,'sha256':hashlib.sha256(d).hexdigest()}
print(json.dumps(metrics,indent=2))
