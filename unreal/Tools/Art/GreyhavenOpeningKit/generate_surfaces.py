#!/usr/bin/env python3
"""Greyhaven & Opening Mission Asset Kit 1.0: regenerate the 44 source maps."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image

def sat(x): return np.clip(x,0,1)
def smooth(a,b,v):
    t=sat((v-a)/(b-a)); return t*t*(3-2*t)
def field(x,y,seed,bands):
    rng=np.random.default_rng(seed)
    z=np.zeros_like(x)
    for f,amp in bands:
        for _ in range(5):
            k,l=rng.integers(-f,f+1,size=2)
            z += amp/5*np.cos(2*np.pi*(k*x+l*y)+rng.uniform(0,2*np.pi))
    return z
def normals(h,strength=10):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*0.5*strength
    dy=(np.roll(h,-1,0)-np.roll(h,1,0))*0.5*strength
    n=np.stack([-dx,dy,np.ones_like(h)],axis=-1)
    n/=np.linalg.norm(n,axis=-1,keepdims=True)
    return 0.5+0.5*n
def save_img(path,arr):
    arr=sat(arr)
    Image.fromarray(np.rint(arr*255).astype(np.uint8),'L' if arr.ndim==2 else 'RGB').save(path)
def generate(out,size=1024):
    q=np.arange(size,dtype=np.float32)/size
    x,y=np.meshgrid(q,q)
    materials={}
    low=field(x,y,101,[(3,.35),(11,.20),(27,.10)])
    high=field(x,y,102,[(47,.18),(89,.09),(127,.06)])
    cols,rows=5,8
    yy=y*rows+low*.12; row=np.floor(yy).astype(int)
    xx=x*cols+0.5*(row%2)+low*.16
    u=xx%1; v=yy%1
    edge=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
    block=smooth(.025,.10,edge)
    tile=np.random.default_rng(103).uniform(-.14,.14,(rows,cols))
    tint=tile[row%rows,np.floor(xx).astype(int)%cols]
    basecol=np.array([.40,.38,.34]); mortar=np.array([.19,.18,.16])
    rgb=mortar+(basecol*(1+tint[...,None]+.22*low[...,None])-mortar)*block[...,None]
    h=.45*block+.08*low+.05*high
    rough=.80-.18*block+.08*high
    materials['Greyhaven_WeatheredAshlar']=(rgb,h,rough,np.zeros_like(h))
    low=field(x,y,121,[(3,.3),(13,.24),(31,.14)])
    high=field(x,y,122,[(61,.18),(97,.12)])
    cols,rows=9,10
    yy=y*rows+low*.14; row=np.floor(yy).astype(int)
    xx=x*cols+0.5*(row%2)+low*.18
    u=xx%1; v=yy%1
    edge=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
    block=smooth(.035,.13,edge)
    center=np.sqrt((u-.5)**2+(v-.5)**2)
    block*=1-smooth(.39,.51,center)
    tile=np.random.default_rng(123).uniform(-.18,.18,(rows,cols))
    tint=tile[row%rows,np.floor(xx).astype(int)%cols]
    basecol=np.array([.28,.27,.25]); mortar=np.array([.17,.16,.15])
    rgb=mortar+(basecol*(1+tint[...,None]+.18*low[...,None])-mortar)*block[...,None]
    h=.38*block+.08*low+.05*high
    rough=.86-.20*block+.08*high
    materials['Greyhaven_IrregularCobble']=(rgb,h,rough,np.zeros_like(h))
    low=field(x,y,141,[(3,.28),(9,.18),(27,.09)])
    high=field(x,y,142,[(51,.11),(97,.07)])
    planks=8
    seam=smooth(.015,.045,np.minimum((x*planks)%1,1-(x*planks)%1))
    grain=np.sin(2*np.pi*(96*x+3*np.sin(2*np.pi*(y+low*.25))))
    knots=.15*np.cos(2*np.pi*(4*y+low*2))*np.cos(2*np.pi*(22*x))
    rgb=np.array([.27,.17,.10])*(.66+.34*seam[...,None])*(1+.12*grain[...,None]+.25*low[...,None]+.06*knots[...,None])
    h=.16*seam+.05*grain+.03*knots+.06*low+.03*high
    rough=.73+.10*low+.05*grain
    materials['Greyhaven_AgedTimber']=(rgb,h,rough,np.zeros_like(h))
    low=field(x,y,161,[(3,.20),(11,.11),(21,.08)])
    high=field(x,y,162,[(43,.08),(79,.06)])
    crack=np.abs(np.sin(2*np.pi*(3*x+1.3*y+low*.25)))
    crack=np.exp(-((crack)/.06)**2)*(0.3+0.7*np.sin(2*np.pi*(2*y+.3))**2)
    rgb=np.array([.78,.75,.68])*(1+.08*low[...,None]-0.06*high[...,None])-crack[...,None]*np.array([.10,.09,.08])
    h=.06*low+.03*high-.05*crack
    rough=.89+.05*low+.04*crack
    materials['Greyhaven_LimePlaster']=(rgb,h,rough,np.zeros_like(h))
    low=field(x,y,181,[(3,.15),(9,.12),(21,.06)])
    rows=14
    v=(y*rows)%1
    sh=smooth(.05,.22,np.minimum(v,1-v))
    col_offset=((np.floor(y*rows).astype(int)%2)*0.5)
    u=((x*7)+col_offset)%1
    cut=smooth(.04,.15,np.minimum(u,1-u))
    mask=sh*cut
    rgb=np.array([.20,.17,.13])*(.70+.30*mask[...,None])*(1+.10*low[...,None])
    h=.18*mask+.03*low
    rough=.82+.05*low
    materials['Greyhaven_RoofShingles']=(rgb,h,rough,np.zeros_like(h))
    low=field(x,y,201,[(7,.11),(19,.08),(41,.05)])
    high=field(x,y,202,[(71,.07),(121,.04)])
    rust=np.clip(low*0.6+high*0.4,0,None)
    rgb=np.array([.14,.15,.16])*(1+.05*high[...,None])+rust[...,None]*np.array([.06,.03,.01])
    h=.04*high+.02*low
    rough=.50+.12*rust
    materials['Greyhaven_WroughtIron']=(rgb,h,rough,np.ones_like(h))
    low=field(x,y,221,[(3,.12),(13,.07),(31,.05)])
    stripes=(np.sin(2*np.pi*4*x)>0).astype(np.float32)
    baseA=np.array([.58,.52,.34]); baseB=np.array([.32,.20,.16])
    rgb=baseA*(1-stripes[...,None])+baseB*stripes[...,None]
    rgb*=1+.06*low[...,None]
    weave=np.sin(2*np.pi*64*x)*np.cos(2*np.pi*64*y)
    h=.03*weave+.03*low
    rough=.82+.05*low
    materials['Greyhaven_MarketCanvas']=(rgb,h,rough,np.zeros_like(h))
    low=field(x,y,241,[(3,.22),(9,.18),(21,.12)])
    high=field(x,y,242,[(41,.14),(97,.08)])
    rgb=np.array([.29,.23,.16])*(1+.55*low[...,None]+.18*high[...,None])
    h=.15*low+.17*high
    rough=.87+.08*low
    materials['Opening_CompactedEarth']=(rgb,h,rough,np.zeros_like(h))
    low=field(x,y,261,[(3,.25),(9,.18),(21,.13)])
    high=field(x,y,262,[(47,.11),(89,.07)])
    tracks=np.exp(-((x-.35)/.08)**2)+np.exp(-((x-.65)/.08)**2)
    tracks*=0.5+0.5*np.sin(2*np.pi*(2*y+low*.3))**2
    rgb=np.array([.18,.14,.10])*(1+.45*low[...,None])-tracks[...,None]*0.03
    h=.10*low+.10*high-.10*tracks
    rough=.92-.18*tracks+.06*low
    materials['Opening_MudTrack']=(rgb,h,rough,np.zeros_like(h))
    low=field(x,y,281,[(3,.18),(11,.12),(27,.09)])
    stems=np.sin(2*np.pi*(80*x+12*y))**2
    clumps=smooth(.45,.85,field(x,y,282,[(2,.4),(5,.25)]))
    rgb=np.array([.49,.43,.20])*(.70+.30*stems[...,None])*(.70+.30*clumps[...,None])
    h=.08*stems+.06*clumps+.04*low
    rough=.86+.04*low
    materials['Opening_DryGrass']=(rgb,h,rough,np.zeros_like(h))
    low=field(x,y,301,[(3,.20),(13,.11),(31,.06)])
    r=np.sqrt((x-.5)**2+(y-.5)**2)
    burn=1-smooth(.18,.46,r)
    char=burn*(.6+.4*np.sin(2*np.pi*(18*x+13*y))**2)
    rgb=np.array([.12,.10,.09])*(1+.10*low[...,None])+(1-burn)[...,None]*np.array([.08,.06,.04])
    rgb-=char[...,None]*0.04
    h=.05*low-.03*burn
    rough=.78+.08*low+.08*char
    materials['Opening_ScorchedGround']=(rgb,h,rough,np.zeros_like(h))
    records=[]
    for name,(rgb,h,rough,metallic) in materials.items():
        folder=out/name
        folder.mkdir(parents=True,exist_ok=True)
        orm=np.stack([np.ones_like(h),sat(rough),sat(metallic)],axis=-1)
        for suffix,val in [('BaseColor',sat(rgb)),('NormalGL',normals(h)),('ORM',orm),('Height',sat(.5+h*.5))]:
            save_img(folder/f'{name}_{suffix}.png',val)
        records.append({'material':name,'resolution':size,'maps':['BaseColor','NormalGL','ORM','Height'],'source':'original procedural starter','normal':'OpenGL +Y; verify UE flip green','orm':'R AO G roughness B metallic','tileability':'inspect seams; use unique patch or decal where necessary'})
    (out/'manifest.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
    print(f'Generated {len(records)*4} PNG maps in {out}')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--size',type=int,default=1024)
    a=p.parse_args()
    if a.size<128 or a.size>2048 or a.size%128:p.error('size must be 128..2048, divisible by 128')
    if a.out.exists() and any(a.out.iterdir()):p.error('choose a new or empty output directory; no overwrites')
    a.out.mkdir(parents=True,exist_ok=True)
    generate(a.out,a.size)
