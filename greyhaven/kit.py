from lib import *
def setup_mats():
    g=globals()
    g['STONE']=mat('stone',(.075,.072,.068),(.16,.15,.135),.82,2.6,.55,.55,moss=.5)
    g['DARK']=mat('darkstone',(.030,.031,.034),(.075,.074,.074),.8,2.2,.6,.6,moss=.35)
    g['CORE']=mat('mortar',(.018,.017,.016),(.035,.032,.028),.95,5,.8,.2,edge=0)
    g['WOOD']=mat('wood',(.030,.019,.012),(.085,.056,.034),.75,3,.5,.45,streak=(1,1,1),edge=.5)
    g['PLANK']=mat('plank',(.055,.035,.021),(.14,.092,.055),.78,4,.5,.4,edge=.5)
    g['SHING']=mat('shingle',(.020,.019,.020),(.060,.053,.050),.7,4,.5,.75,moss=.55,edge=.5,wetr=.2)
    g['PLAST']=mat('plaster',(.115,.098,.076),(.22,.19,.15),.9,1.4,.5,.25,edge=.1)
    g['IRON']=mat('iron',(.016,.016,.018),(.06,.055,.052),.5,8,.35,.4,metal=.85,edge=.9)
    g['RED']=mat('redcloth',(.085,.008,.006),(.17,.018,.012),.88,2.5,.3,.3,edge=.1,trans=.25,fine=160)
    g['GOLD']=mat('thread',(.20,.125,.045),(.34,.22,.085),.6,20,.3,.2,edge=0,fine=200)
    g['SACK']=mat('sack',(.10,.077,.047),(.19,.15,.095),.92,6,.5,.3,fine=130)
    g['BARK']=mat('bark',(.038,.029,.023),(.115,.090,.070),.85,5,.9,.45,moss=.5,edge=.6,bdist=.05)
    g['LEAF']=mat('leaf',(.14,.014,.009),(.29,.046,.020),.6,1.2,.1,.3,edge=0,trans=.45)
    g['GRASS']=mat('grass',(.045,.050,.018),(.12,.105,.040),.8,2,.1,.2,edge=0,trans=.35)
    g['GLOW']=mat('window',(.3,.1,.02),(.5,.2,.05),.4,5,.1,0,edge=0,emit=((1.,.24,.045),(1.,.52,.18),3.2),fine=9)
    g['COAL']=mat('coal',(.02,.01,.01),(.1,.02,.01),.9,14,.6,0,edge=0,emit=((.5,.02,.0),(1.,.30,.05),22.))
    g['CANDLE']=mat('wax',(.45,.33,.2),(.6,.46,.3),.5,6,.1,0,edge=0,emit=((1.,.4,.1),(1.,.5,.16),2.5))
    g['CLIFF']=mat('cliff',(.022,.024,.028),(.070,.070,.073),.85,.5,1.,.5,moss=.2,edge=.6,fine=6,bdist=.25)
class K:pass
def batches():
    for n,m in dict(stone=STONE,dark=DARK,core=CORE,wood=WOOD,plank=PLANK,shing=SHING,plast=PLAST,iron=IRON,red=RED,gold=GOLD,sack=SACK,bark=BARK,leaf=LEAF,grass=GRASS,glow=GLOW,coal=COAL,candle=CANDLE,cliff=CLIFF).items(): setattr(K,n,B(n,m,smooth=True))
    K.S=[stone((.6,.36,.36),7,.018,6,.04,i) for i in range(14)];K.V=[stone((.34,.5,.62),7,.018,5,.04,50+i) for i in range(6)]
    K.P=[plank(1,.2,.05,i) for i in range(10)];K.BM=[plank(1,.24,.24,20+i,wob=.018) for i in range(10)];K.SH=[plank(.42,.24,.028,40+i,wob=.010) for i in range(12)]
    K.fires=[];K.wins=[];K.block=[]
def fire(x,y,z,kind='brazier',e=1.,s=1.):K.fires.append((x,y,z,kind,e,s))
def beam(a,b,w=.24,t=None,bt=None,roll=0):
    M,l=along(a,b,roll);t=t or w;p=rnd.choice(K.BM);(bt or K.wood).add(p,M,sc=(l,w/.24,t/.24))
def board(a,b,w=.2,t=.05,bt=None,roll=0):
    M,l=along(a,b,roll);(bt or K.plank).add(rnd.choice(K.P),M,sc=(l,w/.2,t/.05))
