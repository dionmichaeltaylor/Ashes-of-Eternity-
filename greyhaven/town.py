import sys,os,time;from kit import *
HERE=os.path.dirname(os.path.abspath(__file__))
import argparse
A=argparse.ArgumentParser();A.add_argument('--w',type=int,default=1280);A.add_argument('--h',type=int,default=720);A.add_argument('--spp',type=int,default=32);A.add_argument('--step',type=float,default=.05);A.add_argument('--out',default='t');A.add_argument('--leaf',type=int,default=30);A.add_argument('--crop');A.add_argument('--nopeople',action='store_true');A.add_argument('--blend');A=A.parse_args()
t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;setup_mats();batches()
# ================= layout (metres; camera looks along +y, down)
TX,TY=-5.6,7.6
from oak import old_tree
old_tree(TX,TY,.75,h=11.5,seed=5,leafn=A.leaf)
# ring wall round the tree
for lay in range(3):
    n=26
    for i in range(n):
        a=2*math.pi*(i+lay*.5)/n
        K.stone.add(rnd.choice(K.S),X(TX+3.0*math.cos(a),TY+2.7*math.sin(a),.16+lay*.29,a+math.pi/2,0,rnd.uniform(-.04,.04)),sc=(1.18,1.15,.86))
v,f=lathe([(3.0,.62),(2.2,.80),(1.2,.92),(0,.95)],60);gx,gy=np.meshgrid(np.linspace(-2.9,2.9,150),np.linspace(-2.6,2.6,140));q=np.stack([gx.ravel(),gy.ravel(),gx.ravel()*0],1);rr=np.hypot(q[:,0]/2.9,q[:,1]/2.6);q[:,2]=.74+.22*np.clip(1-rr,0,1)+fbm(q*1.6,4,2)*.10+fbm(q*9,3,3)*.022-np.clip(rr-.96,0,1)*8;K.core.add((q,np.stack([(k:=np.arange(139*150).reshape(139,150)[:,:-1].ravel()),k+1,k+151,k+150],1)),X(TX,TY,0));[K.stone.add(rnd.choice(K.S),X(TX+rnd.uniform(-2.2,2.2),TY-rnd.uniform(.8,2.2),.82,rnd.uniform(0,6),rnd.uniform(-.3,.3)),sc=(rnd.uniform(.2,.5),)*3) for _ in range(26)];K.block.append(('circ',TX,TY,3.35))
for _ in range(34):
    a=rnd.uniform(0,6.3);k_=rnd.uniform(.6,1);n0=len(K.grass.v);grass(TX+2.6*k_*math.cos(a),TY+2.3*k_*math.sin(a),.35,24,.30)
    for j in range(n0,len(K.grass.v)):K.grass.v[j]=K.grass.v[j]+np.array([0,0,.80])
rubble(TX,TY-3.4,.9,8)
pillar_fire(TX-1.7,TY-3.9,1.25,.12,1.);pillar_fire(TX+4.0,TY-2.0,1.45,-.1,1.)
for dx,dy in((-3.1,-3.2),(4.1,-.4)):pole(TX+dx,TY+dy,5.3);banner(TX+dx,TY+dy-.16,5.0,rnd.uniform(-.1,.1),1.05,3.3)
for i in range(16):
    a=-math.pi/2+rnd.uniform(-1.5,1.5);cx,cy=TX+3.0*math.cos(a),TY+2.7*math.sin(a);h=rnd.uniform(.08,.26);K.candle.add(lathe([(.045,0),(.05,h*.2),(.043,h),(0,h)],10),X(cx,cy,1.0));
fire(TX+1.2,TY-2.75,1.2,'candles',.25,.25);fire(TX-.6,TY-2.9,1.2,'candles',.25,.25)
# gatehouse up the steps
G=X(8.6,17.6,0,-.30);gz=1.5
for i in range(8):
    for k in range(9):K.stone.add(stone((.8,.5,.22),6,.012,4,.03,k+i*9),G@X(-3.2+k*.8+rnd.uniform(-.02,.02),-5.4+i*.40,.10+i*.187,rnd.uniform(-.02,.02)),r=rnd.uniform(.4,1.))
    box(K.core,G,0,-5.3+i*.40+.2,i*.187/2,7.0,.42,i*.187+.02)
