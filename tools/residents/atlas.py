#!/usr/bin/env python3
"""Original rag fabrics + CC0 MakeHuman photographic skin/eyes, packed for one PBR surface.
Run with Python 3, numpy, Pillow. Input sources documented in README.
"""
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance
import numpy as np
import argparse
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--art',type=Path,default=Path('crypt/art'));p.add_argument('--hessian',type=Path,required=True);p.add_argument('--profile',choices=['innkeeper','blacksmith','merchant'],required=True);a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
N=2048; rng=np.random.default_rng(8406); A=np.zeros((N,N,3),np.uint8); A[:]=[74,66,56]; R=np.zeros_like(A);R[:,:,1]=220; T=np.zeros_like(A);T[:]=[128,128,255]
def normals(height, gain=1):
    gy,gx=np.gradient(height.astype(np.float32)); v=np.stack((-gx*gain,gy*gain,np.ones_like(gx)),axis=-1);v/=np.linalg.norm(v,axis=-1,keepdims=True);return np.clip((v+1)*127.5,0,255).astype('uint8')
def tile(x,y,s,c,r,n):
    A[y:y+s,x:x+s]=c;R[y:y+s,x:x+s,1]=r;T[y:y+s,x:x+s]=n
# Photographic skin in the original MakeHuman UV; retain scars, lip, nails and face coloration.
skin={'innkeeper':'skins/old_caucasian_male/old_lightskinned_male_diffuse.png','blacksmith':'skins/middleage_african_male/middleage_darkskinned_male_diffuse.png','merchant':'skins/old_asian_male/old_lightskinned_male_diffuse2.png'}[a.profile];img=Image.open(a.source/skin).convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)
img=ImageEnhance.Color(img).enhance(.77); col=np.array(img).astype(float)
noise=Image.fromarray(rng.integers(0,256,(64,64),dtype=np.uint8)).resize((1024,1024),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(12)); grime=np.asarray(noise).astype(float)/255
dirt=.13 if a.profile=='blacksmith' else .06;col=col*(.86+.12*grime[...,None]);col=col*(1-dirt*(grime[...,None]>.54)); lum=col.mean(2)/255; micro=rng.normal(0,.021,(1024,1024)); n=normals(lum*.10+micro,1.6); tile(0,0,1024,np.clip(col,0,255).astype('uint8'),np.clip(169+grime*38,0,255).astype('uint8'),n)
# Re-author colour from the project's licensed fabric texture; broad grime, fine linen cross-weave, scuffed directional fibre.
h=np.asarray(Image.open(a.hessian/'albedo.jpg').convert('RGB').resize((64,64),Image.Resampling.LANCZOS)).mean(2)/255; base=np.tile(h,(8,8));base=(base-base.mean())/(base.std()+1e-5)*.16+.5; base=np.clip(base,0,1)
normal_h=np.asarray(Image.open(a.hessian/'normal_gl.png').convert('RGB').resize((64,64),Image.Resampling.LANCZOS)).astype(float)/127.5-1.; normal_h=np.tile(normal_h,(8,8,1))
Y,X=np.mgrid[:512,:512];
pal={'innkeeper':[(105,75,53),(69,55,43),(151,132,102),(65,46,31),(148,124,89),(115,93,68)],'blacksmith':[(83,77,65),(63,60,51),(109,99,80),(50,36,25),(70,48,33),(72,65,54)],'merchant':[(83,87,68),(58,62,63),(111,112,90),(53,47,36),(67,76,70),(87,87,73)]}[a.profile]
for k,((x,y),basecolor) in enumerate(zip([(1024,1536),(1536,1536),(0,1024),(512,1024),(1024,1024),(1536,1024)],pal)):
    coarse=np.asarray(Image.fromarray(rng.integers(0,255,(26,26),dtype=np.uint8)).resize((512,512),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(2))).astype(float)/255
    weave=np.sin(X*np.pi/2)*.030 + np.sin(Y*np.pi/2)*.032; fine=rng.normal(0,.033,(512,512)); stain=np.asarray(Image.fromarray(rng.integers(0,255,(7,7),dtype=np.uint8)).resize((512,512),Image.Resampling.BICUBIC)).astype(float)/255; dirt=np.clip((stain-.52)*1.65+.16*(coarse-.5),0,.27);mod=.76+.46*base+.20*(coarse-.5)+weave*.20+fine*.55-dirt; c=np.clip(np.array(basecolor)[None,None,:]*mod[:,:,None] + dirt[...,None]*np.array([18,11,3]),0,255).astype('uint8'); r=np.clip(209+base*29+coarse*10,0,255).astype('uint8'); detail=normal_h.copy(); detail[:,:,:2]*=.64;detail[:,:,2]=np.sqrt(np.maximum(.03,1-np.sum(detail[:,:,:2]**2,axis=2)));n=np.clip((detail+1)*127.5,0,255).astype('uint8'); tile(x,y,512,c,r,n)
if a.profile=='innkeeper':
    yy,xx=np.mgrid[:512,:512]; smears=[]
    for cx,cy,rx,ry,strength in [(118,353,62,93,.16),(354,416,94,55,.19),(270,221,49,58,.12),(430,100,38,60,.09)]:smears.append(strength*np.exp(-((xx-cx)/rx)**2-((yy-cy)/ry)**2))
    wear=np.clip(sum(smears)+.045*(base-.5)+rng.normal(0,.014,(512,512)),0,.29);c=np.array([141,119,87])[None,None,:]*(.84+.24*base[...,None]-wear[...,None]);tile(1024,1024,512,np.clip(c,0,255).astype(np.uint8),235,np.clip((normal_h*.80+np.array([0,0,.20])+1)*127.5,0,255).astype(np.uint8))
