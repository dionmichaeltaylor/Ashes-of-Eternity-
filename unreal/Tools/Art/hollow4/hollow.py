"""Puts him together. Every part has a middle plane, a near and a far surface; the fine relief is the sheet's own."""
from build import *; import sys
k0=float(np.load('scale.npy')); 
def relief(d,m,s): r=high(d,m,s)*k0; e=edt(m); return np.clip(r,-55,55)*np.minimum(e/7,1)
def ext(field,m,known,s=14):
    "Carries what is known of a surface on under what covers it."
    M=known.astype('f4'); g=cv2.GaussianBlur(field*M,(0,0),s)/np.maximum(cv2.GaussianBlur(M,(0,0),s),1e-4); return np.where(known,field,0)
Z=lambda P: np.interp(np.arange(H),[p[0] for p in P],[p[1] for p in P]).astype('f4')
mir=lambda L:[((1024-p[0]+2,p[1]),v) for p,v in L]
def limb(name,mf,hid,mb,ycL,hm=1.,relF=14,relB=14,low=None,most=40.):
    if name[:3]=='arm': hid=hid|((cv2.dilate(mf.astype('u1'),np.ones((23,23),'u1'))>0)&mF&(yy<350)&(yy>225)) # it goes on into the body
    m=mf|hid; m=cv2.morphologyEx(m.astype('u1'),cv2.MORPH_CLOSE,np.ones((3,3),'u1'))>0; h=inflate(m)*hm; h=most*np.tanh(h/most); yc=np.repeat(cv2.GaussianBlur(Z([(p[1],v) for p,v in sorted(ycL,key=lambda q:q[0][1])])[:,None],(0,0),9),H,1); rf=relief(dF,mf,relF)*.85; mb=mb&m; rb=relief(dBw,mb,relB)*.85 if mb.any() else 0*rf
    # A tube has its relief from the inflation already: only what departs from it is added.
    rf=rf-high(h,m,relF)*np.minimum(edt(m)/7,1)*mf*.85; rb=rb-high(h,m,relB)*np.minimum(edt(m)/7,1)*mb*.85
    lim=.45*h; f=yc-h-np.clip(rf,-lim,lim*1.6); b=yc+h+np.clip(rb,-lim,lim*1.6)
    if low: f,b=low(f,b,m)
    return solid(name,m,f,b,yc)
# Arms. The side shows the elbow behind the body and the hands before it.
AR=[((398,262),524),((378,330),540),((358,382),560),((335,440),524),((322,505),484),((322,560),468),((318,600),460),((345,645),452),((372,640),452)]; AL=[((610,262),524),((632,330),540),((656,382),560),((685,440),524),((702,505),484),((702,560),468),((710,600),460),((682,640),452)]
bAL=W_(K_['armL']); 
up_=yy<590 # the hands are made by themselves (head.py)
limb('armR',F_['armR']&up_,poly([(385,240),(425,235),(432,300),(425,330),(385,320)])&mF,W_(K_['armR'])&up_,AR,1.05,most=30); limb('armL',F_['armL']&up_,poly([(590,240),(640,240),(640,320),(596,330)])&mF,bAL&up_,AL,1.05,most=30)
# Legs, with the thighs that the skirt covers, and feet that stand flat and reach forwards.
def foot(L,Lb,x0,x1):
    def low(f,b,m):
        w=np.clip((yy-893)/26,0,1); s=ell(edt(m|(yy>974)),13); yc=np.full((H,H),528,'f4'); tf,tb=T(L),T(Lb); rf=relief(dF,m,12)*.6; return f*(1-w)+w*(yc-(yc-tf)*s-rf*(s>.5)), b*(1-w)+w*(yc+(tb-yc)*s)
    return low