for s in(-1,1):
    for q in range(7):K.dark.add(rnd.choice(K.S),G@X(s*3.75,-5.5+q*.55,.45+q*.19,math.pi/2),sc=(1,1.3,2.2))
box(K.core,G,0,1.5,gz/2,34,7.4,gz)
def arch(u,z):
    r=1.75;c=2.6;return not(abs(u-4.)<r and (z<c or (u-4)**2+((z-c)*.72)**2<r*r))
course_wall(G@X(-4,-1.6,gz),8,7.4,arch,K.dark,th=.5,rowh=.4);course_wall(G@X(-4,.6,gz),8,7.4,arch,K.dark)
box(K.core,G,-3,-.5,gz+3.7,2.0,1.6,7.4);box(K.core,G,3,-.5,gz+3.7,2.0,1.6,7.4);box(K.core,G,0,-.5,gz+6.5,4.2,1.6,1.8)
for i in range(15):
    a=math.pi*i/14;K.stone.add(K.V[i%6],G@X(-2.05*math.cos(a),-1.92,gz+2.6+2.05*math.sin(a)*1.33,0,-(a-math.pi/2)*.95),sc=(1.25,1.1,1.0),r=.8)
for i in range(6):
    for s in(-1,1):K.stone.add(rnd.choice(K.S),G@X(s*2.0,-1.9,gz+.2+i*.42),sc=(.95,1.2,1.12),r=.8)
for i in range(8):beam(G@Vector((-1.6+i*.457,-.7,gz+3.0+math.sin(i)*.0)),G@Vector((-1.6+i*.457,-.7,gz+5.2)),.09,bt=K.iron)
for z in(3.4,4.1,4.8):beam(G@Vector((-1.8,-.72,gz+z)),G@Vector((1.8,-.72,gz+z)),.08,bt=K.iron)
def merlons(M,w,z,bt=K.dark,s=1.):
    x=.35
    while x<w:
        for k in range(2):bt.add(rnd.choice(K.S),M@X(x+rnd.uniform(-.02,.02),0,z+.2+k*.36),sc=(1.05*s,1.5,1.05))
        x+=1.15
for s in(-1,1):
    T=G@X(s*5.0,-.6,0)
    for k in range(4):Q=T@X(0,0,0,k*math.pi/2)@X(-1.55,-1.55,0);course_wall(Q,3.1,9.2,(lambda u,z:not(abs(u-1.55)<.16 and 6.<z<7.3)) if k==0 else None,K.dark,th=.5,rowh=.42,core=False);merlons(Q@X(0,-.18,0),3.1,9.3);[K.dark.add(rnd.choice(K.S),Q@X(.3+i*.62,-.2,9.0),sc=(.7,1.5,1.)) for i in range(5)]
    box(K.core,T,0,0,4.6,2.85,2.85,9.1)
    banner(*(T@Vector((0,-1.98,7.4))),-.30,1.25,4.3,pole=False)
    torch(*(T@Vector((-s*1.0,-1.85,4.2))),-.30,.75);p=G@Vector((s*3.6,-3.5,0));
merlons(G@X(-4,-1.7,gz),8,7.5);banner(*(G@Vector((0,-2.0,9.1))),-.30,1.5,3.0)
lantern(*(G@Vector((0,-1.5,gz+3.1))),.8)
p=G@Vector((-4.4,-5.9,0));pillar_fire(p.x,p.y,1.6,-.3,1.);p=G@Vector((4.4,-5.9,0));pillar_fire(p.x,p.y,1.6,-.3,1.)
# curtain walls
for s,l in((-1,17),(1,16)):
    Q=G@(X(-6.5-l,.2,0) if s<0 else X(6.5,.2,0));course_wall(Q,l,6.8,None,K.dark,th=.5,rowh=.42);merlons(Q@X(0,-.1,0),l,6.8)
    for i in range(int(l/.62)):K.dark.add(rnd.choice(K.S),Q@X(.3+i*.62,-.22,6.5),sc=(.8,1.4,.8))
    for i in range(3):torch(*(Q@Vector((l*(i+.5)/3,-.3,3.6))),-.30,.5)
