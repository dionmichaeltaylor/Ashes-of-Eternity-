"""Female Female Vessel starting rags: genuine human topology, bespoke rag tailoring and one mobile PBR atlas.
blender -b -t 2 --python model_female.py -- SOURCE ATLAS OUT [REVIEW_DIR]
All body and eye source geometry is CC0 MakeHuman (see README), all garments authored here.
"""
import bpy, math, sys, json, os
from pathlib import Path
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
src, atlas, out, *reviews = sys.argv[sys.argv.index('--')+1:]
src=Path(src);atlas=Path(atlas);out=Path(out)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
A=lambda *a: np.array(a,float)
B = {'root': (None, A(0,0,0)), 'pelvis': ('root', A(0,0,1.02)), 'spine_01': ('pelvis', A(0,0,1.12)), 'spine_02': ('spine_01', A(0,0,1.26)), 'spine_03': ('spine_02', A(0,0,1.40)), 'neck_01': ('spine_03', A(0,0,1.61)), 'head': ('neck_01', A(0,-.01,1.69))}
for s,k in [(1,'_l'),(-1,'_r')]: B.update({'clavicle'+k:('spine_03',A(s*.04,0,1.55)),'upperarm'+k:('clavicle'+k,A(s*.245,.01,1.535)),'lowerarm'+k:('upperarm'+k,A(s*.42,.03,1.285)),'hand'+k:('lowerarm'+k,A(s*.555,-.03,1.065)),'thigh'+k:('pelvis',A(s*.115,0,.99)),'calf'+k:('thigh'+k,A(s*.145,-.01,.54)),'foot'+k:('calf'+k,A(s*.165,.03,.105)), 'robe'+k:('pelvis',A(s*.17,0,1.03))})
B.update({'robe_f':('pelvis',A(0,-.15,1.02)),'robe_b':('pelvis',A(0,.14,1.02)),'cape_1':('spine_03',A(0,.17,1.52)),'cape_2':('cape_1',A(0,.24,1.08)),'cape_3':('cape_2',A(0,.31,.64))})
# Asset uses the project's original exact Knight rest transforms (all local bone axes +Z).
def loadobj(p):
    v=[];uv=[];faces=defaultdict(list);g='body'
    for l in open(p):
        t=l.split()
        if not t: continue
        if t[0]=='v':v.append(tuple(map(float,t[1:4])))
        elif t[0]=='vt':uv.append(tuple(map(float,t[1:3])))
        elif t[0]=='g':g=t[1]
        elif t[0]=='f':faces[g].append([tuple(int(n)-1 if n else -1 for n in x.split('/')[:2]) for x in t[1:]])
    return np.array(v),np.array(uv),faces
raw,uv,groups=loadobj(src/'base.obj'); original_raw=raw.copy()
# Genuine CC0 MakeHuman female adult macro target mixture, not a deformation of
# the male final mesh. Neutral regional blend avoids assigning a canonical ethnicity.
female_macro=['african-female-young','asian-female-young','caucasian-female-young']
for target in female_macro:
    for l in open(src/(target+'.target')):
        t=l.split()
        if len(t)==4 and t[0].isdigit():raw[int(t[0])]+=np.array(list(map(float,t[1:])))/3.
# Vertical anatomical correspondence to the exact shared rig: preserve adult
# female cross-sections, head shape and pelvic structure. Stretch by the
# neighboring anatomical landmarks rather than global scale.
orig_female=raw.copy()
female_y=[-8.45,-7.5,-3.73,-.05,3.84,5.27,6.32,7.77]
shared_y=[-8.45,-7.45,-3.69,.49,4.33,5.89,6.97,8.50]
raw[:,1]=np.interp(raw[:,1],female_y,shared_y)
# Natural lean adult instead of an exaggerated tight waist silhouette.
waist=np.exp(-((raw[:,1]-1.45)/1.15)**2)*np.exp(-(raw[:,0]/2.45)**4)
raw[:,0]*=1+.055*waist
# Small CC0 adult face morphs; preserve identity ambiguity rather than set a canonical hero.
for target,strength in [('head-age-incr',.30),('head-fat-decr',.15),('head-rectangular',.045)]:
    for l in open(src/(target+'.target')):
        t=l.split()
        if len(t)==4 and t[0].isdigit():raw[int(t[0])]+=float(strength)*np.array(list(map(float,t[1:])))
rig=json.load(open(src/'default.mhskel')); sw=json.load(open(src/'default_weights.mhw'))['weights']
# Anatomical shape starts in the anatomical source A-pose, centered above soles; retarget via source bone line and rest joint weighting.
def conv(v):
    v=np.asarray(v);return np.stack([v[...,0]*.112,(.15-v[...,2])*.112,(v[...,1]+8.17)*.112],axis=-1)
