from studio import *;from body import *
from scipy.spatial import cKDTree
EX='expression/units/caucasian/'
def expr(brow=0,inner=0,slit=0,open_=0,press=0,down=0,smile=0,sneer=0,jaw=0,up=0,wide=0):
    o=[]
    for s in('left','right'):o+=[(EX+f'eyebrows-{s}-down.target',brow),(EX+f'eyebrows-{s}-inner-up.target',inner),(EX+f'eyebrows-{s}-up.target',up),(EX+f'eye-{s}-slit.target',slit),(EX+f'eye-{s}-opened-up.target',wide),(EX+f'nose-{s}-elevation.target',sneer)]
    return [x for x in o+[(EX+'mouth-compression.target',press),(EX+'mouth-depression.target',down),(EX+'mouth-corner-puller.target',smile),(EX+'mouth-open.target',jaw)] if x[1]]
A_='macrodetails/universal-male-young-'
MUSC={'macrodetails/caucasian-male-young.target':.72,'macrodetails/caucasian-male-old.target':.28,A_+'maxmuscle-averageweight.target':.55,A_+'maxmuscle-minweight.target':.45,'macrodetails/proportions/male-young-maxmuscle-averageweight-idealproportions.target':.75}
for s in'lr':
    for n,w in(('upperarm-shoulder-muscle',.55),('upperarm-muscle',.5),('lowerarm-muscle',.5),('upperleg-muscle',.35),('lowerleg-muscle',.4)):MUSC[f'armslegs/{s}-{n}-incr.target']=w
for n,w in(('dorsi',.5),('pectoral',.45)):MUSC[f'torso/torso-muscle-{n}-incr.target']=w
STERN=expr(brow=1.15,slit=.12,press=.5,down=.45,sneer=.4)
HFACE=STERN+[('chin/chin-width-incr.target',.35),('chin/chin-prominent-incr.target',.35),('nose/nose-hump-incr.target',.35),('cheek/l-cheek-bones-incr.target',.5),('cheek/r-cheek-bones-incr.target',.5),('cheek/l-cheek-inner-decr.target',.4),('cheek/r-cheek-inner-decr.target',.4),('eyebrows/eyebrows-trans-forward.target',.4)]
def subdiv(v,f,W,n=1,sm=1):
    for _ in range(n):
        tri=f[:,2]==f[:,3];E=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,3]],f[:,[3,0]]]);E.sort(1);u,i=np.unique(E,axis=0,return_inverse=True);i=i.reshape(4,-1).T+len(v);c=np.arange(len(f))+len(v)+len(u)
        fc=v[f].mean(1);fc[tri]=v[f[tri][:,:3]].mean(1);wc=W[f].mean(1);nv=np.concatenate([v,v[u].mean(1),fc]);W=np.concatenate([W,W[u].mean(1),wc]);F=[]
        for k in range(4):
            q=np.stack([f[:,k],i[:,k],c,i[:,k-1]],1)
            F.append(q[~tri] if k==3 else q)
            if k==2:
                pass
        F=np.concatenate(F);
        # triangles: slot 2-3 is a collapsed edge
        v=nv;f=F
        if sm:
            b=border(f);v=smooth(v,f,sm,.45,keep=None)
            v[b]=nv[b]
    return v,f,W
def border(f):
    E=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,3]],f[:,[3,0]]]);E=E[E[:,0]!=E[:,1]];E.sort(1);u,c=np.unique(E,axis=0,return_counts=True);return np.unique(u[c==1])