# houses
house(-17.6,5.4,1.16,8.5,7,2.9,2.9,3.6,.5,winf=[(1.5,1.6,.95,1.2),(6.6,1.6,1.1,1.2)],door=4.1,chim=(2.6,1.4,3.0))
house(-15.6,15.8,.62,7.5,6,2.7,2.6,3.4,.45,door=3.6,chim=(-2.,.8,2.8),ridge='y')
house(-6.6,18.4,.1,6.5,5,2.6,2.4,3.0,.4,door=3.2)
house(18.6,10.8,-1.05,8,6.5,3.3,2.6,3.3,.4,winf=[(1.6,1.6,.9,1.2),(6.3,1.6,.9,1.2)],door=4.,chim=(1.,1.,2.6))
# foreground roof, lower right
house(12.7,-6.6,.42,7.6,6.4,2.7,0,3.3,0,door=None,chim=(-1.9,1.2,2.7),ridge='y',winf=[(1.5,1.6,.9,1.1),(6.0,1.6,.9,1.1)])
lantern(8.6,-3.6,2.4,.3)
# smithy: open shed on posts
F=X(12.4,5.6,0,-.62);W,D=6.2,4.6
for x in(0,W/2,W):
    for y in(0,D):
        beam(F@Vector((x-W/2,y-D/2,0)),F@Vector((x-W/2,y-D/2,3.1)),.26);K.stone.add(rnd.choice(K.S),F@X(x-W/2,y-D/2,.12),sc=(.95,1.4,1.));
        for s in(-1,1):
            if abs(x+s*.8-W/2)<=W/2:beam(F@Vector((x-W/2,y-D/2,2.3)),F@Vector((x-W/2+s*.8,y-D/2,3.05)),.14)
for y in(-D/2,D/2):beam(F@Vector((-W/2-.4,y,3.15)),F@Vector((W/2+.4,y,3.15)),.26)
for x in(-W/2,0,W/2):
    beam(F@Vector((x,-D/2,3.2)),F@Vector((x,D/2,3.2)),.22);beam(F@Vector((x,0,3.2)),F@Vector((x,0,4.9)),.18)
    for s in(-1,1):beam(F@Vector((x,s*(D/2+.4),3.0)),F@Vector((x,0,5.0)),.2)
roof(F@X(-W/2-.4,-D/2,0),W+.8,D/2,3.3,1.75,.5);roof(F@X(W/2+.4,D/2,0,math.pi),W+.8,D/2,3.3,1.75,.5);beam(F@Vector((-W/2-.5,0,5.2)),F@Vector((W/2+.5,0,5.2)),.2)
fg=F@X(1.3,.9,0)
for k in range(4):course_wall(fg@X(0,0,0,k*math.pi/2)@X(-.75,-.75,0),1.5,1.0,th=.3,rowh=.3)
box(K.core,fg,0,0,.45,1.3,1.3,.9)
p=fg@Vector((0,0,.95));bowl(p.x,p.y,p.z-.12,1.5,1.5)
K.iron.add(stone((.75,.24,.2),8,.004,2,.03,5),F@X(-.9,-.6,.95,.3));K.iron.add(lathe([(.17,.55),(.11,.7),(.12,.86),(0,.86)],14),F@X(-.9,-.6,0));K.wood.add(lathe([(.33,0),(.31,.3),(.30,.55),(0,.55)],24),F@X(-.9,-.6,0));K.block.append(('circ',*(F@Vector((-.9,-.6,0))).xy,.5))
q=F@Vector((-2.2,1.0,0));barrel(q.x,q.y);q=F@Vector((2.6,-1.2,0));barrel(q.x,q.y);q=F@Vector((-2.,-1.9,0));crate(q.x,q.y,.3,.8)
for i in range(7):beam(F@Vector((-2.9+i*.12,2.0,0)),F@Vector((-2.8+i*.15,2.25,1.7+rnd.uniform(0,.5))),.035,bt=K.iron)
K.block.append(('box',*(fg@Vector((0,0,0))).xy,-.62,1.7,1.7))
pole(8.6,6.4,4.2);banner(8.6,6.24,3.9,-.1,.9,2.7)
# right: stone counter with fire, lower wall
pillar_fire(16.6,1.8,1.3,.2,1.)
W1=X(9.4,1.7,0,-.12);course_wall(W1,3.6,.95,None,th=.5);box(K.dark,W1,1.8,.05,1.0,3.8,.7,.16);K.block.append(('box',11.2,1.6,-.12,3.8,.8))
for a,b in((9.9,2.6),(10.8,2.9)):barrel(a,b,.95)
# market stall, lower left
Mk=X(-10.9,-1.9,0,.40)
for x in(-2,2):
    for y,h in((-1.3,2.35),(1.3,3.0)):beam(Mk@Vector((x,y,0)),Mk@Vector((x,y,h)),.15)