ori=conv(raw)
def jnt(n,tag='head'):return ori[np.array(rig['joints'][rig['bones'][n][tag]])].mean(0)
def collapse(n):
    k='_l' if n.endswith('.L') else '_r'; base=n.split('.')[0]
    if base in ('upperarm01','upperarm02','shoulder01'):return 'upperarm'+k if base!='shoulder01' else 'clavicle'+k
    if base in ('lowerarm01','lowerarm02'):return 'lowerarm'+k
    if base=='wrist' or base.startswith(('finger','metacarpal')):return 'hand'+k
    if base.startswith('upperleg'):return 'thigh'+k
    if base.startswith('lowerleg'):return 'calf'+k
    if base.startswith('toe') or base=='foot':return 'foot'+k
    if base=='clavicle':return 'clavicle'+k
    if base.startswith('neck'):return 'neck_01'
    if base.startswith('spine'):return {'spine01':'spine_03','spine02':'spine_02','spine03':'spine_01','spine04':'pelvis','spine05':'pelvis'}[base]
    if base in ('root','pelvis','special01'):return 'pelvis'
    if base=='breast':return 'spine_03'
    if base.startswith('special'):return 'pelvis' if base in ('special03','special04') else 'head'
    return 'head'
W=[defaultdict(float) for _ in raw]
for n,items in sw.items():
    m=collapse(n)
    for i,w in items:W[i][m]+=w

def normalize(w):
    w={n:x for n,x in sorted(w.items(),key=lambda x:x[1],reverse=True)[:4] if x>0.0001};s=sum(w.values());return {n:x/s for n,x in w.items()} if s else {'pelvis':1.}
W=[normalize(w) for w in W]
# Source-to-target affine segment transforms; direction stretch only (preserve bone-adjacent anatomical cross sections).
trans={}
for s,k,suf in [(1,'_l','.L'),(-1,'_r','.R')]:
    for name, sr, en, tg in [('upperarm','upperarm01','lowerarm01','lowerarm'),('lowerarm','lowerarm01','wrist','hand'),('thigh','upperleg01','lowerleg01','calf'),('calf','lowerleg01','foot','foot')]:
        a,b=jnt(sr+suf),jnt(en+suf); c,d=B[name+k][1],B[tg+k][1]; u=(b-a)/np.linalg.norm(b-a);v=(d-c)/np.linalg.norm(d-c);Q=np.array(Vector(u).rotation_difference(Vector(v)).to_matrix()); ratio=np.linalg.norm(d-c)/np.linalg.norm(b-a);M=Q@(np.eye(3)+(ratio-1)*np.outer(u,u));trans[name+k]=(M,c-M@a)
    # Hand rigidly follows lower-arm orientation, preserving fingers, knuckles and palm shape.
    M=trans['lowerarm'+k][0]; u,_,vh=np.linalg.svd(M);Q=u@vh;a=jnt('wrist'+suf);c=B['hand'+k][1];trans['hand'+k]=(Q,c-Q@a)
    # Keep plantar soles flat and natural, moving only x/y to ankles.
    delta=B['foot'+k][1]-jnt('foot'+suf);delta[2]=0;trans['foot'+k]=(np.eye(3),delta)
# Anatomical torso source and Knight hip/head close in height. No artificial stretch of chest/head.
for name in B:
    if name not in trans: trans[name]=(np.eye(3),np.zeros(3))
def fit(p,w):return sum((x*(trans[n][0]@p+trans[n][1]) for n,x in w.items()),np.zeros(3))
V=np.array([fit(p,w) for p,w in zip(ori,W)])
# Source body normals computed prior to garment retargeting; fitted normals from real triangulation for each shell.
def vertexnorm(P,F):
    n=np.zeros_like(P)
    for f in F:
        a=[x[0] for x in f];v=np.cross(P[a[1]]-P[a[0]],P[a[2]]-P[a[0]])
        for i in a:n[i]+=v
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
N=vertexnorm(V,groups['body']);H=vertexnorm(V,groups['helper-tights'])
# One UV atlas. Tile origin image top-left. 4px inset avoids mip seam bleed.
T={'skin':(0,0,1024),'garment':(1024,0,1024),'wrap':(0,1024,512),'belt':(512,1024,512),'panel':(1024,1024,512),'patch':(1536,1024,512),'hair':(0,1536,512),'eye':(512,1536,512),'tunic':(1024,1536,512),'pants':(1536,1536,512)}
def at(tile,u,v):
    x,y,s=T[tile];pad=4;return ((x+pad+(s-2*pad)*u)/2048,1-(y+pad+(s-2*pad)*(1-v))/2048)
verts=[];weights=[];faces=[];uvs=[];component=[];part_tags=[]
SLOT_IDS={'body_skin':1,'head_hair':2,'head_eyes':3,'torso_outer':4,'legs_outer':5,'waist_binding':6,'hip_panels':7,'forearm_l_wrap':8,'forearm_r_wrap':9,'ankle_l_wrap':10,'ankle_r_wrap':11}
DEFAULT_SLOT={'skin':'body_skin','hair':'head_hair','eye':'head_eyes','garment':'torso_outer','wrap':'torso_outer','belt':'waist_binding','panel':'hip_panels','patch':'torso_outer','tunic':'hip_panels','pants':'legs_outer'}
def add(P,F,ww,tex,UV=None,slot=None):
    off=len(verts);verts.extend(P);weights.extend(ww)
    for idx,f in enumerate(F):
        faces.append(tuple(off+i for i in f));component.append(tex);part_tags.append(SLOT_IDS[slot or DEFAULT_SLOT[tex]])
        if UV is not None:uvs.append([at(tex,*uv) for uv in UV[idx]])
        else:
            q=np.array([P[i] for i in f]);normal=np.abs(np.cross(q[1]-q[0],q[2]-q[0]));axis=np.argmax(normal);coords=q[:,[1,2]] if axis==0 else q[:,[0,2]] if axis==1 else q[:,[0,1]];u=np.clip((coords[:,0]+.85)/1.7,.02,.98);v=np.clip((coords[:,1]+.15)/2.2,.02,.98);uvs.append([at(tex,U,VV) for U,VV in zip(u,v)])