def box(bt,M,cx,cy,cz,sx,sy,sz):
    v,f=grid_cube(2);bt.add((v*np.array([sx,sy,sz])/2+np.array([cx,cy,cz]),f),M)
def course_wall(M,w,h,mask=None,bt=None,th=.36,rowh=.34,core=True,zf=0,batter=0):
    """stones on the -y face of a wall lying on local x, 0..w, 0..h"""
    bt=bt or K.stone;z=0
    while z<h-.08:
        rh=min(rowh*rnd.uniform(.82,1.2),h-z);x=-rnd.uniform(0,.3)
        while x<w:
            l=rnd.uniform(.38,.85);x1=min(x+l,w);x0=max(x,0)
            if x1-x0>.1 and (mask is None or mask((x0+x1)/2,z+rh/2)):
                y=rnd.uniform(-.035,.03)+batter*(z/h)
                bt.add(rnd.choice(K.S),M@X((x0+x1)/2,y,z+rh/2+zf,rnd.uniform(-.02,.02),rnd.uniform(-.015,.015),rnd.choice((0,math.pi))),sc=((x1-x0)/.6*.97,th/.36,rh/.36*.96))
            x=x1
        z+=rh
    if core and mask is None: box(K.core,M,w/2,.12+batter/2,h/2,w,.3,h)
def window(M,x,z,w=.8,h=1.1,arch=False,lit=1.):
    box(K.glow if lit else K.core,M,x,.02,z,w,.03,h)
    for a,b in(((x-w/2,z-h/2),(x-w/2,z+h/2)),((x+w/2,z-h/2),(x+w/2,z+h/2)),((x-w/2-.1,z-h/2),(x+w/2+.1,z-h/2)),((x-w/2-.1,z+h/2),(x+w/2+.1,z+h/2))):beam(M@Vector((a[0],-.06,a[1])),M@Vector((b[0],-.06,b[1])),.12)
    n=3
    for i in range(1,n):beam(M@Vector((x-w/2+w*i/n,-.02,z-h/2)),M@Vector((x-w/2+w*i/n,-.02,z+h/2)),.035)
    for i in range(1,4):beam(M@Vector((x-w/2,-.02,z-h/2+h*i/4)),M@Vector((x+w/2,-.02,z-h/2+h*i/4)),.035)
    if lit:K.wins.append((M@Vector((x,-.45,z)),lit,math.atan2(M[1][0],M[0][0])))
def roof(M,w,run,z0,rise,over=.45,sag=.12):
    """one slope: eave along local x at y=-over, climbs to y=run"""
    L=math.hypot(run,rise);t=math.atan2(rise,run);n=int((L+over)/.24);box_y=(run-over)/2
    v,f=grid_cube(16);v=v*np.array([w,L+over,.1])/2;v[:,2]-=sag*np.sin(np.pi*np.clip(v[:,0]/w+.5,0,1))+.03;K.core.add((v,f),M@X(w/2,(run)/2-over*math.cos(t)/2,z0+rise/2-over*math.sin(t)/2-.05,0,0,t))
    for r in range(n):
        x=-rnd.uniform(0,.25)
        while x<w:
            b=rnd.uniform(.17,.30)
            if rnd.random()>.012:
                d=r*.24-over;sg=-sag*math.sin(math.pi*min(max(x/w,0),1))
                K.shing.add(rnd.choice(K.SH),M@X(x+b/2,d*math.cos(t),z0+d*math.sin(t)+.05+sg,0,0,t-.09+rnd.uniform(-.04,.04))@X(0,0,0,math.pi/2+rnd.uniform(-.05,.05)),sc=(1.05,b/.24*.95,rnd.uniform(.8,1.5)))
            x+=b