for y,h in((-1.3,2.35),(1.3,3.0)):beam(Mk@Vector((-2.2,y,h)),Mk@Vector((2.2,y,h)),.13)
nu,nv=60,40;u,v=np.meshgrid(np.linspace(-1,1,nu),np.linspace(-1,1,nv));sg=-.20*(1-u**2)*(1-v**2)-.05*np.abs(np.sin(u*np.pi*2.))*(1-v*.5)+.03*fbm(np.stack([u.ravel()*4,v.ravel()*4,u.ravel()*0],1),3).reshape(u.shape);z=2.72+v*.36+sg;y=v*1.75;edge=np.maximum(0,-v-.86)*7;z=z-edge*(.42+.10*np.abs(np.sin(u*14)));y=y+edge*.18
i=np.arange((nv-1)*nu).reshape(nv-1,nu)[:,:-1].ravel();K.red.add((np.stack([(u*2.35).ravel(),y.ravel(),z.ravel()],1),np.stack([i,i+1,i+nu+1,i+nu],1)),Mk)
for i in range(7):board(Mk@Vector((-2,-1.1+i*.16,.95)),Mk@Vector((2,-1.1+i*.16,.95)),.155,.05)
for i in range(18):board(Mk@Vector((-1.95+i*.23,-1.22,.05)),Mk@Vector((-1.95+i*.23,-1.22,.92)),.21,.035,roll=math.pi/2)
for i in range(40):(K.sack if i%3 else K.red).add(stone((.17,.17,.15),4,.008,1,.07,i),Mk@X(-1.7+(i%10)*.16+(i//20)*1.8,-.9+(i//10%2)*.18+rnd.uniform(-.03,.03),1.05+rnd.uniform(0,.03),i))
for x in(-1.2,0,1.2):
    p=Mk@Vector((x,-.2,1.23));K.iron.add(lathe([(.10,-.2),(.16,-.05),(.12,.1),(.08,.16),(.10,.2),(0,.1)],18),X(*p))
lantern(*(Mk@Vector((1.95,-1.55,1.75))),.8);lantern(*(Mk@Vector((-.6,-.2,2.0))),.6);K.block.append(('box',-10.9,-1.9,.40,4.4,3.0))
p=Mk@Vector((2.55,-.3,3.0));banner(p.x,p.y,2.95,.40+math.pi/2,.85,1.7)
for a in((-7.9,-.2,.2,.85),(-7.7,-1.3,.5,.95),(-8.0,-3.6,.2,.9),(-9.3,-3.9,.8,1.0),(-6.9,-4.0,-.3,.8)):crate(*a,open_=rnd.random()<.45)
crate(-7.7,-1.3,.9,.7,z=.78);crate(-9.3,-3.9,.3,.75,z=.82)
for a in((-6.8,-.7),(-6.6,-2.9),(-10.4,-4.2)):barrel(*a)
barrel(-5.6,-4.4,1.,0,.5)
for a in((-7.1,-2.1),(-6.6,-1.9),(-8.2,-4.6)):sack(*a)
# scatter round the edges
for a in((-12.4,2.3),(-12.6,3.2),(-13.1,8.8),(13.9,8.3),(-2.9,14.6),(-11.9,12.4),(14.3,-1.4),(3.2,16.2)):barrel(*a)
for a in((-12.0,8.9,.4),(-11.4,13.3,.7),(-1.9,14.9,.2),(13.4,-.4,.4),(8.2,12.5,.3),(-10.,14.9,.1),(9.2,11.7,.7)):crate(*a,rnd.uniform(.7,.95),open_=rnd.random()<.5)
for a in((-12.4,9.7),(-10.8,12.6),(12.7,-1.3),(-9.2,14.4),(8.9,13.4),(7.4,12.9)):sack(*a)
pillar_fire(-12.2,10.6,1.5,.3,.9);pillar_fire(1.2,15.4,1.4,0,.9);pillar_fire(-9.6,16.4,1.3,0,.7)
fence([(-13.4,-.3),(-11.2,.3)]);fence([(9.2,-1.2),(8.0,-2.4)]);fence([(-15,11.3),(-12.6,12.)])
# stalls at the back
for bx,by,yw in((4.4,17.0,-.1),(-1.8,16.9,.1)):
    Q=X(bx,by,0,yw)
    for x in(-1.2,1.2):
        for y,h in((-.8,2.),(.8,2.5)):beam(Q@Vector((x,y,0)),Q@Vector((x,y,h)),.12)
    for i in range(12):board(Q@Vector((-1.4+i*.255,-1.05,1.95)),Q@Vector((-1.4+i*.255,1.0,2.6)),.25,.04)
    for i in range(4):board(Q@Vector((-1.2,-.7+i*.2,.9)),Q@Vector((1.2,-.7+i*.2,.9)),.19,.05)
    for i in range(10):board(Q@Vector((-1.1+i*.245,-.78,0)),Q@Vector((-1.1+i*.245,-.78,.9)),.23,.04,roll=math.pi/2)
    lantern(*(Q@Vector((.4,-.6,1.7))),.8);K.block.append(('box',bx,by,yw,2.6,1.9))
# cart
C=X(5.6,13.6,0,.5)
for i in range(7):board(C@Vector((-1.2,-.6+i*.2,.85)),C@Vector((1.2,-.6+i*.2,.85)),.19,.05)
for s in(-1,1):
    board(C@Vector((-1.2,s*.68,1.1)),C@Vector((1.2,s*.68,1.1)),.4,.05,roll=math.pi/2);beam(C@Vector((1.1,s*.4,.8)),C@Vector((2.8,s*.4,.2)),.09)
    th=np.linspace(0,2*np.pi,33);K.wood.add(tube(np.stack([.62*np.cos(th),th*0+s*.85,.62+.62*np.sin(th)],1),.055,8,cap=False),C)
    for i in range(8):a=i*math.pi/4;beam(C@Vector((0,s*.85,.62)),C@Vector((.6*math.cos(a),s*.85,.62+.6*math.sin(a))),.055)
for i in range(4):q=C@Vector((-.8+i*.45,rnd.uniform(-.2,.2),0));sack(q.x,q.y,.88,.9)
K.block.append(('box',5.6,13.6,.5,2.6,1.9))
for _ in range(70):
    a=rnd.choice(K.block);x,y=a[1],a[2];r=(a[3] if a[0]=='circ' else max(a[4],a[5])*.55);t=rnd.uniform(0,6.3);x+=math.cos(t)*r*1.08;y+=math.sin(t)*r*1.08;grass(x,y,.35,rnd.randint(8,30),.3)
    if rnd.random()<.4:rubble(x,y,.4,3,s=(.06,.2))
# ================= ground
def paving():
    from scipy.spatial import cKDTree
    st=A.step;xs=np.arange(-26,26,st);ys=np.arange(-14,24,st);gx,gy=np.meshgrid(xs,ys);P=np.stack([gx.ravel(),gy.ravel()],1);O=np.zeros(len(P))
    r=np.random.default_rng(4);c=.285;I,J=np.meshgrid(np.arange(-96,96),np.arange(-60,100));pt=np.stack([(I+.5*(J%2)).ravel()*c*1.18,J.ravel()*c*.86],1)+r.uniform(-.085,.085,(I.size,2));sc=r.uniform(.78,1.22,len(pt))
    w=np.stack([vn(np.stack([P[:,0]*1.6,P[:,1]*1.6,O],1),3),vn(np.stack([P[:,0]*1.6,P[:,1]*1.6,O],1),4)],1)*.05+np.stack([vn(np.stack([P[:,0]*9,P[:,1]*9,O],1),5),vn(np.stack([P[:,0]*9,P[:,1]*9,O],1),6)],1)*.018
    d,i=cKDTree(pt).query(P+w,k=2,workers=4);e=(d[:,1]-d[:,0])/2;e=np.maximum(0,e-.013);cell=i[:,0]
    dome=np.minimum(1,e/.040);dome=1-(1-dome)**3.4;hh=r.uniform(-.012,.012,len(pt))[cell];tl=r.normal(size=(len(pt),2))*.07;dl=P-pt[cell]
    q=np.stack([P[:,0],P[:,1],O],1)
    big=fbm(q*.16+3,3,8)*.10+fbm(q*.45,3,9)*.055
    mud=fbm(q*.22+40,4,12);far=np.clip((np.abs(P[:,0])-13)/4,0,1)+np.clip((-P[:,1]-6)/4,0,1)
    mudh=-.035+np.clip(mud*.13+.012+.05*far,-.04,.09)+fbm(q*7,4,13)*.014
    st_h=dome*(.034+hh+(dl*tl[cell]).sum(1))+fbm(q*6,4,14)*.010*dome+fbm(q*2.4,2,16)*.012-.03
    h=np.maximum(st_h,mudh);ism=(mudh>st_h)
    z=big+h;water=big*0-.052+fbm(q*.1,2,20)*.02;pud=z<water;z=np.where(pud,water,z)
    m=bpy.data.meshes.new('ground');n,k=len(ys),len(xs);m.vertices.add(n*k);m.vertices.foreach_set('co',np.stack([P[:,0],P[:,1],z],1).astype(np.float32).ravel());ii=np.arange((n-1)*k).reshape(n-1,k)[:,:-1].ravel();f=np.stack([ii,ii+1,ii+k+1,ii+k],1);m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.astype(np.int32).ravel());m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype=np.int32));m.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    for nme,val in(('rnd',r.random(len(pt))[cell]),('mud',ism.astype(float)),('pud',np.clip((water+.012-z)/.012,0,1)*1.0),('gap',1-dome)):a=m.attributes.new(nme,'FLOAT','POINT');a.data.foreach_set('value',val.astype(np.float32))
    m.update(calc_edges=True);o=bpy.data.objects.new('ground',m);S.collection.objects.link(o)
    G=mat('cobble',(.021,.020,.019),(.066,.061,.055),.6,5,.5,.85,edge=.25,moss=.15,wetr=.16,bdist=.012);t=G.node_tree;N,L=t.nodes,t.links;p=N['Principled BSDF']
    def at(n):a=N.new('ShaderNodeAttribute');a.attribute_name=n;return a.outputs['Fac']
    def mx(f,a,b,ty='RGBA'):
        n=N.new('ShaderNodeMix');n.data_type=ty;j=(6,7,2) if ty=='RGBA' else (2,3,0);L.new(f,n.inputs[0])
        for q,s in((a,j[0]),(b,j[1])):
            if isinstance(q,(tuple,float)):n.inputs[s].default_value=q
            else:L.new(q,n.inputs[s])
        return n.outputs[j[2]]
    c0=p.inputs['Base Color'].links[0].from_socket;r0=p.inputs['Roughness'].links[0].from_socket
    c1=mx(at('mud'),c0,(.026,.021,.016,1));c1=mx(at('gap'),c1,(.012,.011,.010,1)) if 0 else c1;c1=mx(at('pud'),c1,(.008,.008,.009,1));L.new(c1,p.inputs['Base Color'])
    r1=mx(at('mud'),r0,.38,'FLOAT');r1=mx(at('pud'),r1,.045,'FLOAT');L.new(r1,p.inputs['Roughness']);ao=[n for n in N if n.bl_idname=='ShaderNodeOutputAOV'][0].inputs[0].links[0].from_node;L.new(r1,ao.inputs[0])
    m.materials.append(G);print('ground',len(f))
