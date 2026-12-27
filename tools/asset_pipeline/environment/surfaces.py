#!/usr/bin/env python3
"""Original periodic procedural environment materials. NumPy/Pillow required.
BaseColor is authored display/sRGB values; normal is +Y (verify UE green flip);
ORM is linear, R=AO (white), G=roughness, B=metallic (zero).
"""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image

def sat(x): return np.clip(x,0,1)
def smooth(a,b,v):
    t=sat((v-a)/(b-a)); return t*t*(3-2*t)
def field(x,y,rng,bands):
    z=np.zeros_like(x)
    for f,amp in bands:
        for _ in range(5):
            k,l=rng.integers(-f,f+1,size=2)
            z+=amp/5*np.cos(2*np.pi*(k*x+l*y)+rng.uniform(0,2*np.pi))
    return z
def write(p,a): Image.fromarray(np.rint(sat(a)*255).astype(np.uint8)).save(p)
def normals(h):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*8
    dy=(np.roll(h,-1,0)-np.roll(h,1,0))*8
    n=np.stack([-dx,dy,np.ones_like(h)],axis=-1)
    return .5+.5*n/np.linalg.norm(n,axis=-1,keepdims=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--size",type=int,default=1024);a=p.parse_args()
    if a.size<128 or a.size>2048 or a.size%128: p.error("size must be 128..2048 divisible by 128")
    a.out.mkdir(parents=True,exist_ok=True)
    q=np.arange(a.size,dtype=np.float32)/a.size;x,y=np.meshgrid(q,q)
    manifest=[]
    for i,name in enumerate(["WeatheredAshlar","IrregularCobble","CompactedEarth","AgedWood"]):
        rng=np.random.default_rng(104+i)
        low=field(x,y,rng,[(3,.35),(11,.20),(27,.12)])
        high=field(x,y,rng,[(47,.19),(89,.1),(127,.06)])
        if name in ("WeatheredAshlar","IrregularCobble"):
            cols,rows=(5,8) if name=="WeatheredAshlar" else (9,10)
            yy=y*rows+low*.14
            row=np.floor(yy).astype(int)
            xx=x*cols+.5*(row%2)+low*.18
            u=xx%1;v=yy%1
            edge=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
            block=smooth(.025,.10,edge)
            if name=="IrregularCobble":
                block*=1-smooth(.39,.51,np.sqrt((u-.5)**2+(v-.5)**2))
            tile=rng.uniform(-.14,.14,(rows,cols))
            tint=tile[row%rows,np.floor(xx).astype(int)%cols]
            base=np.array([.39,.37,.33] if name=="WeatheredAshlar" else [.28,.27,.25])
            mortar=np.array([.19,.18,.16])
            rgb=mortar+(base*(1+tint[...,None]+.3*low[...,None])-mortar)*block[...,None]
            h=.42*block+.09*low+.06*high
            rough=.82-.15*block+.09*high
        elif name=="CompactedEarth":
            h=.16*low+.20*high
            rgb=np.array([.27,.21,.15])*(1+.8*low[...,None]+.25*high[...,None])
            rough=.86+.12*low
        else:
            seam=smooth(.015,.045,np.minimum((x*8)%1,1-(x*8)%1))
            grain=np.sin(2*np.pi*(96*x+2*np.sin(2*np.pi*y)+low*2))
            h=.15*seam+.05*grain+.07*low+.035*high
            rgb=np.array([.25,.16,.095])*(.65+.35*seam[...,None])*(1+.13*grain[...,None]+.35*low[...,None])
            rough=.71+.11*low+.04*grain
        orm=np.stack([np.ones_like(h),sat(rough),np.zeros_like(h)],axis=-1)
        folder=a.out/name;folder.mkdir(exist_ok=True)
        for suffix,val in [("BaseColor",rgb),("NormalGL",normals(h)),("ORM",orm),("Height",sat(.25+h))]:
            write(folder/(name+"_"+suffix+".png"),val)
        manifest.append({"name":name,"size":a.size,"tileable":True,"source":"original procedural starter","normal":"OpenGL +Y","orm":"R AO G roughness B metallic","base_color":"sRGB"})
    (a.out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__": main()
