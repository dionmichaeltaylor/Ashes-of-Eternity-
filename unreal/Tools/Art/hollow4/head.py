"""Head, crown, shoulder bone and cowl, sculpted as solid forms after the sheet's own head studies (its left column and the holed plate at its upper right). Points of the sheet: x right, y away, z down."""
from build import *; from skimage.measure import marching_cubes; from scipy.ndimage import gaussian_filter; from scipy.interpolate import CubicSpline; from strands import Wood; from scipy.ndimage import gaussian_filter1d
RNG=np.random.default_rng(11)
class Clay:
    fat=1.  # how much stouter horns are made than they are written down
    def __init__(s,lo,hi): s.lo=np.array(lo,'i4'); s.shape=tuple(np.array(hi)-lo); s.x,s.y,s.z=[a.astype('f4') for a in np.meshgrid(*[np.arange(a,b) for a,b in zip(lo,hi)],indexing='ij')]; s.d=np.full(s.shape,60.,'f4')
    def noise(s,size,squash=(1,1,1)): q=gaussian_filter(RNG.normal(size=s.shape).astype('f4'),[size*k for k in squash]); return q/q.std()
    def add(s,d,k=3.): x=np.clip(.5+.5*(s.d-d)/k,0,1); s.d=s.d*(1-x)+d*x-k*x*(1-x)
    def cut(s,d,k=2.): d=-d; x=np.clip(.5-.5*(s.d-d)/k,0,1); s.d=s.d*(1-x)+d*x+k*x*(1-x)
    def ball(s,c,r): r=np.broadcast_to(np.array(r,'f4'),3); q=np.sqrt(((s.x-c[0])/r[0])**2+((s.y-c[1])/r[1])**2+((s.z-c[2])/r[2])**2); return (q-1)*r.min()
    def horn(s,pts,k=4.,wander=1.2,flat=0.):
        "A horn along points (x,y,z,r). Its end stays blunt, as a broken bone is."
        p=np.array(pts,'f8'); t=np.linspace(0,len(p)-1,18*(len(p)-1)+1); c=CubicSpline(np.arange(len(p)),p[:,:3],bc_type='natural')(t); r=np.interp(t,np.arange(len(p)),p[:,3]); w=gaussian_filter(RNG.normal(size=(len(t),3)),(4,0)); c+=w/w.std()*wander*np.minimum(np.arange(len(t))/14,1)[:,None]; g=gaussian_filter(RNG.normal(size=len(t)),6); r=r*(1+.055*g/g.std())*s.fat; D=np.full(s.shape,1e9,'f4')
        for i in range(len(c)-1):
            a,b=c[i],c[i+1]; R=max(r[i],r[i+1])+16; q=[slice(max(int(min(a[j],b[j])-R-s.lo[j]),0),max(int(max(a[j],b[j])+R-s.lo[j])+1,0)) for j in range(3)]; q=tuple(q); X,Y,Z=s.x[q],s.y[q],s.z[q]
            if X.size==0: continue
            d=b-a; h=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/(d@d+1e-9),0,1); m=np.sqrt((X-a[0]-h*d[0])**2+(Y-a[1]-h*d[1])**2+(Z-a[2]-h*d[2])**2)-(r[i]+(r[i+1]-r[i])*h); D[q]=np.minimum(D[q],m)
        s.add(D,k)
    def out(s,name,most=None):
        V,T,_,_=marching_cubes(np.pad(s.d,1,constant_values=9.),0.); V=V-1+s.lo; PARTS.append(dict(name=name,V=V.astype('f4'),Q=T.astype('i4'),src=np.full(len(V),2,'u1'),F=np.zeros((1,1),'f4'),B=np.zeros((1,1),'f4'),M=np.zeros((1,1),bool),own=1)); print(name,len(V))
