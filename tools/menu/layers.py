"""Splits the title artwork into layers the menu can move.  python3 layers.py ART(1x) ART(2x) MASKDIR OUT"""
import cv2,numpy as np,sys,json
a1=cv2.imread(sys.argv[1]); big=cv2.imread(sys.argv[2]); D=sys.argv[3]; O=sys.argv[4]; H,W=a1.shape[:2]; S=2; rnd=np.random.default_rng(3)
P=lambda *q:np.array(q,np.int32); K=np.load(D+'/K.npy'); F=np.load(D+'/F.npy')
cv2.fillPoly(K,[P((1366,160),(1364,112),(1378,124),(1392,106),(1404,82),(1420,49),(1424,90),(1444,125),(1462,150),(1440,200),(1370,200))],1)
cv2.fillPoly(K,[P((1255,108),(1290,90),(1290,150),(1262,158),(1248,150))],0)
cnt,_=cv2.findContours(K,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); K=np.zeros_like(K); cv2.fillPoly(K,[c for c in cnt if cv2.contourArea(c)>4000],1)
for h in (P((1121,2),(1127,2),(1138,22),(1131,55),(1118,72),(1114,60)),P((1226,2),(1236,12),(1241,38),(1234,52),(1222,34))): cv2.fillPoly(K,[h],0)
def soft(m,grow=0):
    m=m.astype(np.uint8)
    if grow: m=(cv2.dilate if grow>0 else cv2.erode)(m,np.ones((3,3),np.uint8),iterations=abs(grow))
    m=cv2.GaussianBlur(m.astype(np.float32),(0,0),.9); return np.clip(cv2.resize(m,(W*S,H*S),interpolation=cv2.INTER_CUBIC)*1.7-.45,0,1)
def bleed(img,al):  # carry the colour a little past the edge, so no sky-coloured fringe shows
    hard=(al<.93).astype(np.uint8); out=img.copy(); k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)); solid=1-hard; cur=img*solid[...,None].astype(np.uint8)
    for _ in range(10):
        n=cv2.dilate(solid,k); w=cv2.blur(solid.astype(np.float32),(3,3)); c=cv2.blur(cur.astype(np.float32),(3,3))/np.maximum(w,1e-3)[...,None]; new=(n>0)&(solid==0); cur[new]=np.clip(c[new],0,255).astype(np.uint8); solid=n
    out[hard>0]=cur[hard>0]; return out
def fill(img,m,tex,amp=1.):  # smooth fill from the surroundings, with the grain of real clouds on top
    q=8; s=cv2.resize(img,None,fx=1/q,fy=1/q,interpolation=cv2.INTER_AREA).astype(np.float32); mm=cv2.resize(m.astype(np.float32),(s.shape[1],s.shape[0]),interpolation=cv2.INTER_AREA)>.02; mm=cv2.dilate(mm.astype(np.uint8),np.ones((3,3),np.uint8))>0
    v=s.copy(); w=(~mm).astype(np.float32); lev=[(v*w[...,None],w)]
    while min(lev[-1][1].shape)>4: lev.append((cv2.pyrDown(lev[-1][0]),cv2.pyrDown(lev[-1][1])))
    acc=lev[-1][0]/np.maximum(lev[-1][1],1e-4)[...,None]
    for c,ww in lev[-2::-1]: up=cv2.resize(acc,(ww.shape[1],ww.shape[0]),interpolation=cv2.INTER_LINEAR); acc=np.where((ww>.02)[...,None],c/np.maximum(ww,1e-4)[...,None]*np.clip(ww,0,1)[...,None]+up*(1-np.clip(ww,0,1)[...,None]),up)
    for _ in range(300): b=cv2.blur(acc,(3,3)); acc=np.where(mm[...,None],b,s)
    f=cv2.resize(acc,(img.shape[1],img.shape[0]),interpolation=cv2.INTER_CUBIC)+tex*amp; al=cv2.GaussianBlur(cv2.dilate(m.astype(np.uint8),np.ones((9,9),np.uint8)).astype(np.float32),(0,0),4)[...,None]; return np.clip(img*(1-al)+f*al,0,255).astype(np.uint8)
