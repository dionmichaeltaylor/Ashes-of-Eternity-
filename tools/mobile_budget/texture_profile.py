#!/usr/bin/env python3
"""Only six ground photoscan sidecars; preserve source images and explicit backup."""
import argparse,json,hashlib
from pathlib import Path
from audit_assets import SELECTED
COMMON={'compress/mode':'2','compress/high_quality':'true','compress/channel_pack':'0','mipmaps/generate':'true','mipmaps/limit':'-1','detect_3d/compress_to':'0','process/fix_alpha_border':'false','process/premult_alpha':'false','process/normal_map_invert_y':'false','process/size_limit':'0'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def transform(text,normal):
 lines=text.splitlines(keepends=True);section='';need={**COMMON,'compress/normal_map':'1'if normal else '2'};seen=set()
 for i,line in enumerate(lines):
  if line.strip().startswith('['):section=line.strip()
  if section!='[params]'or '='not in line:continue
  k=line.split('=',1)[0]
  if k in need:
   if k in seen:raise ValueError('duplicate '+k)
   lines[i]=k+'='+need[k]+'\n';seen.add(k)
 if seen!=need.keys():raise ValueError('missing import options '+str(need.keys()-seen))
 return ''.join(lines)
def apply(root,backup):
 if backup.exists():raise ValueError('backup already exists')
 folder=root/'art/greyhaven/ground_art';todo=[]
 for name in sorted(SELECTED):
  p=folder/name;s=Path(str(p)+'.import')
  if not p.is_file()or not s.is_file():raise ValueError('import the six maps first: '+name)
  b=s.read_bytes();todo.append((p,s,b,transform(b.decode(),name.endswith('_N.webp')).encode()))
 backup.mkdir(parents=True);receipt=[]
 for p,s,b,new in todo:
  (backup/s.name).write_bytes(b);receipt.append({'source':p.relative_to(root).as_posix(),'source_sha256':sha(p),'sidecar':s.relative_to(root).as_posix(),'backup_file':s.name,'backup_sha256':hashlib.sha256(b).hexdigest()})
 (backup/'receipt.json').write_text(json.dumps(receipt,indent=2))
 for p,s,b,new in todo:s.write_bytes(new)
 return receipt
def restore(root,backup):
 rows=json.loads((backup/'receipt.json').read_text());todo=[]
 if len(rows)!=6:raise ValueError('incorrect backup')
 for r in rows:
  p=root/r['source'];s=root/r['sidecar'];b=backup/r['backup_file']
  if p.parent!=root/'art/greyhaven/ground_art'or p.name not in SELECTED or s!=Path(str(p)+'.import')or sha(p)!=r['source_sha256']or sha(b)!=r['backup_sha256']:raise ValueError('backup/source mismatch')
  todo.append((s,b.read_bytes()))
 for s,b in todo:s.write_bytes(b)
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('backup',type=Path);p.add_argument('--restore',action='store_true');a=p.parse_args();r=(restore if a.restore else apply)(a.root.resolve(),a.backup.resolve());print(json.dumps({'result':'restored'if a.restore else 'profile applied; reimport required','source_hashes_unchanged':True,'maps':len(r)}))