CX,CY,CZ=541.,452.,126.
def skull(grow=1.):
    "Puts points on the skull that the helm covers."
    R=np.array([43.,49.,51.])*grow; C0=np.array([CX,CY,CZ])
    def on(v): q=v-C0; w=R.copy(); w[0]+=.30*max(q[2],0) if q[0]<0 else 0; q=q*np.array([1,1,1.]); low=max(q[2],0); g=np.sqrt((q[0]/w[0])**2+(q[1]/w[1])**2+(min(q[2],0)/w[2])**2); k=1/max(g,1e-3); return C0+np.array([q[0]*k,q[1]*k,q[2]*k if q[2]<0 else q[2]])
    return on
FORTH=np.array([0,-30,8],'f4')  # his head hangs forward of his breast, as the sheet's side view shows
def forth(*names):
    for p in PARTS:
        if p['name'] in names: p['V']=p['V']+FORTH
def helm():
    """One shell of old bone and bark: brow, cheek plates and the horns that grow out of them and sweep back over the skull. Nothing is stuck on: horn and helm are one lump of clay, webbed where they part."""
    c=Wood((424,362,14),(642,576,248),.68,21); dx,dy,dz=c.x-CX,c.y-CY,c.z-CZ; dn=np.maximum(dz,0); rx=np.where(dx<0,41+.34*dn,41-.05*dn); ry=48-.10*dn; e=np.sqrt((dx/rx)**2+(dy/ry)**2+(np.minimum(dz,0)/50)**2); d=np.abs(e-1)*40-2.7
    th=np.degrees(np.arctan2(dx,-dy)); th=np.broadcast_to(th,c.shape); A=[-180,-130,-105,-88,-72,-58,-47,-38,-28,-18,-8,0,8,18,28,38,47,56,68,85,105,130,180]; Zl=[128,138,160,196,226,238,222,176,136,121,110,104,109,115,126,160,216,240,242,214,166,138,128]
    a=np.arange(-180,181,.5); lim=np.interp(a,A,Zl); q=gaussian_filter(RNG.normal(size=len(a)),1.6); q2=gaussian_filter(RNG.normal(size=len(a)),6); lim=gaussian_filter(lim,2)+q/q.std()*4.*np.clip((np.abs(a)-12)/25,.25,1)+q2/q2.std()*6*np.clip((np.abs(a)-40)/20,0,1); low=np.interp(th,a,lim)
    n1=c.noise(7,(1,1,2.6)); n2=c.noise(2.6,(1,1,3.2)); n3=c.noise(3.2,(1.3,1.3,.7)); rib=1-np.abs(np.sin(np.radians(th)*7+n1*1.05)); rib2=1-np.abs(np.sin(np.radians(th)*19+n1*1.6+n2*.9)); plate=((c.z+n1*16)%31)/31; d=d+1.3-2.9*rib**1.6-1.2*rib2**2-1.6*plate*np.clip(.6+n3*.4,0,1)+1.2*np.clip(1-np.abs(n3)*4.5,0,1)*np.clip(n1+.4,0,1)
    c.add(d,.1); c.cut(-(c.z-low)*.8,1.2); on=skull(1.03)
    # The brow: heavy, low over the nose and rising outwards, so that he looks out from under it.
    for h in ([(545,396,120,4.2),(532,402,113,6.4),(516,410,106,6.4),(501,424,108,4.6)],[(549,396,121,4.2),(561,402,115,6.2),(573,411,109,6.),(584,424,112,4.4)]): c.horn(h,1.,n=6,twist=.5,split=.02,k=5.,wander=.6,snags=0,born=0.)
    for h,f in (([(532,420,100,8.5),(524,404,82,10.5),(515,408,62,9.),(507,424,42,6.2),(503,440,20,2.4)],.72),([(551,414,98,7),(550,402,82,7.8),(546,406,66,6.),(543,416,48,2.2)],.8),([(568,424,102,8),(570,410,86,9.),(570,418,66,7.),(570,438,46,4.6),(572,456,30,1.8)],.72),([(516,440,102,9.5),(500,446,88,11.),(488,466,72,9.6),(478,492,58,7.),(470,522,48,2.6)],.68),([(504,436,124,8.),(484,432,112,10.),(466,448,96,9.),(454,474,78,6.6),(446,500,60,2.4)],.7),([(576,444,106,8.5),(588,452,94,9.4),(598,474,80,8.),(606,502,68,5.6),(612,528,58,2.)],.7),([(546,446,86,9.5),(546,478,72,11.),(549,512,66,9.),(556,544,66,6.),(562,570,70,2.2)],.68)):
        c.horn(h,.96,roots=26,on=on,k=6.5,split=.13,sharp=1.5,snags=1,flat=f,born=2.4)
    c.finish(PARTS,'helm',.22)
