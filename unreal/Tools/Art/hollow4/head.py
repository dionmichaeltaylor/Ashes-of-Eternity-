"""Head, crown, shoulder bone and cowl, sculpted as solid forms after the sheet's own head studies (its left column and the holed plate at its upper right). Points of the sheet: x right, y away, z down."""
from build import *; from skimage.measure import marching_cubes; from scipy.ndimage import gaussian_filter; from scipy.interpolate import CubicSpline
RNG=np.random.default_rng(11)
class Clay:
    def __init__(s,lo,hi): s.lo=np.array(lo,'i4'); s.shape=tuple(np.array(hi)-lo); s.x,s.y,s.z=[a.astype('f4') for a in np.meshgrid(*[np.arange(a,b) for a,b in zip(lo,hi)],indexing='ij')]; s.d=np.full(s.shape,60.,'f4')
    def noise(s,size,squash=(1,1,1)): q=gaussian_filter(RNG.normal(size=s.shape).astype('f4'),[size*k for k in squash]); return q/q.std()
    def add(s,d,k=3.): x=np.clip(.5+.5*(s.d-d)/k,0,1); s.d=s.d*(1-x)+d*x-k*x*(1-x)
    def cut(s,d,k=2.): d=-d; x=np.clip(.5-.5*(s.d-d)/k,0,1); s.d=s.d*(1-x)+d*x+k*x*(1-x)
    def ball(s,c,r): r=np.broadcast_to(np.array(r,'f4'),3); q=np.sqrt(((s.x-c[0])/r[0])**2+((s.y-c[1])/r[1])**2+((s.z-c[2])/r[2])**2); return (q-1)*r.min()
    def horn(s,pts,k=4.,wander=1.2,flat=0.):
        "A horn along points (x,y,z,r). Its end stays blunt, as a broken bone is."
        p=np.array(pts,'f8'); t=np.linspace(0,len(p)-1,18*(len(p)-1)+1); c=CubicSpline(np.arange(len(p)),p[:,:3],bc_type='natural')(t); r=np.interp(t,np.arange(len(p)),p[:,3]); w=gaussian_filter(RNG.normal(size=(len(t),3)),(4,0)); c+=w/w.std()*wander*np.minimum(np.arange(len(t))/14,1)[:,None]; g=gaussian_filter(RNG.normal(size=len(t)),6); r=r*(1+.055*g/g.std()); D=np.full(s.shape,1e9,'f4')
        for i in range(len(c)-1):
            a,b=c[i],c[i+1]; R=max(r[i],r[i+1])+16; q=[slice(max(int(min(a[j],b[j])-R-s.lo[j]),0),max(int(max(a[j],b[j])+R-s.lo[j])+1,0)) for j in range(3)]; q=tuple(q); X,Y,Z=s.x[q],s.y[q],s.z[q]
            if X.size==0: continue
            d=b-a; h=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/(d@d+1e-9),0,1); m=np.sqrt((X-a[0]-h*d[0])**2+(Y-a[1]-h*d[1])**2+(Z-a[2]-h*d[2])**2)-(r[i]+(r[i+1]-r[i])*h); D[q]=np.minimum(D[q],m)
        s.add(D,k)
    def out(s,name,most=None):
        V,T,_,_=marching_cubes(np.pad(s.d,1,constant_values=9.),0.); V=V-1+s.lo; PARTS.append(dict(name=name,V=V.astype('f4'),Q=T.astype('i4'),src=np.full(len(V),2,'u1'),F=np.zeros((1,1),'f4'),B=np.zeros((1,1),'f4'),M=np.zeros((1,1),bool),own=1)); print(name,len(V))
CX,CY,CZ=541.,452.,126.
def helm():
    "Cracked bark over the skull, open before the face, with a long torn plate hanging down each cheek."
    c=Clay((440,382,58),(640,520,240)); dx,dy,dz=c.x-CX,c.y-CY,c.z-CZ; dn=np.maximum(dz,0); rx=np.where(dx<0,41+.34*dn,41-.05*dn); ry=48-.10*dn; e=np.sqrt((dx/rx)**2+(dy/ry)**2+(np.minimum(dz,0)/50)**2); d=np.abs(e-1)*40-2.7
    th=np.degrees(np.arctan2(dx,-dy)); A=[-180,-130,-105,-88,-72,-58,-47,-38,-28,-18,-8,0,8,18,28,38,47,56,68,85,105,130,180]; Zl=[128,136,150,172,196,207,178,146,135,122,107,100,106,113,122,146,186,222,226,196,158,136,128]
    a=np.arange(-180,181,.5); lim=np.interp(a,A,Zl); q=gaussian_filter(RNG.normal(size=len(a)),2.2); q2=gaussian_filter(RNG.normal(size=len(a)),7); lim=gaussian_filter(lim,2)+q/q.std()*4.2*np.clip((np.abs(a)-12)/25,.25,1)+q2/q2.std()*5*np.clip((np.abs(a)-40)/20,0,1); low=np.interp(th,a,lim)
    crack=np.abs(c.noise(3.2,(1,1,1.9))); d=d-.9*np.clip(crack,0,1.4)+1.2+c.noise(1.1,(1,1,2.2))*.35+c.noise(7)*1.6; c.add(d,.1); c.cut(-(c.z-low)*.8,1.5)
    c.out('helm')