def house(x,y,yaw,w,d,h1,h2,rise,jet=.35,winf=None,door=None,chim=None,lit=1.,plaster=True,sides=(1,1,1),ridge='x'):
    """front is local -y.  w along x, d along y"""
    M=X(x,y,0,yaw);faces=[(M@X(-w/2,-d/2,0),w,'f'),(M@X(w/2,-d/2,0,math.pi/2),d,'r'),(M@X(-w/2,d/2,0,-math.pi/2),d,'l')]
    box(K.core,M,0,0,(h1+h2)/2,w-.25,d-.25,h1+h2)
    for F,l,k in faces:
        if k=='r' and not sides[1] or k=='l' and not sides[2]:continue
        dx=door if k=='f' else None;ws=[]
        if k=='f':ws=winf or [(w*.25,1.6,.8,1.),(w*.75,1.6,.8,1.)]
        elif l>3.5:ws=[(l*.5,1.6,.75,1.)]
        def mk(u,z):
            if dx is not None and abs(u-dx)<.75 and z<2.3:return False
            return not any(abs(u-a)<c/2+.12 and abs(z-b)<e/2+.12 for a,b,c,e in ws)
        course_wall(F,l,h1,mk);
        for a,b,c,e in ws:window(F,a,b,c,e,lit=lit)
        if dx is not None:
            for i in range(6):board(F@Vector((dx-.55+i*.22,-.02,0)),F@Vector((dx-.55+i*.22,-.02,2.1)),.21,.06,roll=math.pi/2)
            for q in(-.72,.72):beam(F@Vector((dx+q,-.12,0)),F@Vector((dx+q,-.12,2.35)),.2)
            beam(F@Vector((dx-.95,-.14,2.35)),F@Vector((dx+.95,-.14,2.35)),.26)
            for zz in(.5,1.6):beam(F@Vector((dx-.6,-.08,zz)),F@Vector((dx+.5,-.08,zz)),.07,.03,K.iron)
        if h2<=0:continue
        # upper storey, stepped out
        G=F@X(0,-jet if k=='f' else -.12,h1);box(K.plast if plaster else K.plank,G,l/2,.12,h2/2,l,.12,h2)
        def bm(a,b,t=.2):beam(G@Vector((a[0],0,a[1])),G@Vector((b[0],0,b[1])),t)
        bm((-.15,.05),(l+.15,.05),.28);bm((-.1,h2),(l+.1,h2),.24);n=max(2,round(l/1.35));ux=[l*i/n for i in range(n+1)]
        for u in ux:bm((u,0),(u,h2),.2)
        bm((0,h2*.52),(l,h2*.52),.14)
        for i in range(n):
            a,b=ux[i],ux[i+1]
            if i%2==1 and h2>1.8:window(G,(a+b)/2,h2*.6,min(.85,b-a-.35),h2*.5,lit=lit)
            elif i%2==0:bm((a,.1),(b,h2*.5),.13);
            if i%2==0 and rnd.random()<.6:bm((b,h2*.52),(a,h2),.12)
        if k=='f':
            u=.2
            while u<l:beam(F@Vector((u,.2,h1-.1)),F@Vector((u,-jet-.15,h1-.1)),.17);u+=.7
    H=h1+max(h2,0);j=jet if h2>0 else 0
    if ridge=='x':
        roof(M@X(-w/2-.4,-d/2-j,0),w+.8,d/2+j,H,rise);roof(M@X(w/2+.4,d/2,0,math.pi),w+.8,d/2,H,rise)
        for s in(-1,1):
            q=M@X(s*(w/2+.02),0,H);v=np.array([[0,-d/2-j,0],[0,d/2,0],[0,0,rise],[0,0,rise]]);K.plast.add((v if s>0 else v[[1,0,2,3]],np.array([[0,1,2,2]])),q)
            for a,b in(((-d/2-j-.4,-.3),(0,rise+.05)),((d/2+.4,-.3),(0,rise+.05)),((0,0),(0,rise)),((-d/4,0),(-d/4,rise*.5)),((d/4,0),(d/4,rise*.5)),((-d/2,.02),(d/2,.02))):beam(q@Vector((s*(.4 if a[0]!=b[0] and a[1]<0 else .05),a[0],a[1])),q@Vector((s*(.4 if a[0]!=b[0] and a[1]<0 else .05),b[0],b[1])),.2)
        beam(M@Vector((-w/2-.45,0,H+rise+.08)),M@Vector((w/2+.45,0,H+rise+.08)),.2)
    else:
        roof(M@X(-w/2,d/2+.4,0,-math.pi/2),d+j+.8,w/2,H,rise);roof(M@X(w/2,-d/2-j-.4,0,math.pi/2),d+j+.8,w/2,H,rise)
        q=M@X(0,-d/2-j-.02,H);v=np.array([[-w/2,0,0],[w/2,0,0],[0,0,rise],[0,0,rise]]);K.plast.add((v,np.array([[0,1,2,2]])),q)
        for a,b,o in(((-w/2-.35,-.3),(0,rise+.05),.4),((w/2+.35,-.3),(0,rise+.05),.4),((0,0),(0,rise),.05),((-w/4,0),(-w/4,rise*.5),.05),((w/4,0),(w/4,rise*.5),.05),((-w/2,0),(w/2,0),.05),((-w/4,rise*.48),(w/4,rise*.48),.05)):beam(q@Vector((a[0],-o,a[1])),q@Vector((b[0],-o,b[1])),.2)
        beam(M@Vector((0,-d/2-j-.45,H+rise+.08)),M@Vector((0,d/2+.45,H+rise+.08)),.2)
    if chim:
        cx,cy,ch=chim;C=M@X(cx,cy,H)
        for k in range(4):course_wall(C@X(0,0,0,k*math.pi/2)@X(-.45,-.45,0),.9,ch,th=.22,rowh=.26)
        box(K.dark,C,0,0,ch+.06,1.15,1.15,.16)
        for k in range(4):K.dark.add(rnd.choice(K.S),C@X(.42*math.cos(k*math.pi/2+.78),.42*math.sin(k*math.pi/2+.78),ch+.3),sc=(.4,.6,.9))
    K.block.append(('box',x,y,yaw,w+.3,d+.3))
