#!/usr/bin/env python3
"""Actual base-mip decoded texture comparison; albedo encoded sRGB, roughness
alpha linear, normal angular error after tangent-space XY reconstruction."""
import argparse,json,math
from pathlib import Path
from PIL import Image
import numpy as np
from audit_assets import SELECTED
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-8)
def decode_rg(a):
 xy=a[...,:2]/127.5-1;z=np.sqrt(np.maximum(1-(xy**2).sum(axis=-1),.00001));return norm(np.concatenate([xy,z[...,None]],axis=-1))
def scalar(a,b):
 d=a-b;v=np.abs(d);mse=float((d*d).mean());return {'MAE':float(v.mean()),'P95':float(np.quantile(v,.95)),'PSNR_dB':20*math.log10(255/math.sqrt(mse))if mse>0 else None}
def compare(source,decoded):
 rows=[]
 for name in sorted(SELECTED):
  a=np.asarray(Image.open(source/name).convert('RGBA'),dtype=np.float32);b=np.asarray(Image.open(decoded/(Path(name).stem+'.png')).convert('RGBA'),dtype=np.float32);assert a.shape==b.shape
  row={'texture':name}
  if name.endswith('_N.webp'):
   n=norm(a[...,:3]/127.5-1);m=decode_rg(b);angles=np.degrees(np.arccos(np.clip((n*m).sum(axis=-1),-1,1)))
   row.update(normal_angle_mean_deg=float(angles.mean()),normal_angle_p95_deg=float(np.quantile(angles,.95)),angle_over_15_percent=float((angles>15).mean()*100))
  else:row.update(albedo_encoded_sRGB=scalar(a[...,:3],b[...,:3]),roughness_linear_alpha=scalar(a[...,3],b[...,3]))
  rows.append(row)
 return {'scope':'Actual decoded base mip, not device performance','rows':rows}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('decoded',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();s=json.dumps(compare(a.source,a.decoded),indent=2);print(s)
 if a.out:a.out.write_text(s+'\n')