EYES0=((530.5,411.0,133.),(560.5,412.0,136.5)); EYES=tuple((x,float(y+FORTH[1]),float(z+FORTH[2])) for x,y,z in EYES0)
def face():
    """What is left of a face, deep under the brow: a sharp ridge from brow to chin, fibres that fall away from it to both sides, eyes that slant."""
    c=Clay((510,378,96),(586,466,222)); t=np.clip((c.z-126)/66,0,1); w=22*(1-t)+5.5*t; ax=np.abs(c.x-546-1.5*np.sin(c.z*.05)); fib=np.sin(ax*1.25+c.z*.05+c.noise(6,(1,1,2.5))*1.1); keel=np.exp(-(ax/4.2)**1.4); front=410-9.5*keel*np.clip((c.z-108)/16,0,1)*np.clip((206-c.z)/40,0,1)-3*np.exp(-((c.z-128)/9)**2)+t*5+ax*.16; q=np.sqrt(((c.x-546)/w)**2+((c.y-(front+24))/24)**2); d=(q-1)*np.minimum(w,20)-fib*.8-c.noise(1.4,(1,1,3))*.35; x=np.arange(510,586); n=gaussian_filter(RNG.normal(size=len(x)),1.0); n=n/n.std()*8+192-np.abs(x-546)*1.5; low=n[(c.x-510).astype(int)]; c.add(d,.1); c.cut(-(c.z-low),1.); c.cut(c.z-100,2.)
    def eye(e,s,r): u,v=c.x-e[0],c.z-e[2]; u,v=u*.93+v*s*.36,-u*s*.36+v*.93; return (np.sqrt((u/r[0])**2+((c.y-e[1])/r[1])**2+(v/r[2])**2)-1)*min(r)
    for e,s in zip(EYES0,(1,-1)): c.cut(eye((e[0],e[1]-5,e[2]),s,(9.5,9,4.2)),1.6)
    c.cut(c.ball((547,404,171),(8,9,2.4)),2.)
    for e,s in zip(EYES0,(1,-1)): c.add(eye((e[0],e[1]+1.4,e[2]),s,(4.6,3.2,1.9)),.5)
    c.out('face')
