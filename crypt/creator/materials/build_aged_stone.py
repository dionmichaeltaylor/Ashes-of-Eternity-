"""Author physically sensible age/weathering material from two real CC0 scans.
Usage: python build_aged_stone.py <existing_repo_rock_dir> <verified_polyhaven_lichen_runtime_dir> <out>
Both normal maps are OpenGL +Y; interpolate decoded vectors, normalize.
"""
from pathlib import Path
import hashlib,json,sys
import numpy as np
from PIL import Image
rock,lichen,out=map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
paths=[rock/'rock.webp',rock/'rock_n.webp',lichen/'albedo.jpg',lichen/'normal_gl.png',lichen/'roughness.png']
def load(p,mode='RGB'):return np.asarray(Image.open(p).convert(mode).resize((1024,1024),Image.Resampling.LANCZOS),dtype=np.float32)/255
# Color blends in linear light before encoding sRGB.
a,b=load(paths[0]),load(paths[2])
lin=(a**2.2*.56+b**2.2*.44)**(1/2.2)
# Preserve weathered stone undertone, not warm orange fake illumination.
lin=lin*np.array([.97,1.02,1.055],np.float32)
Image.fromarray(np.uint8(np.clip(lin*255,0,255))).save(out/'aged_stone_albedo.webp',quality=96,method=6)
na=load(paths[1])*2-1; nb=load(paths[3])*2-1
n=.48*na+.52*nb;n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-5)
Image.fromarray(np.uint8(np.clip((n*.5+.5)*255,0,255))).save(out/'aged_stone_normal.png',optimize=True)
r=load(paths[4],'L')
r=np.clip(.25+r*.67,0,1)
Image.fromarray(np.uint8(r*255)).save(out/'aged_stone_roughness.png',optimize=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest={"license":"CC0 derived blend of two real scans (existing project stone + Poly Haven lichen_rock)",
"polyhaven":"https://polyhaven.com/a/lichen_rock","license_source":"https://polyhaven.com/license",
"inputs":[{"name":p.name,"sha256":sha(p)} for p in paths],
"polyhaven_original_provenance":json.loads((lichen/'provenance.json').read_text()),
"derived":[{"name":p.name,"sha256":sha(p),"bytes":p.stat().st_size} for p in sorted(out.glob("aged_stone_*"))]}
(out/'MATERIAL_PROVENANCE.json').write_text(json.dumps(manifest,indent=2))