def subset(F,ps,ww,tex,uv_in=None,slot=None):
    ind=sorted({i for f in F for i,t in f});m={i:j for j,i in enumerate(ind)}; fs=[[m[i] for i,t in f] for f in F];UV=[[uv_in[t] for i,t in f] for f in F] if uv_in is not None else None;add([ps[i] for i in ind],fs,[ww[i] for i in ind],tex,UV,slot)
def tailored(F,P,WW,tex):
    ids=sorted({i for f in F for i,t in f}); rem={i:j for j,i in enumerate(ids)}; p=np.array([P[i] for i in ids]);w=[WW[i] for i in ids];fs=[[rem[i] for i,t in f] for f in F]
    # A single authored subdivision of the garment shell smooths the rough topology cuts.
    adj=defaultdict(list); around=defaultdict(list)
    for k,f in enumerate(fs):
        for i,j in zip(f,f[1:]+f[:1]):adj[tuple(sorted((i,j)))].append(k)
        for i in f:around[i].append(k)
    neighbor=defaultdict(list);boundary=defaultdict(list)
    for i,j in adj:
        neighbor[i].append(j);neighbor[j].append(i)
        if len(adj[i,j])==1:boundary[i].append(j);boundary[j].append(i)
    old=p.copy(); fp=[p[f].mean(0) for f in fs]
    def blend(ws):
        q=defaultdict(float)
        for t in ws:
            for n,x in t.items():q[n]+=x/len(ws)
        return normalize(q)
    fout=[blend([w[i] for i in f]) for f in fs]; outp=[];outw=[]
    for i,q in enumerate(p):
        # Ease cut edges, preserving irregular seam and hem; interior cloth does not inherit blocky face corners.
        if boundary[i]:v=.70*q+.30*p[boundary[i]].mean(0)
        else:v=.80*q+.20*p[neighbor[i]].mean(0)
        outp.append(v);outw.append(w[i])
    ei={}
    for e,fi in adj.items():
        i,j=e;ei[e]=len(outp);mid=(p[i]+p[j])*.5
        if len(fi)==2:mid=.72*mid+.28*(fp[fi[0]]+fp[fi[1]])*.5
        outp.append(mid);outw.append(blend([w[i],w[j]]))
    fi0=len(outp);outp+=fp;outw+=fout;outf=[]
    for k,f in enumerate(fs):
        for j,i in enumerate(f):outf.append([i,ei[tuple(sorted((i,f[(j+1)%len(f)])))],fi0+k,ei[tuple(sorted((i,f[j-1])))]] )
    add(outp,outf,outw,tex)
# Actual tailored cloth topology and baked wrinkles (CC0 system garment). Re-cut and sculpt its shape to an untucked
# medieval rag tunic with torn sleeves and uneven breeches; the original modern print and denim diffuse are discarded.
folder=src/'clothes/female_casualsuit01'; cv,cu,cg=loadobj(folder/'female_casualsuit01.obj'); allcf=[f for fs in cg.values() for f in fs]
# Two genuine disconnected source garment meshes (shirt and trousers).
# Classify by connected vertex topology, not a brittle UV threshold.
adj=defaultdict(set)
for f in allcf:
    ids=[i for i,t in f]
    for i in ids:adj[i].update(ids)
sets=[];unseen=set(adj)
while unseen:
    stack=[unseen.pop()];g=set(stack)
    while stack:
        a=stack.pop();new=adj[a]&unseen;unseen-=new;g|=new;stack.extend(new)
    sets.append(g)
assert len(sets)==2,len(sets)
upper=max(sets,key=lambda g:cv[list(g),1].mean())
tops=[f for f in allcf if f[0][0] in upper];pants=[f for f in allcf if f[0][0] not in upper]
refs=[];started=False
for l in open(folder/'female_casualsuit01.mhclo'):
    tt=l.split()
    if not tt or tt[0].startswith('#'):continue
    if tt[0]=='verts':started=True;continue
    if tt[0]=='delete_verts':break
    if started:refs.append(tt)
assert len(refs)==len(cv),(len(refs),len(cv))
CW=[]; mapped=[]
# The published garment OBJ was authored on a taller/higher-shouldered body. Use its MHCLO
# barycentric binding to refit to our exact anatomical source, not the original tall author mesh.
scale=np.array([np.linalg.norm(raw[5399]-raw[11998])/1.3980,np.linalg.norm(raw[791]-raw[881])/2.2048,np.linalg.norm(raw[962]-raw[5320])/1.8461]); scale=np.clip(scale,.80,1.15)
for q in refs:
    if len(q)==1: CW.append(W[int(q[0])]);mapped.append(raw[int(q[0])]);continue
    refs0=list(map(int,q[:3]));f0=np.array(list(map(float,q[3:6]))); mapped.append((raw[refs0]*f0[:,None]).sum(0)+np.array(list(map(float,q[6:9])))*scale);fractions=np.clip(f0,0,None);fractions/=max(1e-8,fractions.sum());w=defaultdict(float)
    for j,f in zip(refs0,fractions):
        for n,x in W[j].items():w[n]+=float(f)*x
    CW.append(normalize(w))