paving()
# fallen leaves
n=2600;a=R.uniform(0,6.3,n);q=np.abs(R.normal(size=n))*5.2;c=np.stack([TX+np.cos(a)*q,TY-1+np.sin(a)*q,np.full(n,.07)],1);c=c[(c[:,1]>-12)];n=len(c);a=R.normal(size=(n,3));a[:,2]*=.12;a/=np.linalg.norm(a,axis=1,keepdims=True);b=np.cross(a,[0,0,1.]);l=R.uniform(.09,.17,n)[:,None];K.leaf.add((np.stack([c,c+a*l*.5+b*l*.4,c+a*l,c+a*l*.5-b*l*.4],1).reshape(-1,3),np.arange(n*4).reshape(n,4)))
# cliffs and far keep
def cliff(x0,x1,y,h,seed,base=0):
    nu,nv=int((x1-x0)/.16),int(h/.16);u,v=np.meshgrid(np.linspace(x0,x1,nu),np.linspace(0,h,nv));q=np.stack([u.ravel()*.13,v.ravel()*.05,u.ravel()*0],1);cr=1-np.abs(fbm(q,5,seed));c2=1-np.abs(fbm(q*np.array([4,2.2,1]),4,seed+5));y0=y-cr*5-c2*1.3+v.ravel()*.22+fbm(q*22,3,seed+9)*.12;top=h*(.72+.28*fbm(np.stack([u.ravel()*.09,u.ravel()*0,u.ravel()*0],1),4,seed+3));zz=np.minimum(v.ravel(),top)
    i=np.arange((nv-1)*nu).reshape(nv-1,nu)[:,:-1].ravel();K.cliff.add((np.stack([u.ravel(),y0,zz+base],1),np.stack([i,i+1,i+nu+1,i+nu],1)),r=.5)