def emblem(M,s):
    """ash tree over a broken ring, the mark of Greyhaven"""
    def st(p,w=.05,c=False):
        p=[np.array(q)*s for q in p];K.gold.add(tube([(q[0],0,q[1]) for q in p],[w*s*(1-.55*i/len(p)) for i in range(len(p))],6),M,sc=None)
    st([(0,-.62),(0,-.2),(0,.25),(0,.7)],.06)
    for k in(-1,1):
        st([(0,-.05),(k*.22,.12),(k*.42,.42)],.05);st([(0,.2),(k*.15,.36),(k*.22,.62)],.04);st([(0,-.3),(k*.2,-.5),(k*.38,-.55)],.05);st([(k*.5*math.sin(a),-.05-.52*math.cos(a)) for a in np.linspace(.75,2.4,9)],.035)
def banner(x,y,z,yaw,w=1.,h=3.,wind=.12,pole=True,torn=.35):
    M=X(x,y,z,yaw);nu,nv=22,60;u,v=np.meshgrid(np.linspace(-.5,.5,nu),np.linspace(0,1,nv));sd=rnd.randrange(999)
    edge=1-torn*(np.abs(u)*1.3*0+.5+.5*fbm(np.stack([u.ravel()*9,u.ravel()*0,u.ravel()*0+sd],1),3).reshape(u.shape))*.6-.12*(1-np.abs(u)*2)
    vv=v*edge;ph=rnd.uniform(0,6);yy=(np.sin(u*9+vv*4+ph)*.35+np.sin(u*17-vv*5+ph)*.15+np.sin(vv*5+ph)*.5)*wind*(vv**.8)
    p=np.stack([(u*w*(1-.06*vv+.03*np.sin(vv*7+ph))).ravel(),yy.ravel(),(-vv*h).ravel()],1);i=np.arange((nv-1)*nu).reshape(nv-1,nu)[:,:-1].ravel();K.red.add((p,np.stack([i,i+nu,i+nu+1,i+1],1)),M,sway=vv.ravel()*.8)
    emblem(M@X(0,-.05-wind*.35,-h*.42),w*.55)
    beam(M@Vector((-w/2-.15,0,.03)),M@Vector((w/2+.15,0,.03)),.08)
    for k in(-1,1):K.iron.add(lathe([(0,0),(.05,.02),(.06,.07),(.02,.14),(0,.22)],10),M@X(k*(w/2+.17),0,.02,0,k*math.pi/2))
