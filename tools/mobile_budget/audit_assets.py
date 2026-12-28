#!/usr/bin/env python3
"""Godot 4.7.2 offline source and generated texture inventory.

Source totals are not resident VRAM, source triangle counts not draw calls.
Actual GST2 metadata is used only when present; absent import data stays unknown.
"""
import argparse,collections,hashlib,io,json,math,struct,subprocess
from pathlib import Path
from PIL import Image
IMAGES={'.png','.jpg','.jpeg','.webp','.bmp','.tga'}
SELECTED={f'{a}_{b}.webp' for a in ('DampEarth','MossLitter','WeatheredCobble') for b in ('AR','N')}
FORMATS={0:'L8',1:'LA8',2:'R8',3:'RG8',4:'RGB8',5:'RGBA8',17:'BC1',18:'BC2',19:'BC3',20:'BC4',21:'BC5',22:'BC7',23:'BC6H',24:'BC6H',25:'ETC1',26:'ETC2_R11',27:'ETC2_R11S',28:'ETC2_RG11',29:'ETC2_RG11S',30:'ETC2_RGB8',31:'ETC2_RGBA8',32:'ETC2_RGB8A1',33:'ETC2_RA_RG',34:'DXT5_RA_RG',35:'ASTC_4x4',36:'ASTC_4x4_HDR',37:'ASTC_8x8',38:'ASTC_8x8_HDR'}
RAW={0:1,1:2,2:1,3:2,4:3,5:4,6:2,7:2,8:4,9:8,10:12,11:16,12:2,13:4,14:6,15:8,16:4}
BLOCK={i:(4,8 if i in [17,20,25,26,27,30,32] else 16) for i in range(17,37)};BLOCK.update({37:(8,16),38:(8,16)})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def full_mips(w,h):return int(math.floor(math.log2(max(w,h))))
def levels(w,h,mips):
 yield w,h
 for _ in range(mips):
  if w==h==1:break
  w,h=max(1,w//2),max(1,h//2);yield w,h
def bytes_format(w,h,fmt,mips=0):
 if fmt in RAW:return sum(a*b*RAW[fmt] for a,b in levels(w,h,mips))
 if fmt in BLOCK:
  block,bs=BLOCK[fmt];return sum(math.ceil(a/block)*math.ceil(b/block)*bs for a,b in levels(w,h,mips))
 return None
def read_import(p):
 r={'state':'missing','params':{},'paths':{}}
 if not p.is_file():return r
 r['state']='present';sect=''
 for line in p.read_text(errors='replace').splitlines():
  line=line.strip()
  if line.startswith('[')and line.endswith(']'):sect=line[1:-1]
  elif '=' in line:
   k,v=line.split('=',1)
   try:v=json.loads(v)
   except ValueError:pass
   if sect=='params':r['params'][k]=v
   elif sect=='remap'and k.startswith('path'):r['paths'][k]=v
 return r
def ctex_info(p):
 with p.open('rb') as f:b=f.read(52)
 if len(b)!=52:raise ValueError('truncated CTEX')
 magic,version,w,h,*_=struct.unpack_from('<4s8I',b)
 if magic!=b'GST2' or version!=1:raise ValueError('unsupported CTEX header')
 kind,iw,ih,mips,fmt=struct.unpack_from('<IHHII',b,36)
 payload=bytes_format(iw,ih,fmt,mips);actual=p.stat().st_size
 if kind==0 and payload is not None and actual!=52+payload:raise ValueError('raw CTEX payload mismatch')
 return {'container_bytes':actual,'width':iw,'height':ih,'mip_levels':mips+1,'format':FORMATS.get(fmt,str(fmt)),'format_id':fmt,'data_format_id':kind,'nominal_payload_bytes':payload,'RGB8_as_RGBA8_upper_bytes':bytes_format(iw,ih,5,mips) if fmt==4 else payload,'raw_payload_verified':kind==0 and payload is not None}
def semantic(p):
 n=p.name.lower()
 if any(k in n for k in ('_n.','_normal','nor_gl')):return 'normal_linear'
 if '_ar.'in n:return 'sRGB_albedo_linear_roughness_alpha'
 if any(k in n for k in ('_orm','_arm','roughness','_rough.','_ao.','height','mask','context')):return 'linear_data'
 if any(k in n for k in ('_a.','basecolor','albedo','_diff','diffuse')):return 'sRGB_color'
 return 'unspecified_review'
def glb_info(p):
 with p.open('rb') as f:
  magic,ver,n=struct.unpack('<III',f.read(12));assert magic==0x46546c67 and ver==2 and n==p.stat().st_size
  l,t=struct.unpack('<II',f.read(8));assert t==0x4e4f534a
  j=json.loads(f.read(l));f.read(8);start=f.tell()
  tris=verts=surfaces=0
  for m in j.get('meshes',[]):
   for q in m.get('primitives',[]):
    surfaces+=1;v=j['accessors'][q['attributes']['POSITION']]['count'];verts+=v
    c=j['accessors'][q['indices']]['count'] if 'indices'in q else v;mode=q.get('mode',4);tris+=c//3 if mode==4 else max(0,c-2)if mode in (5,6)else 0
  embedded=[]
  for im in j.get('images',[]):
   if 'bufferView'not in im:continue
   v=j['bufferViews'][im['bufferView']];f.seek(start+v.get('byteOffset',0));b=f.read(v['byteLength']);d={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'mime':im.get('mimeType')}
   try:
    with Image.open(io.BytesIO(b))as i:d.update(width=i.width,height=i.height)
   except Exception:pass
   embedded.append(d)
 return {'source_bytes':p.stat().st_size,'mesh_resources':len(j.get('meshes',[])),'primitive_surfaces':surfaces,'source_triangles':tris,'source_vertices':verts,'materials':len(j.get('materials',[])),'embedded_images':embedded}
def assets(root):
 try:paths=subprocess.check_output(['git','ls-files','-z','--',root.name],cwd=root.parent,stderr=subprocess.DEVNULL).decode().split('\0')
 except (FileNotFoundError,subprocess.CalledProcessError):paths=[]
 if any(paths):return [root.parent/x for x in paths if x and Path(x).suffix.lower() in IMAGES|{'.glb'}]
 return [x for x in root.rglob('*')if x.is_file()and '.godot'not in x.parts and x.suffix.lower()in IMAGES|{'.glb'}]
def audit(root):
 tx=[];meshes=[];errors=[];dup=collections.defaultdict(list)
 for p in sorted(assets(root)):
  if not p.is_file():continue
  rel=p.relative_to(root).as_posix();side=read_import(Path(str(p)+'.import'));par=side['params']
  try:
   if p.suffix.lower()=='.glb':
    meshes.append(dict(path=rel,import_generate_lods=par.get('meshes/generate_lods'),**glb_info(p)));continue
   with Image.open(p)as i:w,h,mode=i.width,i.height,i.mode
   m=full_mips(w,h)if par.get('mipmaps/generate')else 0
   if par.get('mipmaps/limit',-1)>=0:m=min(m,par['mipmaps/limit'])
   fmt=5 if 'A'in mode or mode=='P'else 4 if mode=='RGB'else 0
   art=[]
   for k,v in side['paths'].items():
    f=root/v.removeprefix('res://')
    if f.is_file()and f.suffix=='.ctex':art.append(dict(variant=k,path=v,**ctex_info(f)))
   x={'path':rel,'sha256':sha(p),'width':w,'height':h,'source_mode':mode,'source_bytes':p.stat().st_size,'semantic':semantic(p),'sidecar':side['state'],'params':{k:par.get(k)for k in ['compress/mode','compress/high_quality','compress/normal_map','mipmaps/generate','mipmaps/limit','detect_3d/compress_to','process/fix_alpha_border']},'actual_imports':art,'nominal_decoded_bytes':bytes_format(w,h,fmt,m)}
   x['mobile_payload_estimate_only']=bytes_format(w,h,35,m)if par.get('compress/mode')==2 and par.get('compress/high_quality')else x['nominal_decoded_bytes']if par.get('compress/mode',0)in(0,1,3)else None
   tx.append(x);dup[x['sha256']].append(rel)
  except Exception as e:errors.append({'path':rel,'error':str(e)})
 selected=[x for x in tx if 'ground_art/'in x['path'] and Path(x['path']).name in SELECTED]
 for x in selected:
  a=next((v for v in x['actual_imports']if v['variant']=='path.astc'),next((v for v in x['actual_imports']if v['variant']=='path'),None))
  x['chosen_mobile_payload_bytes']=a['nominal_payload_bytes']if a else x['mobile_payload_estimate_only'];x['chosen_mobile_upper_bytes']=a['RGB8_as_RGBA8_upper_bytes']if a else None
 sm=lambda rows,key:sum(v[key]for v in rows if isinstance(v.get(key),int))
 return {'schema':1,'scope':'Source inventory + actual imported cache metadata; not device resident totals','stats':{'textures':len(tx),'glbs':len(meshes),'texture_source_bytes':sm(tx,'source_bytes'),'GLB_source_bytes':sm(meshes,'source_bytes'),'source_triangles_not_frame':sm(meshes,'source_triangles'),'source_surfaces_not_draw':sm(meshes,'primitive_surfaces'),'embedded_images':sum(len(x['embedded_images'])for x in meshes),'images_at_least_2048':sum(max(x['width'],x['height'])>=2048 for x in tx),'images_at_least_4096':sum(max(x['width'],x['height'])>=4096 for x in tx),'textures_with_actual_imports':sum(bool(x['actual_imports'])for x in tx),'actual_import_artifacts':sum(len(x['actual_imports'])for x in tx),'sidecar_absent':sum(x['sidecar']=='missing'for x in tx),'likely_uncompressed_PBR':sum(x['semantic']in ['normal_linear','sRGB_albedo_linear_roughness_alpha','linear_data']and x['params']['compress/mode']in (0,1,3)for x in tx)},'selected':selected,'selected_mobile_payload_bytes':sm(selected,'chosen_mobile_payload_bytes'),'selected_mobile_upper_bytes':sm(selected,'chosen_mobile_upper_bytes'),'duplicate_source_exact_bytes':[v for v in dup.values()if len(v)>1],'textures':tx,'glbs':meshes,'errors':errors}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();r=audit(a.root.resolve());s=json.dumps(r,indent=2)
 if a.out:a.out.write_text(s+'\n');print(json.dumps({k:r[k]for k in ['stats','selected_mobile_payload_bytes','selected_mobile_upper_bytes','errors']},indent=2))
 else:print(s)
 raise SystemExit(bool(r['errors']))
