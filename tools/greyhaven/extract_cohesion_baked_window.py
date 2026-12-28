"""Select only the owner-reviewed Gothic window from exact 2K shared sculpt-bake GLB.
Preserve every source vertex/index attribute and mesh transform; downsample four
atlas textures to 1K (renormalize normal) for one mobile review facade. Keep original
2K source and lantern separate; no duplicate scaffold/mesh or external upload.
"""
from pathlib import Path
import argparse,copy,hashlib,io,json
import numpy as np
from PIL import Image
import refine_tavern_roof_r7 as r

def run(src,out):
 assert hashlib.sha256(src.read_bytes()).hexdigest()=='6bafe65e9e1c338ab985f936a95283ec3475e648fa5682c5bc5ddf2a92debd40'
 j,b=r.load(src);old=copy.deepcopy(j);assert j['nodes'][0]['name']=='Greyhaven_Mullioned_Window';j['nodes']=[j['nodes'][0]];j['meshes']=[j['meshes'][0]];j['scenes'][0]['nodes']=[0];used=[]
 for p in j['meshes'][0]['primitives']:used+=list(p['attributes'].values())+[p['indices']]
 ma={k:i for i,k in enumerate(sorted(set(used)))};image_by_view={i['bufferView']:i['name'] for i in j['images']};va=sorted({j['accessors'][k]['bufferView'] for k in ma}|set(image_by_view));mv={k:i for i,k in enumerate(va)};buf=bytearray();views=[];maps=[]
 for k in va:
  p=copy.deepcopy(j['bufferViews'][k]);assert p.get('buffer',0)==0
  off=p.get('byteOffset',0);raw=bytes(b[off:off+p['byteLength']]);
  if k in image_by_view:
   name=image_by_view[k];im=Image.open(io.BytesIO(raw));assert im.size==(2048,2048);im=im.convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)
   if 'Normal' in name:
    ar=np.array(im,dtype=np.float32)/255*2-1;ar[...,2]=np.maximum(ar[...,2],.025);ar/=np.maximum(1e-8,np.linalg.norm(ar,axis=2,keepdims=True));im=Image.fromarray(np.rint((ar*.5+.5)*255).astype(np.uint8),'RGB')
   obj=io.BytesIO();im.save(obj,format='PNG',optimize=True);raw=obj.getvalue();maps.append({'name':name,'source_size':[2048,2048],'runtime_size':[1024,1024],'runtime_sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
  while len(buf)%4:buf.append(0)
  p['byteOffset']=len(buf);p['byteLength']=len(raw);buf.extend(raw);views.append(p)
 ac=[]
 for k in sorted(ma):p=copy.deepcopy(j['accessors'][k]);p['bufferView']=mv[p['bufferView']];ac.append(p)
 for p in j['meshes'][0]['primitives']:p['attributes']={k:ma[v] for k,v in p['attributes'].items()};p['indices']=ma[p['indices']]
 for i in j['images']:i['bufferView']=mv[i['bufferView']]
 j['accessors']=ac;j['bufferViews']=views;r.write(out,j,buf);jj,bb=r.load(out);assert len(jj['nodes'])==len(jj['meshes'])==1 and jj['materials']==old['materials']
 for k,i in ma.items():assert np.array_equal(r.accessor(old,b,k),r.accessor(jj,bb,i)),k
 tris=sum(jj['accessors'][p['indices']]['count']//3 for p in jj['meshes'][0]['primitives']);assert tris==5564
 qa={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'result_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'actual_triangles':tris,'exact_accessors_verified':len(ma),'material_surfaces':len(jj['meshes'][0]['primitives']),'runtime_maps':maps,'original_source_2K_shared_window_lantern_retained_separately':True,'notes':'Actual 1K mobile window-only derivative; no source geometry/UVs/material parameters changed. Source baked window geometry/texture rights and CC0 scan credits from original sculpt-bake kit. Original lantern unpromoted.'};out.with_suffix('.qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.source,a.output)