EYES=((531.5,411.5,131.),(560.5,412.5,134.5))
def face():
    c=Clay((512,384,92),(584,462,208)); t=np.clip((c.z-126)/56,0,1); w=21*(1-t)+6.5*t; fib=np.sin(c.x*1.35+c.noise(6,(1,1,2.5))*1.1); front=409-3.5*np.exp(-((c.x-546)/5.)**2)*np.clip((c.z-112)/20,0,1)+t*3; q=np.sqrt(((c.x-546)/w)**2+((c.y-(front+24))/24)**2); d=(q-1)*np.minimum(w,20)-fib*.75-c.noise(1.4,(1,1,3))*.35; x=np.arange(512,584); n=gaussian_filter(RNG.normal(size=len(x)),1.0); n=n/n.std()*7+176-np.abs(x-547)*.75; low=n[(c.x-512).astype(int)]; c.add(d,.1); c.cut(-(c.z-low),1.); c.cut(c.z-98,2.)
    for e in EYES: c.cut(c.ball((e[0],e[1]-6,e[2]+.5),(8.5,9,5.5)),2.5)
    # a mouth that is only a darker slit among the fibres, and what is left of teeth
    c.cut(c.ball((547,404,163),(8,9,2.6)),2.)
    for e in EYES: c.add(c.ball((e[0],e[1]+1.4,e[2]),(3.6,3.2,2.3)),.6)
    c.out('face')
def bone(c,rough=1.): c.d+=c.noise(4.0)*.5*rough+np.abs(c.noise(1.5,(1,1,1)))*.38*rough
def crown():
    c=Clay((444,380,28),(618,548,176))
    for h in ([(532,442,102,6),(527,416,93,9.5),(522,431,76,8.8),(517,459,57,6.2),(514,484,42,2.6)],[(548,440,96,5),(546,412,87,7),(543,419,72,5.6),(542,436,55,2.)],[(562,442,104,6),(560,418,92,8),(558,431,77,6.4),(557,455,62,2.4)],[(530,452,122,7),(500,441,112,10.5),(484,464,95,9),(474,492,82,6),(465,516,73,2.8)],[(552,452,120,7),(572,445,111,9),(581,468,101,7.4),(587,492,93,4.8),(591,512,88,2.2)],
              [(541,440,98,8),(542,474,79,10),(546,506,76,8.6),(551,532,82,6),(556,552,94,2.6)],[(502,440,112,7),(495,436,130,6.5),(496,428,149,4.6),(499,424,160,2.)],[(572,446,112,6.5),(580,442,130,6),(579,432,150,4.4),(577,428,162,2.)]): c.horn(h,8.,.8)
    bone(c); c.out('crown')
def shoulder(name,s,f):
    c=Clay((334 if s<0 else 560,470,120),(454 if s<0 else 680,682,290)); X=lambda x: 1014-x if s<0 else x
    # A curved plate over the joint, with round holes in it, and what grows out of it.
    q=np.sqrt(((c.x-X(606))/41)**2+((c.y-534)/56)**2+((c.z-240)/50)**2); d=np.abs(q-1)*43-3.6; c.add(d+c.noise(9)*1.3,.1); c.cut(-(c.z-(226+c.noise(6)*5+.10*np.abs(c.y-538))),3.); c.cut(-((X(584)-c.x)*s-4),4.)
    for y,x,z,r in ((512,634,212,6.5),(537,640,212,7.5),(560,632,208,5.5),(530,616,196,4.5),(552,612,194,3.6)): c.cut(c.ball((X(x),y,z),(r*1.5,r,r*1.5)),2.5)
    for h in ([(606,560,206,9),(612,592,202,11),(622,630,210,8.4),(632,668,230,3.)],[(602,530,204,8),(606,538,178,9),(609,547,152,6.4),(610,556,128,2.4)],[(630,540,216,7),(648,552,204,7.6),(664,568,188,3.)],[(600,500,222,7),(606,490,204,6.4),(606,488,182,4.4),(602,492,164,2.)],[(618,504,232,7),(640,500,246,6.8),(658,502,264,2.6)],[(574,560,184,6),(588,566,190,9),(606,560,204,9)],[(572,512,190,6),(588,506,196,8),(604,512,206,8)]): c.horn([(X(x),y,z,r*f) for x,y,z,r in h],7.)
    bone(c); c.out(name)