def pole(x,y,h):beam((x,y,0),(x+.03,y,h),.13);K.iron.add(lathe([(0,0),(.09,.0),(.10,.1),(.03,.2),(.05,.27),(0,.55)],10),X(x,y,h))
def bowl(x,y,z,s=1.,e=1.):
    K.iron.add(lathe([(0,-.02),(.16,0),(.30,.10),(.38,.24),(.40,.26),(.36,.27),(.26,.15),(0,.10)],26),X(x,y,z),sc=(s,s,s))
    for i in range(16):
        a,b=rnd.uniform(0,6.3),rnd.uniform(0,.26);K.coal.add(stone((.15,.12,.1),3,.01,3,.02,i),X(x+math.cos(a)*b*s,y+math.sin(a)*b*s,z+.22*s,a,b),sc=(s,s,s))
    for i in range(4):
        a=i*1.7+.4;K.wood.add(rnd.choice(K.BM),X(x,y,z+.3*s,a,.35),sc=(.55*s,.28*s,.28*s))
    fire(x,y,z+.38*s,'brazier',e,s)
def pillar_fire(x,y,h=1.2,yaw=0,e=1.,s=1.):
    M=X(x,y,0,yaw);n=int(h/.3)
    for i in range(n):
        for k in range(4):K.stone.add(rnd.choice(K.S),M@X(0,0,0,k*math.pi/2+(i%2)*.0)@X(rnd.uniform(-.06,.06)+(.1 if i%2 else -.1),-.22,.15+i*.3),sc=(.95,.8,.82))
    box(K.core,M,0,0,h/2,.6,.6,h);K.dark.add(stone((1.05,1.05,.18),8,.012,7,.04,77),M@X(0,0,h+.02));K.dark.add(stone((1.1,1.1,.22),8,.014,7,.05,78),M@X(0,0,.08));bowl(x,y,h+.12,s,e);K.block.append(('circ',x,y,.62))
def torch(x,y,z,yaw=0,e=.5):
    K.iron.add(tube([(0,0,-.3),(0,-.25,-.12),(0,-.3,0)],.03,8),X(x,y,z,yaw));p=X(x,y,z,yaw)@Vector((0,-.3,.0));K.iron.add(lathe([(.03,-.2),(.06,0),(.12,.12),(.13,.14),(.05,.05)],12),X(*p));fire(p.x,p.y,p.z+.12,'torch',e,.55)
def lantern(x,y,z,e=.35):
    M=X(x,y,z,rnd.uniform(0,2))
    for a in range(4):K.iron.add(tube([(.11*math.cos(a*1.571),.11*math.sin(a*1.571),-.17),(.12*math.cos(a*1.571),.12*math.sin(a*1.571),.12)],.012,6),M)
    K.iron.add(lathe([(0,.3),(.03,.28),(.05,.2),(.17,.12),(.15,.11)],12),M);K.iron.add(lathe([(.15,-.17),(.16,-.2),(0,-.21)],12),M);K.candle.add(lathe([(.05,-.18),(.05,.02),(0,.03)],8),M);K.iron.add(tube([(0,0,.3),(0,0,.55)],.01,5),M);fire(x,y,z-.02,'lantern',e,.3)
def barrel(x,y,s=1.,z=0,lie=None):
    M=X(x,y,z,rnd.uniform(0,6)) if lie is None else X(x,y,z+.36*s,lie,math.pi/2)@X(0,0,-.5*s)
    pr=[(.33,0),(.36,.12),(.40,.3),(.42,.5),(.40,.7),(.36,.88),(.33,1.0),(.29,1.0),(.29,.95),(0,.95)];v,f=lathe([(a*s,b*s) for a,b in pr],64);a=np.arctan2(v[:,1],v[:,0]);v[:,:2]*=(1-.03*(np.abs(np.sin(a*9))<.12))[:,None];K.plank.add((v,f),M)
    for h,rr in((.1,.365),(.3,.408),(.7,.408),(.9,.365)):K.iron.add(lathe([(rr*s,h*s-.03),(rr*s+.014,h*s-.03),(rr*s+.014,h*s+.03),(rr*s,h*s+.03)],40),M)
    if lie is None and z==0:K.block.append(('circ',x,y,.42*s))
def crate(x,y,yaw,s=.8,z=0,open_=False,goods=None):
    M=X(x,y,z,yaw);h=s*.8;box(K.core,M,0,0,h*.4,s-.1,s-.1,h*.75)
    for k in range(4):
        Q=M@X(0,0,0,k*math.pi/2)
        for i in range(4):board(Q@Vector((-s/2,-s/2,h*(i+.5)/4)),Q@Vector((s/2,-s/2,h*(i+.5)/4)),h/4*.95,.035,roll=math.pi/2)
        beam(Q@Vector((-s/2,-s/2-.02,0)),Q@Vector((-s/2,-s/2-.02,h+.02)),.09)
    if not open_:
        for i in range(5):board(M@Vector((-s/2-.03,-s/2+s*(i+.5)/5,h+.02)),M@Vector((s/2+.03,-s/2+s*(i+.5)/5,h+.02)),s/5*.95,.04)
    else:
        for i in range(26):(goods or K.sack).add(stone((.17,.16,.15),4,.01,1,.07,i),M@X(rnd.uniform(-.38,.38)*s,rnd.uniform(-.38,.38)*s,h*.88+rnd.uniform(0,.08),i))
    if z==0:K.block.append(('box',x,y,yaw,s,s))
