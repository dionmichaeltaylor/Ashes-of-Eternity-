"""R7 male Vessel art proposal: adult anatomical base, angular weathered face, layered torn charcoal cloth, wrapped boots.
Separate from R6 approved gameplay asset. blender -b -t 2 --python tools/hero_r7/model.py -- SOURCE ATLAS OUT [REVIEW_DIR]
All sources are CC0 public assets; bespoke garment recut, folds, wraps, facial fitting and material authoring here.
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
# Mature lean male profile, informed by approved creator concept but not fixed story identity.
# Actual anatomical CC0 adult macro targets, then restrained jaw, cheek, nose, brow and age sculpt morphs.
macro=[('caucasian-male-young',.52),('caucasian-male-old',.48),('universal-male-young-averagemuscle-minweight',.18),('head-age-incr',.45),('head-fat-decr',.22),('head-rectangular',.22),('chin-bones-incr',.28),('chin-width-incr',.16),('chin-jaw-drop-incr',.15),('l-cheek-volume-decr',.22),('r-cheek-volume-decr',.22),('l-cheek-bones-incr',.18),('r-cheek-bones-incr',.18),('eyebrows-trans-down',.15),('eyebrows-angle-down',.15),('nose-hump-incr',.18),('nose-scale-vert-incr',.12),('nose-scale-depth-incr',.12),('mouth-lowerlip-volume-decr',.10)]
for target,strength in macro:
    for l in open(src/(target+'.target')):
        t=l.split()
        if len(t)==4 and t[0].isdigit():raw[int(t[0])]+=float(strength)*np.array(list(map(float,t[1:])))
raw_ground=float(raw[:13380,1].min());scale=1.88/float(raw[:13380,1].max()-raw_ground)
rig=json.load(open(src/'default.mhskel')); sw=json.load(open(src/'default_weights.mhw'))['weights']
# Anatomical shape starts in the anatomical source A-pose, centered above soles; retarget via source bone line and rest joint weighting.
def conv(v):
    v=np.asarray(v);return np.stack([v[...,0]*scale,(.15-v[...,2])*scale,(v[...,1]-raw_ground)*scale],axis=-1)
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
T={'skinhead':(0,0,1024),'skin':(512,1536,512),'garment':(1024,0,1024),'scarf':(0,1024,512),'wrap':(512,1024,512),'panel':(1024,1024,512),'belt':(1536,1024,512),'patch':(1024,1024,512),'hair':(0,1536,512),'eye':(1024,1536,256),'brow':(1280,1536,256),'tunic':(0,1024,512),'pants':(1536,1536,512),'boot':(1536,1536,512)}
def at(tile,u,v):
    x,y,s=T[tile];pad=4;return ((x+pad+(s-2*pad)*u)/2048,1-(y+pad+(s-2*pad)*(1-v))/2048)
verts=[];weights=[];faces=[];uvs=[];component=[];part_tags=[]
SLOT_IDS={'body_skin':1,'head_hair':2,'head_eyes':3,'torso_outer':4,'legs_outer':5,'waist_binding':6,'hip_panels':7,'forearm_l_wrap':8,'forearm_r_wrap':9,'ankle_l_wrap':10,'ankle_r_wrap':11,'shoe_l':12,'shoe_r':13}
DEFAULT_SLOT={'skinhead':'body_skin','skin':'body_skin','hair':'head_hair','eye':'head_eyes','garment':'torso_outer','wrap':'torso_outer','belt':'waist_binding','panel':'hip_panels','patch':'torso_outer','tunic':'hip_panels','pants':'legs_outer','boot':'shoe_l','scarf':'torso_outer','brow':'head_brows'}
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
def refit_proxy(folder,stem):
    cv,cu,cg=loadobj(folder/(stem+'.obj')); refs=[];started=False;scales={}
    for l in open(folder/(stem+'.mhclo')):
        tt=l.split()
        if not tt or tt[0].startswith('#'):continue
        if tt[0] in ('x_scale','y_scale','z_scale'):
            a,b,val=int(tt[1]),int(tt[2]),float(tt[3]);scales[tt[0][0]]=np.clip(abs(raw[a,'xyz'.index(tt[0][0])]-raw[b,'xyz'.index(tt[0][0])])/max(.001,val),.75,1.25)
        if tt[0]=='verts':started=True;continue
        if tt[0]=='delete_verts':break
        if started and tt[0].lstrip('-').isdigit():refs.append(tt)
    assert len(refs)==len(cv),(stem,len(refs),len(cv));ww=[];mapped=[];axis_scale=np.array([scales.get(k,1.) for k in 'xyz'])
    for q in refs:
        if len(q)==1:ww.append(W[int(q[0])]);mapped.append(raw[int(q[0])]);continue
        ki=list(map(int,q[:3]));f0=np.array(list(map(float,q[3:6])));mapped.append((raw[ki]*f0[:,None]).sum(0)+np.array(list(map(float,q[6:9])))*axis_scale);fractions=np.clip(f0,0,None);fractions/=max(1e-8,fractions.sum());w=defaultdict(float)
        for j,f in zip(ki,fractions):
            for n,x in W[j].items():w[n]+=float(f)*x
        ww.append(normalize(w))
    return np.array(mapped),cu,cg,ww
# Actual fitted long-sleeve garment topology and baked folds from a CC0 source. Re-cut the apparel into
# dark medieval cloth (all original modern diffuse excluded). Shirt sleeves and hem are sculpted asymmetrically.
folder=src/'clothes/male_casualsuit01';cv,cu,cg,CW=refit_proxy(folder,'male_casualsuit01');allcf=[f for fs in cg.values() for f in fs]
def is_pants(f):
    u=float(np.mean([cu[t,0] for i,t in f]));return .35<u<.715 and np.mean([cv[i,1] for i,t in f])<2.8
pants=[f for f in allcf if is_pants(f)];tops=[f for f in allcf if not is_pants(f) and not (.715<np.mean([cu[t,0] for i,t in f])<.79 and .285<np.mean([cu[t,1] for i,t in f])<.49 and np.mean([cv[i,1] for i,t in f])>5.2)];ctop={i for f in tops for i,t in f};cpants={i for f in pants for i,t in f};clothraw=cv.copy();low=min(cv[i,1] for i in ctop)
print('TAILOR SOURCE',len(tops),len(pants),'shirt y floor',low)
for i in ctop:
    x,y,z=cv[i];k=max(0,min(1,(low+2.0-y)/2.0));
    if abs(x)<2.2:
        clothraw[i,1]-=k*k*(.63+.16*math.sin(x*6+z*5)+.05*math.cos(z*14));clothraw[i,0]*=1+.035*k;clothraw[i,2]+=.06*k*np.sign(z-.3)
    # Loosen short rag sleeve around elbow, avoid puffed armour shoulders.
    if abs(x)>2.0:clothraw[i,2]+=.035*math.sin(y*7+z*9)*max(0,1-abs(abs(x)-3.2)/1.8)
for i in cpants:
    x,y,z=cv[i];k=max(0,min(1,(-5.4-y)/1.8));clothraw[i,1]+=k*(.54+.10*math.sin(x*11+z*8));clothraw[i,0]*=1+.026*k
cvfit=np.array([fit(conv(q),w) for q,w in zip(clothraw,CW)])
# Clip sleeves along a sculpted irregular continuous boundary (not blocky face deletion).
# Edge intersections are shared, with interpolated UV and skin weights; this retains coherent cloth deformation.
P=list(cvfit);CWW=list(CW);CU=list(cu);edge={};clipped=[];new_cut=[]
def cut_value(i):
    x,y,z=clothraw[i];limit=(3.52 if x>0 else 3.82)+.12*math.sin(y*9+z*6)+.09*math.sin(z*19-x*4)+.035*math.cos(y*27)
    return limit-abs(x)
def blended(a,b,t):
    w=defaultdict(float)
    for n,x in a.items():w[n]+=x*(1-t)
    for n,x in b.items():w[n]+=x*t
    return normalize(w)
for f in tops:
    q=[]
    for j,(i,ui) in enumerate(f):
        h,uh=f[j-1];a0=cut_value(h);b0=cut_value(i);aa=a0>=0;bb=b0>=0
        if aa!=bb:
            t=a0/(a0-b0);key=tuple(sorted((h,i)))
            if key in edge:vi=edge[key]
            else:
                vi=len(P);edge[key]=vi;P.append(np.array(cvfit[h])*(1-t)+np.array(cvfit[i])*t);CWW.append(blended(CW[h],CW[i],t));new_cut.append(vi)
            ti=len(CU);CU.append(cu[uh]*(1-t)+cu[ui]*t);q.append((vi,ti))
        if bb:q.append((i,ui))
    if len(q)>=3:clipped.append(q)
topP=np.array(P);tops=clipped;subset(tops,topP,CWW,'garment',np.array(CU),'torso_outer');subset(pants,cvfit,CW,'garment',cu,'legs_outer')
# Real small frayed sleeve threads from the cut border, attached to the actual edge weights.
for ix in new_cut[::4]:
    p=np.array(topP[ix]);w=CWW[ix];side='_l' if p[0]>0 else '_r';d=(B['hand'+side][1]-B['lowerarm'+side][1]);d/=np.linalg.norm(d);length=.008+.012*(.5+.5*math.sin(ix*7.13));s=Vector(d).cross(Vector((0,1,0))).normalized();q=[p+np.array(s)*.0013,p-np.array(s)*.0013,p+d*length-np.array(s)*.0005,p+d*length+np.array(s)*.0005];add(q,[(0,1,2,3)],[w]*4,'wrap',slot='torso_outer')
# Remove body faces well inside the clothing to prevent poke-through and needless mobile geometry;
# retain edge collar, hands, arms and feet with margin (skin is not a cloth displacement).
def under(q):
    x,y,z=q;ax=abs(x)
    if -.35<y<5.50 and ax<1.64:return True
    limb_cut=(3.52 if x>0 else 3.82)+.12*math.sin(y*9+z*6)+.09*math.sin(z*19-x*4)+.035*math.cos(y*27)
    if y>2.55 and ax>1.46 and ax<limb_cut-.13 and y<6.4:return True
    if -6.18<y<1.3 and ax<2.75:return True
    return False
body=[f for f in groups['body'] if not under(raw[[i for i,t in f]].mean(0)) and original_raw[[i for i,t in f],1].mean()>-6.40]
# Source head photo isolated in a dedicated high-texel-density tile. Exact crop is shared with atlas.py.
HEAD_RECT=(.60,.10,1.0,.875);headfaces=[];bodyfaces=[]
for f in body:
    coords=np.array([uv[t] for i,t in f]);top=1-coords[:,1];
    if original_raw[[i for i,t in f],1].mean()>6.02 and np.all(coords[:,0]>=HEAD_RECT[0]) and np.all(coords[:,0]<=HEAD_RECT[2]) and np.all(top>=HEAD_RECT[1]) and np.all(top<=HEAD_RECT[3]):headfaces.append(f)
    else:bodyfaces.append(f)
headUV=uv.copy();headUV[:,0]=(uv[:,0]-HEAD_RECT[0])/(HEAD_RECT[2]-HEAD_RECT[0]);headUV[:,1]=1-(1-uv[:,1]-HEAD_RECT[1])/(HEAD_RECT[3]-HEAD_RECT[1]);subset(headfaces,V,W,'skinhead',headUV,'body_skin');subset(bodyfaces,V,W,'skin',uv,'body_skin')
# Actual dishevelled short hair, remapped from mature head morph. Opaque geometry trim retains strands without card overdraw.
hair='short02';hv,hu,hf,hw=refit_proxy(src/'hair'/hair,hair);hp=np.array([fit(conv(q),w) for q,w in zip(hv,hw)])
# Uneven subtle outer crown volume from sculpted hair locks, not floating procedural spikes.
headtop=float(V[:13380,2].max());
for i,p in enumerate(hp):
    x,y,z=p;top=max(0,min(1,(z-(headtop-.19))/.20));hp[i,2]+=.004*top*math.sin(x*49+y*27)**2;hp[i,0]+=.003*top*math.sin(y*51+z*18);hp[i,1]-=.002*top*math.sin(x*44+y*23)
    # Keep eyes free: sculpt the longer side-swept source fringe into uneven medium-short locks.
    fr=max(0,min(1,(-y-.055)/.085));hp[i,2]-=.009*fr*max(0,min(1,(headtop+.02-z)/.13))*(.45+.55*math.sin(x*52+y*16)**2);min_front=headtop-.117+.007*math.sin(x*58+.8);hp[i,2]+=max(0,min_front-hp[i,2])*fr*.85
def alpha_faces(groups,UV,path,cut):
    alpha=bpy.data.images.load(str(path));ap=np.array(alpha.pixels[:],dtype=float).reshape(alpha.size[1],alpha.size[0],4)[:,:,0];F=[]
    def at(q):x,y=np.clip(q,0,.999);return ap[int(y*ap.shape[0]),int(x*ap.shape[1])]
    for fs in groups.values():
        for f in fs:
            coords=[UV[t] for i,t in f];v=max(at(np.mean(coords,0)),sum(at(q) for q in coords)/len(coords));
            if v>cut:F.append(f)
    return F
subset(alpha_faces(hf,hu,atlas/'hair_alpha.png',.27),hp,[{'head':1.}]*len(hp),'hair',hu)
# Small irregular flyaway/fringe hairs grow from actual source hairline. Thin tapered 3D fibers rather than large clumps
# or painted stripes across the scalp. Most of each root stays buried in the real hair cap.
hair_faces=alpha_faces(hf,hu,atlas/'hair_alpha.png',.27);hair_tree=BVHTree.FromPolygons([Vector(q) for q in hp],[[i for i,t in f] for f in hair_faces],all_triangles=False)
for k in range(24):
    x=-.073+k/23*.143+.002*math.sin(k*2.7);hits=[]
    for z in np.linspace(headtop-.16,headtop+.005,26):
        p,nm,_,_=hair_tree.ray_cast(Vector((x,-.45,z)),Vector((0,1,0)),.72)
        if p is not None and p.y<-.055:hits.append(p)
    if not hits:continue
    p0=min(hits,key=lambda q:q.z);L=.010+.019*(.5+.5*math.sin(k*2.19));direction=.007*math.sin(k*.8)+.010;path=[]
    for i in range(9):
        t=i/8;path.append(Vector((p0.x+direction*t*t,p0.y+.004-.012*t-.004*math.sin(t*math.pi),p0.z+.015*(1-t)-L*t*t)))
    P0=[];F0=[];U0=[];n=5
    for i,p in enumerate(path):
        d=(path[min(8,i+1)]-path[max(0,i-1)]).normalized();s=d.cross(Vector((0,1,0))).normalized();q=d.cross(s).normalized();r=(.0014+.00045*math.sin(k*1.7)**2)*(1-.87*i/8)
        for j in range(n):th=j/n*math.tau;P0.append(tuple(p+s*math.cos(th)*r+q*math.sin(th)*r))
    for i in range(8):
        for j in range(n):ix=i*n+j;j2=(j+1)%n;F0.append((ix,i*n+j2,(i+1)*n+j2,(i+1)*n+j));U0.append([(.35+.006*j,.45+.025*i),(.35+.006*(j+1),.45+.025*i),(.35+.006*(j+1),.45+.025*(i+1)),(.35+.006*j,.45+.025*(i+1))])
    add(P0,F0,[{'head':1.}]*len(P0),'hair',U0,'head_hair')
# The real CC0 eyebrow source is baked into skinhead UV by atlas.py; no opaque face cards.
ev,eu,ef,ew=refit_proxy(src/'eyes/low-poly','low-poly');ep=np.array([conv(q) for q in ev]);subset([f for fs in ef.values() for f in fs],ep,[{'head':1.}]*len(ep),'eye',eu)
# Actual work boot mesh, remapped to human anatomical feet using its CC0 fit metadata, with soles above the ground plane.
bv,bu,bf,bw=refit_proxy(src/'clothes/shoes03','shoes03');bp=np.array([fit(conv(q),w) for q,w in zip(bv,bw)]);bp[:,2]-=min(0.,float(bp[:,2].min())-.003); bff=[f for fs in bf.values() for f in fs]
for sign,slot in [(1,'shoe_l'),(-1,'shoe_r')]:subset([f for f in bff if np.mean([bv[i,0] for i,t in f])*sign>=0],bp,bw,'boot',bu,slot)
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
    P=[];WW=[];F=[];U=[];n=44;m=6
    for i in range(m):
        t=i/(m-1)
        for j in range(n+1):
            th=j/n*math.tau;z=z0+(z1-z0)*t+.009*math.sin(th*3+turn)+.008*math.sin(th*7+t*3);p=waist_surface(th,z,off+.003*math.sin(th*11+t*math.pi*2));P.append(tuple(p));WW.append({'pelvis':.86,'spine_01':.14})
    for i in range(m-1):
        for j in range(n):k=i*(n+1)+j;F.append((k,k+1,k+n+2,k+n+1));U.append([(j/n,i/(m-1)),((j+1)/n,i/(m-1)),((j+1)/n,(i+1)/(m-1)),(j/n,(i+1)/(m-1))])
    add(P,F,WW,tex,U,'waist_binding')
# Broad dark cloth waist binding under narrow rough cord wraps. Rest follows anatomically fitted shirt surface.
tailored_band(1.045,1.115,.012,'scarf',.3);tailored_band(1.028,1.072,.018,'wrap',1.5);tailored_band(1.082,1.126,.020,'panel',.6)
# Braided waist cords following true waist. Tapered tubes are actual accessory geometry, thin, never armor.
def tube_path(path,r,tex,weights0,slot,n=6):
    P0=[];F0=[];U0=[];m=len(path)
    for i,p in enumerate(path):
        T0=Vector(path[min(m-1,i+1)])-Vector(path[max(0,i-1)]);T0.normalize();up=Vector((0,0,1)) if abs(T0.z)<.92 else Vector((0,1,0));ex=T0.cross(up).normalized();ey=T0.cross(ex).normalized()
        for j in range(n):
            th=j/n*math.tau;R0=r*(1+.10*math.sin(i*.9+th*3));P0.append(tuple(Vector(p)+ex*math.cos(th)*R0+ey*math.sin(th)*R0))
    for i in range(m-1):
        for j in range(n):k=i*n+j;j2=(j+1)%n;F0.append((k,i*n+j2,(i+1)*n+j2,(i+1)*n+j));U0.append([(j/n,i/(m-1)),((j+1)/n,i/(m-1)),((j+1)/n,(i+1)/(m-1)),(j/n,(i+1)/(m-1))])
    add(P0,F0,[weights0]*len(P0),tex,U0,slot)
for i in range(3):
    path=[]
    for j in range(44):th=j/43*math.tau;z=1.051+.024*i+.008*math.sin(th*2+i);path.append(tuple(waist_surface(th,z,.025+.002*i)))
    tube_path(path,.0044,'wrap',{'pelvis':.85,'spine_01':.15},'waist_binding')
knot=np.array(waist_surface(-.95,1.08,.035));tube_path([knot+np.array([.012*math.sin(t*math.tau),-.009*math.cos(t*math.tau),.010*math.cos(t*math.tau)]) for t in np.linspace(0,1,20)],.0053,'wrap',{'pelvis':1},'waist_binding')
for q in (-1,1):tube_path([knot+np.array([q*.020*t+.007*math.sin(t*4),-.005-.018*t,-.020-.15*t]) for t in np.linspace(0,1,22)],.0035,'wrap',{'pelvis':1},'waist_binding')
# Real wrapped, folded scarf strips around neck, rather than a flat shoulder tray. Curved vertical/radial section,
# asymmetric sag, and layered mantle tail. The reference's rolled folds expose the neck and lie against the torso.
body_tree=BVHTree.FromPolygons([Vector(q) for q in V],[[i for i,t in f] for f in groups['body']],all_triangles=False)
def scarf_wrap(layer):
    P0=[];WW=[];F0=[];U=[];n=96;m=12;ends=[];turn=.98 if layer==0 else .95
    for i in range(m):
        u=2*i/(m-1)-1
        for j in range(n+1):
            t=j/n;th=-.7+math.tau*turn*t+layer*.7;fr=max(0.,-math.sin(th));bk=max(0.,math.sin(th));sag=.033*fr+.011*bk;zc=1.588-.032*layer-sag+(.013*math.sin(th*.9+layer));rr=.106+.038*layer+.018*(1-u)+.008*math.cos(u*math.pi*1.7+th*.85);ry=.082+.030*layer+.024*(1-u)+.006*math.cos(u*math.pi*1.3+th);
            x=rr*math.cos(th);y=-.015+ry*math.sin(th);z=zc+u*(.037 if layer==0 else .040)+.035*abs(math.cos(th))+.004*math.sin(u*math.pi*2+th*2)+.005*math.sin(th*3)*(1-abs(u));rad=Vector((math.cos(th),math.sin(th),0));center=Vector((0,-.015,z));desired=Vector((x,y,z));
            # Keep each fold outside actual shirt/neck; radial support preserves rounded scarf volume.
            far=center+rad*.235;hits=[]
            for tr in (shirt_tree,body_tree):
                v,nm,k,dist=tr.ray_cast(far,-rad,.235)
                if v is not None:hits.append((dist,v))
            if hits:
                v=min(hits,key=lambda k:k[0])[1];r_support=min(.225,(v-center).dot(rad)+.009+.011*layer)
                if (desired-center).dot(rad)<r_support:desired=center+rad*r_support
            P0.append(tuple(desired));neck=.18*(1-layer*.6)*(.5+.5*u);a=min(.17,max(0,(abs(desired.x)-.12)/.3));WW.append(normalize({'spine_03':1-a-neck,'neck_01':neck,('clavicle_l' if desired.x>0 else 'clavicle_r'):a}))
    for i in range(m-1):
        for j in range(n):q=i*(n+1)+j;F0.append((q,q+1,q+n+2,q+n+1));U.append([(j/n,i/(m-1)),((j+1)/n,i/(m-1)),((j+1)/n,(i+1)/(m-1)),(j/n,(i+1)/(m-1))])
    add(P0,F0,WW,'scarf' if layer==0 else 'panel',U,'torso_outer')
scarf_wrap(0);scarf_wrap(1)
# One soft torn back/shoulder tail (not hard collar). Ray-conform to actual shirt back and taper with gravity.
P0=[];WW=[];F0=[];U=[];m=18;n=17
for i in range(m):
    t=i/(m-1);cx=.020+.075*t;zc=1.56-.25*t;wid=.155*(1-.52*t)
    for j in range(n):
        u=2*j/(n-1)-1;x=cx+wid*u;z=zc+.025*t*math.sin(u*7)+.019*t*t*math.sin(u*17+1.4);v,nm,k,dist=shirt_tree.ray_cast(Vector((x,.65,z)),Vector((0,-1,0)),1.2);y=v.y+.013 if v is not None else .13+.02*t;y+=.009*t*math.sin(u*12+t*5);P0.append((x,y,z));a=max(0,min(.45,(1.56-z)/.5));WW.append({'spine_03':1-a,'spine_02':a})
for i in range(m-1):
    for j in range(n-1):q=i*n+j;F0.append((q,q+1,q+n+1,q+n));U.append([(j/(n-1),1-i/(m-1)),((j+1)/(n-1),1-i/(m-1)),((j+1)/(n-1),1-(i+1)/(m-1)),(j/(n-1),1-(i+1)/(m-1))])
add(P0,F0,WW,'scarf',U,'torso_outer')
# Uneven overlapping rag panels hang mechanically from the belt, with deliberate large ripped contours.
# Real cloth folds and independent optional robe bones. Small split gaps permit locomotion.
def rag_panel(th0,th1,hem,bone,mat,phase):
    m=14;n=22;P0=[];WW=[];F0=[];U0=[];outer=[]
    for i in range(m):
        t=i/(m-1)
        for j in range(n):
            u=j/(n-1);th=th0+(th1-th0)*u;end=float(np.interp(u,np.linspace(0,1,len(hem)),hem))+.012*math.sin(u*33+phase);z=(1-t)*1.055+t*end;start=np.array(waist_surface(th,1.055,.030));front=max(0,-math.sin(th));back=max(0,math.sin(th));fold=(.003+.015*t)*math.sin(u*math.tau*3.5+phase)+.007*t*math.sin(u*math.tau*7+phase*.5);x=start[0]+(t*.047+fold)*math.cos(th);y=start[1]+(t*(.063+.032*front)+fold)*math.sin(th);z+=.007*math.sin(t*13+u*8);a=max(0,min(1,t*1.7));side='thigh_l' if x>0 else 'thigh_r';ww=normalize({'pelvis':1-a,bone:a*.80,side:a*.20});P0.append((x,y,z));WW.append(ww)
            if i==m-1:outer.append((np.array([x,y,z]),ww))
    for i in range(m-1):
        for j in range(n-1):k=i*n+j;F0.append((k,k+1,k+n+1,k+n));U0.append([(j/(n-1),1-i/(m-1)),((j+1)/(n-1),1-i/(m-1)),((j+1)/(n-1),1-(i+1)/(m-1)),(j/(n-1),1-(i+1)/(m-1))])
    add(P0,F0,WW,mat,U0,'hip_panels')
    # Fine thread repair stitches run sparsely along a torn side edge (millimetre geometry).
    for i0 in range(2,m-2,3):
        for j0 in (0,n-1):
            k=i0*n+j0;p=np.array(P0[k]);inside=np.array(P0[k+(1 if j0==0 else -1)]);d=inside-p;d/=max(1e-8,np.linalg.norm(d));v=np.array(P0[min(m-1,i0+1)*n+j0])-p;v/=max(1e-8,np.linalg.norm(v));rad=np.array([p[0],p[1]+.012,0]);rad/=max(1e-8,np.linalg.norm(rad));a0=p+d*.003+rad*.002;b0=a0+v*.006+d*.003;S0=[a0-v*.00045,a0+v*.00045,b0+v*.00045,b0-v*.00045];add(S0,[(0,1,2,3)],[WW[k]]*4,'wrap',slot='hip_panels')
    for i,(p,w) in enumerate(outer[::2]):
        xshift=.003*math.sin(i*4);L=.010+.016*(.5+.5*math.sin(i*2.77+phase));q=[p+np.array([.0018,0,0]),p-np.array([.0018,0,0]),p+np.array([xshift-.0006,.003,-L]),p+np.array([xshift+.0006,.003,-L])];add(q,[(0,1,2,3)],[w]*4,mat,slot='hip_panels')
rag_panel(-2.68,-1.45,[.72,.62,.52,.61,.44,.50,.57],'robe_f','panel',1.1)
rag_panel(-1.38,-.23,[.64,.49,.61,.38,.45,.51,.69],'robe_l','scarf',2.9)
rag_panel(.08,1.70,[.68,.58,.47,.53,.41,.57,.64],'robe_b','scarf',1.6)
rag_panel(1.82,3.51,[.69,.59,.55,.72,.48,.67,.79],'robe_r','panel',4.2)
rag_panel(-2.78,-1.67,[.94,.86,.74,.70,.79,.90],'robe_f','scarf',2.2)
# Individual thin spiral cloth bindings fit actual surrounding limb, shirt, pants and work boot surfaces.
# Ray-conform from outside along the radial direction; prevents bulky floating cuffs.
arm_tree=BVHTree.FromPolygons([Vector(q) for q in V],[[i for i,t in f] for f in groups['body']],all_triangles=False)
boot_tree=BVHTree.FromPolygons([Vector(q) for q in bp],[[i for i,t in f] for f in bff],all_triangles=False)
pant_tree=BVHTree.FromPolygons([Vector(q) for q in cvfit],[[i for i,t in f] for f in pants],all_triangles=False)
def helix(a,b,start,end,turns,width,r0,r1,tex,base,slot,phase=0):
    a,b=Vector(a),Vector(b);axis=(b-a).normalized();ex=axis.cross(Vector((0,1,0))).normalized();ey=axis.cross(ex).normalized();P0=[];WW=[];F0=[];U0=[];m=int(turns*29)+1;n=4;trees=(arm_tree,shirt_tree) if 'forearm' in slot else (boot_tree,pant_tree)
    # Measure actual underlying radius in a sparse grid, smooth it along shank and around circumference.
    nz=20;nt=28;rad=np.zeros((nz,nt));
    for i in range(nz):
        t=i/(nz-1);center=a+(b-a)*(start+(end-start)*t)
        for j in range(nt):
            th=j/nt*math.tau;d=ex*math.cos(th)+ey*math.sin(th);loc=center+d*.19;hits=[]
            for tr in trees:
                v,nm,ix,dist=tr.ray_cast(loc,-d,.19)
                if v is not None:hits.append((dist,v))
            if hits:rad[i,j]=(min(hits,key=lambda q:q[0])[1]-center).dot(d)
            else:rad[i,j]=r0*(1-t)+r1*t
    # Soft circular and longitudinal filtering retains natural oval anatomy but eliminates discontinuities at hems.
    rad=np.clip(rad,.031 if 'forearm' in slot else .043,.074 if 'forearm' in slot else .085)
    for k in range(3):rad=(rad*2+np.roll(rad,1,1)+np.roll(rad,-1,1)+np.vstack([rad[0:1],rad[:-1]])+np.vstack([rad[1:],rad[-1:]]))/6.
    def radi(t,th):
        fi=np.clip(t,0,1)*(nz-1);i=int(fi);j=(th%math.tau)/math.tau*nt;k=int(j)%nt;return float((1-(fi-i))*((1-(j-int(j)))*rad[i,k]+(j-int(j))*rad[i,(k+1)%nt])+(fi-i)*((1-(j-int(j)))*rad[min(nz-1,i+1),k]+(j-int(j))*rad[min(nz-1,i+1),(k+1)%nt]))
    # Foot shank foundation band prevents abrupt visible openings between spirals. Real tight textile, not a cuff.
    if 'ankle' in slot:
        PP=[];FF=[];UU=[];k0=12;k1=34
        for i in range(k0):
            t=i/(k0-1);center=a+(b-a)*(start+(end-start)*t)
            for j in range(k1+1):th=j/k1*math.tau;d=ex*math.cos(th)+ey*math.sin(th);PP.append(tuple(center+d*(radi(t,th)+.006)))
        for i in range(k0-1):
            for j in range(k1):q=i*(k1+1)+j;FF.append((q,q+1,q+k1+2,q+k1+1));UU.append([(j/k1,i/(k0-1)),((j+1)/k1,i/(k0-1)),((j+1)/k1,(i+1)/(k0-1)),(j/k1,(i+1)/(k0-1))])
        add(PP,FF,[{base:1.}]*len(PP),'scarf',UU,slot)
    for i in range(m):
        t=i/(m-1);th=math.tau*turns*t+phase;f=start+(end-start)*t;d=ex*math.cos(th)+ey*math.sin(th);radius=radi(t,th)+(.009 if 'ankle' in slot else .005)
        for j in range(n):
            u=2*j/(n-1)-1;w=width*.5*(.95+.045*math.sin(th*4+t*11));center=a+(b-a)*f+axis*(u*w);p=center+d*(radius+.0015*math.cos(u*math.pi*.5)+.0008*math.sin(th*3+u*2));P0.append(tuple(p));WW.append({base:1.})
    for i in range(m-1):
        for j in range(n-1):k=i*n+j;F0.append((k,k+1,k+n+1,k+n));U0.append([(i/(m-1),j/(n-1)),(i/(m-1),(j+1)/(n-1)),((i+1)/(m-1),(j+1)/(n-1)),((i+1)/(m-1),j/(n-1))])
    add(P0,F0,WW,tex,U0,slot)
for side,phase in [('_l',1.0),('_r',2.0)]:
    helix(B['lowerarm'+side][1],B['hand'+side][1],.55,.92,3.7,.027,.048,.041,'wrap','lowerarm'+side,'forearm'+side+'_wrap',phase)
    helix(B['calf'+side][1],B['foot'+side][1],.46,.83,5.0,.041,.064,.058,'wrap','calf'+side,'ankle'+side+'_wrap',phase+.7)
# Build one skinned surface. No separate transparent objects, no optional chrome emission or armour fragments.
me=bpy.data.meshes.new('VesselRagsMesh');me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new('VesselRagsHeroR7',me);S.collection.objects.link(ob)
for p in me.polygons:p.use_smooth=True
slot_attr=me.attributes.new('aeg_slot','INT','FACE');slot_attr.data.foreach_set('value',np.array(part_tags,dtype=np.int32))
uvl=me.uv_layers.new(name='UVMap'); flat=np.array([q for f in uvs for q in f],dtype='float32').ravel();uvl.data.foreach_set('uv',flat)
mat=bpy.data.materials.new('Vessel_rags_atlas');mat.use_nodes=True;nodes=mat.node_tree.nodes;L=mat.node_tree.links;bs=nodes['Principled BSDF'];bs.inputs['Metallic'].default_value=0;bs.inputs['Roughness'].default_value=.86
for n,space in [('albedo','sRGB'),('normal','Non-Color'),('roughness','Non-Color')]:
    im=bpy.data.images.load(str(atlas/(n+'.png')));im.colorspace_settings.name=space;im.pack();tx=nodes.new('ShaderNodeTexImage');tx.image=im;tx.label=n
    if n=='albedo':L.new(tx.outputs['Color'],bs.inputs['Base Color'])
    elif n=='normal':nt=nodes.new('ShaderNodeNormalMap');nt.inputs['Strength'].default_value=1.;L.new(tx.outputs['Color'],nt.inputs['Color']);L.new(nt.outputs['Normal'],bs.inputs['Normal'])
    else:sep=nodes.new('ShaderNodeSeparateColor');L.new(tx.outputs['Color'],sep.inputs['Color']);L.new(sep.outputs['Green'],bs.inputs['Roughness'])
me.materials.append(mat)
arm=bpy.data.armatures.new('VesselSkeleton');ro=bpy.data.objects.new('Armature',arm);S.collection.objects.link(ro);bpy.context.view_layer.objects.active=ro;ro.select_set(True);bpy.ops.object.mode_set(mode='EDIT');eb={}
for n,(par,h) in B.items():
    b=arm.edit_bones.new(n);b.head=h;b.tail=h+A(0,0,.08);b.parent=eb.get(par);eb[n]=b
bpy.ops.object.mode_set(mode='OBJECT');gr={n:ob.vertex_groups.new(name=n) for n in B};wg=defaultdict(list)
for i,w in enumerate(weights):
    for n,x in normalize(w).items():wg[n,round(x,5)].append(i)
for (n,x),ids in wg.items():gr[n].add(ids,x,'REPLACE')
ob.parent=ro;md=ob.modifiers.new('Skin','ARMATURE');md.object=ro
# Tangents must be authored explicitly. Sleeve clipping produces small ngons; triangulate an export-only copy,
# preserving the editable source quads, MHCLO-derived UVs, all skin weights, and wardrobe face tags.
bpy.ops.object.select_all(action='DESELECT');export_ob=ob.copy();export_ob.data=ob.data.copy();S.collection.objects.link(export_ob);export_ob.name='VesselRagsHeroR7_Export';bpy.context.view_layer.objects.active=export_ob;export_ob.select_set(True);tri=export_ob.modifiers.new('Runtime triangulation','TRIANGULATE');export_ob.modifiers.move(len(export_ob.modifiers)-1,0);bpy.ops.object.modifier_apply(modifier=tri.name);export_ob.data.calc_tangents(uvmap='UVMap');ro.select_set(True)
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_animations=False,export_skins=True,export_tangents=True,export_all_influences=False)
bpy.data.objects.remove(export_ob,do_unlink=True);bpy.context.view_layer.objects.active=ob;ob.select_set(True)
print('VESSEL MESH',len(verts),'vertices',len(faces),'faces; range',np.min(verts,0),np.max(verts,0)); print('Components',dict((k,component.count(k)) for k in T))
if reviews:
    p=Path(reviews[0]);p.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(p/'vessel_source.blend'))
    (p/'slots_source.json').write_text(json.dumps({'schema':1,'source_attribute':'aeg_slot','slots':{n:{'id':i,'faces':part_tags.count(i)} for n,i in SLOT_IDS.items()},'rig_rest':{n:{'parent':pn,'head_m':list(h)} for n,(pn,h) in B.items()}},indent=2))
    if '--source-only' in reviews:sys.exit(0)
    S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False;S.render.threads_mode='FIXED';S.render.threads=2
    S.world=bpy.data.worlds.new('world');S.world.use_nodes=True;S.world.node_tree.nodes['Background'].inputs[0].default_value=(.10,.115,.13,1);S.world.node_tree.nodes['Background'].inputs[1].default_value=.6
    def light(name,loc,energy,color,size,target=(0,0,1.2)):
        d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.color=color;d.size=size;o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    light('Key above',(-3,-4,6),650,(1,.9,.78),3);light('Neutral rim',(2,3,4.5),330,(.70,.81,1),2);light('Soft bounce',(3,-2,2.0),85,(.88,.91,1),3)
    # neutral studio floor, only in reviews
    bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.006)); floor=bpy.context.object;fm=bpy.data.materials.new('neutral floor');fm.diffuse_color=(.10,.105,.11,1);floor.data.materials.append(fm)
    cd=bpy.data.cameras.new('ReviewCamera');co=bpy.data.objects.new('ReviewCamera',cd);S.collection.objects.link(co);S.camera=co;cd.type='ORTHO';S.view_settings.view_transform='AgX';S.render.image_settings.file_format='PNG'
    for name,pos,target,scale,w,h in [('head',(-.25,-3,1.77),(0,0,1.75),.49,560,560),('front',(-.10,-5,1.04),(0,0,.95),2.2,620,880),('threequarter',(3,-5,2.10),(0,0,.97),2.2,620,880),('rear',(0,5,1.60),(0,0,.95),2.2,620,880),('game_angle',(0,-9.75,14.87),(0,0,.9),9.6,960,540)]:
        co.location=pos;co.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler();cd.ortho_scale=scale;S.render.resolution_x=w;S.render.resolution_y=h;S.render.resolution_percentage=100;S.render.filepath=str(p/(name+'.png'));bpy.ops.render.render(write_still=True)
