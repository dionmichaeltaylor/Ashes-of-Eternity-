# Where the sheet shows bone, in its three pictures (their own points).
import cv2,numpy as np
from parts import poly
def bone(img,where):
    hsv=cv2.cvtColor(img[...,:3],cv2.COLOR_BGR2HSV).astype('f4'); v=cv2.GaussianBlur(hsv[...,2],(0,0),2.2); w=cv2.GaussianBlur(img[...,2].astype('f4')-img[...,0],(0,0),2.2); m=(v>58)&(w>9)&(img[...,3]>200)&where
    m=cv2.morphologyEx(m.astype('u1'),cv2.MORPH_CLOSE,np.ones((5,5),'u1')); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),'u1')); n,l,s,_=cv2.connectedComponentsWithStats(m); return np.isin(l,1+np.nonzero(s[1:,4]>60)[0])
V='/tmp/hv/'; front=cv2.imread(V+'view00_front.png',-1); back=cv2.imread(V+'view02_back.png',-1)[:,::-1].copy(); side=cv2.imread(V+'view01_right.png',-1)
MF=bone(front,poly([(455,30),(600,30),(600,118),(560,128),(520,120),(490,132),(455,110)])|poly([(560,130),(690,130),(690,280),(645,268),(612,236),(575,236)])|poly([(340,130),(436,130),(436,200),(400,236),(340,260)]))
MB=bone(back,poly([(460,30),(670,30),(690,270),(600,262),(520,340),(440,330),(430,190),(480,130)])|poly([(330,150),(400,150),(400,260),(330,260)]))
MS=bone(side,poly([(390,30),(530,30),(530,140),(470,135),(420,125),(390,110)])|poly([(465,90),(670,90),(670,250),(580,232),(545,178),(490,215),(465,215)]))
if __name__=='__main__':
    o=[]
    for a,m in ((front,MF),(back,MB),(side,MS)): c=np.clip(a[...,:3]*2.2,0,255).astype('f4'); c[m]=c[m]*.5+np.array([60,220,60])*.5; o.append(c[20:350,330:690])
    cv2.imwrite('/tmp/rel/x.jpg',cv2.resize(np.hstack(o),None,fx=1.75,fy=1.75))
