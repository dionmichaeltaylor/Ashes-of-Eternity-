"""Horn and old wood as they grow: every horn is a bundle of fibres that twist round one another, part at the broken end and run out over the skull as roots. Used by head.py."""
import numpy as np
from scipy.ndimage import gaussian_filter,gaussian_filter1d
from scipy.interpolate import CubicSpline
def frames(c):
    "A pair of directions square to the curve that never twist by themselves."
    t=np.gradient(c,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; u=np.cross(t[0],[.3,.9,.2]); u/=np.linalg.norm(u); U=[u]
    for i in range(1,len(c)): u=U[-1]-t[i]*(U[-1]@t[i]); U.append(u/np.linalg.norm(u))
    U=np.array(U); return t,U,np.cross(t,U)
class Wood:
    "A block of clay with finer points than the sheet's own (h of them a unit)."
    def __init__(s,lo,hi,h=.6,seed=5): s.h=h; s.lo=np.array(lo,'f4'); n=np.ceil((np.array(hi)-lo)/h).astype(int); s.shape=tuple(n); s.ax=[s.lo[j]+np.arange(n[j],dtype='f4')*h for j in range(3)]; s.x,s.y,s.z=[a.reshape([-1 if j==i else 1 for i in range(3)]) for j,a in enumerate(s.ax)]; s.d=np.full(s.shape,40.,'f4'); s.r=np.random.default_rng(seed); s.g=np.ones(s.shape,'f4'); s.q=np.zeros(s.shape,'f4')
    def noise(s,size,squash=(1,1,1)):
        "Coarse noise is made on a coarse block."
        from scipy.ndimage import zoom
        q=max(1,int(size/s.h/2.2)); sh=[max(4,int(np.ceil(v/q))+1) for v in s.shape]; a=gaussian_filter(s.r.normal(size=sh).astype('f4'),[size*k/s.h/q for k in squash]); a/=a.std()+1e-9
        if q==1: return a[:s.shape[0],:s.shape[1],:s.shape[2]] if tuple(sh)!=s.shape else a
        return zoom(a,[v/(w) for v,w in zip(s.shape,sh)],order=1)[:s.shape[0],:s.shape[1],:s.shape[2]]
    def box(s,a,b): return tuple(slice(max(int((a[j]-s.lo[j])/s.h),0),max(int((b[j]-s.lo[j])/s.h)+2,0)) for j in range(3))
    def add(s,d,k=3.,at=None): D=s.d if at is None else s.d[at]; x=np.clip(.5+.5*(D-d)/k,0,1); v=D*(1-x)+d*x-k*x*(1-x); s.d[at if at is not None else ...]=v
    def cut(s,d,k=2.,at=None): D=s.d if at is None else s.d[at]; d=-d; x=np.clip(.5-.5*(D-d)/k,0,1); s.d[at if at is not None else ...]=D*(1-x)+d*x+k*x*(1-x)
    def ball(s,c,r): r=np.broadcast_to(np.array(r,'f4'),3); return (np.sqrt(((s.x-c[0])/r[0])**2+((s.y-c[1])/r[1])**2+((s.z-c[2])/r[2])**2)-1)*r.min()
    def tube(s,c,r,k,D,at0,grow=3.):
        "Thread c with thickness r into the block D that starts at at0."
        for i in range(len(c)-1):
            a,b=c[i],c[i+1]; R=max(r[i],r[i+1])+grow; q=s.box(np.minimum(a,b)-R,np.maximum(a,b)+R); l=tuple(slice(max(w.start-o.start,0),max(min(w.stop,o.stop)-o.start,0)) for w,o in zip(q,at0)); g=tuple(slice(o.start+w.start,o.start+w.stop) for w,o in zip(l,at0))
            if any(w.stop<=w.start for w in l): continue
            X,Y,Z=s.x[g[0]],s.y[:,g[1]],s.z[:,:,g[2]]; d=b-a; h=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/(d@d+1e-9),0,1); m=np.sqrt((X-a[0]-h*d[0])**2+(Y-a[1]-h*d[1])**2+(Z-a[2]-h*d[2])**2)-(r[i]+(r[i+1]-r[i])*h); E=D[l]; m=m[:E.shape[0],:E.shape[1],:E.shape[2]]; x=np.clip(.5+.5*(E-m)/k,0,1); D[l]=E*(1-x)+m*x-k*x*(1-x)
    def horn(s,pts,fat=1.,n=None,twist=1.6,split=.28,roots=0,on=None,k=4.,wander=1.7,sharp=1.,snags=2,flat=1.,born=2.6):
        """pts: (x,y,z,r). split: the last part of its length over which the fibres part. roots: how far the fibres run on over the thing it grows from; on(p) puts points on that thing."""
        p=np.array(pts,'f8'); m=16*(len(p)-1)+1; t=np.linspace(0,len(p)-1,m); c=CubicSpline(np.arange(len(p)),p[:,:3],bc_type='natural')(t); r=np.interp(t,np.arange(len(p)),p[:,3])*fat; w=gaussian_filter(s.r.normal(size=(m,3)),(4.5,0)); c+=w/w.std()*wander*np.minimum(np.arange(m)/14,1)[:,None]; g=gaussian_filter1d(s.r.normal(size=m),4); g2=gaussian_filter1d(s.r.normal(size=m),10); r=r*np.clip(1+.13*g/g.std()+.12*g2/g2.std(),.7,1.4); T,U,W=frames(c); f=np.linspace(0,1,m); n=n or int(np.clip(5+r.max()*.6,6,11)); lines=[]
        core=r*.66; core=core*np.clip((1-f)/.10,.05,1)**.6; lines.append((c,core)); a0=s.r.uniform(0,6)
        for i in range(n):
            a=a0+2*np.pi*i/n+s.r.normal()*.18+twist*(f-.2)*(1+.25*s.r.normal())+gaussian_filter1d(s.r.normal(size=m),7)*1.3; e=s.r.uniform(1-split,1.) if i%3 else 1.; q=np.clip(f/e,0,1); open_=np.clip((f-(1-split))/split,0,1); rho=r*(s.r.uniform(.56,.74)+.10*gaussian_filter1d(s.r.normal(size=m),8)/.2)+open_**1.5*s.r.uniform(.4,3.4); th=r*np.clip(.34+.10*s.r.normal(),.2,.52)*np.clip((1-q)/(.26*sharp),0,1)**.75; th=np.clip(th,.0,None)+.25; lead=c+(U*np.cos(a)[:,None]+W*(np.sin(a)*flat)[:,None])*rho[:,None]; stop=max(int(np.ceil(e*(m-1)))+1,4); L,H_=lead[:stop],th[:stop]
            if roots:
                R=roots*s.r.uniform(.45,1.25); nb=9; out=(U[0]*np.cos(a[0])+W[0]*np.sin(a[0])); q0=[L[0]]; dr=out*.75-T[0]*.65
                for j in range(nb): v=q0[-1]+dr/np.linalg.norm(dr)*R/nb+s.r.normal(size=3)*.35; v=on(v) if on else v; dr=.72*(v-q0[-1])/(np.linalg.norm(v-q0[-1])+1e-6)*1.+.28*out; q0.append(v)
                q0=np.array(q0[::-1]); L=np.concatenate([q0[:-1],L]); H_=np.concatenate([np.linspace(.5,H_[0],nb+1)[:-1],H_])
            lines.append((L,H_))
        for _ in range(snags):
            i=int(m*s.r.uniform(.12,.72)); a=s.r.uniform(0,6.3); v=U[i]*np.cos(a)+W[i]*np.sin(a); L=r[i]*s.r.uniform(1.5,2.5); q=np.linspace(0,1,7)[:,None]; lines.append((c[i]+v*(r[i]*.45+L*q)+T[i]*L*(.25+.55*s.r.random())*q**1.4+np.cumsum(s.r.normal(size=(7,3))*.25,0),np.linspace(r[i]*.42,.35,7)))
        al=np.concatenate([l for l,_ in lines]); at0=s.box(al.min(0)-6,al.max(0)+6); at0=tuple(slice(q.start,min(q.stop,N_)) for q,N_ in zip(at0,s.shape)); D=np.full(tuple(q.stop-q.start for q in at0),40.,'f4')
        if 0 in D.shape: return
        for l,h in lines: s.tube(l,h,.75,D,at0)
        # how deep between the fibres each point lies, and dark lines that run along the grain
        X,Y,Z=s.x[at0[0]],s.y[:,at0[1]],s.z[:,:,at0[2]]; best=np.full(D.shape,1e9,'f4'); g=np.ones(D.shape,'f4'); far=np.zeros(D.shape,'f4'); ph=[gaussian_filter1d(s.r.normal(size=m),9)*9 for _ in range(3)]
        for i in range(0,m-1,2):
            a,b=c[i],c[min(i+2,m-1)]; R=r[i]*1.5+5; q=s.box(np.minimum(a,b)-R,np.maximum(a,b)+R); l=tuple(slice(max(w.start-o.start,0),max(min(w.stop,o.stop)-o.start,0)) for w,o in zip(q,at0))
            if any(w.stop<=w.start for w in l): continue
            d=b-a; x_,y_,z_=X[l[0]]-a[0],Y[:,l[1]]-a[1],Z[:,:,l[2]]-a[2]; h=np.clip((x_*d[0]+y_*d[1]+z_*d[2])/(d@d+1e-9),0,1); px,py,pz=x_-h*d[0],y_-h*d[1],z_-h*d[2]; e=np.sqrt((px*U[i][0]+py*U[i][1]+pz*U[i][2])**2+((px*W[i][0]+py*W[i][1]+pz*W[i][2])/flat)**2)/r[i]; al_=(i+2*h)/m; an=np.arctan2(px*W[i][0]+py*W[i][1]+pz*W[i][2],px*U[i][0]+py*U[i][1]+pz*U[i][2]); st=.45*np.sin(7*an+ph[0][i])+.35*np.sin(15*an+ph[1][i])+.30*np.sin(29*an+ph[2][i]); v=e+.16*st; B=best[l]; e=e[:B.shape[0],:B.shape[1],:B.shape[2]]; v=v[:B.shape[0],:B.shape[1],:B.shape[2]]; w=e<B; best[l]=np.where(w,e,B); g[l]=np.where(w,v,g[l]); far[l]=np.where(w,np.broadcast_to(al_,px.shape)[:B.shape[0],:B.shape[1],:B.shape[2]],far[l])
        near=(D<s.d[at0]+1.5)&(best<1.5); s.g[at0]=np.where(near,g,s.g[at0]); s.q[at0]=np.where(near,np.clip(far*born,0,1),s.q[at0]); s.add(D,k,at0)
    def finish(s,PARTS,name,fine=.30,keep=1):
        from skimage.measure import marching_cubes,label
        s.d+=s.noise(1.5)*fine*.6+s.noise(4.)*fine*.7; V,T,_,_=marching_cubes(np.pad(s.d,1,constant_values=9.),0.)
        # crumbs away
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        e=np.concatenate([T[:,:2],T[:,1:]]); nc,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(V),len(V))),directed=False); b=np.bincount(l); ok=b>=(900 if keep else 1); f=ok[l[T[:,0]]]; T=T[f]; u,inv=np.unique(T,return_inverse=True); V=V[u]; T=inv.reshape(-1,3); W_=np.clip(np.round(V-1).astype(int),0,np.array(s.shape)-1); G_=s.g[W_[:,0],W_[:,1],W_[:,2]]; V=(V-1)*s.h+s.lo; PARTS.append(dict(name=name,G=G_.astype('f4'),K=s.q[W_[:,0],W_[:,1],W_[:,2]].astype('f4'),V=V.astype('f4'),Q=T.astype('i4'),src=np.full(len(V),2,'u1'),F=np.zeros((1,1),'f4'),B=np.zeros((1,1),'f4'),M=np.zeros((1,1),bool),own=1)); print(name,len(V),flush=True)
