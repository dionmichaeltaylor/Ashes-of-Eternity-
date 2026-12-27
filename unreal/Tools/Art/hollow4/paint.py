"""The sheet's front, back and side laid over the game's mesh, each where it looks at the surface most squarely. Colour, relief, roughness, shade, and which stuff it is."""
import numpy as np,cv2,ctypes,sys,xatlas; from sheet import *; from build import inflate,edt
N=int(sys.argv[1]) if len(sys.argv)>1 else 2048; src=sys.argv[2] if len(sys.argv)>2 else 'low.npz'; dst=sys.argv[3] if len(sys.argv)>3 else 'skin'; L=np.load(src); names=[str(n) for n in L['names']]
V=[];T=[];pid=[]; o=0
for i,n in enumerate(names): v,t=L[n+'_V'],L[n+'_T']; V.append(v);T.append(t+o);pid.append(np.full(len(t),i)); o+=len(v)
V=np.concatenate(V).astype('f4');T=np.concatenate(T).astype('u4');pid=np.concatenate(pid)
def normals(V,T):
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; f=np.cross(b-a,c-a); n=np.zeros_like(V); [np.add.at(n,T[:,i],f) for i in range(3)]; return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
# Outwards: x to the right, y away, z DOWN is a left-handed frame, so the sign is taken from the whole.
Nv=normals(V,T); cen=np.zeros_like(V)
for i in range(len(names)): k=np.unique(T[pid==i]); cen[k]=V[k].mean(0)
flip=np.sign(((V-cen)*Nv).sum(1).sum()); Nv*=flip; print('corners',len(V),'triangles',len(T),'sign',flip)
at=xatlas.Atlas(); at.add_mesh(V,T,Nv); co=xatlas.ChartOptions(); co.max_iterations=2; po=xatlas.PackOptions(); po.resolution=N; po.padding=max(3,N//512); po.create_image=False; po.bilinear=True; at.generate(co,po); vm,ix,uv=at[0]; print('used',round(at.utilization,2) if hasattr(at,'utilization') else '')
V2,N2=V[vm],Nv[vm]; uv=uv.astype('f4'); lib=ctypes.CDLL('./ras.so'); fp=ctypes.POINTER(ctypes.c_float)
def raster(att):
    k=att.shape[1]; out=np.zeros((N*N,k),'f4'); tri=np.full(N*N,-1,'i4'); u=np.ascontiguousarray(uv[ix].reshape(-1,6)); a=np.ascontiguousarray(att[ix].reshape(-1,3*k)); lib.ras(N,len(ix),u.ctypes.data_as(fp),a.ctypes.data_as(fp),k,out.ctypes.data_as(fp),tri.ctypes.data_as(ctypes.POINTER(ctypes.c_int))); return out,tri
att,tri=raster(np.concatenate([V2,N2],1)); k=np.nonzero(tri>=0)[0]; t=tri[k]&((1<<28)-1); P=att[k,:3]; Q=att[k,3:]; Q/=np.maximum(np.linalg.norm(Q,axis=1,keepdims=True),1e-6); part=pid[t]; print('texels',len(k)/N/N)
# --- the three pictures: light taken out of them a little, carried on beyond their edges by mirroring
def lin(a): return (a.astype('f4')/255)**2.2
def mirror(m):
    "For every point outside m, a point inside: as far in as it is out."
    _,lab=cv2.distanceTransformWithLabels(1-m.astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); y,x=np.nonzero(m); lut=np.zeros((lab.max()+1,2),'i4'); lut[lab[y,x]]=np.stack([y,x],1); s=lut[lab]; g=np.stack([yy,xx],-1).astype('i4'); r=np.clip(2*s-g,0,H-1); ok=m[r[...,0],r[...,1]]; r=np.where(ok[...,None],r,s); r[m]=g[m]; return r[...,1].astype('f4'),r[...,0].astype('f4')
def patch(m,near=5,q=8,er=9,tight=.97):
    "Outside m: by mirroring close to the edge, further out by whole pieces moved over from where the same stuff is seen. No stretched colours, no flat facets. The moves are looked for on a small picture."
    mx,my=mirror(m); d=cv2.distanceTransform(1-m.astype('u1'),cv2.DIST_L2,5); n=H//q; core=cv2.resize(cv2.erode(m.astype('u1'),np.ones((er,er),'u1')).astype('f4'),(n,n),interpolation=cv2.INTER_AREA)>tight; todo=cv2.resize(((d>near)&(d<170)).astype('f4'),(n,n),interpolation=cv2.INTER_AREA)>0; R=20; pad=np.pad(core,R); sh=np.full((n,n,2),999,'i4'); C_=[(a,b) for a in range(-R,R+1) for b in range(-R,R+1) if a or b]; V_s=np.stack([pad[R+b:R+b+n,R+a:R+a+n] for a,b in C_]); cost=np.array([1+(a*a+(b*1.4)**2)/120. for a,b in C_])
    for _ in range(40):
        g=(V_s&todo).sum((1,2))/cost; i=int(g.argmax())
        if g[i]<2: break
        k=V_s[i]&todo; sh[k]=C_[i]; todo&=~k
    big_=np.repeat(np.repeat(sh,q,0),q,1); use=(d>near)&(big_[...,0]<900); X=np.where(use,xx+big_[...,0]*q,mx); Y=np.where(use,yy+big_[...,1]*q,my); return np.clip(X,0,H-1).astype('f4'),np.clip(Y,0,H-1).astype('f4')
big={}
def view(img,name):
    hi=cv2.imread('/tmp/hv/hi_%s.png'%name,-1); assert hi.shape[0]==2*H
    a=img[...,3]>200; m=cv2.erode(a.astype('u1'),np.ones((3,3),'u1'))>0; mx,my=mirror(m); c=cv2.remap(img[...,:3],mx,my,cv2.INTER_NEAREST); I=lin(c); l=I@np.array([.07,.72,.21],'f4'); M=m.astype('f4'); lm=cv2.GaussianBlur(l*M,(0,0),36)/np.maximum(cv2.GaussianBlur(M,(0,0),36),1e-3); g=(.055/(lm+.012))**.42*1.55; J=I*g[...,None]; l2=l*g
    J=J/(1+np.maximum(l2-.30,0)[...,None]*1.1)          # glints are light, not colour
    grey=cv2.cvtColor(c,cv2.COLOR_BGR2GRAY).astype('f4'); fine=cv2.GaussianBlur(grey,(0,0),.7)-cv2.GaussianBlur(grey,(0,0),5); loc=np.sqrt(cv2.GaussianBlur(fine**2,(0,0),14))+6; J=np.clip(J,0,1)
    # the finer picture brings its detail; tone and edges are the smaller one's
    big=lin(hi[...,:3]); A=(hi[...,3]>235).astype('f4'); soft_=cv2.GaussianBlur(big*A[...,None],(0,0),2.2)/np.maximum(cv2.GaussianBlur(A,(0,0),2.2),1e-3)[...,None]; ra=np.where(A[...,None]>0,np.clip((big+.004)/(soft_+.004),.35,2.8),1); J2=cv2.resize(cv2.GaussianBlur(J,(0,0),.9),(2*H,2*H),interpolation=cv2.INTER_CUBIC)*ra; J2=J2/(1+np.maximum(J2@np.array([.07,.72,.21],'f4')-.33,0)[...,None]*1.2)
    gh=cv2.cvtColor(hi[...,:3],cv2.COLOR_BGR2GRAY).astype('f4'); gh=np.where(A>0,gh,cv2.resize(grey,(2*H,2*H))); f2=cv2.GaussianBlur(gh,(0,0),1.1)-cv2.GaussianBlur(gh,(0,0),9); l3=np.sqrt(cv2.GaussianBlur(f2**2,(0,0),28))+6; return dict(J=np.clip(J2,0,1),fine=np.clip(f2/l3,-2.2,2.2),raw=cv2.resize(c,(2*H,2*H)))
vF,vB,vS=view(front,'front'),view(back,'back'),view(SIDE:=cv2.imread(V_+'view01_right.png',-1) if (V_:='/tmp/hv/') else None,'side')
seg=np.load('seg_side.npz'); eye=np.zeros((H,H),bool); cv2.circle(q:=eye.astype('u1'),(406,150),12,1,-1); eye=q>0
lay={}
for n in ('arm','leg','skirt','trunk'):
    m=cv2.erode((seg[n]&~eye).astype('u1'),np.ones((3,3),'u1'))>0; lay[n]=patch(m)
def smp(img,x,y,f=cv2.INTER_CUBIC):
    n=len(x); w=4096; h=(n+w-1)//w; X=np.zeros(w*h,'f4');Y=np.zeros(w*h,'f4'); X[:n]=x;Y[:n]=y; r=cv2.remap(img,X.reshape(h,w),Y.reshape(h,w),f,borderMode=cv2.BORDER_REPLICATE); return r.reshape(w*h,-1)[:n]
def through(m,x,y): return smp(m[0],x,y,cv2.INTER_NEAREST)[:,0],smp(m[1],x,y,cv2.INTER_NEAREST)[:,0]
x,y,z=P.T; nx,ny,nz=Q.T
D=np.load('parts.npz'); 
# Round a limb the picture is laid on evenly instead of being drawn out along its flank.
fx=x.copy(); sx=y.copy(); sz=z.copy(); kind=np.array(['trunk']*len(x),dtype='U6')
for i,n in enumerate(names):
    j=part==i
    if not j.any(): continue
    if n[1:4] in('arm','leg') and n[0]=='w': kind[j]=n[1:4]
    elif n[:4]=='toes': kind[j]='leg'
    elif n[:4]=='hand': kind[j]='arm'
    elif n[:3] in('arm','leg'):
        M=D[n+'_M']; r=[np.nonzero(M[q])[0] for q in range(H)]; a=np.array([q.min() if len(q) else np.nan for q in r]); b=np.array([q.max() if len(q) else np.nan for q in r]); g=np.arange(H); ok=~np.isnan(a); a,b=[cv2.GaussianBlur(np.interp(g,g[ok],q[ok]).astype('f4')[:,None],(0,0),3)[:,0] for q in (a,b)]
        zi=np.clip(z[j],0,H-1); mid=np.interp(zi,g,(a+b)/2); half=np.maximum(np.interp(zi,g,(b-a)/2),2); u=np.clip((x[j]-mid)/half,-1,1)
        if n[:3]=='arm' or True: fx[j]=np.where(z[j]<(915 if n[:3]=='leg' else 590),mid+half*(.5*u+.5*np.arcsin(u)*2/np.pi),x[j])
        Fq,Bq=D[n+'_F'],D[n+'_B']; yc=np.array([((Fq[q]+Bq[q])[M[q]]/2).mean() if M[q].any() else np.nan for q in range(H)]); hh=np.array([((Bq[q]-Fq[q])[M[q]]).max()/2 if M[q].any() else np.nan for q in range(H)]); yc,hh=[cv2.GaussianBlur(np.interp(g,g[ok],q[ok]).astype('f4')[:,None],(0,0),3)[:,0] for q in (yc,hh)]
        ms=seg['arm' if n[:3]=='arm' else 'leg']; r=[np.nonzero(ms[q])[0] for q in range(H)]; o2=np.array([len(q)>3 for q in r]); a2=np.interp(g,g[o2],[q.min() for q,w in zip(r,o2) if w]); b2=np.interp(g,g[o2],[q.max() for q,w in zip(r,o2) if w]); a2,b2=[cv2.GaussianBlur(q.astype('f4')[:,None],(0,0),4)[:,0] for q in (a2,b2)]
        w=np.clip((y[j]-np.interp(zi,g,yc))/np.maximum(np.interp(zi,g,hh),2),-1,1); zs=zi if n[:3]=='leg' else np.interp(zi,[230,262,600,660],[205,250,592,598]); zs=np.where((n[:3]=='leg')&(zi<590),590+.35*(590-zi),zs); foot=(n[:3]=='leg')&(zi>900); sx[j]=np.where(foot,y[j],np.interp(zs,g,(a2+b2)/2)+w*.93*np.interp(zs,g,(b2-a2)/2)); sz[j]=zs; kind[j]=n[:3]
    elif n[:5] in('skirt','strip'): kind[j]='skirt'
    elif n in('crown','shoulderL','shoulderR','antler'):
        kind[j]='bone'; q_=n[:3]=='cro'; sz[j]=z[j]+(np.interp(z[j],[48,130],[0,20]) if q_ else -35)
    elif n[:3]=='tat':
        kind[j]='piece'
    elif n[:3]=='hip': kind[j]='hip'
    else: sz[j]=z[j]+18*np.clip((250-z[j])/60,0,1)
pie={k:v for k,v in zip(D['pieces'],D['piecepar'])}
for i,n in enumerate(names):
    j=part==i
    if n in pie: # back to where it was cut out
        x0,cy,cz,yaw,lift,back_,k_=pie[n];  a=np.radians(yaw); u=x[j]-x0; w=y[j]-cy-back_; sx[j]=(u*np.sin(a)+w*np.cos(a))/k_+cy; tt=u*np.cos(a)-w*np.sin(a); sz[j]=(z[j]+lift-cz)/k_+cz; sx[j]-=np.sign(ny[j])*np.abs(tt)*.7*(np.abs(ny[j])>.4)*(n[:3]!='hip')
wf=np.maximum(-ny,0)**6; wb=np.maximum(ny,0)**6; ws=(np.abs(nx)*1.02)**6; up=np.abs(nz)**6*.25; wf+=up*(ny<=0); wb+=up*(ny>0); isp=(kind=='piece')|(kind=='hip'); wf[isp]=wb[isp]=0; ws[isp]=1
isk=kind=='skirt'; fr=np.array([n in('skirtF','stripsF') for n in names])[part]; 
# The inside of the back cloth is what the front shows between his legs; the inside of the front cloth is seen by nobody.
wb[fr]=0; wf[isk&fr]=np.maximum(wf[isk&fr],.02)
mk=(kind=='trunk')&~np.isin(part,[names.index('helm'),names.index('face')])&(z>98)&(z<200)&(x>512)&(x<578)&(y<440); ws[mk]*=.03 # MASKFRONT
W=wf+wb+ws+1e-6; wf,wb,ws=wf/W,wb/W,ws/W
bx,by=smp(mapx,fx,z,cv2.INTER_LINEAR)[:,0],smp(mapy,fx,z,cv2.INTER_LINEAR)[:,0]
# Which layer of the front and of the back a part may take its colour from.
SF,SB=np.load('seg_front.npz'),np.load('seg_back.npz'); FL=dict(arm=('armR','armL'),leg=('legR','legL'),skirt=('skirt',),trunk=('body','head')); 
def pick(vw,lay_,X,Y): X2,Y2=through(lay_,X,Y); f=(X-np.floor(X)); return X2+np.where(X2==np.round(X),X-np.round(X),0),Y2+np.where(Y2==np.round(Y),Y-np.round(Y),0)
C=np.zeros((len(x),3),'f4'); G=np.zeros(len(x),'f4'); nrm=np.zeros((len(x),3),'f4'); raw=np.zeros((len(x),3),'f4')
# Fine relief of each picture as slopes
def slopes(vw,k): f=cv2.GaussianBlur(vw['fine'],(0,0),.8)*k*2; return np.dstack([cv2.Sobel(f,cv2.CV_32F,1,0,ksize=3)/8,cv2.Sobel(f,cv2.CV_32F,0,1,ksize=3)/8])
sl=[slopes(v,1.15) for v in (vF,vB,vS)]
def add(j,vw,sl_,X,Y,w,axis):
    X,Y=X*2+.5,Y*2+.5; c=smp(vw['J'],X,Y); C[j]+=c*w[:,None]; G[j]+=smp(vw['fine'],X,Y,cv2.INTER_LINEAR)[:,0]*w; raw[j]+=smp(vw['raw'].astype('f4'),X,Y,cv2.INTER_LINEAR)*w[:,None]; s=smp(sl_,X,Y,cv2.INTER_LINEAR); e=np.zeros((len(X),3),'f4')
    # a raised thing leans the surface away from its middle
    if axis=='s': e[:,1],e[:,2]=-s[:,0],-s[:,1]
    else: e[:,0],e[:,2]=-s[:,0],-s[:,1]
    nrm[j]+=e*w[:,None]
for kd in ('trunk','arm','leg','skirt'):
    j=np.nonzero(kind==kd)[0]; mf=np.zeros((H,H),bool); mb=mf.copy(); [mf.__ior__(SF[q]) for q in FL[kd]]; [mb.__ior__(SB[q]) for q in FL[kd]]; er=lambda m:cv2.erode(m.astype('u1'),np.ones((3,3),'u1'))>0; lf,lb=patch(er(mf)),patch(er(mb))
    if kd=='skirt':
        a=j[fr[j]]; X,Y=pick(vF,lf,fx[a],z[a]); add(a,vF,sl[0],X,Y,wf[a],'f'); b=j[~fr[j]]; X,Y=pick(vF,patch(cv2.erode(SF['inside'].astype('u1'),np.ones((9,9),'u1'))>0),fx[b],z[b]); add(b,vF,sl[0],X,Y,wf[b],'f')
    else: X,Y=pick(vF,lf,fx[j],z[j]); add(j,vF,sl[0],X,Y,wf[j],'f')
    X,Y=pick(vB,lb,bx[j],by[j]); add(j,vB,sl[1],X,Y,wb[j],'b'); X,Y=pick(vS,lay[kd],sx[j],sz[j]); add(j,vS,sl[2],X,Y,ws[j],'s')
import bonemask as bm
j=np.nonzero(kind=='bone')[0]; er1=lambda m:cv2.erode(m.astype('u1'),np.ones((2,2),'u1'))>0; pb=lambda m: patch(er1(m),3,4,3,.9)
# Bone takes its colour from bone alone, wherever it lies nearest in the picture that looks at it.
mb0=bm.MB; X,Y=pick(vF,pb(bm.MF),x[j],z[j]); add(j,vF,sl[0],X,Y,wf[j],'f'); X,Y=pick(vB,pb(mb0),bx[j],by[j]); add(j,vB,sl[1],X,Y,wb[j],'b'); X,Y=pick(vS,pb(bm.MS),np.clip(sx[j],380,668),np.clip(sz[j],35,248)); add(j,vS,sl[2],X,Y,ws[j],'s')
for kd,ly in (('piece','trunk'),('hip','skirt')):
    j=np.nonzero(kind==kd)[0]
    if len(j)<2: continue
    X,Y=pick(vS,lay[ly],sx[j],sz[j]); add(j,vS,sl[2],X,Y,ws[j],'s')
np.savez('texels.npz',k=k,C=C,G=G,nrm=nrm,raw=raw,part=part,P=P,Q=Q,N=N,kind=kind,wf=wf,tri=t); np.savez_compressed(dst+'_mesh.npz',V=V2,N=N2,uv=uv,T=ix,pid=pid,names=names,flip=flip)
im=np.zeros((N*N,3),'f4'); im[k]=C; im=(np.clip(im,0,1)**(1/2.2)*255).astype('u1').reshape(N,N,3); cv2.imwrite('/tmp/dp/col.png',im); print('mean colour',(C.mean(0)**(1/2.2)*255).round())
