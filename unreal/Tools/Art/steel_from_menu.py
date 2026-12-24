"""Takes the forged steel out of the menu painting: clean patches, evened out and stitched into a tile. Run it here; it writes steel.npy."""
import cv2,numpy as np
im=cv2.imread('../../../crypt/art/menu_knight.png',-1);k=im.shape[1]/1066.
# steel areas of the painting: x0,y0,x1,y1 in the small preview
R=[(700,212,880,300),(745,300,880,385),(600,735,740,830),(620,860,790,985),(870,640,975,790),(590,655,700,720),(535,430,640,530),(385,320,480,400)]
src=[]
for x0,y0,x1,y1 in R:
    c=im[int(y0*k):int(y1*k),int(x0*k):int(x1*k)].astype(np.float32);a=c[...,3:]/255
    f=c[...,:3];base=cv2.GaussianBlur(f,(0,0),38)+6;g=f/base;src.append((np.clip(g,0,4),a[...,0].min(),base.mean((0,1))));print((x0,y0),c.shape,'alpha min',a.min(),'mean',base.mean((0,1)).round())
rng=np.random.default_rng(4);B,O,N=84,34,1024;st=B-O;n=N//st+1;W=N//st*st
out=np.zeros((n*st+O,n*st+O,3),np.float32)
ok=[]
for g,_,_ in src:
    l=g.mean(2);h,w=l.shape
    for y in range(0,h-B,3):
        for x in range(0,w-B,3):
            p=l[y:y+B,x:x+B];lo=cv2.GaussianBlur(p,(0,0),9)
            if np.percentile(p,99.6)<1.75 and p.min()>.18 and lo.max()/lo.min()<2.1: ok.append((g,y,x))
print(len(ok),'clean blocks')
def pick(): g,y,x=ok[rng.integers(len(ok))];p=g[y:y+B,x:x+B];return p[:, ::-1] if rng.random()<.5 else p
def cut(e): # least visible seam, column direction
    c=e.copy()
    for i in range(1,len(c)): p=np.pad(c[i-1],1,constant_values=1e9);c[i]+=np.minimum(np.minimum(p[:-2],p[1:-1]),p[2:])
    m=np.zeros_like(e);j=c[-1].argmin()
    for i in range(len(c)-1,-1,-1):
        m[i,j:]=1
        if i: a=max(0,j-1);j=a+c[i-1,a:j+2].argmin()
    return m
for r in range(n):
    for q in range(n):
        y,x=r*st,q*st;T=out[y:y+B,x:x+B];best=None
        for _ in range(140):
            p=pick();e=0
            if q: e+=((p[:,:O]-T[:,:O])**2).sum()
            if r: e+=((p[:O]-T[:O])**2).sum()
            if best is None or e<best[0]: best=(e,p)
        p=best[1];m=np.ones((B,B),np.float32)
        if q: m[:,:O]*=cut(((p[:,:O]-T[:,:O])**2).sum(2))
        if r: m[:O]*=cut(((p[:O]-T[:O])**2).sum(2).T).T
        m=cv2.GaussianBlur(m,(3,3),0)[...,None] if (q or r) else m[...,None]
        out[y:y+B,x:x+B]=T*(1-m)+p*m
t=out[:1000,:1000];f=100 # wrap it round
for ax in (0,1):
    t=np.moveaxis(t,ax,0);w=np.linspace(0,1,f)[:,None,None];h=t[f:-0 or None].copy();h=t[:-f].copy();h[:f]=t[:f]*w+t[-f:]*(1-w);t=np.moveaxis(h,0,ax)
t=cv2.resize(t,(1024,1024),interpolation=cv2.INTER_CUBIC);g=t.mean(2);t/=g.mean();m=t.mean(2,keepdims=True);t=m+(t-m)*.6;g=t.mean(2);lo=cv2.GaussianBlur(np.tile(t,(3,3,1)),(0,0),60)[1024:2048,1024:2048];t/=lo;g=t.mean(2);print(t.shape,t.min(),t.max(),g.std())
np.save('steel.npy',t.astype(np.float32));cv2.imwrite('steel.png',np.clip(np.tile(t,(1,2,1))*90,0,255))
