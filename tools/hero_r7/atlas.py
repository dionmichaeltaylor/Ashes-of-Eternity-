#!/usr/bin/env python3
"""R7 male survivor: real photographic skin, anatomically painted stubble, scanned fabrics/leather,
actual tailored garment normal/AO; one 2K PBR atlas. No branded/modern garment diffuse.
"""
from pathlib import Path
from PIL import Image,ImageFilter,ImageEnhance,ImageDraw
import numpy as np,argparse
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--hessian',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
N=2048;A=np.zeros((N,N,3),np.uint8);A[:]=[48,43,37];R=np.zeros_like(A);R[:,:,1]=220;T=np.zeros_like(A);T[:]=[128,128,255];rng=np.random.default_rng(9722)
def smooth(lo,hi,v):t=np.clip((v-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def normal(height,gain=1):
 gy,gx=np.gradient(height.astype(float));z=np.ones_like(gx);v=np.stack([-gx*gain,gy*gain,z],-1);v/=np.linalg.norm(v,axis=2,keepdims=True);return np.clip((v+1)*127.5,0,255).astype('uint8')
def tile(x,y,s,col,rough,n):A[y:y+s,x:x+s]=np.clip(col,0,255).astype(np.uint8);R[y:y+s,x:x+s,1]=np.clip(rough,0,255).astype(np.uint8);T[y:y+s,x:x+s]=np.clip(n,0,255).astype(np.uint8)
def rgb(path,s):return np.asarray(Image.open(path).convert('RGB').resize((s,s),Image.Resampling.LANCZOS)).astype(float)
def noise(s,l):return np.asarray(Image.fromarray(rng.integers(0,255,(l,l),dtype=np.uint8)).resize((s,s),Image.Resampling.BICUBIC)).astype(float)/255
# Paint physically localized skin weathering and beard mask in the original base mesh UV, not random face splatter.
v=[];uv=[];faces=[];g=''
for line in open(a.source/'base.obj'):
 t=line.split()
 if not t:continue
 if t[0]=='v':v.append(tuple(map(float,t[1:4])))
 elif t[0]=='vt':uv.append(tuple(map(float,t[1:3])))
 elif t[0]=='g':g=t[1]
 elif t[0]=='f' and g=='body':faces.append([tuple(int(q)-1 for q in x.split('/')[:2]) for x in t[1:]])
v=np.array(v);uv=np.array(uv);x,y,z=v.T;ax=np.abs(x)
# Head lower jaw and chin in the actual source coordinates. Leave lips, eyelids, nose and hairline clean.
front=smooth(.35,.87,z); jaw=smooth(6.28,6.54,y)*(1-smooth(6.93,7.20,y));side=smooth(.15,.38,ax);chin=(1-smooth(.40,.68,ax))*smooth(6.17,6.39,y)*(1-smooth(6.76,6.91,y))*smooth(.27,.64,z);cheek=jaw*side*front;must=smooth(6.76,6.84,y)*(1-smooth(7.00,7.08,y))*(1-smooth(.20,.38,ax))*smooth(.87,1.25,z);beard=np.maximum.reduce([cheek*.88,chin*front,.82*must]);beard*=smooth(6.25,6.50,y)*(1-smooth(7.10,7.30,y));
# Anatomical hand/forearm patina and temple weathering. Skin remains human, no corpse discoloration.
dirt=smooth(2.6,4.45,ax)*smooth(1.3,2.5,y)*(1-smooth(4.9,5.7,y));dirt=np.maximum(dirt,.25*smooth(6.8,7.8,y)*smooth(.42,.63,ax));
def project_mask(values,size=1024):
 im=Image.new('L',(size,size),0);d=ImageDraw.Draw(im)
 for f in faces:
  val=float(np.mean([values[i] for i,t in f]));
  if val<.003:continue
  pts=[(float(uv[t,0])*(size-1),(1-float(uv[t,1]))*(size-1)) for i,t in f];d.polygon(pts,fill=int(255*np.clip(val,0,1)))
 return np.asarray(im.filter(ImageFilter.GaussianBlur(4.0))).astype(float)/255
# Preserve more photographic facial detail in a dedicated 1024 tile rather than a tiny head island of the full skin.
# Source head island rectangle (top-origin), used identically by model.py for per-face UV remapping.
HEAD_RECT=(.60,.10,1.0,.875);S=2048;bm=project_mask(beard,S);dm=project_mask(dirt,S);Image.fromarray((bm*255).astype(np.uint8)).save(a.out/'beard_mask.png')
mid=rgb(a.source/'skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png',S);old=rgb(a.source/'skins/old_caucasian_male/old_lightskinned_male_diffuse.png',S);skin=mid*.45+old*.55
skin=skin*.88 + skin.mean(2,keepdims=True)*.065;grime=noise(S,65);skin*=1-.18*dm[...,None]*(.45+.55*grime[...,None]);
# Fine beard follicles, natural dark stubble over chin/jaw and upper lip; avoid lips.
redlip=np.clip((skin[:,:,0]-skin[:,:,1]-29)/62,0,1);bm*=1-.62*redlip;stubble=rng.random((S,S));stubble=np.where(stubble>.76,1.,0.);stubble=np.asarray(Image.fromarray((stubble*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.38))).astype(float)/255
amount=bm*(.32+.42*stubble+.10*(grime-.5));skin=skin*(1-amount[...,None])+np.array([26,20,19])[None,None,:]*amount[...,None]*.28
# Bake the actual CC0 brow photo directly onto the anatomical skin UV. This produces natural individual strands,
# avoiding a marker-like opaque eyebrow mesh. Closest-point triangle projection preserves the source head layout.
from scipy.spatial import cKDTree
tri=[];triu=[]
for f in faces:
    if np.mean([v[i,1] for i,t in f])<6.5:continue
    for k in range(1,len(f)-1):
        a0=[f[0],f[k],f[k+1]];tri.append([v[i] for i,t in a0]);triu.append([uv[t] for i,t in a0])
tri=np.array(tri);triu=np.array(triu);tree=cKDTree(tri.mean(1));bv=[];bu=[];bf=[]
for l in open(a.source/'eyebrows/eyebrow001/eyebrow001.obj'):
    q=l.split()
    if not q:continue
    if q[0]=='v':bv.append(list(map(float,q[1:4])))
    elif q[0]=='vt':bu.append(list(map(float,q[1:3])))
    elif q[0]=='f':bf.append([tuple(int(n)-1 for n in x.split('/')[:2]) for x in q[1:]])
bv=np.array(bv);bu=np.array(bu);mapped=[]
for point in bv:
    p=point+np.array([0.,-.155,.015]);_,kk=tree.query(p,k=min(14,len(tri)));best=None
    for k in np.atleast_1d(kk):
        t=tri[k];e0=t[1]-t[0];e1=t[2]-t[0];M=np.stack([e0,e1],1);coeff=np.linalg.lstsq(M,p-t[0],rcond=None)[0];w=np.array([1-coeff.sum(),coeff[0],coeff[1]]);w=np.clip(w,0,1);w/=max(1e-6,w.sum());dist=np.linalg.norm((t*w[:,None]).sum(0)-p)
        if best is None or dist<best[0]:best=(dist,(triu[k]*w[:,None]).sum(0))
    mapped.append(best[1])
mapped=np.array(mapped);bimg=np.asarray(Image.open(a.source/'eyebrows/eyebrow001/eyebrow001.png').convert('RGBA')).astype(float)/255.;bh,bw=bimg.shape[:2]
for f in bf:
    for k in range(1,len(f)-1):
        F0=[f[0],f[k],f[k+1]];target=np.array([mapped[i] for i,t in F0]);target=np.stack([target[:,0]*(S-1),(1-target[:,1])*(S-1)],1);source_uv=np.array([bu[t] for i,t in F0]);lo=np.maximum(0,np.floor(target.min(0)).astype(int));hi=np.minimum(S-1,np.ceil(target.max(0)).astype(int));
        if np.any(hi<lo):continue
        M=np.stack([target[1]-target[0],target[2]-target[0]],1)
        if abs(np.linalg.det(M))<1e-6:continue
        yy0,xx0=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1];pts=np.stack([xx0,yy0],-1);co=(pts-target[0])@np.linalg.inv(M).T;weights=np.stack([1-co.sum(-1),co[:,:,0],co[:,:,1]],-1);inside=(weights.min(-1)>=-.005);q=weights@source_uv;ix=np.clip((q[:,:,0]*(bw-1)).astype(int),0,bw-1);iy=np.clip(((1-q[:,:,1])*(bh-1)).astype(int),0,bh-1);c=bimg[iy,ix];alpha=c[:,:,3]*inside*.96;shade=np.clip(c[:,:,:3]*255*.78,0,255);p0=skin[lo[1]:hi[1]+1,lo[0]:hi[0]+1];p0[:]=p0*(1-alpha[...,None])+shade*alpha[...,None]
# Remove unused logo strip at lower-right of source photo; it is outside anatomical UV islands.
skin[int(S*.745):,int(S*.975):]=np.median(skin[100:200,100:200],axis=(0,1))
rough=np.clip(155+34*grime+32*bm,0,255);lum=skin.mean(2)/255;micro=rng.normal(0,.013,(S,S));skin_n=normal(lum*.13+micro+stubble*.014*bm,2.5)
def resize_tile(col,rough,n,size,rect=None):
    if rect is not None:
        x,y,X,Y=[int(q*S) for q in rect];col=col[y:Y,x:X];rough=rough[y:Y,x:X];n=n[y:Y,x:X]
    return (np.asarray(Image.fromarray(np.clip(col,0,255).astype(np.uint8)).resize((size,size),Image.Resampling.LANCZOS)),np.asarray(Image.fromarray(np.clip(rough,0,255).astype(np.uint8)).resize((size,size),Image.Resampling.LANCZOS)),np.asarray(Image.fromarray(n).resize((size,size),Image.Resampling.LANCZOS)))
a0,r0,n0=resize_tile(skin,rough,skin_n,1024,HEAD_RECT);tile(0,0,1024,a0,r0,n0)
a1,r1,n1=resize_tile(skin,rough,skin_n,512);tile(512,1536,512,a1,r1,n1)
# Authentic hessian weaves and scanned leather details. Texture breakup is subtle, not graphic camouflage.
h=rgb(a.hessian/'albedo.jpg',128).mean(2)/255;h=(h-h.mean())/(h.std()+1e-6)*.13+.50;h=np.clip(h,0,1);hn=rgb(a.hessian/'normal_gl.png',128)/127.5-1;hn[:,:,:2]*=.72;hn[:,:,2]=np.sqrt(np.maximum(.02,1-np.sum(hn[:,:,:2]**2,axis=2)));h512=np.tile(h,(4,4));hn512=np.tile(hn,(4,4,1));hnimg=(hn512+1)*127.5
for (X,Y),col,tag,rr in [((0,1024),(49,47,45),'scarf',233),((512,1024),(71,60,46),'wrap',216),((1024,1024),(79,69,57),'panel',229)]:
    coarse=noise(512,21);fine=noise(512,70);mud=noise(512,14);stain=np.clip((mud-.49)*.26+(coarse-.5)*.09,0,.18);w=.78+.34*h512+.14*(coarse-.5)+.06*(fine-.5)-stain;color=np.array(col)[None,None,:]*w[...,None]+stain[...,None]*np.array([15,10,5]);
    yy,xx=np.mgrid[:512,:512];edge0=np.minimum(yy,511-yy);side=np.minimum(xx,511-xx);edge1=np.minimum(edge0,side) if tag=='panel' else edge0;ed=np.exp(-edge1/5.5)*(.65+.35*fine);shadow=np.exp(-((edge1-8.)/4.)**2)*.09;color=color*(1-shadow[...,None])+ed[...,None]*np.array([15,13,10]);normal_factor=.74 if tag=='wrap' else .91;df=hn512.copy();df[:,:,:2]*=normal_factor;df[:,:,2]=np.sqrt(np.maximum(.02,1-np.sum(df[:,:,:2]**2,axis=2)));tile(X,Y,512,color,np.clip(rr-14*h512+18*ed,0,255),(df+1)*127.5)
# Real professionally baked garment folds. UV islands in source: pants central columns; shirt to left/right.
f=a.source/'clothes/male_casualsuit01';ao=np.asarray(Image.open(f/'male_casualsuit01_ao.png').convert('L').resize((1024,1024),Image.Resampling.LANCZOS)).astype(float)/255;nn=rgb(f/'male_casualsuit01_normal.png',1024)/127.5-1;yy,xx=np.mgrid[:1024,:1024];pants=(xx/1024>.35)&(xx/1024<.705);base=np.where(pants[...,None],np.array([53,48,43]),np.array([59,55,51])).astype(float);microfabric=np.tile(h,(8,8));normalfabric=np.tile(hn,(8,8,1));coarse=noise(1024,29);mud=noise(1024,18);wear=np.clip((mud-.53)*.36+.12*(coarse-.5),0,.23);col=base*(.65+.32*ao+.27*microfabric+.12*(coarse-.5)-wear)[...,None]+wear[...,None]*np.array([17,11,5]);col+=rng.normal(0,1.1,(1024,1024))[...,None];nn[:,:,:2]*=1.0;nn[:,:,:2]+=normalfabric[:,:,:2]*.27;nn[:,:,2]=np.sqrt(np.maximum(.02,1-np.sum(nn[:,:,:2]**2,axis=2)));nn[(yy<65)&(xx<260)]=[0,0,1] # unused source watermark pixels, explicitly blanked
# Source garment UV island seam outlines: subtle worn thread edge, dark seam trough and high roughness.
guv=[];edges={}
for l in open(f/'male_casualsuit01.obj'):
    q=l.split()
    if not q:continue
    if q[0]=='vt':guv.append(tuple(map(float,q[1:3])))
    elif q[0]=='f':
        ids=[int(p.split('/')[1])-1 for p in q[1:]]
        for i,j in zip(ids,ids[1:]+ids[:1]):key=tuple(sorted((i,j)));edges[key]=edges.get(key,0)+1
seam=Image.new('L',(1024,1024),0);d=ImageDraw.Draw(seam)
for (i,j),n0 in edges.items():
    if n0!=1:continue
    p0,p1=guv[i],guv[j];d.line([(p0[0]*1023,(1-p0[1])*1023),(p1[0]*1023,(1-p1[1])*1023)],fill=255,width=3)
seam0=np.asarray(seam.filter(ImageFilter.GaussianBlur(.9))).astype(float)/255;seamwide=np.asarray(seam.filter(ImageFilter.GaussianBlur(3.0))).astype(float)/255;col=col*(1-.16*seamwide[...,None])+seam0[...,None]*np.array([12,10,8]);
rough=np.clip(218+14*microfabric+9*coarse+20*seam0,0,255);tile(1024,0,1024,col,rough,(nn+1)*127.5)
# Scanned brown leather reauthored as weathered near-charcoal binding material (belt/worn boots).
ld=rgb(a.source/'brown_leather/albedo.jpg',512).mean(2)/255;ln=rgb(a.source/'brown_leather/normal.png',512);lr=np.asarray(Image.open(a.source/'brown_leather/roughness.jpg').convert('L').resize((512,512))).astype(float);col=np.array([62,44,32])[None,None,:]*(.53+1.1*ld[...,None]);tile(1536,1024,512,col,np.clip(lr*.85+22,158,230),ln)
# Source hair texture and actual baked directional relief; opaque triangle trimming is done by the geometry tool.
hair=a.source/'hair/short02';hi=Image.open(hair/'short02_diffuse.png').convert('RGBA').resize((512,512),Image.Resampling.LANCZOS);ar=np.asarray(hi).astype(float);ha=ar[:,:,3:4]/255;hc=(ar[:,:,:3]*ha+np.array([29,22,18])*(1-ha))*.64;hc=.72*hc+.28*hc.mean(2,keepdims=True);h_norm=rgb(hair/'short02_normal.png',512);h_norm=h_norm*.70+np.array([128,128,255])[None,None,:]*.30;tile(0,1536,512,hc,193,h_norm);Image.fromarray(ar[:,:,3].astype(np.uint8)).save(a.out/'hair_alpha.png')
e=rgb(a.source/'eyes/materials/brown_eye.png',256);tile(1024,1536,256,e,85,np.tile(np.array([128,128,255]),(256,256,1)))
# Actual CC0 brow strands re-cut as opaque geometry. The underlying skin photo stays visible elsewhere.
br=Image.open(a.source/'eyebrows/eyebrow001/eyebrow001.png').convert('RGBA').resize((256,256),Image.Resampling.LANCZOS);b=np.asarray(br).astype(float);ba=b[:,:,3:4]/255
# Retain individual photographic brow strand values; transparent portions blend to skin color, not a black painted strip.
bc=(b[:,:,:3]*.79)*ba+np.array([177,142,119])[None,None,:]*(1-ba);tile(1280,1536,256,bc,198,np.tile(np.array([128,128,255]),(256,256,1)));Image.fromarray(b[:,:,3].astype(np.uint8)).save(a.out/'brow_alpha.png')
shoe=rgb(a.source/'clothes/shoes03/shoes03_diffuse.png',512).mean(2)/255;col=np.array([63,49,38])[None,None,:]*(.55+1.55*shoe[...,None])*(.85+.12*noise(512,28)[...,None]);tile(1536,1536,512,col,np.clip(lr*.68+65,178,235),ln)
for name,arr in [('albedo',A),('normal',T),('roughness',R)]:Image.fromarray(arr).save(a.out/(name+'.png'),compress_level=5)
