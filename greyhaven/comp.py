import sys,json,math,numpy as np,OpenEXR
from PIL import Image
from scipy.ndimage import gaussian_filter as gf,zoom
from lib import fbm
src,out=sys.argv[1],sys.argv[2];hud='hud' in sys.argv
f=OpenEXR.File(src+'.exr',separate_channels=True);ch={}
for p in f.parts:
    for k,c in p.channels.items():ch[k]=c.pixels
if 'keys' in sys.argv:print({k:(v.shape,float(np.nanmin(v)),float(np.nanmax(v))) for k,v in ch.items()})
def g(n,cs):
    r=[]
    for c in cs:r.append(next(v for k,v in ch.items() if k.endswith(n+'.'+c)))
    return np.stack(r,-1).astype(np.float32)
img=g('Combined','RGB');z=next(v for k,v in ch.items() if 'Depth' in k);H,W=z.shape
T=json.load(open('town.json'));cam=np.array([.4,-17.2,12.9]);pt=math.radians(27);tx=.625
F=np.array([0,math.cos(pt),-math.sin(pt)]);U=np.array([0,math.sin(pt),math.cos(pt)]);RR=np.array([1.,0,0])
u,v=np.meshgrid((np.arange(W)+.5)/W*2-1,1-(np.arange(H)+.5)/H*2);ty=tx*H/W
D=F+u[...,None]*tx*RR+v[...,None]*ty*U;z=np.minimum(z,140);P=cam+D*z[...,None]
def proj(p):
    d=np.array(p)-cam;k=d@F;return (d@RR/k/tx+1)/2*W,(1-d@U/k/ty)/2*H,k,W/2/tx/k
# fog: thin near, thick beyond the walls, lying low, broken up by noise
n=fbm(np.stack([P[...,0]*.10,P[...,1]*.10,P[...,2]*.22],-1).reshape(-1,3),4,3).reshape(H,W)
den=np.clip(z-25,0,None)*.0165+np.clip(z-46,0,None)*.028+.05;den*=np.clip(1.10+.6*n,.3,2)*(.75+.7*np.exp(-np.maximum(P[...,2],0)/4.5))
a=1-np.exp(-den);fogc=np.array([.040,.053,.070])*(1+.5*np.clip(v,-.2,1))[...,None];img=img*(1-a[...,None])+fogc*a[...,None]
# glow round each flame, hidden behind nearer walls
glow=np.zeros_like(img);r=np.random.default_rng(1)
for x,y,zz,k,e,s in T['fires']:
    X_,Y_,d,ppm=proj((x,y,zz+.25*s))
    if not(-200<X_<W+200 and -200<Y_<H+200):continue
    xi,yi=int(np.clip(X_,0,W-1)),int(np.clip(Y_,0,H-1));vis=float(np.mean(z[max(0,yi-3):yi+4,max(0,xi-3):xi+4]>d-.5)) if 0<=X_<W and 0<=Y_<H else .4
    rr=2.4*ppm*(.6+.4*e);yy,xx=np.ogrid[:H,:W];q=np.exp(-np.sqrt((xx-X_)**2+(yy-Y_)**2)/rr*2.3);glow+=q[...,None]*np.array([1.,.33,.085])*.115*e*(.25+.75*vis)
    # the flame itself: licking tongues
    if k=='candles':continue
    fh={'brazier':1.0*s,'torch':1.5*s,'lantern':.42*s}[k]*ppm;fw=fh*(.42 if k!='lantern' else .3);x0,x1=int(max(0,X_-fw*2)),int(min(W,X_+fw*2));y0,y1=int(max(0,Y_-fh*1.4)),int(min(H,Y_+fh*.5))
    if x1<=x0 or y1<=y0:continue
    yy,xx=np.mgrid[y0:y1,x0:x1];ft=(Y_+fh*.33-yy)/(fh*1.35);fx=(xx-X_)/fw;sd=r.uniform(0,90)
    nn=fbm(np.stack([fx*1.7+sd,ft*2.4-sd,ft*0+sd],-1).reshape(-1,3),4,5).reshape(ft.shape);fx=fx+nn*.6*np.clip(ft,0,1)
    w=np.clip(ft*7,0,1)**.6*np.clip(1-ft,0,1)**.75;c=np.clip(1.25-np.abs(fx)/np.maximum(w*.92,1e-3)-np.clip(nn,-1,1)*.55*ft-.25*ft,0,1)*((ft>0)&(ft<1))
    c*=(z[y0:y1,x0:x1]>d-.55*max(s,.6));c=c[...,None];col=np.array([2.6,.62,.09])*c+np.array([2.4,1.9,.75])*np.clip(c-.42,0,1)*1.9;img[y0:y1,x0:x1]=img[y0:y1,x0:x1]*(1-c*.6)+col
img+=glow
l=H/900
b=np.maximum(img-.75,0);b=np.minimum(b,6);img+=sum(gf(b,(s*l,s*l,0))*w for s,w in((3,.18),(12,.13),(45,.11)))
# rain
rn=np.zeros((H,W));rg=np.random.default_rng(3)
for _ in range(1500):
    x,y=rg.uniform(0,W),rg.uniform(-30,H);L=rg.uniform(12,40)*l;t=np.arange(int(L));xx=(x+t*.10).astype(int);yy=(y+t).astype(int);m=(xx>=0)&(xx<W)&(yy>=0)&(yy<H);rn[yy[m],xx[m]]+=rg.uniform(.3,1)*np.sin(t[m]/L*np.pi)
img+=gf(rn,.5*l)[...,None]*np.array([.030,.036,.045])*(.4+1.5*np.clip(img.mean(-1,keepdims=True)*4,0,1))
vg=1-.52*np.clip((u*.82)**2+(v*.80)**2,0,1.4);img*=vg[...,None]
img*=1.45
def aces(x):x=x*.8;return np.clip(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0,1)
o=aces(img);lum=o.mean(-1,keepdims=True);o=lum+(o-lum)*1.04;o=np.where(o<.0031308,o*12.92,1.055*np.maximum(o,1e-6)**(1/2.4)-.055)
bl=gf(o,(1.1*l,1.1*l,0));o=o+(o-bl)*.35;o+=rg.normal(size=(H,W,1))*.006
Image.fromarray((np.clip(o,0,1)*255).astype(np.uint8)).save(out)
