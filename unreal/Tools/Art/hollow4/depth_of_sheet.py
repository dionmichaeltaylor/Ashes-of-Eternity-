# Depth of a view in fine detail: the whole figure once, and parts of it from closer by, fitted to the whole.
import numpy as np,cv2,onnxruntime as ort,sys
S=ort.InferenceSession('/tmp/dp/v2s.onnx'); N=S.get_inputs()[0].name
def run(b,size=1022):
    r=cv2.resize(b,(size,size),interpolation=cv2.INTER_AREA if b.shape[0]>size else cv2.INTER_CUBIC)[...,::-1].astype('f4')/255
    r=((r-[.485,.456,.406])/[.229,.224,.225]).astype('f4').transpose(2,0,1)[None]
    return np.squeeze(S.run(None,{N:r})[0])
def fine(rgb,al,out):
    H=rgb.shape[0]; m=al>.5; g=(np.clip(rgb*1.9,0,255)*al[...,None]+128*(1-al[...,None])).astype('u1')
    base=cv2.resize(run(g),(H,H),interpolation=cv2.INTER_CUBIC); acc=np.zeros((H,H),'f4'); wt=np.zeros((H,H),'f4')
    for s in (H//2,H*5//16):
        A=np.zeros((H,H),'f4'); W=np.zeros((H,H),'f4'); st=s//2
        for y in sorted({*range(0,H-s+1,st),H-s}):
            for x in sorted({*range(0,H-s+1,st),H-s}):
                mm=m[y:y+s,x:x+s]
                if mm.mean()<.04: continue
                d=cv2.resize(run(g[y:y+s,x:x+s],770),(s,s),interpolation=cv2.INTER_CUBIC); b=base[y:y+s,x:x+s]
                k=np.stack([d[mm],np.ones(mm.sum())],1); q=np.linalg.lstsq(k,b[mm],rcond=None)[0]
                if q[0]<=0: continue
                w=np.outer(np.hanning(s+2)[1:-1],np.hanning(s+2)[1:-1]).astype('f4')+1e-4
                A[y:y+s,x:x+s]+=w*(d*q[0]+q[1]); W[y:y+s,x:x+s]+=w
        t=np.where(W>0,A/np.maximum(W,1e-6),base)
        # Only the fine part of the closer look is taken; masked blur, so that the ground behind has no say.
        k=s/9.; M=m.astype('f4'); bl=lambda q:cv2.GaussianBlur(q*M,(0,0),k)/np.maximum(cv2.GaussianBlur(M,(0,0),k),1e-3)
        base=np.where(m,bl(base)+(t-bl(t)),base)
    np.save(out,base.astype('f4')); return base
if __name__=='__main__':
    show=[]
    for n in ('view00_front','view01_right','view02_back'):
        a=cv2.imread('/tmp/hv/%s.png'%n,-1); al=a[...,3]/255.
        d=fine(a[...,:3].astype('f4'),al,'/tmp/dp/%s.npy'%n); m=al>.5
        gx,gy=np.gradient(cv2.GaussianBlur(d,(0,0),.7)); L=np.clip(.55-gx*9-gy*9,0,1)*m; show.append((L*255).astype('u1'))
    cv2.imwrite('/tmp/dp/rel.jpg',np.hstack([s[:, 230:790] for s in show]))