def bone(c,rough=1.): c.d+=c.noise(4.0)*.5*rough+np.abs(c.noise(1.5,(1,1,1)))*.38*rough
def shoulder(name,s,f):
    c=Wood((318 if s<0 else 556,466,106),(458 if s<0 else 696,694,300),.72,41 if s<0 else 43); X=lambda x: 1014-x if s<0 else x; C0=np.array([X(606),534.,240.]); R=np.array([44.,59.,53.])
    def on(v): q=(v-C0)/R; return C0+q/max(np.linalg.norm(q),1e-3)*R
    # A curved plate over the joint, with round holes in it, and what grows out of it.
    q=np.sqrt(((c.x-X(606))/41)**2+((c.y-534)/56)**2+((c.z-240)/50)**2); n1=c.noise(8,(1,1.8,1)); n2=c.noise(2.4,(1,2.6,1)); d=np.abs(q-1)*43-3.2+n1*1.5+np.abs(n2)*1.1-.8; d=np.maximum(d,c.z-(222+n1*7+.12*np.abs(c.y-538))); d=np.maximum(d,(X(584)-c.x)*s-4); c.add(d.astype('f4'),.1)
    for y,x,z,r in ((512,634,212,6.5),(537,640,212,7.5),(560,632,208,5.5),(530,616,196,4.5),(552,612,194,3.6)): c.cut(c.ball((X(x),y,z),(r*1.5,r,r*1.5)),3.)
    for h in ([(608,566,206,9),(616,592,200,11),(628,622,206,9.),(642,650,218,4.6)],[(604,528,202,8),(610,532,178,10),(616,538,152,8.),(622,546,126,3.8)],[(630,540,214,7),(648,548,200,8.8),(664,560,182,6.2),(676,572,164,3.)],[(600,500,220,7),(606,488,200,8.4),(610,480,176,6.4),(612,476,152,3.)],[(618,504,232,7),(640,500,246,7.2),(660,500,264,3.2)],[(574,560,184,6),(588,568,188,9),(606,562,204,9)],[(566,506,192,5),(586,504,194,8),(604,512,206,8)],[(620,584,214,6),(640,594,226,6.4),(654,602,244,3.)]): c.horn([(X(x),y,z,r*f) for x,y,z,r in h],1.0,roots=26,on=on,k=5.,split=.14,sharp=1.4,snags=1,flat=.72,born=9.)
    c.finish(PARTS,name,.22)
def cowl(F,B,M):
    "Three torn layers of black cloth round his neck, shoulders and back, laid about the body itself, so there is no seam anywhere."
    from scipy.ndimage import distance_transform_edt as far
    lo,hi=np.array([352,388,76]),np.array([664,680,440]); x,y,z=[np.arange(a,b,2) for a,b in zip(lo,hi)]; f=F[np.ix_(z,x)].T[:,None]; b=B[np.ix_(z,x)].T[:,None]; m=M[np.ix_(z,x)].T[:,None]; Y=y[None,:,None]; O=(Y>f)&(Y<b)&m; O=gaussian_filter(O.astype('f4'),2.2)>.5; sd=(far(~O)-far(O)).astype('f4')*2; sd=gaussian_filter(sd,2.6); X,Yy,Z=[a.astype('f4') for a in np.meshgrid(x,y,z,indexing='ij')]; th=np.degrees(np.arctan2(X-508,-(Yy-520))); a=np.arange(-180,180,.5)
    def ring(s): g=gaussian_filter(RNG.normal(size=len(a)),s*2,mode='wrap'); return g/g.std()
    at=lambda v: np.interp(th,a,v)
    for i,(off,up,front,flank,back,fl) in enumerate(((2.,150,234,236,404,8),(5.,136,206,214,356,10),(8.5,118,178,186,300,13))):
        c2=np.cos(np.radians(a)); hem=np.where(c2>0,flank+(front-flank)*c2**2,flank+(back-flank)*np.abs(c2)**1.3)+ring(11)*11+ring(4)*5+np.maximum(ring(1.4),0)*3
        # long strips, torn loose from one another, a few of them much longer than the rest
        for _ in range(7): q=RNG.uniform(-180,180); w=RNG.uniform(1.6,3.2); L=RNG.uniform(26,70); hem-=L*np.clip(1-np.abs((a-q+180)%360-180)/w,0,1)**.7
        for _ in range(5): q=RNG.uniform(60,300); w=RNG.uniform(5,9); L=RNG.uniform(14,34); hem+=L*np.clip(1-np.abs((a-q+180)%360-180)/w,0,1)**.6
        t=np.clip((Z-up)/(at(hem)-up+1e-3),0,1.15); g=RNG.normal(size=sd.shape).astype('f4'); g=gaussian_filter(g,(6,6,24)); g/=g.std(); g2=gaussian_filter(RNG.normal(size=sd.shape).astype('f4'),(2.,2.,11)); g2/=g2.std()
        # folds start fine at the neck, run down and outwards, and grow deep and few; sharp on top, round below
        lean=np.sign(X-508)*(Z-up)*.16; p1=(th+lean)*.085+g*1.1+i*2.1; p2=(th+lean)*.23+g*1.7+i; p3=(th+lean)*.62+g*1.4+g2*.8; ridge=lambda p: 1-np.abs(np.sin(p))*2
        fold=(1-np.abs(np.sin(p1*.62))*2)*8.2*(.25+t)+(1-np.abs(np.sin(p2*.5))*2)*2.4*(.5+.5*t)+ridge(p3)*.45+g2*.6;  o=off*np.clip((Z-up+18)/26,0,1)+fl*t**1.7*(.55+.45*np.clip(-np.cos(np.radians(th)),0,1))+fold*np.clip((Z-up+20)/40,0,1); up_=up-20*np.clip(-np.cos(np.radians(th)),0,1); o=o-9*np.clip((up_+4-Z)/14,0,1)*(i==2); G=np.gradient(o,2.); d=np.abs(sd-o)/np.sqrt(1+np.minimum(G[0]**2+G[1]**2+G[2]**2,9.))-1.85; d=np.maximum(d,(Z-at(hem))*.8); d=np.maximum(d,(up_-14-Z)*.8)
        # nothing hangs before the face
        Cy=CY+FORTH[1]; Z_=Z-FORTH[2]; wide=np.where(X<543,41+.38*np.clip(Z_-122,0,90),39+.12*np.clip(Z_-122,0,90)); ring_=np.sqrt(((X-CX)/wide)**2+((Yy-Cy)/54)**2)-1.05; d=np.maximum(d,-np.maximum(np.maximum(ring_*40,Yy-(Cy+10+i*5)),(Z-(250-6*i+.0016*(X-543)**2))*.6))
        # and there is air between his jaw and his breast: before the line of his shoulders no cloth reaches further forward than his breast bone
        d=np.maximum(d,(438-Yy)*.8-np.clip(np.abs(X-524)-58,0,200)*1.1)
        V,T,_,_=marching_cubes(np.pad(d,1,constant_values=9.),0.); V=(V-1)*2+lo; n='cape%d'%i; PARTS.append(dict(name=n,V=V.astype('f4'),Q=T.astype('i4'),src=np.full(len(V),2,'u1'),F=np.zeros((1,1),'f4'),B=np.zeros((1,1),'f4'),M=np.zeros((1,1),bool),own=1)); print(n,len(V))
