#!/usr/bin/env python3
"""Loss-controlled core glTF JPEG repacking. Keeps every mesh/accessor byte unchanged.
Use no chroma subsampling for normal vectors; validate pixel and normal-angle errors.
"""
import sys,struct,json,io,math
import numpy as np
from PIL import Image
from pathlib import Path
path=Path(sys.argv[1]); data=path.read_bytes(); n=struct.unpack_from('<I',data,12)[0]; j=json.loads(data[20:20+n]); old=data[28+n:]; new=bytearray(); images={im['bufferView']:im for im in j['images']}; metrics=[]
for i,v in enumerate(j['bufferViews']):
    off=v.get('byteOffset',0); seg=old[off:off+v['byteLength']]
    if i in images:
        im=images[i]; pic=Image.open(io.BytesIO(seg)).convert('RGB'); name=im.get('name',''); quality=97 if 'normal' in name.lower() else 95 if 'albedo' in name.lower() else 97
        x=io.BytesIO();pic.save(x,format='JPEG',quality=quality,subsampling=0,optimize=True); enc=x.getvalue(); orig=np.asarray(pic).astype(np.float32); after=np.asarray(Image.open(x)).astype(np.float32); mae=float(np.mean(np.abs(orig-after))); metric={'name':name,'original_bytes':len(seg),'jpeg_bytes':len(enc),'mean_abs_channel_error_255':round(mae,3)}
        if 'normal' in name.lower():
            a=orig/127.5-1;b=after/127.5-1;a/=np.linalg.norm(a,axis=2,keepdims=True);b/=np.linalg.norm(b,axis=2,keepdims=True); angle=np.arccos(np.clip(np.sum(a*b,axis=2),-1,1))*180/math.pi;metric['normal_angle_mean_deg']=round(float(angle.mean()),3);metric['normal_angle_p95_deg']=round(float(np.percentile(angle,95)),3)
            if metric['normal_angle_p95_deg']>3.:raise RuntimeError('normal compression exceeds tolerance')
        if mae>3.0:raise RuntimeError('texture compression exceeds tolerance')
        metrics.append(metric);seg=enc;im['mimeType']='image/jpeg'
    while len(new)%4:new.append(0)
    v['byteOffset']=len(new);v['byteLength']=len(seg);new.extend(seg)
while len(new)%4:new.append(0)
j['buffers'][0]['byteLength']=len(new);js=json.dumps(j,separators=(',',':')).encode();js+=b' '*(-len(js)%4);out=b'glTF'+struct.pack('<II',2,12+8+len(js)+8+len(new))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(new),b'BIN\0')+new;path.write_bytes(out)
print(json.dumps({'original_bytes':len(data),'compact_bytes':len(out),'texture_metrics':metrics},indent=2))
