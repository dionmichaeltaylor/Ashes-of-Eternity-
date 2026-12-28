"""Greyhaven R6 material-only test: CC0 Poly Haven 2K source -> compact 1K runtime.
Recreates from source directory with API files/info and the indicated downloaded maps;
checks all API MD5 checksums before reading, no upscaling, no painted lighting.
"""
from pathlib import Path
import argparse,hashlib,json,math
from PIL import Image
import numpy as np

SIZE=1024
FAMILIES={
    'SlateFace': ('rock_01','structure','A weathered granite-like neutral-grey surface; no baked shingle grid on modeled slate tiles.'),
    'WeatheredTimber': ('rough_wood','structure','Natural cracked timber, not a photo of several already-modeled boards.'),
    'WeatheredMasonry': ('rock_04','structure','Coarse weathered rock, neutral earth tones; masonry seams are supplied by mesh geometry.'),
    'IrregularSetts': ('cobblestone_floor_001','ground','Uneven worn paving stones with dirt, moss and coherent stone/joint normals.'),
    'StonyDirt': ('stony_dirt_path','ground','Real gravel, fine organic debris and packed dirt with distinct roughness.'),
    'SparseGround': ('sparse_grass','ground','Real roots, sparse grass tufts and damp soil; no cloudy painted noise.'),
}

def digest(path):
    b=path.read_bytes();return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}

def scan(path,kind,ext,api):
    p=path/(kind+'.'+ext);x=api[kind]['2k'][ext];raw=p.read_bytes()
    assert hashlib.md5(raw).hexdigest()==x['md5'],p
    return p,{'kind':kind,'url':x['url'],'md5':x['md5'],**digest(p)}

def rgb(path):
    return np.array(Image.open(path).convert('RGB').resize((SIZE,SIZE),Image.Resampling.LANCZOS),dtype=np.float32)/255

def srgb(arr):
    return np.rint(np.clip(arr,0,1)*255).astype(np.uint8)

def gray(a):return a@np.array([.2126,.7152,.0722],dtype=np.float32)

def grade(a,key):
    # Retain source detail; material color grading modifies hue/contrast, never bakes lighting.
    y=gray(a)[...,None]
    if key=='SlateFace':
        a=(y*.84+a*.16)*1.10*np.array([1.095,1.04,.965])
    elif key=='WeatheredMasonry':
        a=(y*.66+a*.34)*.98*np.array([1.02,1.,.95])
    elif key=='WeatheredTimber':
        a=(y*.30+a*.70)*1.12*np.array([1.045,1.,.955])
    elif key=='IrregularSetts':
        a=(y*.22+a*.78)*.96*np.array([1.015,1.,.975])
    elif key=='StonyDirt':
        a=y*.50+a*.50
        # Subdue over-bright isolated gravel without discarding photographed grain.
        # Tone around a mineral-earth average; raw scan was visibly speckled at game camera.
        a=np.array([.34,.305,.27])+(a-a.mean(axis=(0,1)))*.48
    elif key=='SparseGround':
        a=(y*.25+a*.75)*.97
    return a

def normal(path):
    n=rgb(path)*2-1
    # Normalize after downsampling, preserving coherent +Y tangent-space directions.
    n[...,2]=np.maximum(.025,n[...,2]);n/=np.maximum(1e-8,np.linalg.norm(n,axis=2,keepdims=True))
    return srgb(n*.5+.5)

def save_webp(a,path,mode):Image.fromarray(a,mode).save(path,lossless=True,quality=100,method=4)

def seam(a):
    b=a.astype(np.float32);return float((np.abs(b[0]-b[-1]).mean()+np.abs(b[:,0]-b[:,-1]).mean())/(np.abs(np.diff(b,axis=0)).mean()+np.abs(np.diff(b,axis=1)).mean()+1e-5))

def make(root,out):
    out.mkdir(parents=True,exist_ok=True)
    manifest={'license':'CC0 1.0 Universal','license_url':'https://polyhaven.com/en/license','credit':'Poly Haven, https://polyhaven.com','pack':'Greyhaven texture-only R6.1 review (matte roof/wood and subdued dirt after actual native R6 visual QA). 2K real source -> 1024 x 1024 runtime. No AI upscaling, no displacement, no geometry changes.','source_resolution':2048,'runtime_resolution':SIZE,'materials':{},'maps':{}}
    for key,(source,typ,purpose) in FAMILIES.items():
        path=root/source;api=json.loads((path/'api.json').read_text());info=json.loads((path/'info.json').read_text());
        a,ad=scan(path,'Diffuse','jpg',api);n,nd=scan(path,'nor_gl','png',api);kind,ext=('arm','png') if typ=='structure' else ('Rough','jpg');r,rd=scan(path,kind,ext,api)
        base=srgb(grade(rgb(a),key));norm=normal(n);rough=rgb(r)
        stem=out/key
        if typ=='structure':
            if key in ("SlateFace","WeatheredTimber"):
                # Raw photo roughness (~.51 mean) looked plasticky under project lights.
                # Preserve scanned local roughness variation within dry weathered matte material.
                rough[...,1]=.68+.27*rough[...,1]
            orm=srgb(rough);orm[...,2]=0 # nonmetallic natural surfaces
            Image.fromarray(base,'RGB').save(str(stem)+'_A.jpg',quality=97,subsampling=0,optimize=True)
            save_webp(orm,Path(str(stem)+'_ORM.webp'),'RGB')
        else:
            roughness=srgb(gray(rough));save_webp(np.dstack([base,roughness]),Path(str(stem)+'_AR.webp'),'RGBA')
        save_webp(norm,Path(str(stem)+'_N.webp'),'RGB')
        manifest['materials'][key]={'source':source,'url':'https://polyhaven.com/a/'+source,'purpose':purpose,'author':info['authors'],'source_dimensions_mm':info['dimensions'],'original_max_resolution':info['max_resolution'],'maps':[ad,nd,rd],'normal_convention':'OpenGL +Y; renormalized after resize','packing':'sRGB albedo + independent linear roughness alpha' if typ=='ground' else 'separate sRGB RGB albedo; packed linear AO/Roughness/0 metallic','tile_edge_to_interior_difference':{'albedo':round(seam(base),4),'normal':round(seam(norm),4)},'roughness_mean':round(float((rough[...,1] if typ=='structure' else gray(rough)).mean()),4)}
        print(key,manifest['materials'][key]['tile_edge_to_interior_difference'],flush=True)
    for p in sorted(out.iterdir()):
        if p.suffix not in ('.jpg','.webp'):continue
        manifest['maps'][p.name]={'size':[SIZE,SIZE],**digest(p)}
    manifest['budget']={'unique_runtime_maps':len(manifest['maps']),'source_disk_bytes':sum(x['bytes'] for x in manifest['maps'].values()),'1k_rgba8_mipped_mib_upper_bound':len(manifest['maps'])*4*4/3,'astc_4x4_8bpp_mipped_mib_estimate':len(manifest['maps'])*4/3,'note':'Estimated active maps only, not measured device VRAM or FPS. R4/R3 old sources retained for provenance/fallback; export-all adds storage.'}
    (out/'PROVENANCE.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Packed',len(manifest['maps']),'shared 1K runtime maps')

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('out',type=Path);p=a.parse_args();make(p.source,p.out)
