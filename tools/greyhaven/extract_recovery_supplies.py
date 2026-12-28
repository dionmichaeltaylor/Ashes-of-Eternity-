"""Exact original authored tavern supply triangles, preserving all named materials.
No new primitive geometry. Source triangles must not cross the selection boundary."""
import argparse,copy,hashlib,json,struct
from pathlib import Path
import numpy as np
DT={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5120:'i1',5122:'<i2'}
WIDTH={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
SLOTS={'GH_Board','GH_Iron','GH_EndGrain'}
REGIONS={'supply_kegs':([-8.05,-.05,-18.7],[-6.50,1.01,-16.9]),'supply_crates':([-17.60,-.05,-18.8],[-15.00,1.01,-16.8])}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def matrix(q):
 x,y,z,w=q
 return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def export(src,out):
 d=src.read_bytes();magic,version,size=struct.unpack_from('<III',d);assert (magic,version,size)==(0x46546c67,2,len(d))
 n,tag=struct.unpack_from('<II',d,12);assert tag==0x4e4f534a
 j=json.loads(d[20:20+n]);bn,btag=struct.unpack_from('<II',d,20+n);assert btag==0x004e4942
 buf=d[28+n:28+n+bn];node=j['nodes'][0];assert node['name']=='Tavern' and not node.get('scale')
 R=matrix(node.get('rotation',[0,0,0,1]));t=np.asarray(node.get('translation',[0,0,0]))
 def read_a(k):
  a=j['accessors'][k];v=j['bufferViews'][a['bufferView']];dtype=np.dtype(DT[a['componentType']]);w=WIDTH[a['type']]
  assert not v.get('byteStride') or v['byteStride']==dtype.itemsize*w
  return np.frombuffer(buf,dtype=dtype,count=a['count']*w,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],w)
 rows={}
 for name,(lo,hi) in REGIONS.items():
  selected=[];whole=[];partial=0
  for prim in j['meshes'][node['mesh']]['primitives']:
   mat=j['materials'][prim['material']]['name']
   if mat not in SLOTS:continue
   world=read_a(prim['attributes']['POSITION'])@R.T+t;tri=read_a(prim['indices']).reshape(-1,3)
   in_box=np.all((world[tri]>=lo)&(world[tri]<=hi),axis=2);select=in_box.all(1);partial+=int(np.count_nonzero(in_box.any(1)&~select))
   ids=tri[select].reshape(-1)
   if len(ids)==0:continue
   old,inv=np.unique(ids,return_inverse=True);whole.append(world[old]);selected.append((prim,old,inv,world[old]))
  assert partial==0,'selection would cut original triangles'
  verts=np.concatenate(whole);mn=verts.min(0);mx=verts.max(0);center=np.array([(mn[0]+mx[0])/2,mn[1],(mn[2]+mx[2])/2])
  nbuf=bytearray();views=[];acc=[];materials=[];prims=[]
  def add(a,ctype,typ,normalized=False,index=False):
   while len(nbuf)%4:nbuf.append(0)
   off=len(nbuf);v=np.ascontiguousarray(a).tobytes();nbuf.extend(v)
   views.append({'buffer':0,'byteOffset':off,'byteLength':len(v),'target':34963 if index else 34962})
   arow={'bufferView':len(views)-1,'componentType':ctype,'count':len(a),'type':typ}
   if normalized:arow['normalized']=True
   if typ=='VEC3' and ctype==5126:arow['min']=np.min(a,axis=0).tolist();arow['max']=np.max(a,axis=0).tolist()
   acc.append(arow);return len(acc)-1
  for prim,old,idx,world in selected:
   attributes={}
   for tag,k in prim['attributes'].items():
    a=j['accessors'][k];v=read_a(k)[old].copy()
    if tag=='POSITION':v=(world-center).astype('<f4')
    elif tag in ('NORMAL','TANGENT'):v[:,:3]=(v[:,:3]@R.T).astype('<f4')
    attributes[tag]=add(v,a['componentType'],a['type'],a.get('normalized',False))
   materials.append(copy.deepcopy(j['materials'][prim['material']]))
   prims.append({'attributes':attributes,'indices':add(idx.reshape(-1,1).astype('<u4'),5125,'SCALAR',index=True),'material':len(materials)-1,'mode':4})
  while len(nbuf)%4:nbuf.append(0)
  o={'asset':{'version':'2.0','generator':'Ashes of Eternity source supply extraction'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':name,'mesh':0}],'meshes':[{'name':name,'primitives':prims}],'materials':materials,'bufferViews':views,'accessors':acc,'buffers':[{'byteLength':len(nbuf)}]}
  js=json.dumps(o,separators=(',',':')).encode();js+=b' '*((-len(js))%4);path=out/(name+'.glb')
  path.write_bytes(struct.pack('<III',0x46546c67,2,12+8+len(js)+8+len(nbuf))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(nbuf),0x004e4942)+nbuf)
  rows[name]={'triangles':int(sum(len(s[2])//3 for s in selected)),'partial_triangles':partial,'native_size':(mx-mn).tolist(),'source_world_bounds':[mn.tolist(),mx.tolist()],'sha256':sha(path),'surface_slots':[m['name'] for m in materials]}
 return {'schema':1,'source':'original project tavern.glb','source_sha256':sha(src),'assets':rows}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 result=export(a.source,a.output);(a.output/'SOURCE_QA.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