cv=np.array(mapped)
ctop={i for f in tops for i,t in f}; cpants={i for f in pants for i,t in f}
# identify genuine cut edges, never delete a random row of polygons.
def boundary_faces(F):
    ed=defaultdict(int)
    for f in F:
        ids=[i for i,t in f]
        for i,j in zip(ids,ids[1:]+ids[:1]):ed[tuple(sorted((i,j)))]+=1
    return {i for e,n in ed.items() if n==1 for i in e}
be=boundary_faces(tops); bp=boundary_faces(pants); clothraw=cv.copy()
# top garment drops into an uneven thigh-length tunic, with modest waist ease and irregular front/back tears.
low=min(cv[i,1] for i in ctop); print('SHIRT SOURCE y floor',low,'pant source',min(cv[i,1] for i in cpants),'faces',len(tops),len(pants))
for i in ctop:
    x,y,z=cv[i]; k=max(0,min(1,(low+2.2-y)/2.2))
    # Modest practical linen tunic: ease over chest and abdomen, no corset
    # or exaggerated cleavage. Real garment offsets, not altered body.
    ease=(.135+.055*math.sin((y-low)*1.9))*max(.0,min(1,(5.1-y)/.7))*max(.0,min(1,(2.4-abs(x))/.5))
    clothraw[i,0]+=ease*np.sign(x)*.58
    clothraw[i,2]+=ease*np.sign(z-.15)*.92
    # Loosen upper shoulder curve subtly; preserve exact bone rest joints.
    shoulder=np.exp(-((abs(x)-1.78)/.55)**2)*np.exp(-((y-4.85)/.70)**2)
    clothraw[i,1]+=.075*shoulder
    clothraw[i,2]+=.06*shoulder*np.sign(z-.15);
    if abs(x)<1.9:
        asym=.13*math.sin(x*6+z*5)+.19*math.sin(x*12-z*3)+.07*math.cos(x*22+z*7)
        clothraw[i,1]-=k*k*(.72+asym);clothraw[i,0]*=1+.050*k;clothraw[i,2]+=.12*k*np.sign(z-.3)
    if abs(x)>1.8 and i in be:
        # Unequal torn sleeve hems. Adjust edge along the upper-arm axis, keep shoulder seam intact.
        shorten=(.13+.14*math.sin(z*14+x*7)+.07*math.cos(z*27)) if x<0 else (.30+.20*math.sin(z*12+x*5)+.06*math.cos(z*25));clothraw[i,0]-=math.copysign(shorten,x);clothraw[i,1]+=.60*shorten
for i in cpants:
    x,y,z=cv[i];k=max(0,min(1,(-5.5-y)/1.8));amount=.38 if x<0 else .70;clothraw[i,1]+=k*(amount+.10*math.sin(x*14+z*9)+.06*math.cos(z*22));clothraw[i,0]*=1+.035*math.sin(y*2.8)*max(0,k)
cvfit=np.array([fit(conv(q),w) for q,w in zip(clothraw,CW)])
# Physically loosen worn breeches at the lower leg, especially the rear calf;
# maintain a small real fabric clearance around animated skin, not false holes.
for i in cpants:
    q=cvfit[i];side='_l' if q[0]>0 else '_r'
    a=B['calf'+side][1];b=B['foot'+side][1];d=b-a
    t=np.clip(np.dot(q-a,d)/np.dot(d,d),0.,1.);rad=q-(a+t*d)
    if q[2]<.59:
        k=np.clip((.59-q[2])/.17,0.,1.)
        # Extra loose linen lower leg with a subtle narrowing at the bindings.
        f=.009*k*(.55+.45*np.clip((q[2]-.16)/.13,0.,1.))
        cvfit[i]+=rad/(np.linalg.norm(rad)+1e-9)*f
topP=cvfit.copy();
# Lay real normal map wrinkles over the authored tattering. No original brand art enters atlas.
subset(tops,cvfit,CW,'garment',cu,'torso_outer');subset(pants,cvfit,CW,'garment',cu,'legs_outer')
# Remove body faces well inside the clothing to prevent poke-through and needless mobile geometry;
# retain edge collar, hands, arms and feet with margin (skin is not a cloth displacement).
def under(q):
    x,y,z=q; ax=abs(x)
    if -.05<y<4.86 and ax<1.44:return True
    if 3.65<y<4.6 and ax<1.95 and ax>1.50:return True
    if (-6.05 if x>0 else -6.1)<y<.1 and ax<2.45:return True
    return False
mask=set()
tokens=(folder/'female_casualsuit01.mhclo').read_text().split('delete_verts',1)[1].split()
j=0
while j<len(tokens):
    if not tokens[j].isdigit():j+=1;continue
    a=int(tokens[j])
    if j+2<len(tokens) and tokens[j+1]=='-' and tokens[j+2].isdigit():
        mask.update(range(a,int(tokens[j+2])+1));j+=3
    else:mask.add(a);j+=1
