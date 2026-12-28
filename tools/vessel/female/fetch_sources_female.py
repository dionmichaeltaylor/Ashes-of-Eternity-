#!/usr/bin/env python3
"""Fetch strictly public CC0 female asset input sources; validate every used source hash."""
from pathlib import Path
import hashlib,urllib.request,sys,zipfile,json
D=Path(sys.argv[1]);D.mkdir(parents=True,exist_ok=True)
H=Path(sys.argv[2]);H.mkdir(parents=True,exist_ok=True)
meta=json.load(open(Path(__file__).with_name('source_manifest.json')))
BASE='https://raw.githubusercontent.com/makehumancommunity/makehuman/'+meta['makehuman_revision']+'/'
def fetch(url,p,sha):
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=sha:
        with urllib.request.urlopen(url,timeout=120) as r,p.open('wb') as f:
            while True:
                data=r.read(1024*1024)
                if not data:break
                f.write(data)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==sha, f'Hash mismatch: {p}'
    print(p)
def srcpath(file):
    if file=='LICENSE.MakeHuman.assets.md':return 'LICENSE.ASSETS.md'
    if file=='base.obj':return 'makehuman/data/3dobjs/base.obj'
    if file.startswith('default'):return 'makehuman/data/rigs/'+file
    if file.startswith('head-'):return 'makehuman/data/targets/head/'+file
    if file.endswith('.target'):return 'makehuman/data/targets/macrodetails/'+file
    return None
pack=D/'assets.zip';fetch('https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip',pack,meta['system_assets_zip_sha256'])
with zipfile.ZipFile(pack) as z:
    for file,f in meta['files'].items():
        path=srcpath(file)
        if path:fetch(BASE+path,D/file,f['sha256'])
        else:
            z.extract(file,D);assert hashlib.sha256((D/file).read_bytes()).hexdigest()==f['sha256'],f'Hash mismatch {file}'
for filename,url,sha in [('albedo.jpg','https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/hessian_230/hessian_230_diff_2k.jpg','1c1d66e3764dded1cfafa5147ea56a28ef7648e3c5cae6892b8dada92d408685'),('normal_gl.png','https://dl.polyhaven.org/file/ph-assets/Textures/png/2k/hessian_230/hessian_230_nor_gl_2k.png','a15dc22dfdc3a57715afca999ae417266096146f63a1f6219066a91d58d65b9d')]:fetch(url,H/filename,sha)
