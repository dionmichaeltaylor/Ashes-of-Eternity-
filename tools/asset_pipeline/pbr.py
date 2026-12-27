#!/usr/bin/env python3
"""Generate seamless procedural PBR starting points. All maps are original."""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image

def sat(x): return np.clip(x,0,1)
def save(p,a): Image.fromarray(np.rint(sat(a)*255).astype(np.uint8)).save(p)
def field(x,y,rng,terms):
    z=np.zeros_like(x)
    for f,amp in terms:
        for _ in range(4):
            k,l=rng.integers(-f,f+1,size=2)
            z+=amp*.25*np.cos(2*np.pi*(k*x+l*y)+rng.uniform(0,2*np.pi))
    return z
def normal(h,strength):
    # Periodic central difference; +Y tangent-space convention (flip green for UE if required).
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5*strength
    dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5*strength
    n=np.stack([-dx,dy,np.ones_like(h)],axis=-1)
    return .5+.5*n/np.linalg.norm(n,axis=-1,keepdims=True)
def main():
    p=argparse.ArgumentParser(); p.add_argument("--out",type=Path,required=True); p.add_argument("--size",type=int,default=1024)
    a=p.parse_args()
    if a.size<128 or a.size>2048 or a.size%128: p.error("size must be 128..2048, divisible by 128")
    a.out.mkdir(parents=True,exist_ok=True)
    q=np.arange(a.size,dtype=np.float32)/a.size
    x,y=np.meshgrid(q,q)
    specs=[
      ("ForgedSteel",(.31,.33,.35),.46,1,13),
      ("WornLeather",(.21,.12,.072),.69,0,31),
      ("WovenCloth",(.23,.22,.20),.83,0,57),
      ("Bone",(.52,.46,.35),.63,0,79),
      ("Obsidian",(.11,.105,.12),.39,0,97),
      ("SkinBase",(.49,.33,.27),.55,0,113)]
    records=[]
    for name,color,rough,metal,seed in specs:
        rng=np.random.default_rng(seed)
        broad=field(x,y,rng,[(3,.4),(9,.18),(25,.1)])
        fine=field(x,y,rng,[(49,.16),(83,.12),(127,.07)])
        grain=.5*np.sin(2*np.pi*(128*x+2*np.sin(2*np.pi*3*y)))
        if name=="ForgedSteel": h=.12*broad+.18*fine+.08*grain
        elif name=="WornLeather": h=.35*broad+.6*fine+.08*np.sin(2*np.pi*64*x)*np.sin(2*np.pi*64*y)
        elif name=="WovenCloth": h=.14*broad+.18*np.sin(2*np.pi*64*x)*np.cos(2*np.pi*64*y)
        elif name=="Bone": h=.35*broad+.28*fine+.04*grain
        elif name=="Obsidian": h=.4*broad+.22*fine
        else: h=.12*broad+.25*fine
        albedo=sat(np.array(color)[None,None,:]*(1+(.25*broad+.12*fine)[...,None]))
        roughmap=sat(rough+.12*broad+.08*fine)
        metallic=np.full_like(h,metal)
        # AO defaults to white: no fabricated cavity occlusion. UE ORM: R AO/G roughness/B metallic.
        orm=np.stack([np.ones_like(h),roughmap,metallic],axis=-1)
        folder=a.out/name; folder.mkdir(exist_ok=True)
        for suffix,v in [("BaseColor",albedo),("NormalGL",normal(h,12)),("ORM",orm),("Height",.5+h*.5)]:
            save(folder/(name+"_"+suffix+".png"),v)
        records.append({"material":name,"size":a.size,"metallic":metal,"normal":"OpenGL +Y; verify UE flip green","color":"sRGB","ORM":"linear R=AO G=roughness B=metallic","height":"linear","source":"original procedural starting point"})
    (a.out/"manifest.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__": main()
