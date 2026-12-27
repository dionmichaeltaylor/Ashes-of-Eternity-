#!/usr/bin/env python3
"""Original deterministic VFX source generator, v2. Requires numpy and Pillow.
Outputs linear grayscale masks and RGB packed animation atlases, not Unreal assets.
Run from a working directory: python generate_vfx_sources.py --out ./SourceTextures
"""
import argparse, math, json
from pathlib import Path
import numpy as np
from PIL import Image

def grid(n):
    q=(np.arange(n,dtype=np.float32)+.5)*2/n-1
    return np.meshgrid(q,q)
def sat(v): return np.clip(v,0,1)
def smooth(a,b,v):
    t=sat((v-a)/(b-a))
    return t*t*(3-2*t)
def noise(x,y,p):
    return (.5+.22*np.sin(5*x+3*y+p)+.13*np.sin(11*x-7*y+2*p)+.08*np.sin(23*x+19*y-3*p)+.04*np.sin(47*x-31*y+p))
def line(x,y,ax,ay,bx,by,w):
    dx,dy=bx-ax,by-ay
    t=sat(((x-ax)*dx+(y-ay)*dy)/max(dx*dx+dy*dy,1e-8))
    return np.exp(-((x-ax-t*dx)**2+(y-ay-t*dy)**2)/(w*w))
def arc_mask(x,y,r,w):
    return np.exp(-((np.sqrt(x*x+y*y)-r)/w)**2)
def mask(school,x,y,t):
    p=2*math.pi*t
    r=np.sqrt(x*x+y*y)
    a=np.arctan2(y,x)
    edge=1-smooth(.78,.99,r)
    n=noise(x,y,p)
    if school=="Fire":
        h=sat((.88-y)/1.76)
        axis=.11*np.sin(8*y+p)+.06*np.sin(19*y-2*p)
        width=.57*(1-h)**.8+.025
        body=np.exp(-((x-axis)/width)**2)*smooth(0,.15,h)*(1-smooth(.75,1,h))
        core=sat(body*(.7+.55*n))
        detail=sat(body*(n-.24)*2)
        return core,detail,edge*body
    if school=="Blood":
        v=np.zeros_like(x)
        for k in range(5):
            theta=2*math.pi*k/5
            z=a-theta-.55*r-.16*np.sin(p+6*r+k)
            ang=np.arctan2(np.sin(z),np.cos(z))
            v=np.maximum(v,np.exp(-(ang/(.19+.08*(1-r)))**2)*smooth(.06,.24,r)*(1-smooth(.65,.91,r)))
        core=sat(v+.65*np.exp(-(r/.28)**2))
        return core,core*sat(.4+n),edge*core
    if school=="Earth":
        v=np.zeros_like(x)
        for k in range(7):
            theta=2*math.pi*k/7+.12*np.sin(k*4.1)
            angle=theta+.14*np.sin(r*16+k)
            v=np.maximum(v,np.exp(-(np.sin(a-angle)*r/.018)**2)*smooth(.1,.18,r)*(1-smooth(.65,.92,r)))
        v*=.6+.4*n
        ring=arc_mask(x,y,.57+.025*np.sin(7*a),.025)
        return sat(v+.65*ring),edge*noise(2*x,2*y,0),edge
    if school=="Lightning":
        rng=np.random.default_rng(572)
        pts=[(-.85,0.)]+[(float(-.85+i*.17),float(rng.uniform(-.23,.23))) for i in range(1,10)]+[(.85,0.)]
        v=np.zeros_like(x)
        for i,((ax,ay),(bx,by)) in enumerate(zip(pts,pts[1:])):
            v=np.maximum(v,line(x,y,ax,ay,bx,by,.014))
            if i in (2,4,6):
                by2=ay+(.36 if i==4 else -.38)
                v=np.maximum(v,.7*line(x,y,ax,ay,ax+.24,by2,.009))
        return v,sat(v*1.6),edge*v
    if school=="Celestial":
        rings=np.maximum(arc_mask(x,y,.72,.012),arc_mask(x,y,.43,.009))
        # Original sevenfold lattice; not a borrowed glyph.
        rays=np.exp(-(np.sin(3.5*(a+.3*np.sin(p)))*r/.015)**2)*smooth(.19,.25,r)*(1-smooth(.69,.75,r))
        v=sat(rings+.65*rays+.5*arc_mask(x,y,.19,.009))
        return v,sat(v*(.8+.2*np.cos(7*a+p))),edge*v
    raise ValueError(school)

def save(path,v):
    Image.fromarray(np.rint(sat(v)*255).astype(np.uint8)).save(path)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--size",type=int,default=512)
    args=ap.parse_args()
    if args.size<64 or args.size>1024 or args.size%4: ap.error("size must be 64..1024 and divisible by 4")
    args.out.mkdir(parents=True,exist_ok=True)
    schools={"Fire":"TurbulentMask","Blood":"ViscousTendrils","Earth":"FractureNetwork","Lightning":"BranchFilament","Celestial":"RadialLattice"}
    x,y=grid(args.size)
    records=[]
    for school,suffix in schools.items():
        base=mask(school,x,y,0)[0]
        name=f"T_AOE_{school}_{suffix}_02.png"
        save(args.out/name,base)
        records.append({"file":name,"channels":"R: shape","size":args.size})
        # 16-frame loop. RGB = core, detail, coverage. Use linear data sampling.
        # 2px replicated gutters per tile reduce bleed at base mip; clamp/disable mips for atlas use or author isolated mips.
        tile=args.size//4
        xx,yy=grid(tile-4)
        atlas=np.zeros((args.size,args.size,3),dtype=np.float32)
        for i in range(16):
            frame=np.stack(mask(school,xx,yy,i/16),axis=-1)
            frame=np.pad(frame,((2,2),(2,2),(0,0)),mode="edge")
            row,col=divmod(i,4)
            atlas[row*tile:(row+1)*tile,col*tile:(col+1)*tile]=frame
        name=f"T_AOE_{school}_PackedLoop_02.png"
        save(args.out/name,atlas)
        records.append({"file":name,"channels":"R: core; G: detail; B: coverage","grid":[4,4],"frames":16,"gutter_px":2,"size":args.size})
    r=np.sqrt(x*x+y*y)
    for name,v in [("T_AOE_Impact_RadialFalloff_02.png",(1-smooth(0,1,r))**2),("T_AOE_Noise_Cloud_02.png",noise(x,y,0))]:
        save(args.out/name,v)
        records.append({"file":name,"channels":"R: scalar","size":args.size})
    (args.out/"manifest_v2.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__": main()