def sack(x,y,z=0,s=1.):
    v,f=grid_cube(14);p=v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),.9);p=p*np.array([.30,.24,.36])*s;p[:,2]=np.maximum(p[:,2]*(1+.0),-.27*s);sd=rnd.randrange(99);p*=(1+.13*fbm(p*4/s+sd,3))[:,None];t=np.clip((p[:,2]/s-.18)/.2,0,1);p[:,:2]*=(1-.75*t+.5*np.maximum(0,t-.8)*3)[:,None];K.sack.add((p,f),X(x,y,z+.27*s,rnd.uniform(0,6),rnd.uniform(-.15,.15)))
    if z==0:K.block.append(('circ',x,y,.32*s))
def fence(pts,h=1.):
    for a,b in zip(pts[:-1],pts[1:]):
        a=np.array(a);b=np.array(b);n=max(1,round(np.linalg.norm(b-a)/1.4))
        for i in range(n+1):
            p=a+(b-a)*i/n;beam((p[0],p[1],0),(p[0]+rnd.uniform(-.07,.07),p[1]+rnd.uniform(-.07,.07),h*rnd.uniform(.95,1.2)),.13)
        for z in(.4,.82):beam((*a,h*z),(*b,h*z+rnd.uniform(-.06,.06)),.10)
        c=(a+b)/2;K.block.append(('box',c[0],c[1],math.atan2(b[1]-a[1],b[0]-a[0]),np.linalg.norm(b-a),.25))
def grass(x,y,r,n,h=.35):
    for _ in range(n):
        a,q=rnd.uniform(0,6.3),r*math.sqrt(rnd.random());bx,by=x+math.cos(a)*q,y+math.sin(a)*q;l=h*rnd.uniform(.5,1.3);d=rnd.uniform(0,6.3);w=.012;lean=rnd.uniform(.1,.6)*l;c,s=math.cos(d),math.sin(d);t=np.linspace(0,1,5);ct=np.stack([bx+c*lean*t**2,by+s*lean*t**2,l*(t-.25*t**2)],1);sd=np.array([-s,c,0])*w;v=np.concatenate([ct-sd*(1-t)[:,None],ct+sd*(1-t)[:,None]]);i=np.arange(4);K.grass.add((v,np.stack([i,i+5,i+6,i+1],1)),sway=np.concatenate([t,t])*.5)
def rubble(x,y,r,n,bt=None,s=(.12,.45)):
    for _ in range(n):
        a,q=rnd.uniform(0,6.3),r*rnd.random();z=rnd.uniform(*s);(bt or K.stone).add(rnd.choice(K.S),X(x+math.cos(a)*q,y+math.sin(a)*q,z*.2,rnd.uniform(0,6),rnd.uniform(-.4,.4),rnd.uniform(-.4,.4)),sc=(z/.4,)*3)