def strings(F,M):
    "Dry roots strung across his throat and breast, from shoulder to shoulder, as the sheet's front shows."
    c=Wood((396,384,176),(622,520,330),.8,61); f=cv2.GaussianBlur(np.where(M,F,520).astype('f4'),(0,0),4); on=lambda x,z: float(f[int(np.clip(z,0,H-1)),int(np.clip(x,0,H-1))])
    for x0,z0,x1,z1,sag,r in ((446,214,590,206,34,1.9),(452,206,582,214,50,1.6),(440,226,596,220,26,1.7),(458,200,574,198,64,1.5),(436,238,560,262,20,1.7),(470,250,604,232,18,1.6),(446,262,540,300,10,1.5),(500,262,600,250,24,1.4),(470,212,556,292,8,1.5),(560,214,476,286,10,1.4)):
        t=np.linspace(0,1,26); w=gaussian_filter1d(RNG.normal(size=(26,2)),2.4,axis=0); w/=w.std(); x=x0+(x1-x0)*t+w[:,0]*2.; z=z0+(z1-z0)*t+sag*4*t*(1-t)+w[:,1]*2.6; y=np.array([on(a,b) for a,b in zip(x,z)])-2.4+np.abs(w[:,0])*-.8; L=np.stack([x,y,z],1); al=c.box(L.min(0)-6,L.max(0)+6); al=tuple(slice(q.start,min(q.stop,n)) for q,n in zip(al,c.shape)); D=np.full(tuple(q.stop-q.start for q in al),40.,'f4'); c.tube(L,r*(1+.25*np.sin(t*23+x0)),.8,D,al); c.add(D,.8,al)
    c.finish(PARTS,'strings',.2)