LR=[((452,430),506),((446,540),472),((424,610),434),((408,662),414),((390,740),462),((378,830),512),((368,900),546),((360,960),528)]; LL=[((560,430),506),((588,540),472),((612,610),434),((630,665),414),((640,740),462),((640,830),512),((645,900),546),((670,955),528)]
thR=poly([(424,420),(492,420),(486,500),(474,560),(440,650),(400,640),(424,560)]); thL=poly([(524,420),(586,420),(602,520),(628,630),(650,668),(600,680),(568,600),(534,520)])
limb('legR',F_['legR'],thR,W_(K_['legR']),LR,1.22,most=60,low=foot([((368,905),522),((364,930),498),((350,955),452),((345,972),436),((380,972),438),((318,972),446)],[((368,900),578),((362,940),598),((362,972),600),((325,970),520),((385,970),590)],310,392))
limb('legL',F_['legL'],thL,W_(K_['legL']),LL,1.22,most=60,low=foot([((645,905),522),((658,930),500),((690,955),462),((715,970),440),((640,950),500)],[((645,900),578),((640,940),598),((636,965),600),((720,970),470),((690,968),540)],612,726))
# Cloth: a cone about the hips, open at the slit, torn at the hem.
side=np.zeros((H,H),'f4'); cone=(F_['skirt']|F_['inside']|F_['legR']|F_['legL']|F_['body']); 
# Front and back of the cone as the side shows them, and round between.
PF=cv2.GaussianBlur(Z([(360,466),(400,456),(430,440),(470,425),(520,416),(600,412),(650,418),(750,434),(880,448)])[:,None],(0,0),12); PB=cv2.GaussianBlur(Z([(360,564),(400,572),(440,581),(520,595),(600,596),(700,593),(800,588),(880,580)])[:,None],(0,0),12); PM=506.
def outer():
    a=np.interp(np.arange(H),[330,372,440,560,655,900],[440,440,408,392,370,370]); b=np.interp(np.arange(H),[330,372,440,560,660,765,900],[592,592,606,634,664,692,692]); u=(np.arange(H)[None]-((a+b)/2)[:,None])/((b-a)/2)[:,None]; return cv2.GaussianBlur(np.sqrt(np.maximum(1-np.abs(u)**2.2,0)).astype('f4'),(0,0),2)