def sst(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
class P:
    def __init__(s,B):s.B=B;s.p=[];s.ref=None
    def add(s,name,v,f,W,mat,solid=0,off=0,sub=0,r=.5):
        if isinstance(W,dict):
            q=np.zeros((len(v),len(BN)))
            for k,w in W.items():q[:,BN.index(k)]=w
            W=q
        s.p.append([name,np.asarray(v,float),np.asarray(f),W/np.maximum(W.sum(1,keepdims=True),1e-9),mat,solid,off,sub,r])
    def shell(s,pred,off,sm=0,sub=1,group='body'):
        v,f,W=s.B.region(pred,group);v=v+nrm(v,f)*off
        if sm:v=smooth(v,f,sm,.5)
        if sm>6:v=v+nrm(v,f)*.003
        return subdiv(v,f,W,sub)
def push(v,ref,d,it=2):
    rv,rn=ref;t=cKDTree(rv)
    for _ in range(it):
        q,i=t.query(v,k=4);h=((v[:,None]-rv[i])*rn[i]).sum(2).mean(1);near=q[:,0]<.12;v=v+rn[i[:,0]]*np.where(near,np.clip(d-h,0,.06),0)[:,None]
    return v
def ring(pts,c,n,wid,thk,lift=.004,seg=72,th=.03,ax=None):
    """a strap pulled tight round whatever is at that height"""
    c=np.array(c,float);n=np.array(n,float);n/=np.linalg.norm(n);a=np.cross(n,ax or(0,1,.01));a/=np.linalg.norm(a);b=np.cross(n,a);d=pts-c;q=d[np.abs(d@n)<th];x,y=q@a,q@b;A=np.linspace(0,2*np.pi,seg,endpoint=False);h=np.array([(x*math.cos(t)+y*math.sin(t)).max() for t in A]) # support
    # convex outline from the support function
    dh=(np.roll(h,-1)-np.roll(h,1))/(2*A[1]);px=h*np.cos(A)-dh*np.sin(A);py=h*np.sin(A)+dh*np.cos(A)
    for _ in range(3):px=(np.roll(px,1)+2*px+np.roll(px,-1))/4;py=(np.roll(py,1)+2*py+np.roll(py,-1))/4
    C=np.stack([px,py],1);T=np.roll(C,-1,0)-np.roll(C,1,0);N=np.stack([T[:,1],-T[:,0]],1);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    pr=[(0,-1),(1,-.92),(1.15,-.6),(1.0,0),(1.15,.6),(1,.92),(0,1)];V=[]
    for r,z in pr:o=C+N*(lift+thk*r);V.append(c+o[:,:1]*a+o[:,1:]*b+n*z*wid/2)
    m=len(pr);V=np.stack(V,1).reshape(-1,3);i=np.arange(seg);F=[]
    for k in range(m-1):j=(i+1)%seg;F.append(np.stack([i*m+k,j*m+k,j*m+k+1,i*m+k+1],1))
    return V,np.concatenate(F),lambda t:(c+(C[int(t/2/np.pi*seg)%seg]+N[int(t/2/np.pi*seg)%seg]*(lift+thk*1.2))@np.stack([a,b]),(N[int(t/2/np.pi*seg)%seg])@np.stack([a,b]),n)
def near_w(v,ref_v,ref_W,k=8):
    d,i=cKDTree(ref_v).query(v,k=k);w=1/(d+.005)**2;w/=w.sum(1,keepdims=True);return (ref_W[i]*w[...,None]).sum(1)
def grid(nu,nv,wrap=False):
    i=np.arange((nv-1)*nu).reshape(nv-1,nu);i=(i if wrap else i[:,:-1]).ravel();j=(i//nu)*nu+(i+1)%nu if wrap else i+1;return np.stack([i,j,j+nu,i+nu],1)
def plate(c,ax,out,rad,a0,a1,l,flare,n=(26,9),rim=.006,ridge=.0,ecc=1.):
    """curved armour lame wrapped round axis `ax` with its middle facing `out`; scalloped, rolled lower edge"""
    ax=np.array(ax,float);ax/=np.linalg.norm(ax);out=np.array(out,float);out-=ax*(out@ax);out/=np.linalg.norm(out);sd=np.cross(ax,out);A,t=np.meshgrid(np.linspace(a0,a1,n[0]),np.linspace(0,1,n[1]))
    e=np.abs((A-(a0+a1)/2)/((a1-a0)/2));L=l*(1-.22*e**3);r=rad+flare*t**1.6-.010*np.sin(t*np.pi)*0+rim*np.maximum(0,t-.86)/.14+ridge*np.exp(-((A-(a0+a1)/2)/.13)**2)*(.4+.6*t)
    v=np.array(c)+(np.cos(A)*r)[...,None]*out+(np.sin(A)*r*ecc)[...,None]*sd+(t*L)[...,None]*ax;return v.reshape(-1,3),grid(*n)
def rivet(P_,p,n,s,W,mat):
    n=np.array(n)/np.linalg.norm(n);q=Vector(n).to_track_quat('Z','Y').to_matrix();v,f=lathe([(1,0),(.92,.4),(.6,.72),(0,.85)],10);v=v*s@np.array(q).T+p;P_.add('rivet',v,f,W,mat)
def strands(P_,name,pts,nor,dirs,L,w,W,mat,r,curl=.3,n=5):
    m=len(pts);t=np.linspace(0,1,n);D=dirs+r.normal(size=(m,3))*curl;D/=np.linalg.norm(D,axis=1,keepdims=True);L=L*r.uniform(.6,1.25,m);S=np.cross(D,nor);S/=np.linalg.norm(S,axis=1,keepdims=True)+1e-9
    c=pts[:,None]+(D[:,None]*t[None,:,None]+nor[:,None]*(.25*t*(1-t)+.10*t)[None,:,None])*L[:,None,None];ww=w*(1-t**2*.95);v=np.concatenate([c-S[:,None]*ww[None,:,None],c+S[:,None]*ww[None,:,None]],1).reshape(-1,3);b=np.arange(m)[:,None]*2*n+np.arange(n-1)[None];b=b.ravel();P_.add(name,v,np.stack([b,b+1,b+n+1,b+n],1),np.repeat(W,2*n,0),mat,r=np.repeat(r.random(m),2*n))
def mats():
    k=dict(fine=150,bdist=.003)
    M=dict(coat=mat('p_coat',(.020,.018,.018),(.052,.044,.040),.78,9,.6,.35,edge=.5,**k),leather=mat('p_lea',(.030,.018,.012),(.090,.052,.031),.52,11,.55,.35,edge=.9,**k),dark=mat('p_dark',(.016,.014,.013),(.045,.036,.030),.5,12,.5,.35,edge=.8,**k),steel=mat('p_steel',(.055,.056,.060),(.17,.165,.16),.40,13,.4,.3,metal=.95,edge=1.,wetr=.18,**k),blade=mat('p_blade',(.22,.23,.25),(.42,.43,.45),.28,20,.15,.2,metal=1,edge=.5,**k),red=mat('p_red',(.040,.005,.005),(.095,.011,.009),.88,10,.5,.3,edge=.35,**k),brass=mat('p_brass',(.10,.062,.022),(.28,.18,.070),.42,18,.3,.2,metal=.9,edge=.8,**k),cloth=mat('p_cloth',(.040,.034,.028),(.090,.074,.058),.92,8,.6,.3,edge=.4,**k),
      hair=mat('p_hair',(.014,.010,.008),(.050,.035,.026),.5,20,.1,.25,edge=0),eye=mat('p_eye',(.5,.47,.42),(.62,.58,.52),.12,10,.02,0,edge=0),iris=mat('p_iris',(.05,.075,.085),(.12,.16,.17),.08,300,.0,0,edge=0),pupil=mat('p_pup',(.003,.003,.003),(.004,.004,.004),.05,3,0,0,edge=0))
    M['grey']=mat('p_grey',(.10,.095,.09),(.24,.225,.21),.5,20,.1,.2,edge=0);M['ochre']=mat('p_ochre',(.075,.047,.020),(.15,.10,.045),.9,8,.5,.3,edge=.35,**k);s=mat('p_skin',(.27,.150,.105),(.40,.245,.175),.50,16,.35,.22,edge=.12,fine=520,bdist=.0022);p=s.node_tree.nodes['Principled BSDF'];p.inputs['Subsurface Weight'].default_value=.16;p.inputs['Subsurface Radius'].default_value=(.012,.004,.002);p.inputs['Subsurface Scale'].default_value=.6;M['skin']=s;return M
def face(P_,B,M,beard=1.,brow=1.,seed=0,hair=0,hairm='hair',bald=False):
    r=np.random.default_rng(seed);h=BN.index('head');W1={'head':1.}
    v,f,W=B.region(lambda v,w:(w[:,h]+w[:,BN.index('neck01')]>.02));v,f,W=subdiv(v,f,W,1,1);d=v-smooth(v,f,14);v=v+d*.85+nrm(v,f)*(fbm(v*210,2,3)*.00035+fbm(v*70,2,4)*.0004)[:,None];P_.add('head',v,f,W,M['skin'],sub=1);N=nrm(v,f)
    E=[]
    for g in('helper-l-eye','helper-r-eye'):
        q=np.unique(B.F[B.G==g]);e=B.V[q];c=(e.min(0)+e.max(0))/2;R0=(e[:,0].max()-e[:,0].min())/2;c=c.copy();E.append((c,R0));front=np.array([0,-1.,-.04]);front/=np.linalg.norm(front);Q=np.array(Vector(front).to_track_quat('Z','Y').to_matrix())
        a=np.linspace(0,np.pi,24)
        def cap(a0,a1,k,m):
            a=np.linspace(a0,a1,14);vv,ff=lathe([(math.sin(t)*R0*k,math.cos(t)*R0*k) for t in a],28);P_.add('eye',vv@Q.T+c,ff,W1,m)
        cap(.44,3.1,1.,M['eye']);cap(.17,.45,1.004,M['iris']);cap(0,.18,1.006,M['pupil'])
        lid=v[(np.abs(v-c).max(1)<R0*1.9)]
    (c1,R0),(c2,_)=E;ez=c1[2];ex=abs(c1[0]);ey=c1[1]-R0;FC=.5*(c1+c2)
    fr=(N[:,1]<-.15)&(W[:,h]>.5);u=np.abs(v[:,0])/ex;z=(v[:,2]-ez)/ex;pick=lambda p,n:r.choice(np.where(p)[0],n)
    if brow:
        i=pick(fr&(u>.35)&(u<1.75)&(np.abs(z-(.36+.27*np.clip(u-.35,0,.85)-.25*np.clip(u-1.25,0,1)))<.13),int(900*brow));dr=np.stack([np.sign(v[i,0]),np.zeros(len(i)),.25-.35*(u[i]-.8)],1);strands(P_,'brow',v[i]+r.normal(size=(len(i),3))*.0012,N[i],dr,.0085,.00032,W[i],M[hairm],r,.16)
    # lashes line
    if beard:
        ch=fr|((W[:,h]>.4)&(N[:,2]<.2)&(v[:,1]<FC[1]+.075));low=ch&(z<-1.35)&(z>-4.3)&(v[:,1]<FC[1]+.078)&~((z>-2.75)&(z<-1.95)&(u<.80))&~((u<.9)&(z>-1.55))&~((u>1.0)&(z>-1.7-.4*0)&(v[:,1]<FC[1]+.03));i=pick(low,int(17000*beard));dr=np.stack([v[i,0]*2,-.15+0*u[i],-1+0*u[i]],1);strands(P_,'beard',v[i]+r.normal(size=(len(i),3))*.0022,N[i],dr,.009+.007*beard,.00036,W[i],M[hairm],r,.24)
    if hair:
        sc=(W[:,h]>.6)&(((z>2.9)|((z>2.4)&(v[:,1]>FC[1]+.05)))|((v[:,1]>FC[1]+.095)&(z>-1.9))|((v[:,1]>FC[1]+.070)&(z>.3)))&~((v[:,1]<FC[1]+.10)&(np.abs(v[:,0])>.074)&(z<.6));i=pick(sc,9000);top_=np.clip((z[i]-1)/2.5,0,1);dr=np.stack([v[i,0]*3.5,.55+.9*top_,-1.05+.7*top_],1);strands(P_,'hair',v[i]+r.normal(size=(len(i),3))*.0035,N[i],dr,hair,.0014,W[i],M[hairm],r,.20,7)
    return E
def ell(vs,z,n=72,dz=.03):
    q=vs[np.abs(vs[:,2]-z)<dz];A=np.linspace(0,2*np.pi,n,endpoint=False);c=np.array([0,(q[:,1].min()+q[:,1].max())/2]);h=np.array([((q[:,0]-c[0])*math.cos(t)+(q[:,1]-c[1])*math.sin(t)).max() for t in A]);return A,h,c
def skirt(P_,ref,z0,z1,mat,panels,flare=(.10,.08),lift=.012,seed=0,tat=.10,fold=.018,solid=.006,name='skirt',nv=44):
    """cloth hung from the waist in overlapping tails"""
    r=np.random.default_rng(seed);A,h,c=ell(ref,z0);zs=np.linspace(0,1,nv);iL,iR,ro=BN.index('upperleg01.L'),BN.index('upperleg01.R'),BN.index('root');kL,kR=BN.index('lowerleg01.L'),BN.index('lowerleg01.R')
    # hull radius at each height, never narrowing on the way down
    H=[];hp=None
    for t in zs:
        z=z0-(z0-z1)*t;_,q,_c=ell(ref,max(z,.12),dz=.03);q=q+(_c[1]-c[1])*np.sin(A);hp=q if hp is None else np.maximum(hp*.995,q);H.append(hp.copy())
    H=np.array(H);H=(np.roll(H,2,1)+np.roll(H,-2,1)+2*H+np.roll(H,1,1)+np.roll(H,-1,1))/6
    for k in range(2):H[1:-1]=(H[:-2]+2*H[1:-1]+H[2:])/4
    for k,(a0,a1,ln) in enumerate(panels):
        nu=int(np.degrees(a1-a0)/2.2)+4;a=np.linspace(a0,a1,nu);U,T=np.meshgrid(a,zs);hem=1-tat*(.5+.5*fbm(np.stack([a*9+seed,a*0+k*3.3,a*0],1),4,seed));T2=T*ln*hem[None];zz=z0-(z0-z1)*T2
        ia=(U%(2*np.pi))/(2*np.pi)*72;i0=np.floor(ia).astype(int)%72;fa=ia-np.floor(ia);tz=np.clip(T2*(nv-1),0,nv-1.001);j0=tz.astype(int);ft=tz-j0
        g=lambda j:H[j,i0]*(1-fa)+H[j,(i0+1)%72]*fa
        R_=g(j0)*(1-ft)+g(np.minimum(j0+1,nv-1))*ft;ph=r.uniform(0,6);fo=(np.sin(U*11+ph+1.5*np.sin(T2*3+ph))+.5*np.sin(U*23+ph*2+T2*2))*fold*T2**.7
        R_=R_+lift+.007*(k%2)+T2**1.25*(flare[0]*np.abs(np.cos(U))+flare[1]*np.abs(np.sin(U)))+fo+.020*np.exp(-((U-a0)/.09)**2)*T2+.020*np.exp(-((U-a1)/.09)**2)*T2
        x,y=R_*np.cos(U),c[1]+R_*np.sin(U);v=np.stack([x.ravel(),y.ravel(),zz.ravel()],1);v+=fbm(v*28,3,seed)[:,None]*.0022
        W=np.zeros((len(v),len(BN)));t=T2.ravel();l=sst(-.13,.13,v[:,0]);b=np.clip(t*1.25,0,.72);W[:,ro]=1-b;W[:,iL]=b*l;W[:,iR]=b*(1-l);P_.add(name,v,grid(nu,nv),W,mat,solid=solid,sub=1,r=.35+.3*r.random())
def hood(P_,ref,refW,B,M,mat,up=True,seed=1,mantle=True):
    hd=B.j('head');nu,rows=60,[];h=.0
    pr=[(1.0,.004,.010,.020),(.985,.050,.055,.020),(.955,.088,.096,.012),(.90,.113,.126,.004),(.82,.124,.140,.0),(.72,.127,.143,.0),(.60,.126,.138,.002),(.48,.122,.128,.004),(.36,.120,.118,.006),(.26,.128,.115,.010),(.16,.158,.130,.012),(.06,.205,.150,.014),(-.05,.245,.170,.016),(-.17,.268,.182,.016)]
    if not up:pr=pr[8:]
    KS=B.V[B.body][:,:,2].max()/1.86;zt,zb=1.905*KS,1.50*KS;S_=np.linspace(0,len(pr)-1,46);pr=np.array([[np.interp(s,range(len(pr)),[p[k] for p in pr]) for k in range(4)] for s in S_])
    V=[];cy=hd[1]+.028
    for s,(z,a,b,y0) in enumerate(pr):
        op=(.92*sst(.27,.42,z)*(1-sst(.70,.86,z))) if up else 0. # face opening half-angle
        A=np.linspace(-np.pi/2+op,1.5*np.pi-op,nu);x=a*np.cos(A);y=cy+y0+b*np.sin(A);e=np.exp(-((np.arange(nu)/(nu-1)*2-1)**2-1)**2/.05) if op>.05 else np.zeros(nu);ee=np.exp(-np.minimum(np.arange(nu),nu-1-np.arange(nu))/3.2)*min(op,1)
        fd=(np.sin(A*7+z*9)*.005+np.sin(A*13-z*5)*.004)*(1.3-z*.6)+.006*np.sin(z*30+np.sin(A)*5)*np.clip(np.sin(A),0,1)*(z<.8)+ .010*np.sin(z*26+np.abs(np.cos(A))*2.2)*(z<.42)*(z>.0)
        rr=np.stack([np.cos(A),np.sin(A)],1);x=x+rr[:,0]*fd+rr[:,0]*ee*.010;y=y+rr[:,1]*fd-ee*.030-.034*sst(.45,.80,z)*np.clip(-np.sin(A),0,1)**1.5;zz=np.full(nu,zb+(zt-zb)*z)
        zz=zz-(.055*np.abs(np.cos(A))**2 if z<.12 else 0)*np.clip((.12-z)/.2,0,1)+.03*np.clip(-(z)/.17,0,1)*fbm(np.stack([A*3,A*0+seed,A*0],1),3)
        V.append(np.stack([x,y,zz],1))
    V=np.concatenate(V);nv=len(V)//nu;lo=V[:,2]<1.62*KS;V2=push(V,ref,.016,3);V=np.where(lo[:,None],V2,V);f=grid(nu,nv);V=smooth(V,f,2,.5);V+=fbm(V*30,3,seed)[:,None]*.002
    cl=[k for k,(z,*_) in enumerate(pr) if (z>.845 or .06<z<.28) and up]
    for k in cl:
        m=(V[k*nu]+V[k*nu+nu-1])/2;V[k*nu]=m;f=np.where(f==k*nu+nu-1,k*nu,f)
    V[:nu]=V[:nu].mean(0);V[nu:2*nu]=V[nu:2*nu]*.7+V[0]*.3
    W=near_w(V,ref[0],refW);t=sst(1.55*KS,1.66*KS,V[:,2])[:,None];H=np.zeros_like(W);H[:,BN.index('head')]=1;W=W*(1-t)+H*t;P_.add('hood',V,f,W,mat,solid=.007,off=1,sub=1)
def sword(P_,M,p0,p1,W,sheath=False,L=.86,face_=(0,1,0)):
    """hilt at p0, tip towards p1"""
    p0=np.array(p0,float);d=np.array(p1)-p0;d/=np.linalg.norm(d);n=np.array(face_,float);n-=d*(n@d);n/=np.linalg.norm(n);s=np.cross(n,d);Q=np.stack([s,n,d],1);T=lambda v:v@Q.T+p0
    z=np.linspace(0,1,24);w=.027*(1-.25*z)*np.where(z>.9,np.sqrt(np.clip((1-z)/.1,0,1)),1)+.0004;o=[(-1,0),(-.35,.55),(-.12,.38),(.12,.38),(.35,.55),(1,0),(.35,-.55),(.12,-.38),(-.12,-.38),(-.35,-.55)];k=1.35 if sheath else 1
    v=np.array([[a*w[i]*k,b*.0085*(1-.4*z[i])*k*(1.4 if sheath else 1),z[i]*L] for i in range(24) for a,b in o]);P_.add('blade',T(v),grid(10,24,True),W,M['dark'] if sheath else M['blade'])
    if sheath:
        for zz in(.03,.36,.68):
            i=int(zz*23);v=np.array([[a*(w[i]*k+.004),b*.02+0*.0,zz*L+q] for q in(-.02,.02) for a,b in o]);P_.add('sfit',T(v),grid(10,2,True),W,M['steel'],solid=.004)
    t=np.linspace(-1,1,17);v,f=tube(np.stack([t*.115,t*0,-.012+.020*t**2*np.abs(t)],1),.0095+.004*np.abs(t)**4,10);P_.add('guard',T(v),f,W,M['steel']);zz=np.linspace(-.018,-.205,40);v,f=tube(np.stack([zz*0,zz*0,zz],1),.0145+.0018*np.sin(zz*320)+.002*np.sin((zz+.018)*17),12);P_.add('grip',T(v),f,W,M['leather']);v,f=lathe([(0,.0),(.013,.001),(.024,.012),(.026,.022),(.020,.034),(.009,.041),(0,.043)],18);v[:,2]=-.203-v[:,2];P_.add('pommel',T(v),f[:,::-1],W,M['steel'])
def buckle(P_,at,s,W,m):
    p,n,ax=at;n=n/np.linalg.norm(n);t=np.cross(ax,n);t/=np.linalg.norm(t);Q=lambda a,b:p+t*a*s+ax*b*s+n*.004
    c=[Q(x,y) for x,y in((-1,-.8),(-1,.8),(-.8,1),(.8,1),(1,.8),(1,-.8),(.8,-1),(-.8,-1),(-1,-.8),(-1,0))];v,f=tube(c,.0042*s/.022,8);P_.add('buckle',v,f,W,m);v,f=tube([Q(-1.05,0),Q(0,.05)+n*.004,Q(1.1,0)],.003*s/.022,6);P_.add('tongue',v,f,W,m)
def base_clothes(P_,B,M,coat='coat',legs='cloth',sleeve='wrist',boots='dark',loose=0):
    ix=lambda *n:[i for i,b in enumerate(BN) if any(b.startswith(q) for q in n)];leg=ix('upperleg','lowerleg','foot','toe');hand=ix('wrist','finger');fore=ix('lowerarm');upa=ix('upperarm');hd=ix('head');ne=ix('neck');nk=1.565*B.V[B.body][:,:,2].max()/1.85
    def ct(v,w):
        a=(w[:,leg].sum(1)<.62)&(w[:,hd].sum(1)<.12)&(v[:,2]<nk)&(w[:,hand].sum(1)<.35)
        return a&(w[:,fore].sum(1)<.02)&(w[:,upa].sum(1)<.55) if sleeve=='none' else a
    v,f,W=P_.shell(ct,.014+loose,4+int(loose*2200),2);fo=fbm(v*np.array([15,15,7]),3,5)*.0045+(1-np.abs(fbm(v*np.array([9,9,16.]),2,9)))*.005*np.clip(W[:,fore].sum(1)+W[:,upa].sum(1),0,1);v=v+nrm(v,f)*fo[:,None];P_.add('coat',v,f,W,M[coat],solid=.004,off=1);C=(v,nrm(v,f),W)
    v,f,W=P_.shell(lambda v,w:(w[:,leg].sum(1)>.35)&(w[:,ix('foot','toe')].sum(1)<.5),.012,3,2);v=v+nrm(v,f)*(fbm(v*np.array([13,13,8]),3,7)*.004+(1-np.abs(fbm(v*np.array([8,8,18.]),2,3)))*.005*np.exp(-((v[:,2]-.55)/.12)**2))[:,None];P_.add('legs',v,f,W,M[legs]);Lg=(v,nrm(v,f),W)
    # boots: toes merged, then a sole and cuffs
    v,f,W=B.region(lambda v,w:(v[:,2]<.44)&(v[:,2]>.075)&(w[:,leg].sum(1)>.5));k=v[:,2]<.13;v0=v+nrm(v,f)*.012;v1=smooth(v0,f,40,.5);v1=v1+nrm(v1,f)*.013;t=sst(.10,.17,v0[:,2])[:,None];v=v1*(1-t)+(smooth(v0,f,3)+nrm(v0,f)*.009)*t;v[:,2]=np.maximum(v[:,2],-.004);v,f,W=subdiv(v,f,W,2);v=v+nrm(v,f)*((1-np.abs(fbm(v*np.array([10,10,22.]),2,11)))*.005*np.exp(-((v[:,2]-.14)/.07)**2)+.004*fbm(v*24,3,2))[:,None];v[:,2]=np.maximum(v[:,2],.004);P_.add('boots',v,f,W,M[boots],solid=.005,off=1);Bt=(v,nrm(v,f),W)
    for s in(-1,1):
        q=v[v[:,0]*s>0];ank=B.j('foot.L' if s>0 else 'foot.R');kn=B.j('lowerleg01.L' if s>0 else 'lowerleg01.R');b='lowerleg01.L' if s>0 else 'lowerleg01.R'
        for zz,wd in((.425,.045),(.30,.022),(.17,.022)):
            t=(zz-ank[2])/(kn[2]-ank[2]);a,g,at=ring(q,ank+(kn-ank)*t,(kn-ank),wd,.005,.001,48);P_.add('strap',a,g,{b:1.},M['leather'])
            if zz<.4:buckle(P_,at(2.6 if s>0 else .5),.014,{b:1.},M['steel'])
        S_='L' if s>0 else 'R';fv,_f,_w=B.region(lambda v,w:(v[:,2]<.13)&(v[:,0]*s>0)&(w[:,leg].sum(1)>.5));tp=B.j('toe1-1.'+S_);dr=tp-ank;dr[2]=0;dr/=np.linalg.norm(dr);sd=np.array([-dr[1],dr[0],0]);o=np.array([ank[0],ank[1],0]);l=(fv-o)@dr;wv=(fv-o)@sd;l0,l1=l.min()-.012,l.max()+.020;ns,na=34,40;SS=np.linspace(0,1,ns);Wd=[];Hh=[];Md=[]
        for t in SS:
            c=l0+(l1-l0)*t;k=np.abs(l-np.clip(c,l.min()+.025,l.max()-.045))<.022;Wd.append((wv[k].max()-wv[k].min())/2);Md.append((wv[k].max()+wv[k].min())/2);Hh.append(min(fv[k,2].max(),.125))
        G=lambda a,n=4:np.convolve(np.pad(a,(n,n),'edge'),np.ones(2*n+1)/(2*n+1),'valid');Wd=G(np.array(Wd))+.011;Md=G(np.array(Md));Hh=G(np.array(Hh))+.012;rd=np.sqrt(np.clip(1-((SS-.78)/.22).clip(0,1)**2.6,0,1));hr=np.sqrt(np.clip(1-((.13-SS)/.13).clip(0,1)**2.4,0,1));Wd=Wd*np.maximum(rd*hr,.02);Hh=.022+(Hh-.022)*np.maximum(rd**.7*(.55+.45*hr),.05)
        A=np.linspace(0,2*np.pi,na,endpoint=False);ca,sa=np.cos(A),np.sin(A);px=np.sign(ca)*np.abs(ca)**.72;pz=np.where(sa>0,np.abs(sa)**.85,0)
        V=np.stack([o+dr*(l0+(l1-l0)*t)+sd*(Md[i]+Wd[i]*px[:,None]) for i,t in enumerate(SS)]);V[...,2]=.020+(Hh[:,None]-.020)*pz[None]+.004*np.sin(SS*42)[:,None]*np.exp(-((SS-.58)/.10)**2)[:,None]*pz
        wt=np.zeros((ns*na,len(BN)));q_=np.repeat(sst(.62,.80,SS),na);wt[:,BN.index('toe1-1.'+S_)]=q_;wt[:,BN.index('foot.'+S_)]=1-q_;P_.add('foot',V.reshape(-1,3)+0*fbm(V.reshape(-1,3)*30,3,3)[:,None],grid(na,ns,True),wt,M[boots],sub=1)
        pr=[(1.02,.022),(1.10,.020),(1.10,.003),(.9,0.),(.0,0.)];T=np.concatenate([o+dr*(l0+(l1-l0)*(.5+(SS-.5)*1.02))[:,None]*1.+sd*(Md+Wd*1.07)[:,None],(o+dr*(l0+(l1-l0)*(.5+(SS-.5)*1.02))[:,None]+sd*(Md-Wd*1.07)[:,None])[::-1]]);ce=T.mean(0);V=np.concatenate([ce+(T-ce)*(1+(k-1)*.35 if k>.5 else 0)+np.array([0,0,z]) for k,z in pr]);wt2=np.zeros((len(T),len(BN)));q_=np.r_[sst(.62,.80,SS),sst(.62,.80,SS)[::-1]];wt2[:,BN.index('toe1-1.'+S_)]=q_;wt2[:,BN.index('foot.'+S_)]=1-q_;P_.add('sole',V,grid(len(T),5,True),np.tile(wt2,(5,1)),M['dark'])
        v2,f2,at=ring(np.concatenate([q[np.abs(q[:,2]-.10)<.05]]),ank+np.array([0,0,.035]),(0,-.25,1),.018,.005,.006,40);P_.add('strap',v2,f2,{'foot.'+S_:.5,b:.5},M['leather'])
    return C,Lg,Bt
def hero(M):
    B=Body(MUSC,1.86,HFACE);Q=P(B);ix=lambda *n:[i for i,b in enumerate(BN) if any(b.startswith(q) for q in n)]
    face(Q,B,M,beard=.75,seed=4,hair=.035)
    C,Lg,Bt=base_clothes(Q,B,M,sleeve='none')
    # bare, defined upper arms
    v,f,W=B.region(lambda v,w:(w[:,ix('upperarm','lowerarm','wrist')].sum(1)>.22)&(w[:,ix('finger')].sum(1)<.3)&(w[:,ix('spine','root')].sum(1)<.6));v,f,W=subdiv(v,f,W,2);d=v-smooth(v,f,60);v=v+d*.9;Q.add('arms',v,f,W,M['skin'])
    arms=(v,nrm(v,f),W)
    # gloves
    v,f,W=Q.shell(lambda v,w:w[:,ix('wrist','finger')].sum(1)>.08,.0045,1,2);Q.add('gloves',v,f,W,M['dark'])
    # cuirass, with overlapping bands down the back and belly
    v,f,W=Q.shell(lambda v,w:(w[:,ix('upperarm','lowerarm','wrist','finger')].sum(1)<.16)&(np.abs(v[:,0])<.34)&(v[:,2]>1.02)&(v[:,2]<1.55)&(w[:,ix('neck','head')].sum(1)<.4)&(w[:,ix('clavicle')].sum(1)<.8),.030,9,3)
    dd=smooth(v,f,40);v=v+(v-dd)*.5;zz=v[:,2];N=nrm(v,f);bh=.062;q=((zz-1.02)-.05*(v[:,0]/.18)**2*np.sign(N[:,1])*-0)/bh;fr=q-np.floor(q);low=1-sst(1.31,1.33,zz);off=low*(.010*(1-fr)*np.minimum(1,fr/.10)-.002)+(1-low)*.006+.006*np.exp(-(v[:,0]/.012)**2)*(1-low);v=v+N*off[:,None]+fbm(v*26,3,2)[:,None]*.0015;Q.add('cuirass',v,f,W,M['leather'],solid=.006,off=1);Cu=(v,nrm(v,f),W);t=cKDTree(v)
    for k in range(5):
        for a in np.linspace(0,2*np.pi,20,endpoint=False):
            z=1.02+bh*(k+.30)+0;A,h,c=ell(v,z,72,.012);i=int(a/(2*np.pi)*72);p=np.array([h[i]*math.cos(a),c[1]+h[i]*math.sin(a),z]);_,j=t.query(p);rivet(Q,v[j]+Cu[1][j]*.004,Cu[1][j],.0052,W[j][None].repeat(40,0),M['steel'])
    allv=np.concatenate([C[0],Cu[0]]);allW=np.concatenate([C[2],Cu[2]]);ref=(np.concatenate([Cu[0]]),Cu[1])
    low=np.concatenate([Cu[0],C[0],Lg[0],Bt[0]])
    d=np.radians;skirt(Q,low,1.045,.47,M['coat'],[(d(-62),d(20),.86),(d(8),d(86),1.),(d(94),d(172),1.),(d(160),d(242),.86)],seed=3,flare=(.055,.075),tat=.22)
    skirt(Q,low,1.05,.74,M['leather'],[(d(-40),d(-6),.9),(d(-10),d(26),1.),(d(154),d(190),1.),(d(186),d(220),.9)],seed=8,lift=.030,flare=(.045,.05),tat=.04,fold=.003,solid=.009,name='tasset',nv=20)
    skirt(Q,low,1.05,.50,M['red'],[(d(-106),d(-74),.95),(d(76),d(104),.86)],seed=5,lift=.036,flare=(.03,.05),tat=.30,fold=.008,name='tabard')
    tor=np.concatenate([Cu[0],C[0][C[0][:,2]<1.05]]);tw=np.concatenate([Cu[2],C[2][C[0][:,2]<1.05]])
    for z,w_,tl,m in((1.065,.060,0,'dark'),(1.015,.034,.17,'leather')):
        v,f,at=ring(np.concatenate([tor,Q.p[-1][1][:80]]),(0,.01,z),(tl,.05,1),w_,.008,.024 if z<1.05 else .012);Q.add('belt',v,f,{'root':1.} if z<1.05 else {'root':.5,'spine04':.5},M[m]);
        A=[at(t) for t in np.linspace(0,2*np.pi,73)];i=min(range(73),key=lambda k:A[k][0][1]+abs(A[k][0][0])*3);buckle(Q,A[i],.034 if z>1.05 else .022,{'root':1.},M['brass'])
        if z<1.05:
            for a in(.10,.17,.33,.40):
                p,n,ax=A[int(a*72)];s=np.cross(ax,n);v0,f0=grid_cube(6);e=np.sign(v0)*np.abs(v0)**.7;vv=p+n*.022+s*(e[:,:1]*.036)+n*(e[:,1:2]*.022)-ax*.045+ax*(e[:,2:]*.045);Q.add('pouch',vv,f0,{'root':.8,('upperleg01.L' if p[0]>0 else 'upperleg01.R'):.2},M['leather'],sub=1);vv=p+n*.026+s*(e[:,:1]*.040)+n*(e[:,1:2]*.022)-ax*.020+ax*(e[:,2:]*.022);Q.add('flap',vv,f0,{'root':.8,('upperleg01.L' if p[0]>0 else 'upperleg01.R'):.2},M['dark'],sub=1);rivet(Q,p+n*.050-ax*.032,n,.006,{'root':1.},M['brass'])
    # crossed straps that carry the swords
    for s in(-1,1):
        v,f,at=ring(Cu[0],(0,.0,1.30),(s*.60,.0,.62),.040,.006,.004,90,.02);Q.add('baldric',v,f,near_w(v,Cu[0],Cu[2]),M['dark']);A=[at(t) for t in np.linspace(0,2*np.pi,73)];i=min(range(73),key=lambda k:A[k][0][1]);buckle(Q,A[i],.026,near_w(np.repeat(A[i][0][None],1,0),Cu[0],Cu[2]).repeat(1,0)*1. if 0 else {'spine01':.6,'spine02':.4},M['brass'])
    # hood and mantle
    cr=np.concatenate([Cu[0],arms[0]]);cn=np.concatenate([Cu[1],arms[1]]);cw=np.concatenate([Cu[2],arms[2]]);hood(Q,(cr,cn),cw,B,M,M['coat'])
    # shoulders
    for s,S_ in((1,'L'),(-1,'R')):
        sh=B.j('upperarm01.'+S_);el=B.j('lowerarm01.'+S_);wr=B.j('wrist.'+S_);ax=(el-sh)/np.linalg.norm(el-sh);out=np.array([s*1.,.0,.85]);ua,cl='upperarm01.'+S_,'clavicle.'+S_
        n=4
        for k in range(n):
            q=.045*k-.050;rad=.138-.0062*k;v,f=plate(sh+ax*q-np.array([0,-.004,0]),ax,out,rad,-1.62+.05*k,1.62-.05*k,.086-.004*k,.015,(40,12),.005,.010,1.02);v=v+fbm(v*22,3,k)[:,None]*.0015;t=min(.35+.16*k,1);w={ua:t,cl:1-t} if t<1 else {ua:1.};Q.add('pauldron',v,f,w,M['steel'],solid=.005,off=1,sub=1,r=.3+.1*k)
            for a in(-1.25,-.62,.62,1.25):
                o2=out-ax*(out@ax);o2/=np.linalg.norm(o2);sd=np.cross(ax,o2);dr=o2*math.cos(a)+sd*math.sin(a)*1.02;rivet(Q,sh+np.array([0,.004,0])+ax*(q+.058)+dr*(rad+.016),dr,.0055,w,M['brass'])
        # cap over the point of the shoulder
        v0,f0=lathe([(math.sin(t)*.128,math.cos(t)*.120) for t in np.linspace(.0,1.18,12)],36);o2=out/np.linalg.norm(out);U=np.array(Vector(o2).to_track_quat('Z','Y').to_matrix());v=v0@U.T+sh+o2*.018-ax*.045;Q.add('cap',v,f0[:,::-1],{cl:.65,ua:.35},M['steel'],solid=.005,off=0,sub=1,r=.62);v,f=tube(np.concatenate([v[-36:],v[-36:-35]]),.0055,8);Q.add('caprim',v,f,{cl:.65,ua:.35},M['brass'])
        # arm strap, elbow, bracer
        lo='lowerarm01.'+S_;am=arms[0][arms[0][:,0]*s>0];v,f,at=ring(am,sh+(el-sh)*.72,ax,.026,.004,.0005,40,.012);Q.add('astrap',v,f,{ua:1.},M['leather'])
        fa=(wr-el);fl=np.linalg.norm(fa);fx=fa/fl;reg=lambda v,w:(((v-el)@fx)>fl*.20)&(((v-el)@fx)<fl*.98)&(w[:,BN.index(lo)]+w[:,BN.index('wrist.'+S_)]>.5)&(v[:,0]*s>.1)
        v,f,W=Q.shell(reg,.013,6,2);t=((v-el)@fx)/fl;q=(t-.2)/.26;fr=q-np.floor(q);v=v+nrm(v,f)*(.006*(1-fr)*np.minimum(1,fr/.12))[:,None]+fbm(v*30,3,4)[:,None]*.001;Q.add('bracer',v,f,W,M['steel'],solid=.005,off=1);bv=v
        for t in(.30,.62,.92):v,f,at=ring(bv,el+fa*t,fx,.020,.004,.004,40,.014);Q.add('bstrap',v,f,{lo:1.},M['leather']);buckle(Q,at(1.4),.013,{lo:1.},M['brass'])
        # knee and shin plates
        kn=B.j('lowerleg01.'+S_);an=B.j('foot.'+S_);dx=(an-kn)/np.linalg.norm(an-kn);kb='lowerleg01.'+S_
        q=Bt[0][Bt[0][:,0]*s>0];ql=np.concatenate([q,Lg[0][Lg[0][:,0]*s>0]])
        for k in range(4):
            c=kn+dx*(.10+.066*k);z=ql[np.abs((ql-c)@dx)<.02]-c;z=z-np.outer(z@dx,dx);fy=(z@np.array([0,-1.,0]));rad=(z[:,0].max()-z[:,0].min())/2*1.06;cc=c+np.array([(z[:,0].max()+z[:,0].min())/2,-(fy.max()-rad*1.0),0]);v,f=plate(cc,dx,(s*.10,-1,0),rad+.003,-1.2,1.2,.080,.003,(24,8),.003,.008);Q.add('greave',v,f,{kb:1.},M['steel'],solid=.004,off=1,sub=1,r=.4+.05*k)
        z=ql[np.abs(ql[:,2]-kn[2])<.025];cx=z[:,0].mean();yy=z[:,1].min();v0,f0=lathe([(math.sin(t)*.066,math.cos(t)*.052) for t in np.linspace(0,1.45,10)],26);U=np.array(Vector((s*.08,-1,0)).to_track_quat('Z','Y').to_matrix());v=v0*np.array([.95,1.15,1])@U.T+np.array([cx,yy+.030,kn[2]]);Q.add('knee',v,f0[:,::-1],{kb:.5,'upperleg01.'+S_:.5},M['steel'],solid=.004,sub=1,r=.7);v,f,at=ring(ql,(cx,z[:,1].mean(),kn[2]-.045),(0,0,1),.020,.004,.002,40);Q.add('kstrap',v,f,{kb:1.},M['leather'])
        # swords
        Q_=(-s*.23,.0,0);bk=Cu[0][:,1].max();sword(Q,M,(s*.205,bk+.045+.022*(s>0),1.66),(-s*.36,bk+.095+.022*(s>0),.70),{'spine01':.45,'spine02':.55},sheath=True,L=1.02)
    return B,Q
POSE={'hero':dict(y0=0,arm=26),}
def stand(arm=27,fore=6,lean=2,twist=0,head=(0,0),leg=(5,-7),curl=38,wide=-2.):
    p={'spine04':euler(x=lean*.4,z=twist*.4),'spine02':euler(x=lean*.3,z=twist*.4),'spine01':euler(x=lean*.3,z=twist*.4),'neck01':euler(x=head[0]*.4,z=head[1]*.4),'head':euler(x=head[0]*.6,z=head[1]*.6)}
    for s,S_ in((1,'L'),(-1,'R')):
        l=leg[0] if s>0 else leg[1];p['clavicle.'+S_]=euler(y=s*3);p['upperarm01.'+S_]=euler(x=6*(1 if s>0 else .4),y=s*arm);p['lowerarm01.'+S_]=euler(x=fore+16,z=-s*4);p['wrist.'+S_]=euler(y=s*4)
        p['upperleg01.'+S_]=euler(x=-l,y=s*wide*-1.6);p['lowerleg01.'+S_]=euler(x=max(l,0)*1.0+3);p['foot.'+S_]=euler(x=-(max(l,0)+3)+l,y=0)
        p['toe1-1.'+S_]=np.eye(3)
        for i in range(2,6):
            for j in(1,2,3):p[f'finger{i}-{j}.{S_}']=rot((s*.35,-.9*0+.0,1.) if 0 else np.array([0,-.35*0,0])+np.array([s*0.0+.0,1.,0])*s+np.array([.0,0,.25]),math.radians(curl*(.6 if j==1 else 1)))
    return p
def posed(Q,pose):
    RT=bones(Q.B,pose);vs=[skin(Q.B,p[1],p[3],RT) for p in Q.p];lo=min(v[:,2].min() for v,p in zip(vs,Q.p) if p[0]=='sole')
    for v in vs:v[:,2]-=lo
    return [(p[0],v,p[2],p[4],p[5],p[6],p[7],p[8]) for v,p in zip(vs,Q.p)]
def place(L,M4=None):
    M4=np.array(M4) if M4 is not None else np.eye(4);g={}
    for n,v,f,m,so,of,su,r in L:
        k=(m.name,so,of,su);g.setdefault(k,[[],[],[],0,m]);q=g[k];q[0].append(v@M4[:3,:3].T+M4[:3,3]);q[1].append(np.asarray(f)+q[3]);q[2].append(np.broadcast_to(np.asarray(r,float),(len(v),)));q[3]+=len(v)
    for (n,so,of,su),q in g.items():obj('ch_'+n,np.concatenate(q[0]),np.concatenate(q[1]),q[4],su,so,np.concatenate(q[2]),off=of)

def folk(M,kind,seed=0):
    r=np.random.default_rng(seed);Y='macrodetails/universal-male-young-';O='macrodetails/universal-male-old-'
    K_=dict(lord=dict(mix={'macrodetails/caucasian-male-old.target':.55,'macrodetails/caucasian-male-young.target':.45,O+'maxmuscle-averageweight.target':.6,Y+'averagemuscle-averageweight.target':.4},h=1.84,ex=expr(brow=.5,inner=.5,down=.4,press=.3),coat='red',legs='cloth',sk=(.42,'cloth'),hair=.05,beard=1.,hm='grey',mantle='dark',armor=1),
     widow=dict(mix={'macrodetails/caucasian-female-old.target':.5,'macrodetails/caucasian-female-young.target':.5,'macrodetails/universal-female-young-averagemuscle-averageweight.target':1.},h=1.66,ex=expr(inner=1.,down=.8,slit=.3),coat='coat',legs='cloth',sk=(.07,'coat'),hood='dark',beard=0,hm='grey'),
     merchant=dict(mix={'macrodetails/caucasian-male-old.target':.4,'macrodetails/caucasian-male-young.target':.6,Y+'averagemuscle-maxweight.target':1.},h=1.74,ex=expr(up=.6,smile=.5,jaw=.15),coat='ochre',legs='cloth',sk=(.55,'ochre'),hair=.04,beard=.8,hm='hair'),
     guard=dict(mix=MUSC,h=1.83,ex=expr(brow=.6,slit=.4,press=.3),coat='coat',legs='dark',sk=(.5,'coat'),hood='coat',beard=.35,hm='hair',armor=1),
     farmer=dict(mix={'macrodetails/african-male-young.target':.8,'macrodetails/african-male-old.target':.2,Y+'averagemuscle-minweight.target':1.},h=1.78,ex=expr(inner=.6,wide=.4,jaw=.2),coat='cloth',legs='leather',sk=(.62,'cloth'),hair=.012,beard=.3,hm='hair'),
     monk=dict(mix={'macrodetails/caucasian-male-old.target':.7,'macrodetails/caucasian-male-young.target':.3,O+'averagemuscle-averageweight.target':1.},h=1.72,ex=expr(slit=.4,down=.4),coat='cloth',legs='cloth',sk=(.08,'cloth'),hood='cloth',beard=.9,hm='grey'))[kind]
    B=Body(K_['mix'],K_['h'],K_['ex']);Q=P(B);sc=K_['h']/1.85;face(Q,B,M,beard=K_['beard'],brow=.7,seed=seed,hair=K_.get('hair',0),hairm=K_['hm']);C,Lg,Bt=base_clothes(Q,B,M,coat=K_['coat'],legs=K_['legs'],loose=.012);ix=lambda *n:[i for i,b in enumerate(BN) if any(b.startswith(q) for q in n)]
    v,f,W=B.region(lambda v,w:w[:,ix('wrist','finger')].sum(1)>.12);v,f,W=subdiv(v,f,W,1);Q.add('hands',v,f,W,M['dark'] if K_.get('armor') else M['skin'])
    t=C[2][:,ix('upperarm','lowerarm','wrist','finger')].sum(1)<.12;tor=C[0][t];TN=C[1][t];TW=C[2][t];low=np.concatenate([tor,Lg[0],Bt[0]]);d=np.radians;zl,m=K_['sk'];w0=1.06*sc;full=zl<.2
    pn=[(d(-88),d(40),1.),(d(30),d(150),1.),(d(140),d(268),1.)] if full else [(d(-84),d(60),.95),(d(50),d(130),1.),(d(120),d(264),.95)]
    skirt(Q,low,w0,zl,M[m],pn,seed=seed+20,flare=(.10,.12) if full else (.06,.07),tat=.05,fold=.022,nv=50)
    v,f,at=ring(np.concatenate([tor,Q.p[-1][1][:60]]),(0,.01,w0-.01),(0,.03,1),.05,.007,.010);Q.add('belt',v,f,{'root':.6,'spine04':.4},M['leather']);A=[at(q) for q in np.linspace(0,2*np.pi,73)];i=min(range(73),key=lambda k:A[k][0][1]);buckle(Q,A[i],.026,{'root':1.},M['brass'])
    for a in(.14,.36):p,n,ax=A[int(a*72)];s=np.cross(ax,n);v0,f0=grid_cube(6);e=np.sign(v0)*np.abs(v0)**.7;Q.add('pouch',p+n*.024+s*(e[:,:1]*.04)+n*(e[:,1:2]*.024)-ax*.06+ax*(e[:,2:]*.055),f0,{'root':1.},M['leather'],sub=1)
    if K_.get('hood'):hood(Q,(tor,TN),TW,B,M,M[K_['hood']],seed=seed+1)
    if K_.get('mantle'):hood(Q,(tor,TN),TW,B,M,M[K_['mantle']],up=False,seed=seed+1)
    if K_.get('armor'):
        for s,S_ in((1,'L'),(-1,'R')):
            sh=B.j('upperarm01.'+S_);el=B.j('lowerarm01.'+S_);ax=(el-sh)/np.linalg.norm(el-sh);out=np.array([s,0,.85])
            for k in range(3):v,f=plate(sh+ax*(.05*k-.06),ax,out,.128-.005*k,-1.5,1.5,.09,.014,(36,10),.005,.008);Q.add('pauldron',v,f,{'upperarm01.'+S_:.35+.2*k,'clavicle.'+S_:.65-.2*k},M['steel'],solid=.005,off=1,sub=1)
    return B,Q
