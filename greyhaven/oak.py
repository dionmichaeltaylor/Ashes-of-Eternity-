"""An old tree grown as one surface: roots twist up into the trunk and run on as limbs."""
from kit import *
from skimage.measure import marching_cubes
from scipy.spatial import cKDTree
def spline(P,n):
    P=np.array(P,float);P=np.concatenate([[2*P[0]-P[1]],P,[2*P[-1]-P[-2]]]);out=[]
    for t in np.linspace(0,len(P)-3-1e-6,n):
        i=int(t);u=t-i;a,b,c,d=P[i:i+4];out.append(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
    return np.array(out)
def old_tree(x,y,z,h=11.5,seed=3,leafn=30,vox=.045,clear=5.6):
    r=np.random.default_rng(seed);o=np.array([x,y,z]);strands=[];tips=[];fine=[];fork=h*.36
    # strands: root tip -> flare -> twisting trunk -> limb
    n=10;lim=[]
    for i in range(n):
        a=2*math.pi*i/n+r.uniform(-.16,.16);tw=1.0+r.uniform(-.2,.2);L=r.uniform(2.3,2.95);limb=i%5!=4;w=r.uniform(-.35,.35);up=[]
        P=[(L*math.cos(a+w),L*math.sin(a+w),-.28),(L*.74*math.cos(a+w*.75),L*.74*math.sin(a+w*.75),.0),(L*.50*math.cos(a+w*.2),L*.50*math.sin(a+w*.2),.12),(.92*math.cos(a),.92*math.sin(a),.42),(.64*math.cos(a+.2*tw),.64*math.sin(a+.2*tw),1.05),(.50*math.cos(a+.6*tw),.50*math.sin(a+.6*tw),1.9),(.47*math.cos(a+1.0*tw),.47*math.sin(a+1.0*tw),fork*.74)]
        j_=r.uniform(.78,1.22);R_=[.03,.09,.15,.22*j_,.24*j_,.22*j_,.23*j_]
        b=a+1.35*tw
        if limb:
            sp=r.uniform(4.2,6.6);rise=r.uniform(.28,.95);P+=[(.70*math.cos(b),.70*math.sin(b),fork)];R_+=[.27];q=np.array(P[-1]);d=np.array([math.cos(b)*.75,math.sin(b)*.75,rise]);m=5
            for k in range(m):d=d+r.normal(size=3)*np.array([.30,.30,.20]);d[2]=np.clip(d[2],.02,1.2);d/=np.linalg.norm(d);q=q+d*sp/m*r.uniform(.9,1.2);P.append(tuple(q));R_.append(.27*(1-(k+1)/(m+.4))**.75+.03)
        else:P+=[(.40*math.cos(b),.40*math.sin(b),fork*.95)];R_+=[.10]
        N=max(24,len(P)*7);S_=spline(P,N)+o;rr=np.interp(np.linspace(0,len(P)-1,N),range(len(P)),R_);strands.append((S_,rr))
        if limb:lim.append((S_,rr,int(N*(8/ (len(P)-1)))))
    # second order limbs share the same surface
    def grow(S_,rr,k0,dep,cnt,ln):
        for i in range(cnt):
            j=int(k0+(len(S_)-1-k0)*((i+r.uniform(.2,.9))/cnt));j=min(j,len(S_)-2);t=S_[j+1]-S_[j-1];t/=np.linalg.norm(t);u=np.cross(t,r.normal(size=3));u/=np.linalg.norm(u);u[2]=abs(u[2]) if S_[j][2]<z+4.6 else u[2];ang=r.uniform(.6,1.05);d=t*math.cos(ang)+u*math.sin(ang)
            if dep<4:d[2]=max(d[2],-.05)+.12
            q=S_[j].copy();P=[q.copy()];L=ln*r.uniform(.7,1.25);m=5
            for k in range(m):d=d+r.normal(size=3)*.24+np.array([0,0,.06 if dep<4 else -.02]);d/=np.linalg.norm(d);q=q+d*L/m;P.append(q.copy())
            N=20;C=spline(P,N);ra=min(rr[j]*.66,.20 if dep==2 else .1);R2=ra*(1-np.linspace(0,1,N))**.75+.006;(strands if dep==2 else fine).append((C,R2))
            if dep>=3:tips.extend(C[k] for k in range(5,N,3))
            if dep<4:grow(C,R2,4,dep+1,(4,5)[dep-2],ln*.60)
            if dep==4:
                for _ in range(3):
                    k=r.integers(6,N);dd=C[k]-C[k-3]+r.normal(size=3)*.18;dd/=np.linalg.norm(dd);e=C[k]+dd*np.linspace(0,.55,7)[:,None]+np.cumsum(r.normal(size=(7,3))*.012,0);e[0]=C[k];fine.append((e,np.linspace(.008,.002,7)));tips.append(e[-1])
    for S_,rr,k0 in lim:grow(S_,rr,k0,2,4,2.3);tips.extend(S_[k] for k in range(len(S_)-6,len(S_),2))
    # one blended volume
    seg=[(S_[i],S_[i+1],rr[i],rr[i+1]) for S_,rr in strands for i in range(len(S_)-1)];core=spline([(0,0,-.3),(.05,0,1),(-.04,.05,2.4),(0,0,fork*.92)],16)+o;cr=np.interp(np.linspace(0,1,16),[0,.3,.8,1],[.52,.36,.34,.15]);seg+=[(core[i],core[i+1],cr[i],cr[i+1]) for i in range(15)]
    pt=np.concatenate([s[0] for s in strands]);lo=pt.min(0)-.6;hi=pt.max(0)+.6;dim=np.ceil((hi-lo)/vox).astype(int)+1;F=np.full(dim,.6,np.float32)
    for a,b,ra,rb in seg:
        pad=max(ra,rb)+.42;i0=np.maximum(((np.minimum(a,b)-pad-lo)/vox).astype(int),0);i1=np.minimum(((np.maximum(a,b)+pad-lo)/vox).astype(int)+1,dim);g=np.stack(np.meshgrid(*[lo[k]+np.arange(i0[k],i1[k])*vox for k in range(3)],indexing='ij'),-1);ab=b-a;t=np.clip((g-a)@ab/(ab@ab),0,1);D=np.linalg.norm(g-a-t[...,None]*ab,axis=-1)-(ra+(rb-ra)*t);sl=tuple(slice(i0[k],i1[k]) for k in range(3));f=F[sl];k=min(.04+.30*max(ra,rb),.095);hh=np.maximum(k-np.abs(f-D),0)/k;F[sl]=np.minimum(f,D)-hh*hh*k*.25
    v,f,_,_=marching_cubes(F,0.);v=v*vox+lo;f=f[:,::-1]
    from people import subdiv
    from body import nrm,smooth
    q=np.concatenate([f,f[:,2:]],1);v=smooth(v,q,4,.5)
    e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);u,ix=np.unique(e,axis=0,return_inverse=True);ix=ix.reshape(3,-1).T+len(v);v=np.concatenate([v,v[u].mean(1)]);f=np.concatenate([np.stack([f[:,0],ix[:,0],ix[:,2]],1),np.stack([f[:,1],ix[:,1],ix[:,0]],1),np.stack([f[:,2],ix[:,2],ix[:,1]],1),ix]);q=np.concatenate([f,f[:,2:]],1);v=smooth(v,q,2,.5)
    # bark follows the grain of the nearest strand
    A_=np.array([(a+b)/2 for a,b,_,_ in seg]);T_=np.array([(b-a)/np.linalg.norm(b-a) for a,b,_,_ in seg]);RA=np.array([(ra+rb)/2 for *_,ra,rb in seg]);dd,ii=cKDTree(A_).query(v,k=6);w=1/(dd+.03)**2;t0=T_[ii[:,0]];sg=np.sign((T_[ii]*t0[:,None]).sum(2,keepdims=True));g=(T_[ii]*sg*w[...,None]).sum(1);g/=np.linalg.norm(g,axis=1,keepdims=True);ra=(RA[ii]*w).sum(1)/w.sum(1)
    al=(v*g).sum(1,keepdims=True);p=v-g*al*.93;wb=np.stack([vn(v*2.3+k*9.1,k) for k in range(3)],1)*.10;p=p+wb;rid=1-np.abs(fbm(p*11,2,seed));rid=np.clip((rid-.45)/.5,0,1);plates=1-np.abs(fbm(v*np.array([5,5,5.])+wb*6,2,seed+4));fi=fbm(p*30,2,seed+8)
    am=np.clip(ra/.24,.12,1);N=nrm(v,q);v=v+N*(am*(.060*(rid-.55)-.008*np.clip(plates-.8,0,1)*5*.5+.010*fi)+.05*fbm(v*1.7,2,seed+2)*am)[:,None]
    K.bark.add((v,q),r=.5)
    for C,R2 in fine:K.bark.add(tube(C,R2,9 if R2[0]>.03 else 5),r=.5,sway=.2)
    P_=np.array([p for p in tips if p[2]>clear-.9+r.uniform(-.5,.7)]);cl=fbm(P_*.75,2,seed+31);P_=P_[cl>np.quantile(cl,.42)];m=int(leafn*len(P_)) if len(P_) else 0
    if leafn:
        c=P_[r.integers(0,len(P_),m)]+r.normal(size=(m,3))*np.array([.24,.24,.17]);a=r.normal(size=(m,3));a[:,2]-=.7;a/=np.linalg.norm(a,axis=1,keepdims=True);b=np.cross(a,r.normal(size=(m,3)));b/=np.linalg.norm(b,axis=1,keepdims=True);nn=np.cross(a,b);l=r.uniform(.12,.23,m)[:,None];w=l*.40
        K.leaf.add((np.stack([c,c+a*l*.45+b*w+nn*.015,c+a*l,c+a*l*.45-b*w+nn*.015],1).reshape(-1,3),np.arange(m*4).reshape(m,4)),sway=1.)
    print('tree',len(q),'tips',len(P_),'leaves',m)
