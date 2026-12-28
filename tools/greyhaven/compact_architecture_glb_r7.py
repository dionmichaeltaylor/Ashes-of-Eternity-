"""Lossless static GLB packing: remove unused accessors and buffer regions left by
roof replacement; preserve every referenced vertex/index accessor value exactly.
No quantization or additional simplification, no material/node/scene changes."""
from pathlib import Path
import argparse,copy,hashlib,json,numpy as np
import refine_tavern_roof_r7 as r

def compact(src,out):
 j,b=r.load(src);assert not j.get('animations') and not j.get('skins') and not j.get('extensionsUsed'), 'static building only'
 old=copy.deepcopy(j);used=[]
 for mesh in j['meshes']:
  for p in mesh['primitives']:
   assert not p.get('targets');used.extend(p['attributes'].values());used.append(p['indices'])
 ma={k:i for i,k in enumerate(sorted(set(used)))};va=sorted({j['accessors'][k]['bufferView'] for k in ma}|{i['bufferView'] for i in j.get('images',[]) if 'bufferView' in i});mv={k:i for i,k in enumerate(va)};buf=bytearray();views=[]
 for k in va:
  p=copy.deepcopy(j['bufferViews'][k]);assert p.get('buffer',0)==0
  while len(buf)%4:buf.append(0)
  off=p.get('byteOffset',0);raw=b[off:off+p['byteLength']];p['byteOffset']=len(buf);buf.extend(raw);views.append(p)
 ac=[]
 for k in sorted(ma):
  p=copy.deepcopy(j['accessors'][k]);p['bufferView']=mv[p['bufferView']];ac.append(p)
 for mesh in j['meshes']:
  for p in mesh['primitives']:
   p['attributes']={k:ma[v] for k,v in p['attributes'].items()};p['indices']=ma[p['indices']]
 for i in j.get('images',[]):
  if 'bufferView' in i:i['bufferView']=mv[i['bufferView']]
 j['accessors']=ac;j['bufferViews']=views;r.write(out,j,buf);jj,bb=r.load(out)
 assert jj['nodes']==old['nodes'] and jj['materials']==old['materials'] and jj.get('scenes')==old.get('scenes')
 for k,i in ma.items():assert np.array_equal(r.accessor(old,b,k),r.accessor(jj,bb,i)),k
 return {'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'packed_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'source_bytes':src.stat().st_size,'packed_bytes':out.stat().st_size,'verified_exact_accessors':len(ma),'removed_accessors':len(old['accessors'])-len(ma),'note':'All referenced index/vertex data exact; no topology or visual changes. Original source geometry remains in original GLB and generation scripts.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();q=compact(a.source,a.output);print(json.dumps(q,indent=2));a.output.with_suffix('.packing.json').write_text(json.dumps(q,indent=2)+'\n')