# Physically scanned brown leather for actual waist straps / merchant pouch and the smith's dense work apron.
leather_path=a.source/'brown_leather';lv=np.asarray(Image.open(leather_path/'albedo.jpg').convert('RGB').resize((512,512),Image.Resampling.LANCZOS)).astype(float);lg=lv.mean(2)/255; ln=np.asarray(Image.open(leather_path/'normal.png').convert('RGB').resize((512,512),Image.Resampling.LANCZOS));lr=np.asarray(Image.open(leather_path/'roughness.jpg').convert('L').resize((512,512),Image.Resampling.LANCZOS));k=np.clip(.65+.80*lg,.65,1.20);leather=np.array([65,45,31])[None,None,:]*k[...,None];tile(512,1024,512,np.clip(leather,0,255).astype(np.uint8),np.maximum(lr,190),ln)
if a.profile=='blacksmith':
    coarse=np.asarray(Image.fromarray(rng.integers(0,255,(12,12),dtype=np.uint8)).resize((512,512),Image.Resampling.BICUBIC)).astype(float)/255; soot=np.clip((coarse-.40)*.65,0,.36);l=leather*(.80+.20*lg[...,None]-soot[...,None]);tile(1024,1024,512,l.clip(0,255).astype(np.uint8),np.maximum(lr,198),ln)
# CC0 professionally baked cloth relief from MakeHuman garment UV. Brand graphics and jeans diffuse excluded.
# Original garment is entirely re-authored to a medieval loden/linen palette, with local mud and weave over baked folds.
folder=a.source/'clothes/male_casualsuit06'; ao=np.asarray(Image.open(folder/'male_casualsuit06_ao.png').convert('L').resize((1024,1024),Image.Resampling.LANCZOS)).astype(float)/255
nn=np.asarray(Image.open(folder/'male_casualsuit06_normal.png').convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)).astype(float)/127.5-1
Y,X=np.mgrid[:1024,:1024]; shirt=Y<445;shirt_col,pants_col={'innkeeper':([119,87,60],[79,66,50]),'blacksmith':([96,87,73],[64,58,49]),'merchant':([84,90,78],[62,66,65])}[a.profile];color=np.where(shirt[...,None],np.array(shirt_col),np.array(pants_col)).astype(float)
coarse=np.asarray(Image.fromarray(rng.integers(0,255,(22,22),dtype=np.uint8)).resize((1024,1024),Image.Resampling.BICUBIC)).astype(float)/255
mud=np.asarray(Image.fromarray(rng.integers(0,255,(10,10),dtype=np.uint8)).resize((1024,1024),Image.Resampling.BICUBIC)).astype(float)/255
micro=np.tile(base,(2,2)); dirt=np.clip((mud-.47)*2.8+(coarse-.5)*.52,0,.62); col=color*(.67+.20*micro+.27*ao+.24*(coarse-.5)-dirt)[...,None]+dirt[...,None]*np.array([25,17,7]); col+=rng.normal(0,1.9,(1024,1024))[...,None]
# Preserve wrinkle direction, add fine hessian without overwhelming it at the permanent game camera distance.
detail=np.tile(normal_h,(2,2,1)); nn[:,:,:2]*=1.02;nn[:,:,:2]+=detail[:,:,:2]*.24;nn[:,:,2]=np.sqrt(np.maximum(.015,1-np.sum(nn[:,:,:2]**2,axis=2))); r=np.clip(213+micro*20+coarse*12,0,255).astype(np.uint8);tile(1024,0,1024,np.clip(col,0,255).astype(np.uint8),r,np.clip((nn+1)*127.5,0,255).astype(np.uint8))
# CC0 short04 source haircut: composite its transparent RGB onto dark hair, to support the game's one opaque material.
hair={'innkeeper':'short04','blacksmith':'short01','merchant':'short02'}[a.profile];hi=Image.open(a.source/'hair'/hair/(hair+'_diffuse.png')).convert('RGBA').resize((512,512),Image.Resampling.LANCZOS); ar=np.asarray(hi).astype(float);ha=ar[:,:,3:4]/255;hc=np.clip(ar[:,:,:3]*ha+np.array([36,29,23])*(1-ha),0,255);hc=hc*.72+hc.mean(2,keepdims=True)*.28+(24 if a.profile=='innkeeper' else 9 if a.profile=='merchant' else 0);tile(0,1536,512,np.clip(hc,0,255).astype(np.uint8),200,normals((hc.mean(2)/255)*.10,1.2)); Image.fromarray(ar[:,:,3].astype('uint8')).save(a.output/'hair_alpha.png')
# Real iris from CC0 official pack. Plain sclera pixels remain separate from fabric.
e=Image.open(a.source/'eyes/materials/brown_eye.png').convert('RGB').resize((512,512),Image.Resampling.LANCZOS);tile(512,1536,512,np.asarray(e),90,np.tile(np.array([128,128,255],dtype=np.uint8),(512,512,1)))
shoe=np.asarray(Image.open(a.source/'clothes/shoes03/shoes03_diffuse.png').convert('RGB').resize((512,512),Image.Resampling.LANCZOS)).astype(float);sv=shoe.mean(2)/255; dust=np.clip((sv-.18)*.8,0,.45);leather=np.array([66,50,38])[None,None,:]*(.55+sv[...,None]*1.8)+dust[...,None]*np.array([38,27,17]);tile(1536,1536,512,np.clip(leather,0,255).astype(np.uint8),209,normals(sv*.18,1.4))
for name,arr in [('albedo',A),('normal',T),('roughness',R)]: Image.fromarray(arr).resize((1024,1024),Image.Resampling.LANCZOS).save(a.output/(name+'.png'),compress_level=5)
