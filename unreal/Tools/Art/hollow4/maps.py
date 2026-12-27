"""Relief, shade, roughness and stuff for every point of the texture, and which corner of the mesh is which stuff."""
import bpy,numpy as np,cv2,sys,ctypes; sys.path.insert(0,'.'); from mesh4 import *; from paint_h import *
dst=sys.argv[1] if len(sys.argv)>1 else 'skin'; X=np.load('texels.npz'); M=np.load(dst+'_mesh.npz'); D=np.load('parts.npz'); N=int(X['N']); k=X['k']; P,Q=X['P'],X['Q']; part=X['part']; names=[str(n) for n in M['names']]; wf=X['wf']; kind=X['kind']
nx,ny,nz=Q.T; n=Q.copy()
for i,nm in enumerate(names):
    j=np.nonzero(part==i)[0]
    if D[nm+'_M'].shape[0]<9 or not len(j): continue
    m=D[nm+'_M']; g=[]
    for A,s in ((D[nm+'_F'],1),(D[nm+'_B'],-1)):
        W=m.astype('f4'); b=cv2.GaussianBlur(A*W,(0,0),1.1)/np.maximum(cv2.GaussianBlur(W,(0,0),1.1),1e-3); gx=cv2.Sobel(b,cv2.CV_32F,1,0,ksize=3)/8*(cv2.erode(m.astype('u1'),np.ones((5,5),'u1'))>0); gz=cv2.Sobel(b,cv2.CV_32F,0,1,ksize=3)/8*(cv2.erode(m.astype('u1'),np.ones((5,5),'u1'))>0); e=np.dstack([s*gx,-s*np.ones_like(gx),s*gz]); g.append(e/np.linalg.norm(e,axis=2,keepdims=True))
    f,b=[smp(q.astype('f4'),P[j,0],P[j,2],cv2.INTER_LINEAR) for q in g]; w1=np.clip((-ny[j]-.25)/.3,0,1)[:,None]; w2=np.clip((ny[j]-.25)/.3,0,1)[:,None]; r=f*w1+b*w2+Q[j]*(1-w1-w2); r/=np.maximum(np.linalg.norm(r,axis=1,keepdims=True),1e-6); ok=(r*Q[j]).sum(1)>.2; n[j]=np.where(ok[:,None],r,Q[j])
from scipy.spatial import cKDTree
grain=np.ones(len(P),'f4'); grown=np.zeros(len(P),'f4'); wear=np.zeros(len(P),'f4') # stands out +1, lies deep -1
for i,nm in enumerate(names):
    if nm not in D['own']: continue
    j=np.nonzero(part==i)[0]; v,q=D[nm+'_V'],D[nm+'_Q']; f=np.cross(v[q[:,1]]-v[q[:,0]],v[q[:,2]]-v[q[:,0]]); vn=np.zeros_like(v); [np.add.at(vn,q[:,c],f) for c in range(3)]; vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-9); _,ix=cKDTree(v).query(P[j],k=6,workers=2); ee=np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,0]]]); ee=np.concatenate([ee,ee[:,::-1]]); dg=np.bincount(ee[:,0],minlength=len(v)); av=lambda w: np.stack([np.bincount(ee[:,0],w[ee[:,1],c_],len(v)) for c_ in range(w.shape[1])],1)/np.maximum(dg,1)[:,None]; w_=v.copy()
    for _ in range(34 if nm in('crown','antler','shoulderL','shoulderR','helm') else 14): w_=av(w_)
    cv_=((v-w_)*vn).sum(1); s_=np.sign((vn[ix[:,0]]*Q[j]).sum(1).mean()); vn*=s_; cv_=cv_*s_; cv_=np.clip(cv_/(np.percentile(np.abs(cv_),92)+1e-6),-1,1); wear[j]=cv_[ix[:,0]]; grain[j]=(D[nm+'_G'][ix].mean(1) if nm+'_G' in D.files else 1.); grown[j]=(D[nm+'_K'][ix].mean(1) if nm+'_K' in D.files else 0.); dt=(vn[ix]*Q[j][:,None]).sum(2); w=np.maximum(dt,0)**2+1e-6; r=(vn[ix]*w[...,None]).sum(1); r/=np.maximum(np.linalg.norm(r,axis=1,keepdims=True),1e-6); r=r+(r-Q[j])*.35; r/=np.maximum(np.linalg.norm(r,axis=1,keepdims=True),1e-6); ok=(r*Q[j]).sum(1)>.15; n[j]=np.where(ok[:,None],r,Q[j])