def antler(yB,known):
    "The horn that grows out of his spine and across to one shoulder, over the cloth."
    y0=cv2.GaussianBlur(np.where(known,yB,0).astype('f4'),(0,0),7)/np.maximum(cv2.GaussianBlur(known.astype('f4'),(0,0),7),1e-3); at=lambda x,z: float(y0[int(z),int(min(x,596))])-max(x-590,0)*.9+17+9*np.clip((z-150)/90,0,1); q=lambda L: [(x,at(x,z)+dy,z,r) for x,z,r,dy in L]; c=Wood((416,470,116),(644,700,362),.75,51)
    for h in ([(506,146,7,-6),(488,156,10.5,0),(477,186,12,2),(474,220,10,2),(475,250,12,3),(481,284,10,1),(500,312,8,-2)],[(478,190,7,0),(464,192,5.5,6),(450,190,2.4,12)],[(476,250,7,0),(462,256,5.6,7),(447,258,2.4,13)],[(486,158,8,0),(504,150,6.5,5),(524,140,2.6,12)],[(500,312,8,-2),(524,306,7.5,0),(550,272,8.5,1),(578,246,8.5,0),(604,228,9,-4)],[(552,270,6,0),(548,254,4.6,7),(543,238,2.,12)],[(480,282,6.5,0),(468,296,5,5),(456,312,2.2,9)],[(500,312,7,-2),(504,334,5,0),(508,352,2.2,3)]): c.horn(q(h),1.1,roots=16,k=2.4,wander=2.)
    c.finish(PARTS,'antler',.25)
def rows(p):
    "Where a limb lies in each row: its middle and half its breadth, across and in depth."
    M,F,B=p['M'],p['F'],p['B']; g=np.arange(H); r=[np.nonzero(M[i])[0] for i in g]; ok=np.array([len(q)>4 for q in r]); sm=lambda v: gaussian_filter(np.interp(g,g[ok],np.array(v)[ok]),5); a=sm([q.min() if len(q) else 0 for q in r]); b=sm([q.max() if len(q) else 0 for q in r]); f=sm([F[i][M[i]].min() if len(q) else 0 for i,q in zip(g,r)]); k=sm([B[i][M[i]].max() if len(q) else 0 for i,q in zip(g,r)]); return (a+b)/2,(b-a)/2,(f+k)/2,(k-f)/2
def wraps():
    "Strips of cloth wound about the shins and the forearms, and toes with nails."
    P={p['name']:p for p in PARTS}
    for n,z0,z1,turns,r in (('legR',690,890,6.5,4.2),('legL',690,890,6.,4.2),('armR',440,570,5.,3.4),('armL',440,570,5.5,3.4)):
        cx,rx,cy,ry=rows(P[n]); lo=[int(min(cx[z0:z1]-rx[z0:z1]))-16,int(min(cy[z0:z1]-ry[z0:z1]))-16,z0-14]; hi=[int(max(cx[z0:z1]+rx[z0:z1]))+16,int(max(cy[z0:z1]+ry[z0:z1]))+16,z1+14]; c=Clay(lo,hi)
        for way,tn,ph in ((1,turns,RNG.uniform(0,6)),(-1,turns*.45,RNG.uniform(0,6)),(1,turns*.6,RNG.uniform(0,6))):
            t=np.linspace(0,1,int(tn*9)); z=z0+(z1-z0)*t+3.5*np.sin(t*31+ph); a=ph+way*t*tn*2*np.pi; i=np.clip(z,0,H-1); g=np.arange(H); w=lambda v: np.interp(i,g,v); k=.97; c.horn(np.stack([w(cx)+(w(rx)*k+.6)*np.cos(a),w(cy)+(w(ry)*k+.6)*np.sin(a),z,np.full(len(t),r)*(1+.18*np.sin(t*17+ph))],1).tolist(),1.6,.5)
        c.d+=c.noise(1.6,(1.4,1.4,.8))*.5; c.out('w'+n)
    for n,L in (('toesR',((371,376,378,1.25),(358,358,357,1.),(346,342,339,.95),(336,328,323,.9),(327,316,309,.85))),('toesL',((646,641,639,1.25),(661,662,663,1.),(675,680,683,.95),(687,696,701,.9),(698,710,717,.85)))):
        c=Clay((296 if n=='toesR' else 624,410,934),(394 if n=='toesR' else 732,524,980))
        for i,(a,b,d,k) in enumerate(L): f=i*5; c.horn([(a,500+f*.4,953,8*k),(.6*a+.4*b,474+f,958,7*k),(b,456+f,964,6.6*k),((b+d)/2,444+f,967,5.4*k),(d,434+f,969,3.*k),(d,424+f,973,1.1)],3.,.3)
        c.d+=c.noise(2.)*.35; c.d=np.maximum(c.d,c.z-974.5); c.out(n)