def covered(f):
    ids=[i for i,t in f];q=raw[ids].mean(0);x,y,z=q
    if under(q):return True
    # Preserve enough skin at collar and torn sleeve/shank edges while
    # removing genuinely covered topology where source garment mask declares.
    if not all(i in mask for i in ids):return False
    if y<-5.75 or abs(x)>2.10 or y>5.45:return False
    return True
body=[f for f in groups['body'] if not covered(f)]; subset(body,V,W,'skin',uv)
# Professional CC0 female haircut geometry, opaque texture atlas. Filter transparent cards geometrically.
# Source pose is identical to the MakeHuman head; small adult morph shifts applied by nearest head surface.
from mathutils.kdtree import KDTree
ids=[i for i in range(13380) if original_raw[i,1]>6.5]; kd=KDTree(len(ids))
for i in ids:kd.insert(Vector(original_raw[i]),i)
kd.balance()
def headfit(q):
    co,i,d=kd.find(Vector(q));return conv(q+(raw[i]-original_raw[i])*max(0,1-d*.9))
def fit_accessory(folder,name,geo):
    lines=[];started=False
    for l in open(folder/(name+'.mhclo')):
        t=l.split()
        if not t or t[0].startswith('#'):continue
        if t[0]=='verts':started=True;continue
        if t[0] in ('delete_verts','weights'):break
        if started and t[0].isdigit():lines.append(t)
    if len(lines)!=len(geo):
        print('Accessory refit nearest fallback',name,len(lines),len(geo))
        return np.array([headfit(q) for q in geo])
    points=[]
    for q in lines:
        if len(q)==1:points.append(raw[int(q[0])]);continue
        inds=list(map(int,q[:3]));f=np.array(list(map(float,q[3:6])))
        points.append(np.sum(raw[inds]*f[:,None],axis=0)+np.array(list(map(float,q[6:9]))))
    return conv(np.asarray(points))
hairdir=src/'hair/short03'; hv,hu,hf=loadobj(hairdir/'short03.obj'); hp=fit_accessory(hairdir,'short03',hv);
# Original fringe is swept away from the eye line for a practical traveling
# hairstyle. Continuous vertex deformation on the CC0 authored hair shell.
x,y,z=hp.T
front=np.clip((-y-.071)/.043,0.,1.);front=front*front*(3-2*front)
fringe=front*np.exp(-((x+.029)/.068)**2)*np.exp(-((z-1.748)/.047)**2)
hp[:,2]+=.052*fringe;hp[:,0]-=.009*fringe

alpha=bpy.data.images.load(str(atlas/'hair_alpha.png'));ap=np.array(alpha.pixels[:],dtype=float).reshape(alpha.size[1],alpha.size[0],4)[:,:,0];
def alpha_at(q):
    x,y=np.clip(q,0,.999);return ap[int(y*ap.shape[0]),int(x*ap.shape[1])]
HFs=[]
for fs in hf.values():
    for f in fs:
        coords=[hu[t] for i,t in f]; score=max(alpha_at(np.mean(coords,0)),sum(alpha_at(q) for q in coords)/len(coords));
        if score>.33:HFs.append(f)
subset(HFs,hp,[{'head':1.}]*len(hp),'hair',hu)
eyeV,eyeUV,eyeF=loadobj(src/'eyes/low-poly/low-poly.obj'); ep=fit_accessory(src/'eyes/low-poly','low-poly',eyeV); subset([f for fs in eyeF.values() for f in fs],ep,[{'head':1.}]*len(ep),'eye',eyeUV)
# Fabric strips have individually authored contours, dropped folds, irregular ripped hems and correct joint weights.
def strip(P,F,ww,tex):add(P,F,ww,tex)
def band(center,radii,z0,z1,tex,bone,turn=0,dr=.004,segs=36,rows=5):
    cx,cy=center;rx,ry=radii;P=[];WW=[];F=[]
    for i in range(rows):
        t=i/(rows-1)
        for j in range(segs+1):
            th=j/segs*math.tau; q=th+turn; wr=dr*math.sin(th*7+.7*t)+dr*.45*math.sin(th*13+4*t);z=(1-t)*z0+t*z1+.005*math.sin(q*4+2*t)+.006*math.cos(q*9)*abs(t-.5)
            P.append((cx+(rx+wr)*math.cos(q),cy+(ry+wr)*math.sin(q),z));WW.append(bone if isinstance(bone,dict) else {bone:1.})
    for i in range(rows-1):
        for j in range(segs):k=i*(segs+1)+j;F.append((k,k+1,k+segs+2,k+segs+1))
    strip(P,F,WW,tex)
# Geometrically conform the visible waist binding to the fitted real shirt, rather than intersecting a fixed ring.
shirt_tree=BVHTree.FromPolygons([Vector(q) for q in topP],[[i for i,t in f] for f in tops],all_triangles=False)
def waist_surface(th,z,off):
    d=Vector((math.cos(th),math.sin(th),0)); p=Vector((0,-.012,z));v,n,idx,dist=shirt_tree.ray_cast(p+d*.60,-d,1.2)
    if v is None:v=Vector((.18*math.cos(th),-.012+.12*math.sin(th),z))
    return v+d*off