n=n+X['nrm']*np.where(np.isin(np.array(names)[part],D['own']),.34,.62)[:,None]; n/=np.linalg.norm(n,axis=1,keepdims=True); bad=~((n*Q).sum(1)>=.15); n[bad]=Q[bad]
bpy.ops.wm.read_factory_settings(use_empty=True); me,T=make(M); me.calc_tangents(uvmap='UVMap'); nl=len(me.loops); tg=np.zeros(nl*3,'f4'); me.loops.foreach_get('tangent',tg); bs=np.zeros(nl,'f4'); me.loops.foreach_get('bitangent_sign',bs); ln=np.zeros(nl*3,'f4'); me.loops.foreach_get('normal',ln)
uv=M['uv'][T.ravel()].astype('f4'); lib=ctypes.CDLL('./ras.so'); fp=ctypes.POINTER(ctypes.c_float); a=np.concatenate([tg.reshape(-1,3),ln.reshape(-1,3),bs[:,None]],1).astype('f4').copy(); out=np.zeros((N*N,7),'f4'); tri=np.full(N*N,-1,'i4'); u=np.ascontiguousarray(uv.reshape(-1,6)); lib.ras(N,len(T),u.ctypes.data_as(fp),a.ctypes.data_as(fp),7,out.ctypes.data_as(fp),tri.ctypes.data_as(ctypes.POINTER(ctypes.c_int)))
o=out[k]; nn=o[:,3:6]/np.maximum(np.linalg.norm(o[:,3:6],axis=1,keepdims=True),1e-6); tt=o[:,:3]-nn*(o[:,:3]*nn).sum(1,keepdims=True); tt/=np.maximum(np.linalg.norm(tt,axis=1,keepdims=True),1e-6); bb=np.cross(nn,tt)*np.sign(o[:,6:7]); w=n*np.array([1,1,-1],'f4'); ts=np.stack([(w*tt).sum(1),(w*bb).sum(1),np.maximum((w*nn).sum(1),.12)],1); ts/=np.linalg.norm(ts,axis=1,keepdims=True)
# --- what it is made of, out of its colours and where it is
raw=X['raw']; hsv=cv2.cvtColor(np.clip(raw,0,255).astype('u1')[None],cv2.COLOR_BGR2HSV)[0].astype('f4'); full=lambda v,b0=0.: (lambda im:(im.__setitem__(k,v),im)[1])(np.full((N*N,)+v.shape[1:],b0,'f4')).reshape((N,N)+v.shape[1:])
def soft(v,s):
    m=full(np.ones(len(k),'f4')); return (cv2.GaussianBlur(full(v.astype('f4')),(0,0),s)/np.maximum(cv2.GaussianBlur(m,(0,0),s),1e-3)).reshape(-1)[k]
