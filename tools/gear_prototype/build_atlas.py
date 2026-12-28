"""One wearable material atlas. Genuine CC0 Poly Haven leather+metal maps, artist-tinted and cropped."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance
import json
root=Path(__file__).parent
out=root/'atlas';out.mkdir(exist_ok=True)
N=2048; S=1024;A=np.zeros((N,N,3),np.uint8);R=np.zeros_like(A);T=np.zeros_like(A);T[:]=[128,128,255]
def im(folder,file,crop=None):
 p=Image.open(root/'materials'/folder/file).convert('RGB')
 if crop:p=p.crop(crop)
 return p.resize((S,S),Image.Resampling.LANCZOS)
def source(folder,crop=None,sat=1,val=1,tint=(1,1,1),rough_shift=0,metal=None,normal_scale=1):
 a=ImageEnhance.Color(im(folder,'albedo.jpg',crop)).enhance(sat);a=np.array(a,dtype=float)*val*np.array(tint)
 r=np.array(im(folder,'orm.png',crop),dtype=float)
 actual=np.array(im(folder,'roughness.jpg',crop),dtype=float).mean(2)
 r[:,:,1]=np.clip(actual+rough_shift,25,250)
 if metal is not None:r[:,:,2]=metal
 n=np.array(im(folder,'normal_gl.png',crop),dtype=float)/127.5-1.0
 n[:,:,:2]*=normal_scale;n[:,:,2]=np.sqrt(np.maximum(.03,1.-np.sum(n[:,:,:2]**2,axis=2)))
 return np.clip(a,0,255).astype(np.uint8),np.clip(r,0,255).astype(np.uint8),np.clip((n+1)*127.5,0,255).astype(np.uint8)
# Front of leather, iron single panel crop, dark sole/strap leather, rubbed edge leather.
for x,y,d in [
 (0,0,source('brown_leather',sat=.65,val=.78,tint=(.93,.88,.83),rough_shift=5,metal=0,normal_scale=.76)),
 (S,0,source('metal_plate_02',crop=(110,80,362,320),sat=.18,val=1.18,tint=(.90,.97,1.03),rough_shift=-8,normal_scale=.58)),
 (0,S,source('brown_leather',sat=.50,val=.45,tint=(.79,.73,.69),rough_shift=13,metal=0,normal_scale=.70)),
 (S,S,source('brown_leather',sat=.65,val=1.12,tint=(1.05,.95,.86),rough_shift=-2,metal=0,normal_scale=.70))]:
 a,r,n=d;A[y:y+S,x:x+S]=a;R[y:y+S,x:x+S]=r;T[y:y+S,x:x+S]=n
for name,data in [('albedo',A),('orm',R),('normal',T)]:Image.fromarray(data).save(out/(name+'.png'),compress_level=5)
print('Atlas authored; actual PBR maps and distinct material tiles')
