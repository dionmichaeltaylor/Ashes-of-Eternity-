import json,re,os,numpy as np,math
HERE=os.path.dirname(os.path.abspath(__file__))
D=os.environ.get('MAKEHUMAN',os.path.join(HERE,'..','mh'))+'/makehuman/data/'
def tgt(p,n):
    o=np.zeros((n,3))
    for l in open(D+'targets/'+p):
        if l[0] in'#\n':continue
        a=l.split();o[int(a[0])]=[float(x) for x in a[1:4]]
    return o
_c={}
def base():
    if _c:return _c
    V=[];F=[];G=[];g=''
    for l in open(D+'3dobjs/base.obj'):
        if l[:2]=='v ':V.append([float(x) for x in l.split()[1:4]])
        elif l[:2]=='g ':g=l.split()[1]
        elif l[:2]=='f ':q=[int(x.split('/')[0])-1 for x in l.split()[1:]];F.append(q if len(q)==4 else q+[q[2]]);G.append(g)
    _c.update(V=np.array(V),F=np.array(F),G=np.array(G));return _c
RIG=json.load(open(D+'rigs/default.mhskel'));WT=json.load(open(D+'rigs/default_weights.mhw'))['weights']
KEEP={'root','spine04','spine02','spine01','neck01','head','clavicle.L','clavicle.R','upperarm01.L','upperarm01.R','lowerarm01.L','lowerarm01.R','wrist.L','wrist.R','upperleg01.L','upperleg01.R','lowerleg01.L','lowerleg01.R','foot.L','foot.R','toe1-1.L','toe1-1.R'}|{f'finger{i}-{j}.{s}' for i in range(1,6) for j in(1,2,3) for s in'LR'}
def top(b):
    while b not in KEEP:b=RIG['bones'][b]['parent']
    return b
BN=[];
def _o(b):
    if b in BN:return
    p=RIG['bones'][b]['parent']
    if p:_o(top(p))
    BN.append(b)
for b in sorted(KEEP):_o(b)
PA=[(-1 if not RIG['bones'][b]['parent'] else BN.index(top(RIG['bones'][b]['parent']))) for b in BN]
class Body:
    def __init__(s,mix,height=1.85,face=()):
        b=base();n=len(b['V']);v=b['V'].copy()
        for p,w in list(mix.items())+list(face):v+=w*tgt(p,n)
        s.F=b['F'];s.G=b['G'];v=np.stack([v[:,0],-v[:,2],v[:,1]],1)
        bv=np.unique(s.F[s.G=='body']);lo,hi=v[bv,2].min(),v[bv,2].max();v[:,2]-=lo;v*=height/(hi-lo);s.V=v
        s.H=np.array([v[RIG['joints'][RIG['bones'][x]['head']]].mean(0) for x in BN])
        W=np.zeros((n,len(BN)))
        for k,l in WT.items():
            j=BN.index(top(k))
            for i,w in l:W[i,j]+=w
        t=W.sum(1,keepdims=True);s.W=np.where(t>0,W/np.maximum(t,1e-9),0);s.has=t[:,0]>0
        s.body=s.F[s.G=='body'];s.dom=s.W.argmax(1)
    def j(s,n):return s.H[BN.index(n)]
    def region(s,pred,group='body'):
        f=s.F[s.G==group];m=pred(s.V,s.W);f=f[m[f].all(1)];u,i=np.unique(f,return_inverse=True);return s.V[u].copy(),i.reshape(-1,4),s.W[u].copy()
def nrm(v,f):
    n=np.zeros_like(v);c=np.cross(v[f[:,2]]-v[f[:,0]],v[f[:,3]]-v[f[:,1]]);tri=f[:,2]==f[:,3];c[tri]=np.cross(v[f[tri,1]]-v[f[tri,0]],v[f[tri,2]]-v[f[tri,0]])
    for k in range(4):np.add.at(n,f[:,k],c)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def smooth(v,f,k=5,l=.5,keep=None):
    from scipy.sparse import coo_matrix
    a=np.concatenate([f[:,0],f[:,1],f[:,2],f[:,3]]);b=np.concatenate([f[:,1],f[:,2],f[:,3],f[:,0]]);q=a!=b;a,b=a[q],b[q];n=len(v);M=coo_matrix((np.ones(2*len(a)),(np.r_[a,b],np.r_[b,a])),(n,n)).tocsr();M.data[:]=1;d=np.asarray(M.sum(1)).ravel();v=v.copy()
    for _ in range(k):
        w=M@v/np.maximum(d,1)[:,None];w=v+l*(w-v)
        if keep is not None:w[keep]=v[keep]
        v=w
    return v
def rot(ax,a):
    ax=np.array(ax,float);ax/=np.linalg.norm(ax);c,s=math.cos(a),math.sin(a);x,y,z=ax;return np.array([[c+x*x*(1-c),x*y*(1-c)-z*s,x*z*(1-c)+y*s],[y*x*(1-c)+z*s,c+y*y*(1-c),y*z*(1-c)-x*s],[z*x*(1-c)-y*s,z*y*(1-c)+x*s,c+z*z*(1-c)]])
def euler(x=0,y=0,z=0):return rot((0,0,1),math.radians(z))@rot((0,1,0),math.radians(y))@rot((1,0,0),math.radians(x))
def bones(B,pose,root=(0,0,0)):
    """pose: bone -> world-axis rotation matrix, inherited down the chain"""
    n=len(BN);RR=[None]*n;T=[None]*n
    for i in range(n):
        l=pose.get(BN[i],np.eye(3));p=PA[i]
        if p<0:RR[i]=l;T[i]=B.H[i]+np.array(root)
        else:RR[i]=RR[p]@l;T[i]=T[p]+RR[p]@(B.H[i]-B.H[p])
    return np.array(RR),np.array(T)
def skin(B,v,W,RT):
    R_,T=RT;o=np.zeros_like(v)
    for i in range(len(BN)):
        w=W[:,i:i+1]
        if w.any():o+=w*((v-B.H[i])@R_[i].T+T[i])
    return o
HERO={'macrodetails/caucasian-male-young.target':.8,'macrodetails/caucasian-male-old.target':.2,'macrodetails/universal-male-young-maxmuscle-averageweight.target':.75,'macrodetails/universal-male-young-averagemuscle-averageweight.target':.25,'macrodetails/proportions/male-young-maxmuscle-averageweight-idealproportions.target':.7}
