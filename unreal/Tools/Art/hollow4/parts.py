"""Which part of the picture is which part of him. Rough outlines by hand; the real borders are found where the relief breaks."""
import numpy as np,cv2; from skimage.segmentation import watershed
H=1024
def poly(P): m=np.zeros((H,H),'u1'); cv2.fillPoly(m,[np.round(np.array(P)*16).astype('i4')],1,cv2.LINE_8,4); return m>0
def line(P,w): m=np.zeros((H,H),'u1'); cv2.polylines(m,[np.round(np.array(P)*16).astype('i4')],False,1,w,cv2.LINE_8,4); return m>0
def cut(mask,d,lum,seeds,wl=.004):
    k=cv2.GaussianBlur(d,(0,0),1.); g=np.hypot(*np.gradient(k)); g=g/ g[mask].mean()+wl*np.hypot(*np.gradient(cv2.GaussianBlur(lum,(0,0),1.2)))
    mk=np.zeros((H,H),'i4')
    for i,(n,s) in enumerate(seeds): mk[s&mask]=i+1
    L=watershed(g,mk,mask=mask); return {n:L==i+1 for i,(n,_) in enumerate(seeds)}
FRONT=[('armR',line([(398,275),(378,330),(358,385),(335,440),(322,500),(322,560),(318,600)],16)|line([(318,600),(345,645)],3)|line([(318,585),(350,624)],3)),
 ('armL',line([(612,285),(632,330),(658,385),(685,440),(702,500),(702,560),(708,610)],16)|line([(708,610),(682,640)],3)|line([(680,560),(671,585)],3)),
 ('legR',line([(452,535),(442,600),(410,662),(388,740),(376,830),(366,900),(355,955)],14)|line([(320,968),(380,968)],6)),
 ('legL',line([(628,668),(640,740),(640,830),(646,900),(690,955)],12)|line([(628,940),(715,968)],5)),
 ('inside',line([(476,640),(462,700),(452,745),(456,790)],8)|line([(478,690),(490,750)],6)|line([(505,740),(510,820)],4)|line([(515,700),(512,720)],3)|line([(562,700),(560,740)],4)|line([(583,690),(584,745)],6)|line([(570,745),(592,780)],3)|line([(484,560),(480,600)],3)),
 ('skirt',line([(420,455),(600,450)],20)|line([(512,470),(515,610),(507,665)],8)|line([(545,470),(540,650),(545,880)],10)|line([(585,470),(592,560),(610,600)],16)|line([(572,560),(572,655)],6)|line([(620,520),(648,620),(662,680),(684,745)],5)|line([(412,500),(402,580),(382,640)],10)|line([(424,515),(424,602)],6)|line([(485,470),(487,500)],4)),
 ('body',line([(505,240),(505,380)],60)|line([(445,250),(445,340)],10)|line([(575,250),(575,350)],10)|line([(400,215),(620,215)],16)|line([(450,410),(580,400)],14)),
 ('head',line([(540,80),(545,170)],30)|line([(440,170),(470,150)],30)|line([(520,60),(518,52)],3)|line([(480,95),(474,84)],3))]
# On the back, turned.
BACK=[('armR',line([(385,310),(375,400),(368,480),(368,540)],14)|line([(358,560),(364,590)],4)),('armL',line([(618,290),(640,350),(672,430),(692,500),(700,560),(703,600)],16)|line([(703,600),(680,640)],3)|line([(678,560),(672,585)],3)),
 ('legR',line([(405,690),(385,760),(380,850),(378,930),(380,965)],16)),('legL',line([(618,665),(620,760),(615,850),(614,930),(620,965)],18)|line([(620,960),(680,967)],4)),
 ('skirt',line([(446,690),(449,800)],5)|line([(440,470),(560,470)],20)|line([(420,500),(395,600),(368,690)],8)|line([(455,520),(455,740)],10)|line([(505,520),(505,760),(515,830)],14)|line([(475,700),(465,860)],8)|line([(535,520),(540,640),(538,700)],10)|line([(570,520),(575,590),(560,660),(565,740)],14)|line([(600,500),(640,600),(652,690)],6)|line([(650,730),(652,850)],3)),
 ('body',line([(505,150),(505,400)],70)|line([(410,220),(430,300)],20)|line([(590,220),(640,200)],14)|line([(560,240),(575,330)],14)|line([(430,430),(580,430)],14)),('head',line([(545,70),(545,110)],24)|line([(505,82),(515,95)],3))]
if __name__=='__main__':
    out=[]
    for f,dn,S,flip in (('view00_front','view00_front',FRONT,False),('view02_back','view02_back',BACK,True)):
        a=cv2.imread('/tmp/hv/%s.png'%f,-1); d=np.load('/tmp/dp/%s.npy'%dn)
        if flip: a,d=a[:,::-1],d[:,::-1]
        a=a.copy(); d=d.copy(); m=a[...,3]>110; lum=cv2.cvtColor(np.clip(a[...,:3]*2.,0,255).astype('u1'),cv2.COLOR_BGR2GRAY).astype('f4'); P=cut(m,d,lum,S); np.savez_compressed('seg_%s.npz'%f[7:],**P)
        c=np.clip(a[...,:3]*2.4,0,255).astype('f4'); col=dict(armR=(80,80,255),armL=(255,120,80),legR=(80,255,255),legL=(255,255,80),inside=(200,60,200),skirt=(90,220,90),body=(150,150,150),head=(60,150,255))
        for n,q in P.items(): c[q]=c[q]*.55+np.array(col[n])*.45
        c[~m]=30; out.append(cv2.resize(c[30:990,280:740].astype('u1'),None,fx=1.5,fy=1.5))
    cv2.imwrite('/tmp/dp/seg.jpg',np.hstack(out))
