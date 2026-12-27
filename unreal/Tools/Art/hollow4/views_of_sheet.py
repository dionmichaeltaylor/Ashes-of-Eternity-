import cv2,numpy as np,json,zipfile,math
P=dict(front=[(0,640),(0,772)],)
def matte(k):
    x4=cv2.imread(f'{k}_x4.png'); a=cv2.imread(f'{k}_i.png',-1)[:,:,3]; h,w=a.shape
    m=a.astype(np.float32)/255; m=np.clip((m-.35)/.4,0,1)
    if k=='side':   # shadow on the ground behind the front foot
        pts=np.array([[108,683],[128,708],[165,722],[200,733],[236,735],[236,748],[236,560],[150,600],[118,640]],np.int32)
        q=np.zeros_like(a); cv2.fillPoly(q,[np.array([[118,684],[126,693],[143,704],[165,712],[183,722],[186,733],[176,739],[150,738],[236,748],[236,680],[150,680],[121,676]],np.int32)],1); m[q>0]=0
        m[738:,:]=0
    if k=='back':
        # keep feet, drop the dark ground: only lit skin near the floor
        lum=cv2.GaussianBlur(cv2.cvtColor(cv2.imread(f'{k}_i.png'),cv2.COLOR_BGR2GRAY),(0,0),1.2)
        q=np.ones_like(a); q[708:,:]=0
        foot=np.zeros_like(a); cv2.fillPoly(foot,[np.array([[24,716],[30,709],[60,696],[74,684],[100,684],[108,706],[106,716],[70,717],[40,717]],np.int32),np.array([[246,714],[252,700],[262,684],[290,684],[295,706],[292,718],[270,719],[256,716]],np.int32)],1)
        z=np.zeros_like(a); z[700:,:]=1; m[(z>0)&(foot==0)]=0
    if k=='front':
        foot=np.zeros_like(a); cv2.fillPoly(foot,[np.array([[20,762],[24,750],[44,730],[80,730],[82,756],[78,765],[30,766]],np.int32),np.array([[268,735],[276,722],[316,722],[340,742],[358,756],[356,762],[318,763],[296,748],[272,742]],np.int32)],1)
        z=np.zeros_like(a); z[738:,:]=1; m[(z>0)&(foot==0)]=0
    n,l,s,_=cv2.connectedComponentsWithStats((m>.5).astype(np.uint8),connectivity=8); big=[i for i in range(1,n) if s[i,4]>60]; keep=np.isin(l,big); keep=cv2.dilate(keep.astype(np.uint8),np.ones((3,3),np.uint8))
    m=m*keep; M=cv2.resize(m,(w*4,h*4),interpolation=cv2.INTER_CUBIC); M=np.clip((cv2.GaussianBlur(M,(0,0),2)-.3)/.4,0,1)
    # colours of the figure carried outwards so no grey wall is left on the edges
    core=(M>.97).astype(np.uint8); core=cv2.erode(core,np.ones((5,5),np.uint8)); d,lab=cv2.distanceTransformWithLabels(1-core,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    ys,xs=np.nonzero(core); lut=np.zeros((lab.max()+1,2),np.int32); lut[lab[ys,xs]]=np.stack([ys,xs],1); src=lut[lab]; near=x4[src[...,0],src[...,1]]; near=cv2.GaussianBlur(near,(0,0),1.5)
    t=np.clip(d/6,0,1)[...,None]; c=(x4*(1-t)+near*t).astype(np.uint8)
    return np.dstack([c,(M*255).astype(np.uint8)])
out={}
for k in ('front','side','back'): out[k]=matte(k); cv2.imwrite(f'{k}_cut.png',out[k])
def box(a): ys,xs=np.nonzero(a[:,:,3]>128); return xs.min(),xs.max()+1,ys.min(),ys.max()+1
H=2*round(1024/1.1); S=2048
def place(a,cx=None,flip=False):
    x0,x1,y0,y1=box(a); f=H/(y1-y0); pre=a.astype(np.float32); al=pre[...,3:]/255; pre[...,:3]*=al
    if flip: pre=pre[:,::-1]; x0,x1=a.shape[1]-x1,a.shape[1]-x0
    c=(x0+x1)/2 if cx is None else cx
    Mx=np.array([[f,0,S/2-c*f],[0,f,(S-H)/2-y0*f]],np.float32); r=cv2.warpAffine(pre,Mx,(S,S),flags=cv2.INTER_AREA if f<1 else cv2.INTER_CUBIC,borderValue=(0,0,0,0))
    sm=cv2.GaussianBlur(pre,(0,0),max(.01,.45/f)); r=cv2.warpAffine(sm,Mx,(S,S),flags=cv2.INTER_CUBIC); aa=r[...,3:]/255; r[...,:3]=np.where(aa>.003,r[...,:3]/np.maximum(aa,.003),0); return np.clip(r,0,255).astype(np.uint8)
fr=place(out['front']); b0=box(out['back']); import re
best=json.load(open('/tmp/hv/bestc.json'))
ba=place(out['back'],best); sd=place(out['side'])
cv2.imwrite('/tmp/hv/hi_front.png',fr); cv2.imwrite('/tmp/hv/hi_back.png',ba[:,::-1]); cv2.imwrite('/tmp/hv/hi_side.png',sd[:,::-1])