def tree(x,y,z=.6,h=11,seed=3,leaves=True,rad=.95,spread=1.,lean=(0,0),limbs=5,leafn=46):
    r=np.random.default_rng(seed);tips=[]
    def bark(k):
        def g(v,c):
            d=v-c;l=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;q=np.concatenate([d/l*1.7*max(1,k*2.6),c[:,2:]*.45],1);n=fbm(q*2.2+seed,4,seed);ridge=1-np.abs(n)*1.6
            return c+d*(1+.17*ridge[:,None]-.08+.10*vn(q*.7+5)[:,None])
        return g
    def limb(p,d,l,ra,dep):
        n=max(6,int(l*5));P=[p];q=d/np.linalg.norm(d);w=r.normal(size=3);a=np.zeros(3)
        for i in range(n):
            a=.8*a+r.normal(size=3)*.13;up=np.array([0,0,.10 if dep<3 else .02]);q=q+a*.32+up*.4;q/=np.linalg.norm(q);P.append(P[-1]+q*l/n)
        P=np.array(P);t=np.linspace(0,1,len(P));rr=ra*(1-.55*t) if dep<4 else ra*(1-.9*t);K.bark.add(tube(P,rr,max(6,int(26-dep*5)),bark(ra) if dep<4 else None),r=.5,sway=(0 if dep<3 else .25))
        if dep>=3:tips.extend([(P[k],dep) for k in range(len(P)//3,len(P),2)])
        if dep==5:return
        k=[limbs,4,4,3,2][dep-1] if dep>1 else limbs
        for i in range(k):
            f=r.uniform(.45,1.) if dep>1 else r.uniform(.86,1);j=int(f*(len(P)-1));ax=P[j]-P[max(j-1,0)];ax/=np.linalg.norm(ax);an=2*math.pi*i/k+r.uniform(-.4,.4);u=np.cross(ax,[.3,.9,.1]);u/=np.linalg.norm(u);vv=np.cross(ax,u);op=r.uniform(.55,.95) if dep>1 else r.uniform(.75,1.1);nd=ax*math.cos(op)+(u*math.cos(an)+vv*math.sin(an))*math.sin(op)*spread
            if dep==1:nd[2]=max(nd[2],.38)
            limb(P[j]-ax*.02,nd,l*r.uniform(.62,.85) if dep>1 else h*.36*r.uniform(.85,1.2),ra*.45*(.62 if dep>1 else 1.05)*r.uniform(.9,1.15) if dep>1 else ra*.50*r.uniform(.8,1.15),dep+1)
    # trunk: twisted and flared
    n=46;t=np.linspace(0,1,n);H=h*.44;P=np.stack([x+lean[0]*t+.22*np.sin(t*5+1),y+lean[1]*t+.18*np.sin(t*4),z-.3+H*t],1);rr=rad*(.62+.75*np.exp(-t*7)+.12*t)
    def tw(v,c):
        d=v-c;an=np.arctan2(d[:,1],d[:,0]);tt=(c[:,2]-z)/H;fl=1+.20*np.sin(an*5+tt*4+1)*np.exp(-tt*1.4)+.12*np.sin(an*3-tt*3);d=d*fl[:,None];return bark(rad)(c+d,c)
    K.bark.add(tube(P,rr,150,tw),r=.5)
    d=np.array([lean[0]*.3,lean[1]*.3,1.]);dep=1;top=P[-1]
    for i in range(limbs):
        an=2*math.pi*i/limbs+r.uniform(-.3,.3);e=r.uniform(.40,.75);limb(top-np.array([0,0,.5]),np.array([math.cos(an)*spread,math.sin(an)*spread,e]),h*.42*r.uniform(.85,1.15),rad*.52*r.uniform(.8,1.1),2)
    for i in range(11):
        an=2*math.pi*i/11+r.uniform(-.2,.2);L=r.uniform(1.3,2.3)*rad;tt=np.linspace(0,1,16);wb=np.cumsum(r.normal(size=16)*.05);px=x+np.cos(an+wb)*(rad*.7+L*tt);py=y+np.sin(an+wb)*(rad*.7+L*tt);pz=z+1.0*rad*np.exp(-tt*4.5)-.02-.25*tt**3;K.bark.add(tube(np.stack([px,py,pz],1),rad*.34*(1-.85*tt)+.02,18,bark(.3)),r=.5)
    if leaves:
        vs=[];fs=[];k=0
        for p,dep in tips:
            if p[2]<5.6+r.uniform(-.5,.9):continue
            m=int(leafn*r.uniform(.4,1.3));c=p+r.normal(size=(m,3))*np.array([.46,.46,.30]);
            a=r.normal(size=(m,3));a[:,2]-=.7;a/=np.linalg.norm(a,axis=1,keepdims=True);b=np.cross(a,r.normal(size=(m,3)));b/=np.linalg.norm(b,axis=1,keepdims=True);nn=np.cross(a,b);l=r.uniform(.13,.25,m)[:,None];w=l*.42
            q=np.stack([c,c+a*l*.5+b*w+nn*.015,c+a*l,c+a*l*.5-b*w+nn*.015],1).reshape(-1,3);K.leaf.add((q,np.arange(m*4).reshape(m,4)),sway=1.)
    return tips
