"""Preserve exact original Greyhaven authored source prop triangles.
The kit is real source furniture and hand-built fence geometry, re-centered
for instancing. No primitive replacements or partial source-triangle cuts.
"""
import argparse,copy,hashlib,json,struct
from pathlib import Path
import numpy as np
from extract_recovery_supplies import matrix,DT,WIDTH
SPECS=[('FenceA','roadfencea','RoadFenceA',None,None),('FenceB','roadfenceb','RoadFenceB',None,None),('Woodpile','smithy','Smithy',{'GH_Bark','GH_Board','GH_EndGrain'},([9.3,-.3,-23.0],[12,1.15,-22.0])),('MarketGoods','merchant','Merchant',{'GH_Willow','GH_Apple','GH_Bread','GH_Clay'},None),('Lantern','gate_flanks','GateLeft',{'GH_Iron','GH_GateLantern'},([-6.5,2.1,14.22],[-5.7,3.0,14.8]))]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build(root,dst):
 raw=bytearray();views=[];acc=[];materials=[];mat_by_name={};meshes=[];nodes=[];audit={}
 def add(a,ct,typ,normalized=False,idx=False):
  raw.extend(b'\0'*((-len(raw))%4));off=len(raw);a=np.ascontiguousarray(a);raw.extend(a.tobytes());views.append({'buffer':0,'byteOffset':off,'byteLength':a.nbytes,'target':34963 if idx else 34962});r={'bufferView':len(views)-1,'componentType':ct,'count':len(a),'type':typ}
  if typ=='VEC3'and ct==5126:r.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  if normalized:r['normalized']=True
  acc.append(r);return len(acc)-1
 for name,asset,nodename,slots,region in SPECS:
  source=root/(asset+'.glb');d=source.read_bytes();n=struct.unpack_from('<I',d,12)[0];j=json.loads(d[20:20+n]);buf=d[28+n:];node=next(q for q in j['nodes']if q['name']==nodename);R=matrix(node.get('rotation',[0,0,0,1]));t=np.array(node.get('translation',[0,0,0]));selected=[];allpos=[];partial=0
  def read(k):
   a=j['accessors'][k];v=j['bufferViews'][a['bufferView']];return np.frombuffer(buf,dtype=DT[a['componentType']],count=a['count']*WIDTH[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],WIDTH[a['type']])
  for prim in j['meshes'][node['mesh']]['primitives']:
   mat=j['materials'][prim['material']];m=mat['name']
   if slots is not None and m not in slots:continue
   pos=read(prim['attributes']['POSITION'])@R.T+t;tri=read(prim['indices']).reshape(-1,3)
   if region and name=="GardenSeat":
    # Extract only whole welded source pieces: seat board and its two original
    # supporting legs. Nearby tabletop triangles crossing this selection are
    # not cut, and no other source piece is partially selected.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    v,ids=np.unique(np.round(pos,5),axis=0,return_inverse=True)
    x,y,z=ids[tri].T
    graph=coo_matrix((np.ones(len(x)*2),(np.r_[x,x],np.r_[y,z])),shape=(len(v),len(v))).tocsr()
    count,labels=connected_components(graph,directed=False)
    lo,hi=region;inside=np.all((v>=lo)&(v<=hi),axis=1)
    included=np.bincount(labels,weights=inside.astype(float),minlength=count)==np.bincount(labels,minlength=count)
    tri=tri[included[labels[ids[tri[:,0]]]]]
   elif region:
    lo,hi=region;inside=np.all((pos[tri]>=lo)&(pos[tri]<=hi),axis=2);partial+=int(np.count_nonzero(inside.any(1)&~inside.all(1)));tri=tri[inside.all(1)]
   if len(tri)==0:continue
   old,inv=np.unique(tri.reshape(-1),return_inverse=True);allpos.append(pos[old]);selected.append((prim,mat,old,inv,pos[old]))
  assert partial==0 and selected,(name,partial)
  P=np.concatenate(allpos);straight=np.eye(3)
  if name.startswith('Fence'):
   # Source road fence follows a diagonal road. Rigidly align its principal
   # length to local +Z, preserving every original face/normal and UV.
   _,axes=np.linalg.eigh(np.cov(P[:,[0,2]].T));axis=axes[:,-1];axis*=1 if axis[1]>0 else -1;angle=-np.arctan2(axis[0],axis[1]);c,s=np.cos(angle),np.sin(angle);straight=np.array([[c,0,s],[0,1,0],[-s,0,c]]);P=P@straight.T
  lo=P.min(0);hi=P.max(0);center=np.array([(lo[0]+hi[0])/2,lo[1],(lo[2]+hi[2])/2]);prims=[]
  for prim,mat,old,idx,pos in selected:
   attrs={}
   for key,k in prim['attributes'].items():
    ar=j['accessors'][k];v=read(k)[old].copy()
    if key=='POSITION':v=(pos@straight.T-center).astype('<f4')
    elif key in ['NORMAL','TANGENT']:v[:,:3]=(v[:,:3]@R.T@straight.T).astype('<f4')
    attrs[key]=add(v,ar['componentType'],ar['type'],ar.get('normalized',False))
   if mat['name'] not in mat_by_name:mat_by_name[mat['name']]=len(materials);materials.append(copy.deepcopy(mat))
   prims.append({'attributes':attrs,'indices':add(idx.reshape(-1,1).astype('<u4'),5125,'SCALAR',idx=True),'material':mat_by_name[mat['name']],'mode':4})
  nodes.append({'name':name,'mesh':len(meshes)});meshes.append({'name':name,'primitives':prims});audit[name]={'source':asset,'source_sha256':sha(source),'source_node':nodename,'triangles':sum(len(x[3])//3 for x in selected),'partial_source_triangles':partial,'native_dimensions':(hi-lo).tolist(),'source_bounds':[lo.tolist(),hi.tolist()],'materials':[x[1]['name']for x in selected]}
 raw.extend(b'\0'*((-len(raw))%4));o={'asset':{'version':'2.0','generator':'Ashes original authored Greyhaven prop extraction'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':meshes,'materials':materials,'bufferViews':views,'accessors':acc,'buffers':[{'byteLength':len(raw)}]};js=json.dumps(o,separators=(',',':')).encode();js+=b' '*((-len(js))%4);dst.write_bytes(struct.pack('<III',0x46546c67,2,12+8+len(js)+8+len(raw))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(raw),0x004e4942)+raw);return {'schema':1,'sha256':sha(dst),'bytes':dst.stat().st_size,'assets':audit}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);r=build(a.root,a.output/'authored_yard_props.glb');(a.output/'PROP_QA.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
