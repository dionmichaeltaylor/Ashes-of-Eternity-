import numpy as np,cv2,sys; import scipy.sparse as sp,scipy.sparse.linalg as sl
from sheet import *; from parts import poly,line
F_=np.load('seg_front.npz'); K_=np.load('seg_back.npz'); W_=lambda m: warp(m.astype('f4'),cv2.INTER_LINEAR)>.5
SIDE=cv2.imread(V+'view01_right.png',-1); dS=np.load('/tmp/dp/view01_right.npy'); dBw=warp(dB); mF=front[...,3]>110; mB=W_(back[...,3]>110)
def inflate(m):
    "How thick a round thing with this outline is: a strip comes out as a tube, whatever its width."
    ys,xs=np.nonzero(m); n=len(ys); ix=np.full((H,H),-1,'i4'); ix[ys,xs]=np.arange(n); r=[];c=[]
    for dy,dx in ((0,1),(1,0),(0,-1),(-1,0)):
        q=ix[np.clip(ys+dy,0,H-1),np.clip(xs+dx,0,H-1)]; k=q>=0; r.append(np.nonzero(k)[0]); c.append(q[k])
    A=sp.csr_matrix((-np.ones(sum(map(len,r))),(np.concatenate(r),np.concatenate(c))),(n,n))+sp.diags(np.full(n,4.)); u=sl.spsolve(A.tocsc(),np.ones(n)); h=np.zeros((H,H),'f4'); h[ys,xs]=np.sqrt(np.maximum(2*u,0)); return h
def high(d,m,s):
    M=m.astype('f4'); b=cv2.GaussianBlur(d*M,(0,0),s)/np.maximum(cv2.GaussianBlur(M,(0,0),s),1e-3); return np.where(m,d-b,0).astype('f4')
edt=lambda m: cv2.distanceTransform(m.astype('u1'),cv2.DIST_L2,5)
T=lambda L,sm=0.: tps([p for p,_ in L],[[v] for _,v in L],sm)[...,0]
ell=lambda e,E: np.sqrt(np.maximum(1-(1-np.minimum(e/E,1))**2,0))
small=lambda a,b,k=6.: -np.logaddexp(-a/k,-b/k)*k+0*a
def scale():
    "What one step of the reader is worth, from the arms and legs, which must be round."
    out=[]
    for S,d,ns in ((F_,dF,('armR','armL','legR','legL')),(K_,dB,('armL','legR','legL'))):
        for n in ns:
            m=S[n].copy(); m[900:]=0; h=inflate(m); e=edt(m); k=m&(e>.25*18); a,b=high(d,k,14)[k],high(h,k,14)[k]; out.append((n,float((a*b).sum()/(a*a).sum()),float(np.corrcoef(a,b)[0,1])))
    return out
PARTS=[]
def solid(name,m,yF,yB,yc,srcF=True,srcB=True):
    "Near and far surface, sewn together along the outline."
    a=(m.astype('u1')); k=np.zeros((H,H),bool); q=(a[:-1,:-1]&a[1:,:-1]&a[:-1,1:]&a[1:,1:])>0; k[:-1,:-1]|=q;k[1:,:-1]|=q;k[:-1,1:]|=q;k[1:,1:]|=q
    full=np.zeros((H,H),'i4'); [np.add.at(full,(slice(None),),0)]; full[:-1,:-1]+=q;full[1:,:-1]+=q;full[:-1,1:]+=q;full[1:,1:]+=q; rim=k&(full<4); inn=k&(full==4)
    ys,xs=np.nonzero(k); iF=np.full((H,H),-1,'i4'); iF[ys,xs]=np.arange(len(ys)); y2,x2=np.nonzero(inn); iB=iF.copy(); iB[y2,x2]=len(ys)+np.arange(len(y2))
    Y=np.where(rim,yc,yF)[ys,xs]; V=np.concatenate([np.stack([xs,Y,ys],1),np.stack([x2,yB[y2,x2],y2],1)]).astype('f4')
    qy,qx=np.nonzero(q); f=lambda I,s: np.stack([I[qy,qx],I[qy+1,qx],I[qy+1,qx+1],I[qy,qx+1]],1)[:, ::s]
    PARTS.append(dict(name=name,F=np.where(m,yF,0).astype('f4'),B=np.where(m,yB,0).astype('f4'),M=m,V=V,Q=np.concatenate([f(iF,1),f(iB,-1)]),nf=len(ys),src=np.concatenate([np.zeros(len(ys)),np.ones(len(y2))]).astype('u1'))); return PARTS[-1]
def sidepiece(name,poly_,x0,yaw=0.,lift=0.,most=9.,back=0.,k=1.,mask=None,cloth=None):
    "A piece cut out of the side view, as thick as it is narrow: spikes that the front only shows from their ends."
    m=mask if mask is not None else poly(poly_)&(SIDE[...,3]>128); m=cv2.morphologyEx(m.astype('u1'),cv2.MORPH_OPEN,np.ones((2,2),'u1'))>0; h=inflate(m); thin=np.clip(cv2.GaussianBlur(m.astype('f4'),(0,0),11)*1.7-.12,.10,1); h=most*np.tanh(h/most*1.1)*thin; r_=high(dS,m,8)*float(np.load('scale.npy'))*.8*np.minimum(edt(m)/4,1)
    p=solid(name,m,-h-np.clip(r_,-.5*h,h),h+np.clip(r_,-.5*h,h),np.zeros((H,H),'f4')); PARTS.pop(); V=p['V']; ys,zs,t=V[:,0].copy(),V[:,2].copy(),V[:,1].copy(); cy,cz=ys.mean(),zs.max(); a=np.radians(yaw)
    X=x0+t*np.cos(a)+(ys-cy)*k*np.sin(a); Y=cy+(ys-cy)*k*np.cos(a)-t*np.sin(a)+back; Zz=cz+(zs-cz)*k-lift; 
    if cloth: # hangs on the cone round his hips: further out below, and bending in towards front and back
        z0,slant,bend=cloth; w_=(ys-cy)/(ys.max()-ys.min())*2; X=X+slant*(zs-z0)-np.sign(slant)*bend*w_**2
    p['uv2']=np.stack([ys,zs],1); p['V']=np.stack([X,Y,Zz],1).astype('f4'); p['Q']=p['Q'][:,::-1]; p['src'][:]=2; p['F']=p['B']=np.zeros((1,1),'f4'); p['M']=np.zeros((1,1),bool); p['par']=(x0,cy,cz,yaw,lift,back,k); PARTS.append(p)
def shell(name,m,y,thick,out):
    "Cloth: one surface with a thickness that runs out towards the torn edge. out: -1 looks forward, +1 back."
    e=edt(m); t=thick*np.minimum(e/4,1); a,b=(y,y+t) if out<0 else (y-t,y); p=solid(name,m,a,b,y); return p
if __name__=='__main__':
    sc=scale(); print(sc); k=float(np.median([v for _,v,c in sc if c>.5])); print('one step of depth is',round(k,1),'points'); np.save('scale.npy',k)