cliff(-46,46,42,26,3);cliff(-60,60,64,40,8)
for x,y,w,h in((-22,52,5,24),(-14,55,4,19),(20,50,6,26),(28,54,4.5,21),(4,60,7,27)):
    for k in range(4):course_wall(X(x,y,2)@X(0,0,0,k*math.pi/2)@X(-w/2,-w/2,0),w,h,None,K.dark,th=.7,rowh=.8)
    for k in range(4):merlons(X(x,y,2)@X(0,0,0,k*math.pi/2)@X(-w/2,-w/2-.2,0),w,h,s=1)
if not A.nopeople:
    import people as PP
    MM=PP.mats();_,HQ=PP.hero(MM);PP.place(PP.posed(HQ,PP.stand(arm=25,fore=8,lean=4,twist=-10,head=(4,-8),leg=(9,-9),curl=40,wide=0)),X(1.3,1.0,.03,math.radians(166)))
    kit={k:PP.folk(MM,k,i)[1] for i,k in enumerate(('lord','widow','merchant','guard','farmer','monk'))}
    for i,(k,x,y,a) in enumerate((('lord',1.2,9.0,-10),('guard',-3.4,2.6,150),('farmer',-7.2,2.0,60),('merchant',-5.9,-1.0,115),('monk',-5.0,-.2,-70),('widow',-10.9,3.6,70),('monk',-9.6,8.6,40),('farmer',12.3,5.2,-95),('guard',4.2,12.0,-20),('guard',12.6,12.9,-60),('merchant',4.0,15.2,-10),('widow',3.0,14.3,140),('merchant',-1.8,15.3,170),('farmer',-4.9,-3.3,20),('widow',8.2,9.6,30))):
        PP.place(PP.posed(kit[k],PP.stand(arm=22+i%4*2,fore=8+14*(i%3),lean=1+i%4*2,twist=(i%5-2)*5,head=(4+i%3*4,(i%5-2)*9),leg=((8,-6),(-4,6),(4,-3))[i%3],curl=22)),X(x,y,.02,math.radians(a)))
