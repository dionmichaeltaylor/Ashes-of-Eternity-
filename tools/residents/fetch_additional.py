#!/usr/bin/env python3
"""Pinned CC0 resident art inputs, after tools/vessel/fetch_sources.py."""
from pathlib import Path
import json,hashlib,urllib.request,sys,zipfile
root=Path(sys.argv[1]);here=Path(__file__).resolve().parent
def fetch(url,path,sha):
 path.parent.mkdir(parents=True,exist_ok=True)
 if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
  with urllib.request.urlopen(url,timeout=120) as r: path.write_bytes(r.read())
 assert hashlib.sha256(path.read_bytes()).hexdigest()==sha,f'Hash mismatch: {path}'
for x in json.loads((here/'extra_sources.json').read_text()):fetch(x['url'],root/x['file'],x['sha256'])
for x in json.loads((here/'brown_leather_provenance.json').read_text()):fetch(x['url'],root/'brown_leather'/x['filename'],x['sha256'])
pack=root/'assets.zip';assert hashlib.sha256(pack.read_bytes()).hexdigest()=='b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107'
with zipfile.ZipFile(pack) as z:
 for n in z.namelist():
  if n.startswith(('skins/old_caucasian_male/','skins/middleage_african_male/','skins/old_asian_male/','hair/short01/','hair/short02/','hair/short04/','clothes/shoes03/')) and not n.endswith('/'):z.extract(n,root)
print('Pinned CC0 resident art inputs ready')