def tailored_band(z0,z1,off,tex,turn=0):
    P=[];WW=[];F=[];U=[];n=56;m=9
    for i in range(m):
        t=i/(m-1)
        for j in range(n+1):
            th=j/n*math.tau;z=z0+(z1-z0)*t+.009*math.sin(th*3+turn)+.008*math.sin(th*7+t*3);p=waist_surface(th,z,off+.003*math.sin(th*11+t*math.pi*2));P.append(tuple(p));WW.append({'pelvis':.86,'spine_01':.14})
    for i in range(m-1):
        for j in range(n):k=i*(n+1)+j;F.append((k,k+1,k+n+2,k+n+1));U.append([(j/n,i/(m-1)),((j+1)/n,i/(m-1)),((j+1)/n,(i+1)/(m-1)),(j/n,(i+1)/(m-1))])
    add(P,F,WW,tex,U,'waist_binding')
tailored_band(1.025,1.105,.018,'belt',.3);tailored_band(1.053,1.081,.025,'wrap',1.3)
# Separate split rag panels are anchored at the rope line and follow optional existing robe bones.
def panel(th0,th1,zbot,lengths,tex,bone,phase):
    n=24; m=10;P=[];WW=[];F=[];U=[]
    for i in range(m):
        t=i/(m-1)
        for j in range(n):
            s=j/(n-1);th=(1-s)*th0+s*th1;end=zbot+.055*math.sin(7*th+phase)+.026*math.cos(13*th)+.014*math.sin(29*th);z=(1-t)*1.05+t*end
            start=waist_surface(th,1.055,.024); rx=abs(start.x/max(.10,abs(math.cos(th)))) if abs(math.cos(th))>.25 else .19; ry=abs((start.y+.012)/max(.10,abs(math.sin(th)))) if abs(math.sin(th))>.25 else .14; rx=min(.22,max(.16,rx))+t*.035; ry=min(.19,max(.11,ry))+t*.054; fold=(.003+.010*t)*math.sin(8*th+phase)+.003*t*math.sin(17*th);P.append(((rx+fold)*math.cos(th), (ry+fold)*math.sin(th)-.012,z));w=min(1.,max(0.,(t-.1)/.45));WW.append(normalize({'pelvis':1-w,bone:w}));
    for i in range(m-1):
        for j in range(n-1):k=i*n+j;F.append((k,k+1,k+n+1,k+n));U.append([(j/(n-1),1-i/(m-1)),((j+1)/(n-1),1-i/(m-1)),((j+1)/(n-1),1-(i+1)/(m-1)),(j/(n-1),1-(i+1)/(m-1))])
    add(P,F,WW,tex,U,'hip_panels')
panel(-2.68,-1.40,.69,(),'panel','robe_f',2.0);panel(-1.26,.18,.78,(),'patch','robe_l',4.4);panel(.36,2.60,.74,(),'tunic','robe_b',1.0);panel(2.74,3.54,.83,(),'panel','robe_r',.2)
# Wrapped forearm and ankle fabric follows the actual segment axes, never a massive gauntlet or boot.
def limbwrap(a,b,start,end,r,tex,bone,twist=0):
    a,b=Vector(a),Vector(b);axis=(b-a).normalized();ex=axis.cross(Vector((0,1,0))).normalized();ey=axis.cross(ex).normalized();P=[];WW=[];F=[];U=[];n=30;m=12
    for i in range(m):
        t=i/(m-1);f=start+(end-start)*t;rad=(1-t)*r[0]+t*r[1]
        for j in range(n+1):
            th=j/n*math.tau; fold=.0021*math.sin(th*3+twist)+.003*math.sin(t*math.tau*3+th*.5);u=math.cos(th);v=math.sin(th);p=a+(b-a)*f+ex*u*(rad+fold)+ey*v*(rad*.88+fold);P.append(tuple(p));WW.append({bone:1})
    for i in range(m-1):
        for j in range(n):k=i*(n+1)+j;F.append((k,k+1,k+n+2,k+n+1));U.append([(j/n,i/(m-1)),((j+1)/n,i/(m-1)),((j+1)/n,(i+1)/(m-1)),(j/n,(i+1)/(m-1))])
    slot={'lowerarm_l':'forearm_l_wrap','lowerarm_r':'forearm_r_wrap','calf_l':'ankle_l_wrap','calf_r':'ankle_r_wrap'}[bone];add(P,F,WW,tex,U,slot)