for b in B.all:b.build()
import json;json.dump(dict(fires=K.fires,wins=[(tuple(p),l,y) for p,l,y in K.wins],block=K.block),open('town.json','w'))
print('built',time.time()-t0)
# ================= light
wd=bpy.data.worlds.new('w');S.world=wd;wd.use_nodes=True;t=wd.node_tree;bg=t.nodes['Background'];tc=t.nodes.new('ShaderNodeTexCoord');sp=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(tc.outputs['Generated'],sp.inputs[0]);cr=t.nodes.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(.05,.07,.10,1);cr.color_ramp.elements[1].color=(.20,.27,.37,1);cr.color_ramp.elements[0].position=.0;cr.color_ramp.elements[1].position=.8;t.links.new(sp.outputs[2],cr.inputs[0]);t.links.new(cr.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.42
fires=bpy.data.collections.new('fire');S.collection.children.link(fires);cold=bpy.data.collections.new('cold');S.collection.children.link(cold)
def light(kind,name,loc,e,col,size,coll,rot=None):
    l=bpy.data.lights.new(name,kind);l.energy=e;l.color=col
    if kind=='AREA':l.size=size
    elif kind=='SUN':l.angle=size
    else:l.shadow_soft_size=size
    o=bpy.data.objects.new(name,l);coll.objects.link(o);o.location=loc
    if rot:o.rotation_euler=rot
    return o
sky=light('AREA','back',(3,34,24),8200,(.58,.71,1.),15,cold);sky.rotation_euler=(Vector((0,4,0))-sky.location).to_track_quat('-Z','Y').to_euler()
light('SUN','moon',(0,0,20),.42,(.55,.70,1.),.10,cold,(math.radians(-48),math.radians(16),0))
E0={'brazier':520,'torch':430,'lantern':190,'candles':170}
for x,y,z,k,e,s in K.fires:light('POINT','f',(x,y,z+.28*s+.08),E0[k]*e,(1.,.40,.115),.16 if k!='lantern' else .05,fires)
light('POINT','crown',(TX+.5,TY-3.2,3.4),330,(1.,.50,.22),.6,fires);light('POINT','crown2',(TX-3.4,TY-1.5,3.6),160,(1.,.50,.22),.6,fires)
for p,l,yw in K.wins:
    if p.y>-20:o=light('AREA','win',p,26,(1.,.42,.13),.8,fires,(math.radians(90),0,yw))
if not A.nopeople:
    ppl=bpy.data.collections.new('people');[ppl.objects.link(o) for o in S.objects if o.name.startswith('ch_')]
    for nm,loc,e,col,sz in(('hrim',(5.5,8.5,8.5),950,(.62,.76,1.),2.5),('hkey',(-6.5,-3.5,6.5),420,(1.,.74,.50),2.5),('hfill',(4,-9,9),330,(.72,.82,1.),4)):
        o=light('AREA',nm,loc,e,col,sz,cold);o.rotation_euler=(Vector((1.,1.5,1.))-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.light_linking.receiver_collection=ppl
# ================= camera
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);S.collection.objects.link(co);S.camera=co;co.location=(.4,-17.2,12.9);co.rotation_euler=(math.radians(90-27.),0,0);c.sensor_fit='HORIZONTAL';c.angle=2*math.atan(.625);c.clip_end=300
S.render.engine='CYCLES';C=S.cycles;C.samples=A.spp;C.use_adaptive_sampling=True;C.adaptive_threshold=.03;C.use_denoising=True;C.denoiser='OPENIMAGEDENOISE';C.max_bounces=5;C.diffuse_bounces=3;C.glossy_bounces=3;C.transmission_bounces=2;C.transparent_max_bounces=4;C.caustics_reflective=False;C.caustics_refractive=False;C.sample_clamp_indirect=4;C.sample_clamp_direct=30;S.render.use_persistent_data=False
S.render.resolution_x=A.w;S.render.resolution_y=A.h;S.view_settings.view_transform='Raw'
V=S.view_layers[0];V.use_pass_z=True;V.use_pass_normal=True;V.use_pass_diffuse_color=True;a=V.aovs.add();a.name='mask';a.type='COLOR'
S.render.image_settings.media_type='MULTI_LAYER_IMAGE';S.render.image_settings.file_format='OPEN_EXR_MULTILAYER';S.render.image_settings.color_depth='32'
if A.crop:
    q=[float(z) for z in A.crop.split(',')];S.render.use_border=True;S.render.use_crop_to_border=True;S.render.border_min_x,S.render.border_min_y,S.render.border_max_x,S.render.border_max_y=q
if A.blend:bpy.ops.wm.save_as_mainfile(filepath=A.blend)
S.render.filepath=os.path.join(HERE,A.out+'.exr');bpy.ops.render.render(write_still=True);print('done',time.time()-t0)