S_=outer(); coneF,coneB=PM-(PM-PF)*S_,PM+(PB-PM)*S_
bump=T([((590,560),-6),((612,600),-10),((628,640),-26),((520,560),0),((520,700),0),((440,560),-6),((420,600),-10),((680,720),0),((540,870),0),((400,480),0),((620,480),0),((650,560),0),((392,640),0)],1.)
mS=cv2.morphologyEx(((F_['skirt'])&(yy>430)).astype('u1'),cv2.MORPH_OPEN,np.ones((3,3),'u1'))>0; mS|=poly([(412,430),(604,430),(606,452),(410,452)])&(F_['body']|F_['skirt']); mS=cv2.morphologyEx(mS.astype('u1'),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))>0; tuck=9*np.clip((466-yy)/30,0,1); shell('skirtF',mS,coneF+tuck+bump*np.clip((yy-470)/30,0,1)-relief(dF,mS,26)*.7,5,-1)
bS=W_(K_['skirt']); mI=F_['inside']; hide=poly([(412,430),(604,430),(622,530),(560,600),(430,600),(400,530)]); legs=cv2.erode((W_(K_['legR']|K_['legL'])&~mI&(yy>560)).astype('u1'),np.ones((11,11),'u1'))>0; mBS=cv2.morphologyEx(((bS|mI|hide)&~legs&(yy>430)).astype('u1'),cv2.MORPH_OPEN,np.ones((3,3),'u1'))>0; n,l,st,_=cv2.connectedComponentsWithStats(mBS.astype('u1')); mBS=l==1+np.argmax(st[1:,4]); mBS&=~((xx>632)&(yy>592)); mBS=cv2.morphologyEx(cv2.morphologyEx(mBS.astype('u1'),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13))),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))>0; n,l,st,_=cv2.connectedComponentsWithStats(mBS.astype('u1')); mBS=l==1+np.argmax(st[1:,4]) # no tail at his hip, no square holes
y=coneB-tuck+relief(dBw,bS&mBS,26)*.7; shell('skirtB',mBS,cv2.GaussianBlur(y,(0,0),.8),5,1)
# The trunk with hood, mask and crown.
mT=(F_['body']|F_['head'])|(poly([(420,385),(598,385),(604,472),(410,472)])&mF); mT|=poly([(388,235),(430,235),(430,300),(395,290)])&mF; mT|=poly([(592,235),(640,235),(630,290),(592,300)])&mF; mT|=(cv2.dilate((F_['body']).astype('u1'),np.ones((9,9),'u1'))>0)&mF&(yy>225)&(yy<350); mT[472:]=0; hd=(yy<150); mT=np.where(hd,cv2.morphologyEx(mT.astype('u1'),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(43,43)))>0,mT)&(yy>74)
YC=[((470,85),462),((520,55),474),((585,95),462),((545,90),470),((420,180),512),((595,150),500),((385,190),520),((640,200),520),((430,300),526),((588,300),526),((443,365),516),((592,372),516),((410,440),506),((606,440),506),((375,245),520),((650,255),520)]
TF=[((545,150),436),((547,176),444),((530,92),420),((488,170),440),((490,222),424),((540,205),450),((520,60),462),((474,84),462),((583,96),456),((440,180),470),((410,196),490),((462,130),468),((495,100),440),((570,200),456),((510,270),444),((550,330),446),((470,300),450),((510,355),458),((400,215),492),((612,215),492),((380,195),512),((640,205),510),((440,250),470),((590,250),478),((500,420),426),((585,400),448),((425,430),462),((445,465),446),((560,465),430),((600,460),452)]
TB=[((540,72),500),((524,54),486),((530,100),520),((530,130),548),((500,150),586),((500,180),606),((470,215),622),((480,260),622),((500,310),612),((440,270),602),((560,260),606),((510,360),578),((455,365),558),((575,365),558),((510,420),588),((425,435),556),((595,435),556),((400,215),556),((612,215),558),((585,110),500),((474,90),490),((440,170),566),((590,160),540)]
h=inflate(mT); yc=T(YC,.5); e=edt(mT|(yy>470)); s=ell(e,30); lim=h*(1.2+.9*np.clip((345-yy)/60,0,1)); DF=(yc-T(TF,.5)); DB=(T(TB,.5)-yc); soft=lambda D: lim*np.tanh(np.maximum(D*s,1)/np.maximum(lim,1e-3)); bT=mT&W_(K_['body']|K_['head'])
w=np.clip((yy-372)/40,0,1); belt=3-11*np.clip((yy-446)/26,0,1); f=yc-soft(DF)*(1-w)-w*(yc-coneF+belt*s)-relief(dF,mT,30); b=yc+soft(DB)*(1-w)+w*(coneB+belt*s-yc)+relief(dBw,bT,30); f=np.minimum(f,yc-.3*np.minimum(h,8)); b=np.maximum(b,yc+.3*np.minimum(h,8)); solid('trunk',mT,f,b,yc)
# What the front shows only from its end: the crown swept back, the spikes on the shoulders, the horn on his back. Out of the side view.
import head
head.all_(b,mT,f); head.cowl(f,b,mT); head.strips(coneF,coneB)
sg=np.load('seg_side.npz')['skirt']; mc=(sg&(yy>600)&(xx>500))|poly([(524,440),(560,440),(578,452),(590,480),(599,520),(604,560),(602,625),(506,625),(508,560),(514,480)]); mc&=(xx>500); n,l,st,_=cv2.connectedComponentsWithStats(mc.astype('u1')); mc=l==1+np.argmax(st[1:,4])
sidepiece('hipL',None,602,most=3.5,mask=mc,cloth=(446,.235,26)); sidepiece('hipR',None,412,most=3.5,mask=mc,cloth=(446,-.165,26))
np.savez_compressed('parts.npz',names=[p['name'] for p in PARTS],**{p['name']+'_'+q:p[q] for p in PARTS for q in ('V','Q','src','F','B','M','uv2','G','K') if q in p},own=[p['name'] for p in PARTS if 'own' in p],mapx=mapx,mapy=mapy,pieces=[p['name'] for p in PARTS if 'par' in p],piecepar=[p['par'] for p in PARTS if 'par' in p]); print([(p['name'],len(p['V']),[round(float(v)) for v in (p['V'][:,1].min(),p['V'][:,1].max())]) for p in PARTS])