def hands():
    "Four long fingers and a thumb, spread and bent like claws, with knuckles, and nails as long as a joint."
    for n,m in (('handR',0),('handL',1)):
        X=lambda x: 1024-x if m else x; c=Wood((282 if not m else 640,396,560),(384 if not m else 742,500,706),.62,81+m)
        c.horn([(X(321),464,572,10.5),(X(319),460,590,11.5),(X(317),456,606,13.),(X(317),453,622,11.)],1.05,n=8,twist=.3,split=.02,k=3.,wander=.5,snags=0,flat=.62,born=0.)
        for p in ([(306,452,614,5.6),(298,440,638,5.8),(299,428,658,4.6),(309,419,676,3.4),(322,414,690,.7)],[(313,451,618,5.8),(310,438,645,6.),(314,425,668,4.8),(326,416,686,3.5),(340,412,699,.7)],[(322,452,617,5.6),(326,439,643,5.8),(334,427,665,4.7),(347,418,681,3.4),(361,415,692,.7)],[(330,455,611,5.),(339,445,632,5.2),(350,435,650,4.2),(363,428,663,3.),(376,426,671,.6)],[(329,450,594,5.2),(343,437,606,5.4),(353,425,622,4.4),(357,416,640,3.),(355,411,656,.6)]):
            # the joints stand out
            c.horn([(X(x),y,z,r) for x,y,z,r in p],1.,n=6,twist=.7,split=.03,k=2.2,wander=.5,snags=0,born=1.)
        c.finish(PARTS,n,.16)
def cords():
    "Cord wound about his waist over the cloth, knotted at one side, with loose ends."
    t0=[p for p in PARTS if p['name']=='trunk'][0]; cx,rx,cy,ry=rows(t0); c=Clay((380,400,372),(636,622,560)); g=np.arange(H); w=lambda v,z: np.interp(np.clip(z,392,452),g,v)
    for ph,z0,sl,tn,r in ((.4,404,16,2.2,3.),(2.3,428,-15,1.8,2.7),(4.1,414,9,1.4,3.4)):
        t=np.linspace(0,1,int(tn*22)); a=ph+t*tn*2*np.pi; z=z0+sl*np.sin(a+ph)+6*(t-.5)+2.4*np.sin(t*37); c.horn(np.stack([w(cx,z)+(w(rx,z)+1.9)*np.cos(a),w(cy,z)+(w(ry,z)+1.9)*np.sin(a),z,np.full(len(t),r)],1).tolist(),1.6,.35)
    kx,kz=472,424; ky=float(w(cy,kz)-w(ry,kz))-5
    c.add(c.ball((kx,ky,kz),(11,7,9)),3.)
    for dx,L,r in ((-5,58,2.3),(3,92,2.5),(9,44,2.)): z=np.linspace(kz+2,kz+L,7); c.horn(np.stack([kx+dx*(1+.05*(z-kz))+2.2*np.sin(z*.13+dx),ky-1-.10*(z-kz)+1.4*np.sin(z*.09),z,np.full(7,r)],1).tolist(),1.4,.4)
    c.d+=c.noise(1.3,(1,1,1))*.4; c.out('cords')
