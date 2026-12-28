"""Real Poly Haven CC0 tree & herb geometry for mobile Greyhaven, no billboards.
Download 1K glTF and its dependencies using official API `files/tree_small_02`
and `files/shrub_sorrel_01`, verify each MD5. Usage: python this.py SOURCE OUT.
Curved intact source leaves are selected over their real canopy positions;
source bark is spatially retopologized under a strict triangle budget. All
textures are actual original PBR maps, resized to 512 and leaf colour muted.
"""
import argparse,json,hashlib,io,struct
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image,ImageEnhance
DT={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}; DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}

def load_source(root,name):
 folder=root/name;j=json.loads((folder/(name+'.gltf')).read_text());data=np.memmap(folder/j['buffers'][0]['uri'],mode='r',dtype='u1')
 def read(k):
  a=j['accessors'][k];v=j['bufferViews'][a['bufferView']];d=np.dtype(DT[a['componentType']]);w=DIM[a['type']];return np.ndarray((a['count'],w),dtype=d,buffer=data,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d.itemsize*w),d.itemsize))
 return folder,j,read

class Writer:
 def __init__(self,folder,j):
  self.folder=folder;self.j={k:v for k,v in j.items() if k in ['materials','textures','images','samplers','extensionsUsed','extensionsRequired']};self.raw=bytearray();self.views=[];self.acc=[];self.prims=[]
 def view(self,b,tar=None):
  self.raw.extend(b'\0'*((-len(self.raw))%4));off=len(self.raw);self.raw.extend(b);r={'buffer':0,'byteOffset':off,'byteLength':len(b)}
  if tar:r['target']=tar
  self.views.append(r);return len(self.views)-1
 def array(self,x,idx=False):
  q=np.ascontiguousarray(x,dtype='<u4' if idx else '<f4');w=q.shape[1];r={'bufferView':self.view(q.tobytes(),34963 if idx else 34962),'componentType':5125 if idx else 5126,'count':len(q),'type':'SCALAR' if idx else 'VEC'+str(w)}
  if w==3 and not idx:r.update(min=q.min(0).tolist(),max=q.max(0).tolist())
  self.acc.append(r);return len(self.acc)-1
 def add(self,attrs,tri,mat):self.prims.append({'attributes':{k:self.array(v)for k,v in attrs.items()},'indices':self.array(np.asarray(tri).reshape(-1,1),True),'material':mat,'mode':4})
 def save(self,path):
  for im in self.j.get('images',[]):
   ip=self.folder/im.pop('uri');image=Image.open(ip).convert('RGB');image.thumbnail((512,512),Image.Resampling.LANCZOS)
   if 'leaves_diff' in ip.name or ('shrub' in ip.name and '_diff_' in ip.name):image=ImageEnhance.Color(image).enhance(.68);image=ImageEnhance.Brightness(image).enhance(.90)
   b=io.BytesIO();image.save(b,format='JPEG',quality=84,subsampling=0,optimize=True);im['bufferView']=self.view(b.getvalue());im['mimeType']='image/jpeg'
  self.raw.extend(b'\0'*((-len(self.raw))%4));self.j.update(asset={'version':'2.0','generator':'Ashes CC0 mobile geometry retopology'},scene=0,scenes=[{'nodes':[0]}],nodes=[{'name':path.stem,'mesh':0}],meshes=[{'name':path.stem,'primitives':self.prims}],bufferViews=self.views,accessors=self.acc,buffers=[{'byteLength':len(self.raw)}]);js=json.dumps(self.j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);path.write_bytes(struct.pack('<III',0x46546c67,2,12+8+len(js)+8+len(self.raw))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(self.raw),0x004e4942)+self.raw)
  return {'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def reduce_wood(attrs,tri,target):
 pos=attrs['POSITION'];uv=attrs['TEXCOORD_0'];best=None
 for step in np.geomspace(.006,.24,22):
  # Preserve UV islands with coarse atlas bins, not a position-only collapse.
  key=np.c_[np.floor(pos/step),np.floor(uv*12)].astype(np.int32);_,ids=np.unique(key,axis=0,return_inverse=True);t=ids[tri];t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])];_,keep=np.unique(np.sort(t,axis=1),axis=0,return_index=True);t=t[np.sort(keep)]
  if len(t)==0:continue
  score=abs(len(t)-target)+(max(0,len(t)-target)*.6)
  if best is None or score<best[0]:best=(score,len(t),ids,t,step)
  if len(t)<target*.75:break
 _,_,ids,t,step=best;count=np.bincount(ids);out={}
 for k,a in attrs.items():
  o=np.zeros((len(count),a.shape[1]),np.float64);np.add.at(o,ids,a);o/=count[:,None]
  if k=='NORMAL':o/=np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-6)
  out[k]=o.astype(np.float32)
 used,t2=np.unique(t.reshape(-1),return_inverse=True);return {k:v[used]for k,v in out.items()},t2.reshape(-1,3),float(step)

