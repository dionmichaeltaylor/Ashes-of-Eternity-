"""One shared original Poly Haven CC0 photographed lime/stone wall PBR set.
Use verified root architecture pack source (not an AI-painted or upscaled texture).
2m tile, 2K source -> 1K mobile runtime. Preserve scan microstructure/roughness.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image
from pack_premium_pbr import normal,rgb,srgb,save_webp,gray,seam,digest

def run(root,out):
 out.mkdir(parents=True,exist_ok=True);p=root/'medieval_wall_01';records=next(q for q in json.loads((root/'manifest.json').read_text()) if q['asset']=='medieval_wall_01');info=json.loads((p/'info.json').read_text());assert info['dimensions']==[2000,2000];files={}
 for q in records['maps']:
  x=p/q['file'];raw=x.read_bytes();assert hashlib.md5(raw).hexdigest()==q['provider_md5'] and hashlib.sha256(raw).hexdigest()==q['sha256'] and len(raw)==q['bytes'];files[q['map']]=x
 base=rgb(files['Diffuse']);lum=gray(base)[...,None];base=srgb((.68*lum+.32*base)*np.array([.98,1.0,1.015]));norm=normal(files['nor_gl']);orm=rgb(files['arm']);orm[...,2]=0;orm=srgb(orm)
 Image.fromarray(base,'RGB').save(out/'HistoricLimeWall_A.jpg',quality=97,subsampling=0,optimize=True);save_webp(norm,out/'HistoricLimeWall_N.webp','RGB');save_webp(orm,out/'HistoricLimeWall_ORM.webp','RGB')
 qa={'source':records,'author':info['authors'],'dimensions_mm':info['dimensions'],'license_url':'https://polyhaven.com/en/license','runtime_size':1024,'runtime_maps':{x.name:{**digest(x),'size':[1024,1024]} for x in out.glob('HistoricLimeWall_*')},'normal':'OpenGL +Y normals renormalized after resize','roughness':'original ARM AO R and roughness G, non-metallic B=0','uv_scale':.5,'purpose':'lime-plaster infill actual textured substrate; no duplicate masonry grout over geometry','tile_edge_ratio':{'albedo':seam(base),'normal':seam(norm)},'budget':'3 unique 1024 maps; ~4 MiB ASTC 4x4 mipped estimate or 16 MiB raw RGBA8 mipped upper bound; no physical M2 measurement'}
 (out/'LIME_WALL_PROVENANCE.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.source,a.output)
