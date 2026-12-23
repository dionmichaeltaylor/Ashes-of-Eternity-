import sys,json; from bvh import *
import os; HERE=os.path.dirname(os.path.abspath(__file__))
B=['pelvis','spine_01','spine_02','spine_03','neck_01','head','clavicle_l','upperarm_l','lowerarm_l','hand_l','clavicle_r','upperarm_r','lowerarm_r','hand_r','thigh_l','calf_l','foot_l','thigh_r','calf_r','foot_r']
S=['Hips','LowerBack','Spine','Spine1','Neck1','Head','LeftShoulder','LeftArm','LeftForeArm','LeftHand','RightShoulder','RightArm','RightForeArm','RightHand','LeftUpLeg','LeftLeg','LeftFoot','RightUpLeg','RightLeg','RightFoot']
KID={'upperarm_l':('LeftArm','LeftForeArm'),'lowerarm_l':('LeftForeArm','LeftHand'),'upperarm_r':('RightArm','RightForeArm'),'lowerarm_r':('RightForeArm','RightHand'),'thigh_l':('LeftUpLeg','LeftLeg'),'calf_l':('LeftLeg','LeftFoot'),'thigh_r':('RightUpLeg','RightLeg'),'calf_r':('RightLeg','RightFoot')}
def m2q(m):
    q=np.empty(m.shape[:-2]+(4,)); 
    for ix in np.ndindex(m.shape[:-2]):
        a=m[ix]; K=np.array([[a[0,0]-a[1,1]-a[2,2],0,0,0],[a[0,1]+a[1,0],a[1,1]-a[0,0]-a[2,2],0,0],[a[0,2]+a[2,0],a[1,2]+a[2,1],a[2,2]-a[0,0]-a[1,1],0],[a[2,1]-a[1,2],a[0,2]-a[2,0],a[1,0]-a[0,1],a.trace()]])/3
        w,v=np.linalg.eigh(K); q[ix]=v[:,-1]*(1 if v[3,-1]>=0 else -1)
    return q
cache={}
def src(n):
    if n in cache: return cache[n]
    N,P,Rr,X=load(f'{HERE}/bvh/{n}.bvh',4); ix=[N.index(s) for s in S]; T=Rr[:,0]; D=np.einsum('jfab,jcb->jfac',Rr[ix],T[ix]) # delta from T pose
    hip=X[N.index('Hips'),0,1]-X[N.index('LeftToeBase'),0,1];_=(X[N.index('LeftFoot'),0,1],X[N.index('RightFoot'),0,1]); dirs={b:(lambda v:(v/np.linalg.norm(v)))(X[N.index(k),0]-X[N.index(j),0]) for b,(j,k) in KID.items()}
    cache[n]=(D.transpose(1,0,2,3),X,N,hip,dirs); return cache[n]
