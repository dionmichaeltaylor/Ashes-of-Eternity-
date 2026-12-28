#!/usr/bin/env python3
"""Fetch only public CC0 source assets. No private reference uploads or paid tools."""
from pathlib import Path
import hashlib,urllib.request,sys,zipfile
D=Path(sys.argv[1]);D.mkdir(parents=True,exist_ok=True)
base='https://raw.githubusercontent.com/makehumancommunity/makehuman/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/'
def fetch(url,path,sha):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
        with urllib.request.urlopen(url,timeout=120) as r, path.open('wb') as f:
            while True:
                b=r.read(1024*1024)
                if not b:break
                f.write(b)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==sha, f'Source hash mismatch: {path}'
    print(path.name,sha)
for remote,local,sha in [('3dobjs/base.obj','base.obj','8e761e6624b8f54536409135d1636da63b32486a90d4897f84e121d144f6fb4c'),('rigs/default.mhskel','default.mhskel','99f179bce0aa850b45d4191a1d0d234c5851f881c057439470ded3bddf729a24'),('rigs/default_weights.mhw','default_weights.mhw','0f3641d651ae3d00ad6b4ccee43142edb109d3bd909d27d9e4139ef1beed8625'),('targets/head/head-age-incr.target','head-age-incr.target','ff677345bd81e3f439bdf75496bbee620ca3c3f029955a546837afd283abf73a'),('targets/head/head-fat-decr.target','head-fat-decr.target','00473b6069f9cf6c05a2f1fd0c0bae20bb4ec45e9552bb5695f1d1533f3cc119'),('targets/head/head-rectangular.target','head-rectangular.target','bbfcbd4d6334df18515e73abb707b8a948adb74e0aba88a728c8e146dd5f4e4b')]:fetch(base+remote,D/local,sha)
pack=D/'assets.zip';fetch('https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip',pack,'b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107')
with zipfile.ZipFile(pack) as z:
    for name in z.namelist():
        if name.startswith(('skins/middleage_caucasian_male/','eyes/low-poly/','eyes/materials/brown','hair/short04/','clothes/male_casualsuit06/')) and not name.endswith('/'):z.extract(name,D)
for filename,url,sha in [('albedo.jpg','https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/hessian_230/hessian_230_diff_2k.jpg','1c1d66e3764dded1cfafa5147ea56a28ef7648e3c5cae6892b8dada92d408685'),('normal_gl.png','https://dl.polyhaven.org/file/ph-assets/Textures/png/2k/hessian_230/hessian_230_nor_gl_2k.png','a15dc22dfdc3a57715afca999ae417266096146f63a1f6219066a91d58d65b9d')]:fetch(url,D/'hessian_230'/filename,sha)