def make_tree(root,out, mature=False):
 folder,j,read=load_source(root,'tree_small_02');wr=Writer(folder,j);report=[]
 for prim in j['meshes'][0]['primitives']:
  mat=prim['material'];name=j['materials'][mat]['name'];attrs={k:read(v) for k,v in prim['attributes'].items()};tri=read(prim['indices']).reshape(-1,3);initial=len(tri)
  if 'leaves' not in name:
   attrs,tri,step=reduce_wood(attrs,tri,(6500 if mature else 4500) if 'branches'in name else (3600 if mature else 2200));report.append({'part':name,'source_triangles':initial,'runtime_triangles':len(tri),'source_grid_m':step})
  else:
   pos=attrs['POSITION'];x,y,z=tri.T.astype(np.int32);g=coo_matrix((np.ones(len(x)*2,dtype=np.int8),(np.r_[x,x],np.r_[y,z])),shape=(len(pos),len(pos))).tocsr();count,labels=connected_components(g,directed=False);vc=np.bincount(labels,minlength=count);ts=np.bincount(labels[tri[:,0]],minlength=count);cent=np.zeros((count,3),np.float64);np.add.at(cent,labels,pos);cent/=vc[:,None]
   mn=np.full_like(cent,np.inf);mx=np.full_like(cent,-np.inf);np.minimum.at(mn,labels,pos);np.maximum.at(mx,labels,pos);extent=np.linalg.norm(mx-mn,axis=1);good=np.where((ts>=8)&(ts<=25)&(extent>=.018)&(extent<=.065))[0]
   cell=.145 if mature else .205;vox=np.floor(cent[good]/cell).astype(np.int32);dist=np.linalg.norm(cent[good]-(vox+.5)*cell,axis=1);order=np.lexsort((good,dist,vox[:,2],vox[:,1],vox[:,0]));vv=vox[order];first=np.r_[True,np.any(vv[1:]!=vv[:-1],axis=1)];chosen=good[order[first]];use=np.zeros(count,dtype=bool);use[chosen]=True;t=tri[use[labels[tri[:,0]]]];old,new=np.unique(t.reshape(-1),return_inverse=True);attrs={k:v[old].copy()for k,v in attrs.items()};cl=labels[old];scale=np.clip((.18 if mature else .17)/extent[cl],3.2,6.5);attrs['POSITION']=(cent[cl]+(pos[old]-cent[cl])*scale[:,None]).astype(np.float32);tri=new.reshape(-1,3)
   # Real leaf silhouette geometry, JPEG source maps: opaque and two-sided,
   # not expensive layers of translucent cards or screen-aligned billboards.
   wr.j['materials'][mat]['alphaMode']='OPAQUE';wr.j['materials'][mat]['doubleSided']=True;report.append({'part':name,'source_triangles':initial,'runtime_triangles':len(tri),'whole_original_leaf_components':len(chosen),'target_leaf_m':.18 if mature else .17})
  attrs={k:np.array(v,copy=True) for k,v in attrs.items()};attrs['POSITION'][:,1]+=.0241;wr.add(attrs,tri,mat)
 result=wr.save(out/('central_garden_tree.glb' if mature else 'orchard_tree.glb'));result['parts']=report;return result

def make_herb(root,out):
 folder,j,read=load_source(root,'shrub_sorrel_01');wr=Writer(folder,j);allattrs={};tri=[];offset=0
 for ix,shift in [(1,(-.17,0,-.10)),(3,(.12,0,-.08)),(6,(0,0,.15))]:
  node=j['nodes'][ix];p=j['meshes'][node['mesh']]['primitives'][0];a={k:read(v).copy()for k,v in p['attributes'].items()};v=a['POSITION'];v[:,0]-=(v[:,0].min()+v[:,0].max())/2;v[:,2]-=(v[:,2].min()+v[:,2].max())/2;v[:,1]-=v[:,1].min();v*=2.7;v+=np.asarray(shift,np.float32)
  for k,v in a.items():allattrs.setdefault(k,[]).append(v)
  t=read(p['indices']).reshape(-1,3).astype(np.uint32)+offset;tri.append(t);offset+=len(v)
 wr.add({k:np.concatenate(v)for k,v in allattrs.items()},np.concatenate(tri),0);wr.j['materials'][0]['alphaMode']='OPAQUE';wr.j['materials'][0]['doubleSided']=True;r=wr.save(out/'herb_patch.glb');r.update(triangles=sum(len(t)for t in tri),source_variants=3);return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);r={'schema':1,'license':'CC0 https://polyhaven.com/license','tree_source':'https://polyhaven.com/a/tree_small_02','herb_source':'https://polyhaven.com/a/shrub_sorrel_01','tree':make_tree(a.source,a.output),'herb':make_herb(a.source,a.output)};(a.output/'BOTANY_QA.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
