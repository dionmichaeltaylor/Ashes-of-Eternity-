#!/usr/bin/env python3
"""Original rag fabrics + CC0 MakeHuman photographic skin/eyes, packed for one PBR surface.
Run with Python 3, numpy, Pillow. Input sources documented in README.
"""
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
import numpy as np
import argparse
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--art',type=Path,default=Path('crypt/art'));p.add_argument('--hessian',type=Path,required=True);a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
N=2048; rng=np.random.default_rng(8406); A=np.zeros((N,N,3),np.uint8); A[:]=[74,66,56]; R=np.zeros_like(A);R[:,:,1]=220; T=np.zeros_like(A);T[:]=[128,128,255]
def normals(height, gain=1):
    gy,gx=np.gradient(height.astype(np.float32)); v=np.stack((-gx*gain,gy*gain,np.ones_like(gx)),axis=-1);v/=np.linalg.norm(v,axis=-1,keepdims=True);return np.clip((v+1)*127.5,0,255).astype('uint8')
def tile(x,y,s,c,r,n):
    A[y:y+s,x:x+s]=c;R[y:y+s,x:x+s,1]=r;T[y:y+s,x:x+s]=n
# Photographic skin in the original MakeHuman UV; retain scars, lip, nails and face coloration.
img=Image.open(a.source/'skins/middleage_asian_female/middleage_lightskinned_female_diffuse2.png').convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)
img=ImageEnhance.Color(img).enhance(.77); col=np.array(img).astype(float)
noise=Image.fromarray(rng.integers(0,256,(64,64),dtype=np.uint8)).resize((1024,1024),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(12)); grime=np.asarray(noise).astype(float)/255
col=col*(.72+.19*grime[...,None]);col=col*(1-.12*(grime[...,None]>.62)); lum=col.mean(2)/255; micro=rng.normal(0,.021,(1024,1024)); n=normals(lum*.10+micro,1.6); tile(0,0,1024,np.clip(col,0,255).astype('uint8'),np.clip(169+grime*38,0,255).astype('uint8'),n)
# Re-author colour from the project's licensed fabric texture; broad grime, fine linen cross-weave, scuffed directional fibre.
h=np.asarray(Image.open(a.hessian/'albedo.jpg').convert('RGB').resize((64,64),Image.Resampling.LANCZOS)).mean(2)/255; base=np.tile(h,(8,8));base=(base-base.mean())/(base.std()+1e-5)*.16+.5; base=np.clip(base,0,1)
normal_h=np.asarray(Image.open(a.hessian/'normal_gl.png').convert('RGB').resize((64,64),Image.Resampling.LANCZOS)).astype(float)/127.5-1.; normal_h=np.tile(normal_h,(8,8,1))
Y,X=np.mgrid[:512,:512]; 
for k,(x,y,basecolor) in enumerate([(1024,1536,(111,98,79)),(1536,1536,(72,70,60)),(0,1024,(150,136,110)),(512,1024,(58,47,39)),(1024,1024,(107,94,70)),(1536,1024,(84,75,62))]):
    coarse=np.asarray(Image.fromarray(rng.integers(0,255,(26,26),dtype=np.uint8)).resize((512,512),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(2))).astype(float)/255
    weave=np.sin(X*np.pi/2)*.030 + np.sin(Y*np.pi/2)*.032; fine=rng.normal(0,.033,(512,512)); stain=np.asarray(Image.fromarray(rng.integers(0,255,(7,7),dtype=np.uint8)).resize((512,512),Image.Resampling.BICUBIC)).astype(float)/255; dirt=np.clip((stain-.50)*2.8+.14*(coarse-.5),0,.54);mod=.76+.46*base+.20*(coarse-.5)+weave*.20+fine*.55-dirt; c=np.clip(np.array(basecolor)[None,None,:]*mod[:,:,None] + dirt[...,None]*np.array([18,11,3]),0,255).astype('uint8'); r=np.clip(209+base*29+coarse*10,0,255).astype('uint8'); detail=normal_h.copy(); detail[:,:,:2]*=.64;detail[:,:,2]=np.sqrt(np.maximum(.03,1-np.sum(detail[:,:,:2]**2,axis=2)));n=np.clip((detail+1)*127.5,0,255).astype('uint8'); tile(x,y,512,c,r,n)