def cowl(F,B,M):
    "Three torn layers of black cloth round his neck, shoulders and back, laid about the body itself, so there is no seam anywhere."
    from scipy.ndimage import distance_transform_edt as far
    lo,hi=np.array([352,388,84]),np.array([664,668,424]); x,y,z=[np.arange(a,b,2) for a,b in zip(lo,hi)]; f=F[np.ix_(z,x)].T[:,None]; b=B[np.ix_(z,x)].T[:,None]; m=M[np.ix_(z,x)].T[:,None]; Y=y[None,:,None]; O=(Y>f)&(Y<b)&m; O=gaussian_filter(O.astype('f4'),2.2)>.5; sd=(far(~O)-far(O)).astype('f4')*2; sd=gaussian_filter(sd,2.6); X,Yy,Z=[a.astype('f4') for a in np.meshgrid(x,y,z,indexing='ij')]; th=np.degrees(np.arctan2(X-508,-(Yy-520))); a=np.arange(-180,180,.5)
    def ring(s): g=gaussian_filter(RNG.normal(size=len(a)),s*2,mode='wrap'); return g/g.std()
    at=lambda v: np.interp(th,a,v)
    for i,(off,up,front,flank,back,fl) in enumerate(((2.5,150,236,240,396,10),(6.5,140,212,214,330,12),(10.5,122,182,190,262,12))):
        c2=np.cos(np.radians(a)); hem=np.where(c2>0,flank+(front-flank)*c2**2,flank+(back-flank)*np.abs(c2)**1.3)+ring(9)*8+ring(2.6)*6+np.maximum(ring(1.1),0)*6
        for _ in range(9): q=RNG.uniform(-180,180); w=RNG.uniform(2,5); L=RNG.uniform(16,46); hem-=L*np.clip(1-np.abs((a-q+180)%360-180)/w,0,1)
        t=np.clip((Z-up)/(at(hem)-up+1e-3),0,1.15); g=RNG.normal(size=sd.shape).astype('f4'); g=gaussian_filter(g,(5,5,16)); g/=g.std(); g2=gaussian_filter(RNG.normal(size=sd.shape).astype('f4'),(2.2,2.2,7)); g2/=g2.std(); fold=-np.abs(np.sin(th*.11+g*1.3+i*2.1+Z*.010))*5.+2.6+np.sin(th*.34+g*2.1+i)*1.3+np.sin(th*.9+g*1.6+g2*1.2)*.6; o=off*np.clip((Z-up+18)/26,0,1)+fl*t**1.7*(.55+.45*np.clip(-np.cos(np.radians(th)),0,1))+fold*(.45+t); d=np.abs(sd-o)-2.; d=np.maximum(d,(Z-at(hem))*.8); d=np.maximum(d,(up-14-Z)*.8)
        # nothing hangs before the face
        wide=np.where(X<543,40+.38*np.clip(Z-122,0,90),37+.10*np.clip(Z-122,0,90)); ring_=np.sqrt(((X-CX)/wide)**2+((Yy-CY)/52)**2)-1.05; d=np.maximum(d,-np.maximum(np.maximum(ring_*40,Yy-(CY+4+i*5)),(Z-(214-6*i+.0016*(X-543)**2))*.6))
        V,T,_,_=marching_cubes(np.pad(d,1,constant_values=9.),0.); V=(V-1)*2+lo; n='cape%d'%i; PARTS.append(dict(name=n,V=V.astype('f4'),Q=T.astype('i4'),src=np.full(len(V),2,'u1'),F=np.zeros((1,1),'f4'),B=np.zeros((1,1),'f4'),M=np.zeros((1,1),bool),own=1)); print(n,len(V))