limbwrap(B['lowerarm_r'][1],B['hand_r'][1],.49,.89,(.050,.041),'wrap','lowerarm_r',.8)
limbwrap(B['lowerarm_l'][1],B['hand_l'][1],.70,.96,(.044,.038),'belt','lowerarm_l',.1)
# Deliberately leave bare human feet, with narrow linen shank bindings above them.
limbwrap(B['calf_l'][1],B['foot_l'][1],.75,.90,(.051,.046),'wrap','calf_l',.7)
limbwrap(B['calf_r'][1],B['foot_r'][1],.80,.95,(.050,.044),'patch','calf_r',1.2)
# Two smoothly cut rag sash strips, ray-conform to the authored torso. Continuous cloth edges rather than pixel stair steps.
# Each front/back panel follows real chest shape; width varies where the sash is gathered at the waist.
bvh=BVHTree.FromPolygons([Vector(q) for q in topP],[[i for i,t in f] for f in tops],all_triangles=False)
for side in (-1,1):
    P=[];WW=[];F=[];U=[];m=27;n=9
    for i in range(m):
        t=i/(m-1);cx=.140-.240*t;cz=1.545-.485*t;wid=.047+.009*math.sin(t*math.pi)+.003*math.sin(t*23)
        for j in range(n):
            u=j/(n-1)-.5; x=cx+u*wid*1.55; z=cz-u*wid*.95;loc=Vector((x,side*1.,z));v,nrm,idx,dist=bvh.ray_cast(loc,Vector((0,-side,0)),2.)
            if v is None:
                yy=side*(.125+.03*math.sin(t*math.pi));v=Vector((x,yy,z))
            off=.010+.003*math.sin(u*math.tau*2+t*6);v.y+=side*off;P.append(tuple(v));a=max(0,min(1,(z-1.11)/.27));WW.append(normalize({'spine_03':a,'pelvis':(1-a)*.45,'spine_02':(1-a)*.55}))
    for i in range(m-1):
        for j in range(n-1):k=i*n+j;F.append((k,k+1,k+n+1,k+n) if side==-1 else (k+n,k+n+1,k+1,k));U.append([(j/(n-1),1-i/(m-1)),((j+1)/(n-1),1-i/(m-1)),((j+1)/(n-1),1-(i+1)/(m-1)),(j/(n-1),1-(i+1)/(m-1))] if side==-1 else [(j/(n-1),1-(i+1)/(m-1)),((j+1)/(n-1),1-(i+1)/(m-1)),((j+1)/(n-1),1-i/(m-1)),(j/(n-1),1-i/(m-1))])
    add(P,F,WW,'patch',U,'torso_outer')
# Small hand-sewn fabric repair patches. They are thin conformal cloth with rough edge geometry and thread repairs,
# not armour plates. Dark damaged shirt remains visible; patch positions break the overly symmetric silhouette.
def sew_patch(cx,cz,w,h,side,tex,rot=0):
    n=7;m=8;P=[];WW=[];F=[];U=[]
    def point(u,v,extra=0):
        dx=(u-.5)*w; dz=(v-.5)*h; x=cx+dx*math.cos(rot)-dz*math.sin(rot); z=cz+dx*math.sin(rot)+dz*math.cos(rot)
        v0,nrm,idx,dist=shirt_tree.ray_cast(Vector((x,side*.8,z)),Vector((0,-side,0)),1.5)
        if v0 is None:v0=Vector((x,side*.128,z))
        v0.y+=side*(.003+extra);return v0
    for i in range(m):
        v=i/(m-1)
        for j in range(n):
            u=j/(n-1);uu=u+(.022*math.sin(v*39) if j in (0,n-1) else 0);vv=v+(.025*math.cos(u*28) if i in (0,m-1) else 0);p=point(uu,vv);P.append(tuple(p));a=max(0,min(1,(p.z-1.14)/.28));WW.append(normalize({'spine_03':a,'spine_02':1-a}))
    for i in range(m-1):
        for j in range(n-1):k=i*n+j;F.append((k,k+1,k+n+1,k+n));U.append([(j/(n-1),i/(m-1)),((j+1)/(n-1),i/(m-1)),((j+1)/(n-1),(i+1)/(m-1)),(j/(n-1),(i+1)/(m-1))])
    add(P,F,WW,tex,U,'torso_outer')
    # A few hand-stitched repair threads: short cloth strips, tiny geometry, readable at close inspection.
    for edge in range(4):
        for j in range(3,11,2):
            t=j/13
            U0=(.085,t) if edge==0 else (.92,t) if edge==1 else (t,.08) if edge==2 else (t,.92)
            u,v=U0;du=.07 if edge in (0,1) else .012;dv=.014 if edge in (0,1) else .07; ss=.006
            pts=[point(u-du,v-dv,ss),point(u+du,v+dv,ss),point(u+du+.018,v+dv+.016,ss),point(u-du+.018,v-dv+.016,ss)]; wz=max(0,min(1,(pts[0].z-1.14)/.28));add([tuple(q) for q in pts],[(0,1,2,3)],[normalize({'spine_03':wz,'spine_02':1-wz})]*4,'wrap')