# cloud grain, made fresh so nothing from the picture repeats
T=np.zeros((H*S,W*S),np.float32)
for f,amp in ((6,7.),(12,5.),(24,3.2),(50,2.),(110,1.1),(240,.7),(500,.5)): T+=amp*cv2.resize(rnd.normal(0,1,(f*9//16+2,f+2)).astype(np.float32),(W*S,H*S),interpolation=cv2.INTER_CUBIC)
T=(T*.9)[...,None]*np.float32([1.,.9,1.05])
up=lambda m:cv2.resize(m.astype(np.uint8),(W*S,H*S),interpolation=cv2.INTER_NEAREST)
gone=cv2.dilate(((K>0)|(F>0)).astype(np.uint8),np.ones((7,7),np.uint8)); bg=fill(big,up(gone),T)
ui=np.zeros((H,W),np.uint8); cv2.rectangle(ui,(180,390),(604,742),1,-1); cv2.rectangle(ui,(176,4),(598,390),1,-1); cv2.fillPoly(ui,[P((590,165),(692,172),(690,215),(662,330),(600,330))],1); clear=fill(bg,up(ui),T,.6)
cv2.imwrite(O+'/menu_back.png',clear)
# the knight
x0=760; al=soft(K,0); k=bleed(big,al); cv2.imwrite(O+'/menu_knight.png',np.dstack([k,(al*255).astype(np.uint8)])[:,x0*S:])
# fragments, packed in one strip
fr=[]; X=0; parts=[]
for i in range(1,7):
    m=soft(F==i,1); ys,xs=np.where(m>.01); y0,y1,xa,xb=ys.min()-3,ys.max()+4,xs.min()-3,xs.max()+4; y0=max(0,y0); c=bleed(big,m)[y0:y1,xa:xb]; parts.append(np.dstack([c,(m[y0:y1,xa:xb]*255).astype(np.uint8)])); fr.append([X,0,int(xb-xa),int(y1-y0),(xa+xb)/2/S,(y0+y1)/2/S]); X+=int(xb-xa)+4
A=np.zeros((max(p.shape[0] for p in parts),X,4),np.uint8)
for p,f in zip(parts,fr): A[:p.shape[0],f[0]:f[0]+p.shape[1]]=p
cv2.imwrite(O+'/menu_shards.png',A)
# iron plates with the words taken off
def plate(name,box,shape,words,src):
    x,y,w,h=box; c=big[y*S:(y+h)*S,x*S:(x+w)*S].copy(); a,b=[(q-x)*S for q in words]; t0,t1=[(q-y)*S for q in src]
    L=c[t0:t1,a-34:a].astype(np.float32); R=c[t0:t1,b:b+34].astype(np.float32); n=b-a; u=np.linspace(0,1,n)[None,:,None]; lo=cv2.blur(L,(1,9)).mean(1,keepdims=True)*(1-u)+cv2.blur(R,(1,9)).mean(1,keepdims=True)*u
    g=c[t0:t1,b:min(b+120,c.shape[1]-70)].astype(np.float32); g=g-cv2.GaussianBlur(g,(0,0),14); g=np.hstack([g,g[:,::-1]]); g=np.tile(g,(1,n//g.shape[1]+1,1))[:,:n]; c[t0:t1,a:b]=np.clip(lo+g,0,255); m=np.zeros(c.shape[:2],np.uint8); cv2.fillPoly(m,[((np.array(shape)-[x,y])*S).astype(np.int32)],255,cv2.LINE_AA); cv2.imwrite(f'{O}/{name}.png',np.dstack([c,m]))
plate('plate_hot',(182,392,420,78),[(183,431),(217,395),(247,400),(537,400),(566,396),(599,432),(566,467),(537,464),(412,467),(247,463),(217,466)],(236,410),(407,455))
plate('plate',(211,470,358,68),[(213,501),(226,484),(225,473),(255,475),(530,475),(553,473),(553,485),(566,500),(553,517),(555,535),(530,532),(250,532),(223,535),(227,518)],(278,434),(482,526))
json.dump({'shards':fr,'knight_x':x0,'size':[W,H]},open(O+'/menu.json','w'))