sc=N/2048; val=soft(hsv[:,2],5*sc); warm=soft(raw[:,2]-raw[:,0],5*sc); z=P[:,2]; x=P[:,0]
isn=lambda *a: np.isin(np.array(names)[part],a)
own_bone=isn('shoulderL','shoulderR','antler')*1.+isn('helm')*np.clip(.18+1.1*grown,0,1); mask=isn('helm')*(1-np.clip(.18+1.1*grown,0,1)); claw=isn('handR','handL')*np.clip((grown-.74)/.10,0,1); face=isn('face')*1.; bone=np.maximum(own_bone,mask); tr=isn('trunk'); capes=isn('cape0','cape1','cape2','cords','strings','stripsF','stripsB')
cloth=np.maximum(isn('skirtF','skirtB','stripsF','stripsB','hipL','hipR','wlegR','wlegL','warmR','warmL')*1.,capes*1.); limb=isn('armR','armL','legR','legL');  cloth=np.maximum(cloth,tr*np.where((z>372)|(P[:,1]>520)|(z<236),1,np.clip((36-val)/14,0,1)))
cloth=np.clip(cloth*(1-bone)*(1-face),0,1); skin=np.clip(1-bone-cloth,0,1); G=X['G']
rough=own_bone*.66+mask*.74+skin*.60+cloth*.92-.09*np.clip(G,-1,1.5)*(bone+skin)-.03*np.clip(G,-1,1)*cloth; cavity=np.clip(1+.30*np.minimum(G,0),.35,1)
np.savez('stuff.npz',bone=bone,skin=skin,cloth=cloth)
C=X['C'].copy(); l=C@np.array([.07,.72,.21]);
# Each stuff keeps its own colour. Only how light and dark change within it comes from the sheet; its painted lights and shadows do not.
lb=soft(l,16*sc); det=np.clip((l+.006)/(lb+.006),.30,2.4); wide=np.clip((lb+.01)/(np.median(lb)+.01),.4,2.2); bgr=lambda r,g,b: np.array([b,g,r],'f4'); violet=np.clip((raw[:,0]+raw[:,2]-2*raw[:,1])/40.,0,1)*tr*np.clip((P[:,1]<500)*1.-np.abs(x-505)/140,0,1)*(z>236)*(z<395); violet=np.clip(soft(violet,6*sc)*1.6,0,1)
from scipy.ndimage import gaussian_filter
def cloud(size,seed):
    r=np.random.default_rng(seed); f=gaussian_filter(r.normal(size=(96,96,96)).astype('f4'),1.6,mode='wrap'); f/=f.std(); q=(P/size*1.6)%96; from scipy.ndimage import map_coordinates; return map_coordinates(f,q.T,order=1,mode='wrap')
n1,n2,n3=cloud(15.,1),cloud(4.,2),cloud(1.7,3)
# Bone: grey-ivory, stained brown in broad clouds, with dark pits. Nothing of the sheet's light in it.
stain=np.clip(.62+.24*n1+.10*n2,0,1)[:,None]; pits=np.clip((-n3-.9)/.8,0,1)[:,None]*.45; cb=(bgr(.330,.255,.185)*(1-stain)+bgr(.560,.470,.355)*stain)*(1-pits)*(1+.07*n2[:,None])*(det**.18)[:,None]; cm=bgr(.138,.116,.108)*(det**.55*wide**.15)[:,None]*(1+.16*n1+.10*n2)[:,None]; cf=bgr(.085,.058,.088)*(det**.6)[:,None]; cc=bgr(.052,.046,.050)*(det**.60*wide**.22)[:,None]*(1+.20*n1+.12*n2)[:,None]+bgr(.034,.027,.019)*np.clip(n1-.2,0,1.2)[:,None]; cs=bgr(.142,.101,.084)*(det**.70*wide**.30)[:,None]*(1+.14*n1+.08*n2)[:,None]; cs=cs*(1-violet[:,None])+violet[:,None]*bgr(.070,.040,.095)*(det**.8)[:,None]
low_=np.clip((z-870)/60,0,1)*isn('legR','legL','toesR','toesL')+np.clip((z-600)/50,0,1)*isn('armR','armL')*.7; cs=cs*(1-.52*low_[:,None])
cs=cs*(1-claw[:,None])+claw[:,None]*bgr(.036,.029,.026); rope=isn('cords')[:,None]; thin=isn('strings')[:,None]; cc=np.where(rope,bgr(.085,.054,.030)*(1+.22*n2+.12*n3)[:,None]*(det**.35)[:,None],cc); cc=np.where(thin,bgr(.070,.050,.040)*(1+.22*n2+.12*n3)[:,None],cc)
up_,dn_=np.clip(wear,0,1)[:,None],np.clip(-wear,0,1)[:,None]
cb=cb*(1+.40*up_)*(1-.80*dn_**.8)*(1-dn_*bgr(.0,.10,.25)*.6); cm=cm*(1+.55*up_)*(1-.50*dn_); cc=np.where(capes[:,None],cc*(1+1.15*up_)*(1-.50*dn_)+bgr(.022,.019,.015)*up_,cc)
root=np.zeros(len(P),'f4')
for nm_,sx_ in (('shoulderL',606),('shoulderR',408)): es=np.sqrt(((P[:,0]-sx_)/44)**2+((P[:,1]-534)/59)**2+((P[:,2]-240)/53)**2); root=np.where(isn(nm_),np.clip((1.5-es)/.7,0,1)*.6,root)
root=(root*np.clip(.9+.25*n2,0,1.1))[:,None]*.80; cb=cb*(1-root)+root*bgr(.225,.180,.150)*(1+.5*up_)*(1-.75*dn_)*(1+.10*n2[:,None])
deep_=(np.clip((.92-grain)/.24,0,1)**.9)[:,None]*own_bone[:,None]; cb=cb*(1-.82*deep_)+deep_*.82*bgr(.070,.046,.034)*(1+.2*n2[:,None]); cb=cb*(1+.22*np.clip((grain-1.02)/.15,0,1)[:,None])
C=own_bone[:,None]*cb+mask[:,None]*cm+face[:,None]*cf+cloth[:,None]*cc+(skin*(1-face))[:,None]*cs; C=np.clip(C,0,.80).astype('f4')
eyes=isn('face')*np.maximum(np.exp(-(((x-530.5)/4.2)**2+((z-141.)/2.2)**2)),np.exp(-(((x-560.5)/4.2)**2+((z-144.5)/2.2)**2)))*(P[:,1]<470)
def fill(im,ch):
    m=np.zeros(N*N,'u1'); m[k]=1; m=m.reshape(N,N); _,lab=cv2.distanceTransformWithLabels(1-m,cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL); y_,x_=np.nonzero(m); lut=np.zeros((lab.max()+1,2),'i4'); lut[lab[y_,x_]]=np.stack([y_,x_],1); s=lut[lab]; return im[s[...,0],s[...,1]]