def all_(yB,known,yF): strings(yF,known); wraps(); cords(); antler(yB,known); helm(); face(); forth('helm','face'); hands(); shoulder('shoulderL',1,1.); shoulder('shoulderR',-1,.92)
def strips(coneF,coneB):
    "Torn lengths of cloth that hang over the skirt from under the cords, front and back, each with a fold of its own."
    r=np.random.default_rng(77); vol=lambda V,T: (V[T[:,0]]*np.cross(V[T[:,1]],V[T[:,2]])).sum(); k=next(p for p in PARTS if p['name']=='cords'); want=np.sign(vol(k['V']-k['V'].mean(0),k['Q']))
    for name,cone,out,L in (('stripsF',coneF,-1,((452,250,13),(470,150,9),(489,300,14),(506,205,10),(522,330,13),(541,240,12),(560,290,15),(578,170,10),(438,190,11))),('stripsB',coneB,1,((436,230,14),(456,300,12),(476,210,13),(497,320,15),(517,250,11),(538,305,14),(560,220,13),(580,260,12)))):
        AV,AT,o=[],[],0
        for x0,long,wide in L:
            n=int(long/3.2); m=7; t=np.linspace(0,1,n); z=430+long*t; g=gaussian_filter1d(r.normal(size=n),7); g/=g.std(); g2=gaussian_filter1d(r.normal(size=n),2.2); g2/=g2.std(); mid=506+(x0-506)*(1+.30*np.clip((z-440)/200,0,1.2))+g*2.6; w=wide*(1-.30*t)*(1+.10*g2)*np.clip((1-t)/.16,0,1)**.55*(1-.35*(r.random()<.5)*np.clip((t-.6)/.05,0,1))+.5; ph=r.uniform(0,6); lift=r.uniform(3.5,9)+3*t; u=np.linspace(-1,1,m)
            X=mid[:,None]+w[:,None]*u*(.92+.08*np.cos(z[:,None]*.05)); zi=np.clip(z,0,H-1); base=np.array([np.interp(np.clip(X[i],412,604),np.arange(H),cone[int(zi[i])]) for i in range(n)]); fold=2.6*np.sin(u[None]*2.6+ph+z[:,None]*.012+g[:,None]*.5)*(.5+t[:,None])+1.0*np.sin(u[None]*7+ph*2); Y=base+out*(lift[:,None]+fold+2.2*u[None]**2*-1); th=1.5*np.minimum(1,(1-np.abs(u[None])*.5)); A=np.stack([X,Y-out*0,np.repeat(z[:,None],m,1)],2); B_=np.stack([X,Y+out*th,np.repeat(z[:,None],m,1)+0*X],2); V=np.concatenate([A.reshape(-1,3),B_.reshape(-1,3)]); q=[]; N_=n*m
            for i in range(n-1):
                for j in range(m-1): a=i*m+j; q+=[(a,a+1,a+m+1),(a,a+m+1,a+m),(N_+a,N_+a+m+1,N_+a+1),(N_+a,N_+a+m,N_+a+m+1)]
                a,b=i*m,i*m+m-1; q+=[(a,a+m,N_+a+m),(a,N_+a+m,N_+a),(b,N_+b+m,b+m),(b,N_+b,N_+b+m)]
            for j in range(m-1): a=j; b=(n-1)*m+j; q+=[(a,N_+a+1,a+1),(a,N_+a,N_+a+1),(b,b+1,N_+b+1),(b,N_+b+1,N_+b)]
            T=np.array(q,'i4'); T=T if np.sign(vol(V-V.mean(0),T))==want else T[:,::-1]; AV.append(V); AT.append(T+o); o+=len(V)
        V,T=np.concatenate(AV).astype('f4'),np.concatenate(AT).astype('i4'); PARTS.append(dict(name=name,V=V,Q=T,src=np.full(len(V),2,'u1'),F=np.zeros((1,1),'f4'),B=np.zeros((1,1),'f4'),M=np.zeros((1,1),bool),own=1)); print(name,len(V))