def antler(yB,known):
    "The horn that grows out of his spine and across to one shoulder, over the cloth."
    y0=cv2.GaussianBlur(np.where(known,yB,0).astype('f4'),(0,0),7)/np.maximum(cv2.GaussianBlur(known.astype('f4'),(0,0),7),1e-3); at=lambda x,z: float(y0[int(z),int(min(x,596))])-max(x-590,0)*.9+17+9*np.clip((z-150)/90,0,1); q=lambda L: [(x,at(x,z)+dy,z,r) for x,z,r,dy in L]; c=Clay((420,470,124),(640,690,352))
    for h in ([(506,146,7,-6),(488,156,10.5,0),(477,186,12,2),(474,220,10,2),(475,250,12,3),(481,284,10,1),(500,312,8,-2)],[(478,190,7,0),(464,192,5.5,6),(450,190,2.4,12)],[(476,250,7,0),(462,256,5.6,7),(447,258,2.4,13)],[(486,158,8,0),(504,150,6.5,5),(524,140,2.6,12)],[(500,312,8,-2),(524,306,7.5,0),(550,272,8.5,1),(578,246,8.5,0),(604,228,9,-4)],[(552,270,6,0),(548,254,4.6,7),(543,238,2.,12)],[(480,282,6.5,0),(468,296,5,5),(456,312,2.2,9)],[(500,312,7,-2),(504,334,5,0),(508,352,2.2,3)]): c.horn(q(h),8.,.9)
    bone(c); c.out('antler')
def rows(p):
    "Where a limb lies in each row: its middle and half its breadth, across and in depth."
    M,F,B=p['M'],p['F'],p['B']; g=np.arange(H); r=[np.nonzero(M[i])[0] for i in g]; ok=np.array([len(q)>4 for q in r]); sm=lambda v: gaussian_filter(np.interp(g,g[ok],np.array(v)[ok]),5); a=sm([q.min() if len(q) else 0 for q in r]); b=sm([q.max() if len(q) else 0 for q in r]); f=sm([F[i][M[i]].min() if len(q) else 0 for i,q in zip(g,r)]); k=sm([B[i][M[i]].max() if len(q) else 0 for i,q in zip(g,r)]); return (a+b)/2,(b-a)/2,(f+k)/2,(k-f)/2
def wraps():
    "Strips of cloth wound about the shins and the forearms, and toes with nails."
    P={p['name']:p for p in PARTS}
    for n,z0,z1,turns,r in (('legR',690,890,6.5,4.2),('legL',690,890,6.,4.2),('armR',440,592,5.5,3.4),('armL',440,592,6.,3.4)):
        cx,rx,cy,ry=rows(P[n]); lo=[int(min(cx[z0:z1]-rx[z0:z1]))-16,int(min(cy[z0:z1]-ry[z0:z1]))-16,z0-14]; hi=[int(max(cx[z0:z1]+rx[z0:z1]))+16,int(max(cy[z0:z1]+ry[z0:z1]))+16,z1+14]; c=Clay(lo,hi)
        for way,tn,ph in ((1,turns,RNG.uniform(0,6)),(-1,turns*.45,RNG.uniform(0,6)),(1,turns*.6,RNG.uniform(0,6))):
            t=np.linspace(0,1,int(tn*9)); z=z0+(z1-z0)*t+3.5*np.sin(t*31+ph); a=ph+way*t*tn*2*np.pi; i=np.clip(z,0,H-1); g=np.arange(H); w=lambda v: np.interp(i,g,v); k=.97; c.horn(np.stack([w(cx)+(w(rx)*k+.6)*np.cos(a),w(cy)+(w(ry)*k+.6)*np.sin(a),z,np.full(len(t),r)*(1+.18*np.sin(t*17+ph))],1).tolist(),1.6,.5)
        c.d+=c.noise(1.6,(1.4,1.4,.8))*.5; c.out('w'+n)
    for n,L in (('toesR',((371,376,378,1.25),(358,358,357,1.),(346,342,339,.95),(336,328,323,.9),(327,316,309,.85))),('toesL',((646,641,639,1.25),(661,662,663,1.),(675,680,683,.95),(687,696,701,.9),(698,710,717,.85)))):
        c=Clay((296 if n=='toesR' else 624,410,934),(394 if n=='toesR' else 732,524,980))
        for i,(a,b,d,k) in enumerate(L): f=i*5; c.horn([(a,500+f*.4,953,8*k),(.6*a+.4*b,474+f,958,7*k),(b,456+f,964,6.6*k),((b+d)/2,444+f,967,5.4*k),(d,434+f,969,3.*k),(d,424+f,973,1.1)],3.,.3)
        c.d+=c.noise(2.)*.35; c.d=np.maximum(c.d,c.z-974.5); c.out(n)
def all_(yB,known): wraps(); antler(yB,known); helm(); face(); crown(); shoulder('shoulderL',1,1.); shoulder('shoulderR',-1,.92)