# CC0 professionally baked cloth relief from MakeHuman garment UV. Brand graphics and jeans diffuse excluded.
# Original garment is entirely re-authored to a medieval loden/linen palette, with local mud and weave over baked folds.
folder=a.source/'clothes/female_casualsuit01'; ao=np.asarray(Image.open(folder/'female_casualsuit01_ao.png').convert('L').resize((1024,1024),Image.Resampling.LANCZOS)).astype(float)/255
nn=np.asarray(Image.open(folder/'female_casualsuit01_normal.png').convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)).astype(float)/127.5-1
# Generate exact UV coverage from connectivity, so top and pants remain
# physically distinct fabrics including UV islands below the middle seam.
v=[];uv=[];faces=[]
for line in open(folder/'female_casualsuit01.obj'):
    t=line.split()
    if not t:continue
    if t[0]=='v':v.append(list(map(float,t[1:4])))
    elif t[0]=='vt':uv.append(list(map(float,t[1:3])))
    elif t[0]=='f':faces.append([tuple(int(q)-1 for q in x.split('/')[:2]) for x in t[1:]])
from collections import defaultdict
adj=defaultdict(set)
for f in faces:
    ii=[i for i,t in f]
    for i in ii:adj[i].update(ii)
unseen=set(adj);groups=[]
while unseen:
    g={unseen.pop()};stack=list(g)
    while stack:
        new=adj[stack.pop()]&unseen;unseen-=new;g|=new;stack.extend(new)
    groups.append(g)
V=np.array(v);top=max(groups,key=lambda g:V[list(g),1].mean());mask=Image.new('L',(1024,1024));d=ImageDraw.Draw(mask)
for f in faces:
    if f[0][0] in top:d.polygon([(round(1023*uv[t][0]),round(1023*(1-uv[t][1]))) for i,t in f],fill=255)
mask=mask.filter(ImageFilter.MaxFilter(11));shirt=np.asarray(mask)>127
Y,X=np.mgrid[:1024,:1024];color=np.where(shirt[...,None],np.array([98,89,74]),np.array([59,59,51])).astype(float)
coarse=np.asarray(Image.fromarray(rng.integers(0,255,(22,22),dtype=np.uint8)).resize((1024,1024),Image.Resampling.BICUBIC)).astype(float)/255
mud=np.asarray(Image.fromarray(rng.integers(0,255,(10,10),dtype=np.uint8)).resize((1024,1024),Image.Resampling.BICUBIC)).astype(float)/255
micro=np.tile(base,(2,2)); dirt=np.clip((mud-.47)*2.8+(coarse-.5)*.52,0,.62); col=color*(.67+.20*micro+.27*ao+.24*(coarse-.5)-dirt)[...,None]+dirt[...,None]*np.array([25,17,7]); col+=rng.normal(0,1.9,(1024,1024))[...,None]
# Preserve wrinkle direction, add fine hessian without overwhelming it at the permanent game camera distance.
detail=np.tile(normal_h,(2,2,1)); nn[:,:,:2]*=1.02;nn[:,:,:2]+=detail[:,:,:2]*.24;nn[:,:,2]=np.sqrt(np.maximum(.015,1-np.sum(nn[:,:,:2]**2,axis=2))); r=np.clip(213+micro*20+coarse*12,0,255).astype(np.uint8);tile(1024,0,1024,np.clip(col,0,255).astype(np.uint8),r,np.clip((nn+1)*127.5,0,255).astype(np.uint8))
# CC0 short03 source haircut: composite its transparent RGB onto dark hair, to support the game's one opaque material.
hi=Image.open(a.source/'hair/short03/short03_diffuse.png').convert('RGBA').resize((512,512),Image.Resampling.LANCZOS); ar=np.asarray(hi).astype(float);ha=ar[:,:,3:4]/255;hc=np.clip(ar[:,:,:3]*np.array([.78,.72,.67])[None,None,:]*ha+np.array([30,22,17])*(1-ha),0,255);tile(0,1536,512,hc.astype(np.uint8),200,normals((hc.mean(2)/255)*.10,1.2)); Image.fromarray(ar[:,:,3].astype('uint8')).save(a.output/'hair_alpha.png')
# Real iris from CC0 official pack. Plain sclera pixels remain separate from fabric.
e=Image.open(a.source/'eyes/materials/brown_eye.png').convert('RGB').resize((512,512),Image.Resampling.LANCZOS);tile(512,1536,512,np.asarray(e),90,np.tile(np.array([128,128,255],dtype=np.uint8),(512,512,1)))
for name,arr in [('albedo',A),('normal',T),('roughness',R)]: Image.fromarray(arr).save(a.output/(name+'.png'),compress_level=5)