np.savez('maps.npz',C=C,ts=ts,rough=rough,cavity=cavity,eyes=eyes,N=N,k=k)
col=fill((np.clip(full(C),0,1)**(1/2.2)*255).astype('u1'),3); nr=fill(((full(ts)[...,::-1]*.5+.5)*255).round().astype('u1'),3); cv2.imwrite('/tmp/dp/col.png',col); cv2.imwrite('/tmp/dp/nor_gl.png',nr)
ro=fill(np.clip(full(rough)*255,0,255).astype('u1'),1); cv2.imwrite('/tmp/dp/rough.png',ro); cv2.imwrite('/tmp/dp/eyes.png',fill((full(eyes)*255).astype('u1'),1)); st=np.stack([bone,cloth,skin],1); cv2.imwrite('/tmp/dp/stuff.png',fill((full(st)*255).astype('u1'),3)); print('bone %.2f cloth %.2f skin %.2f'%(bone.mean(),cloth.mean(),skin.mean()))

tri=X['tri']; nt=len(M['T']); q=np.stack([np.bincount(tri,w,nt) for w in (skin,bone,cloth)],1); sl=q.argmax(1); sl[isn_:=np.isin(np.array(names)[M['pid']],['skirtF','skirtB','stripsF','stripsB','hipL','hipR','cape0','cape1','cape2'])]=2
# neighbours decide together, so that no triangle stands alone
from scipy.sparse import coo_matrix
T0=M['T'].astype('i4'); _,inv=np.unique(np.round(M['V'],2),axis=0,return_inverse=True); inv=inv.ravel(); W=coo_matrix((np.ones(3*nt),(np.repeat(np.arange(nt),3),inv[T0].ravel()))).tocsr(); A=W@W.T
for _ in range(4): o1=np.eye(3)[sl]; v=A@o1; sl=np.where(isn_,2,v.argmax(1))
np.save(dst+'_slots.npy',sl); print('slots skin bone cloth',np.bincount(sl,minlength=3))
