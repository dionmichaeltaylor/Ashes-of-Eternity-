import numpy as np,cv2
def smp(img,x,y,f=cv2.INTER_CUBIC):
    n=len(x); w=4096; h=(n+w-1)//w; X=np.zeros(w*h,'f4');Y=np.zeros(w*h,'f4'); X[:n]=x;Y[:n]=y; r=cv2.remap(img,X.reshape(h,w),Y.reshape(h,w),f,borderMode=cv2.BORDER_REPLICATE); return r.reshape(w*h,-1)[:n]