sew_patch(-.067,1.34,.085,.098,-1,'patch',-.17)
sew_patch(.06,1.20,.105,.09,1,'panel',.19)
# Open neck: no floating collar, armour or jewellery.
# Build one skinned surface. No separate transparent objects, no optional chrome emission or armour fragments.
me=bpy.data.meshes.new('VesselFemaleRagsMesh');me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new('VesselFemaleRags',me);S.collection.objects.link(ob)
for p in me.polygons:p.use_smooth=True
slot_attr=me.attributes.new('aeg_slot','INT','FACE');slot_attr.data.foreach_set('value',np.array(part_tags,dtype=np.int32))
uvl=me.uv_layers.new(name='UVMap'); flat=np.array([q for f in uvs for q in f],dtype='float32').ravel();uvl.data.foreach_set('uv',flat)
mat=bpy.data.materials.new('Vessel_female_rags_atlas');mat.use_nodes=True;nodes=mat.node_tree.nodes;L=mat.node_tree.links;bs=nodes['Principled BSDF'];bs.inputs['Metallic'].default_value=0;bs.inputs['Roughness'].default_value=.86
for n,space in [('albedo','sRGB'),('normal','Non-Color'),('roughness','Non-Color')]:
    im=bpy.data.images.load(str(atlas/(n+'.png')));im.colorspace_settings.name=space;im.pack();tx=nodes.new('ShaderNodeTexImage');tx.image=im;tx.label=n
    if n=='albedo':L.new(tx.outputs['Color'],bs.inputs['Base Color'])
    elif n=='normal':nt=nodes.new('ShaderNodeNormalMap');nt.inputs['Strength'].default_value=1.;L.new(tx.outputs['Color'],nt.inputs['Color']);L.new(nt.outputs['Normal'],bs.inputs['Normal'])
    else:sep=nodes.new('ShaderNodeSeparateColor');L.new(tx.outputs['Color'],sep.inputs['Color']);L.new(sep.outputs['Green'],bs.inputs['Roughness'])
me.materials.append(mat)
arm=bpy.data.armatures.new('VesselFemaleSkeleton');ro=bpy.data.objects.new('Armature',arm);S.collection.objects.link(ro);bpy.context.view_layer.objects.active=ro;ro.select_set(True);bpy.ops.object.mode_set(mode='EDIT');eb={}
for n,(par,h) in B.items():
    b=arm.edit_bones.new(n);b.head=h;b.tail=h+A(0,0,.08);b.parent=eb.get(par);eb[n]=b
bpy.ops.object.mode_set(mode='OBJECT');gr={n:ob.vertex_groups.new(name=n) for n in B};wg=defaultdict(list)
for i,w in enumerate(weights):
    for n,x in normalize(w).items():wg[n,round(x,5)].append(i)
for (n,x),ids in wg.items():gr[n].add(ids,x,'REPLACE')
ob.parent=ro;md=ob.modifiers.new('Skin','ARMATURE');md.object=ro
# Triangulate at export, retaining skin & tangents. Deterministic output.
bpy.context.view_layer.objects.active=ob;ob.select_set(True);ro.select_set(True)
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_animations=False,export_skins=True,export_tangents=True,export_all_influences=False)
print('VESSEL MESH',len(verts),'vertices',len(faces),'faces; range',np.min(verts,0),np.max(verts,0)); print('Components',dict((k,component.count(k)) for k in T))
if reviews:
    p=Path(reviews[0]);p.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(p/'vessel_female_source.blend'))
    (p/'slots_source.json').write_text(json.dumps({'schema':1,'source_attribute':'aeg_slot','slots':{n:{'id':i,'faces':part_tags.count(i)} for n,i in SLOT_IDS.items()},'rig_rest':{n:{'parent':pn,'head_m':list(h)} for n,(pn,h) in B.items()}},indent=2))
    if '--source-only' in reviews:sys.exit(0)
    S.render.engine='CYCLES';S.cycles.samples=10;S.cycles.use_denoising=True;S.render.threads_mode='FIXED';S.render.threads=2
    S.world=bpy.data.worlds.new('world');S.world.use_nodes=True;S.world.node_tree.nodes['Background'].inputs[0].default_value=(.10,.115,.13,1);S.world.node_tree.nodes['Background'].inputs[1].default_value=.6
    def light(name,loc,energy,color,size,target=(0,0,1.2)):
        d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.color=color;d.size=size;o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    light('Key above',(-3,-4,6),650,(1,.9,.78),3);light('Neutral rim',(2,3,4.5),330,(.70,.81,1),2);light('Soft bounce',(3,-2,2.0),85,(.88,.91,1),3)
    # neutral studio floor, only in reviews
    bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.006)); floor=bpy.context.object;fm=bpy.data.materials.new('neutral floor');fm.diffuse_color=(.10,.105,.11,1);floor.data.materials.append(fm)
    cd=bpy.data.cameras.new('ReviewCamera');co=bpy.data.objects.new('ReviewCamera',cd);S.collection.objects.link(co);S.camera=co;cd.type='ORTHO';S.view_settings.view_transform='AgX';S.render.image_settings.file_format='PNG'
    for name,pos,target,scale,w,h in [('front',(-.10,-5,1.04),(0,0,.95),2.2,620,880),('threequarter',(3,-5,2.10),(0,0,.97),2.2,620,880),('rear',(0,5,1.60),(0,0,.95),2.2,620,880),('isometric',(0,-9.75,14.87),(0,0,.9),9.6,960,540),('head',(-.25,-3,2.0),(0,0,1.65),.54,440,440)]:
        co.location=pos;co.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler();cd.ortho_scale=scale;S.render.resolution_x=w;S.render.resolution_y=h;S.render.resolution_percentage=100;S.render.filepath=str(p/(name+'.png'));bpy.ops.render.render(write_still=True)