def yawm(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def head(D,f): v=D[f,0]@np.array([0,0,1.]); return np.arctan2(v[0],v[2])
def norm(q): return q/np.linalg.norm(q,axis=-1,keepdims=True)
def cont(q): # keep signs continuous in time
    for f in range(1,len(q)): s=np.sign((q[f]*q[f-1]).sum(-1)); s[s==0]=1; q[f]*=s[:,None]
    return q
def smooth(q,p,k=1):
    q=cont(q.copy()); w=np.array([.25,.5,.25]) 
    for _ in range(k): q[1:-1]=.25*q[:-2]+.5*q[1:-1]+.25*q[2:]; p[1:-1]=.25*p[:-2]+.5*p[1:-1]+.25*p[2:]
    return norm(q),p
out=[];data=[]
def emit(name,q,p,meta):
    q=cont(q); off=sum(len(d) for d in data); a=np.concatenate([np.round(q*32000).reshape(len(q),-1),np.round(p*8000)],1).astype('<i2'); data.append(a.tobytes()); out.append(dict(name=name,n=len(q),off=off//2,**meta)); print(name,len(q),meta)
def feats(D,X,N,hip):
    y=np.unwrap([head(D,f) for f in range(len(D))]); r=[]
    for f in range(len(D)): r.append(np.concatenate([(yawm(-y[f])@(X[N.index(s),f]-X[0,f]))/hip for s in('LeftFoot','RightFoot','LeftLeg','RightLeg','LeftHand','RightHand','Head')]))
    return np.array(r),y
def loop(name,n,a0,a1,lo,hi,K=6,idle=False):
    D,X,N,hip,_=src(n); a1=min(a1,len(D)-1); F,y=feats(D,X,N,hip); best=(9e9,)
    for a in range(a0,a1-lo):
        for b in range(a+lo,min(a1,a+hi)+1):
            if b-2<0 or b+1>=len(D) or a<2: continue
            d=((F[a]-F[b])**2).sum()+3*(((F[a+1]-F[a-1])-(F[b+1]-F[b-1]))**2).sum()+ (0 if idle else .15*(y[a]-y[b])**2)
            if d<best[0]: best=(d,a,b)
    d,a,b=best; L=b-a; root=X[0]; tv=root[b]-root[a]; dist=np.hypot(tv[0],tv[2])/hip; th=(np.mean(y[a:b]) if idle or dist<.15 else np.arctan2(tv[0],tv[2])); fl=min(X[N.index('LeftToeBase')][a:b,1].min(),X[N.index('RightToeBase')][a:b,1].min())
    def get(f0,f1):
        fr=np.arange(f0,f1); u=(fr-a)/L; M=[yawm(-th-(0 if idle else 0)) for _ in fr]; q=m2q(np.array([M[i]@D[f] for i,f in enumerate(fr)])); p=np.array([M[i]@(root[f]-root[a]-tv*u[i]*[1,0,1]) for i,f in enumerate(fr)])/hip; p[:,1]=(root[fr,1]-fl)/hip; return q,p
    q,p=get(a,b); 
    if a-K>=1: # last K frames ease into the frames that come before the loop start
        q2,p2=get(a-K,a); 
        for i in range(K): w=(i+1)/(K+1); w=w*w*(3-2*w); j=L-K+i; s=np.sign((q[j]*q2[i]).sum(-1,keepdims=True)); q[j]=norm(q[j]*(1-w)+q2[i]*s*w); p[j]=p[j]*(1-w)+p2[i]*w
    else:
        q2,p2=get(b,min(b+K,len(D))); K=len(q2)
        for i in range(K): w=1-(i+1)/(K+1); w=w*w*(3-2*w); s=np.sign((q[i]*q2[i]).sum(-1,keepdims=True)); q[i]=norm(q[i]*(1-w)+q2[i]*s*w); p[i]=p[i]*(1-w)+p2[i]*w
    p[:,[0,2]]-=p[:,[0,2]].mean(0)
    if not idle: # phase 0: left foot furthest ahead
        fz=[(yawm(-th)@(X[N.index('LeftFoot'),f]-X[N.index('RightFoot'),f]))[2] for f in range(a,b)]; r=int(np.argmax(fz)); q=np.roll(q,-r,0); p=np.roll(p,-r,0)
    emit(name,q,p,dict(loop=1,dist=round(float(dist),3),src=n,err=round(float(d),3)))
def act(name,n,a,b,hit,air=None,drop=0):
    D,X,N,hip,_=src(n); y=np.unwrap([head(D,f) for f in range(len(D))]); th=y[hit if hit else a]; fl=np.percentile(np.minimum(X[N.index('LeftToeBase')][a:b,1],X[N.index('RightToeBase')][a:b,1]),5); fr=np.arange(a,b); M=yawm(-th); q=m2q(M@D[a:b]); p=np.array([M@(X[0,f]-X[0,a]) for f in fr])/hip; p[:,1]=(X[0,fr,1]-fl)/hip
    if drop: t=np.clip(np.arange(b-a)/13,0,1); lo=np.minimum(p[:,1],.2); p[:,1]=lo+(1-lo)*(1-t**2); p[:,[0,2]]=(p[:,[0,2]]-p[0,[0,2]])*.35
    if air: p[:,1]=np.minimum(p[:,1],air)
    q,p=smooth(q,p); emit(name,q,p,dict(hit=int((hit or a)-a),src=n))
if __name__=='__main__':
    loop('idleA','137_15',30,330,110,190,24,True); loop('idleB','137_15',560,960,110,190,24,True)
    loop('walkArms','104_41',90,330,30,90); loop('walkHunch','77_19',22,128,20,70); loop('walkDrunk','137_16',60,250,25,75); loop('walkDead','120_22',90,290,25,75)
    loop('run','16_35',2,40,18,30); loop('sprint','09_01',2,36,16,28); loop('jog','02_03',2,43,18,32); loop('walk','02_01',2,85,26,44)
    act('claw','113_13',150,186,168); act('lunge','02_05',280,322,300); act('lungeB','02_05',376,424,398); act('slam','79_01',74,112,96); act('hack','80_71',142,186,166); act('slash','02_07',72,132,96); act('cut','02_07',186,232,204); act('punch','111_19',55,95,72)
    act('fallBack','90_18',14,62,0); act('fallFwd','90_16',101,150,0,None,1); act('throw','111_33',398,440,418)
    loop('crawl','133_01',84,235,30,90); act('getup','140_01',78,204,196)
    dirs=src('02_01')[4]; O=HERE+'/../../game/t/'; open(O+'moves.bin','wb').write(b''.join(data)); json.dump(dict(bones=B,fps=30,dirs={k:[round(float(x),4) for x in v] for k,v in dirs.items()},clips=out),open(O+'moves.json','w')); print(sum(map(len,data)))
