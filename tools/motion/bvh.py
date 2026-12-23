import numpy as np,re,sys
def rot(ax,a):
    c,s=np.cos(a),np.sin(a); o=np.ones_like(a); z=np.zeros_like(a)
    m={'X':[[o,z,z],[z,c,-s],[z,s,c]],'Y':[[c,z,s],[z,o,z],[-s,z,c]],'Z':[[c,-s,z],[s,c,z],[z,z,o]]}[ax]; return np.array(m).transpose(2,0,1)
def load(f,step=4):
    L=open(f).read().split('MOTION'); N=[];P=[];O=[];C=[];st=[];
    for l in L[0].split('\n'):
        t=l.split()
        if not t: continue
        if t[0] in('ROOT','JOINT'): N.append(t[1]);P.append(st[-1] if st else -1);C.append([]);O.append(None);cur=len(N)-1
        elif t[0]=='End': N.append('End%d'%len(N));P.append(st[-1]);C.append([]);O.append(None);cur=len(N)-1
        elif t[0]=='{': st.append(cur)
        elif t[0]=='}': st.pop()
        elif t[0]=='OFFSET': O[cur]=np.array(list(map(float,t[1:])))
        elif t[0]=='CHANNELS': C[cur]=t[2:]
    D=np.array([list(map(float,l.split())) for l in L[1].strip().split('\n')[2:] if l.strip()]); D=np.vstack([D[:1],D[1::step]]); F=len(D); R=[None]*len(N);X=[None]*len(N); c=0
    for i in range(len(N)):
        r=np.tile(np.eye(3),(F,1,1)); t=np.tile(O[i],(F,1))
        for ch in C[i]:
            v=D[:,c]; c+=1
            if 'position' in ch: t=t.copy(); t[:,'XYZ'.index(ch[0])]+=v
            else: r=r@rot(ch[0],np.radians(v))
        if P[i]<0: R[i]=r;X[i]=t
        else: R[i]=R[P[i]]@r; X[i]=X[P[i]]+np.einsum('fij,fj->fi',R[P[i]],t)
    return N,P,np.array(R),np.array(X)   # joints x frames
