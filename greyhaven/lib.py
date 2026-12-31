import bpy,math,numpy as np,random
from mathutils import Matrix,Vector
R=np.random.default_rng(7);rnd=random.Random(7)
# ---------- noise
def _h(i,j,k,s):
    n=(i*374761393+j*668265263+k*2147483647%4294967291+s*974711).astype(np.int64)&0xffffffff
    n=((n^(n>>13))*1274126177)&0xffffffff
    n=((n^(n>>16))*2246822519)&0xffffffff
    return ((n^(n>>15))&0xffffff)/0xffffff
def vn(p,s=0):
    f=np.floor(p);i=f.astype(np.int64);u=p-f;u=u*u*u*(u*(u*6-15)+10);o=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):
                o=o+(u[:,0] if a else 1-u[:,0])*(u[:,1] if b else 1-u[:,1])*(u[:,2] if c else 1-u[:,2])*_h(i[:,0]+a,i[:,1]+b,i[:,2]+c,s)
    return o*2-1
def fbm(p,o=4,s=0,g=.5):
    a=1;t=0;q=np.array(p,float)
    for k in range(o): t=t+a*vn(q,s+k);a*=g;q=q*2.03+17.1
    return t
# ---------- meshes
def grid_cube(n):
    vs=[];fs=[];b=0;l=np.linspace(-1,1,n+1)
    for ax in range(3):
        for sg in(-1,1):
            a,c=np.meshgrid(l,l,indexing='ij');v=np.zeros((a.size,3));v[:,ax]=sg;v[:,(ax+1)%3]=a.ravel();v[:,(ax+2)%3]=c.ravel()
            i=np.arange(n*(n+1)).reshape(n,n+1)[:,:-1].ravel();f=np.stack([i,i+n+1,i+n+2,i+1],1)
            if sg<0:f=f[:,::-1]
            vs.append(v);fs.append(f+b);b+=len(v)
    v=np.concatenate(vs);f=np.concatenate(fs);k,ix,inv=np.unique(np.round(v,5),axis=0,return_index=True,return_inverse=True)
    return v[ix],inv.reshape(-1)[f]
def stone(dim,n=7,rough=.03,chips=5,rad=.05,seed=0):
    r=np.random.default_rng(seed);v,f=grid_cube(n);d=np.array(dim)/2
    p=np.sign(v)*np.abs(v)**.8*d;inn=np.clip(p,-(d-rad),d-rad);e=p-inn;l=np.linalg.norm(e,axis=1,keepdims=True)+1e-9;p=inn+e/l*rad
    for _ in range(chips):
        q=r.normal(size=3);q/=np.linalg.norm(q);h=(np.abs(q)*d).sum()*r.uniform(.68,.93);p-=np.maximum(0,p@q-h)[:,None]*q
    p+=fbm(p*5+seed*7.3,3,seed)[:,None]*rough*(p/np.linalg.norm(p,axis=1,keepdims=True))
    return p,f
def plank(l,w,t,seed=0,n=(14,5,2),wob=.012):
    """beam along x, worn"""
    r=np.random.default_rng(seed);nx,ny,nz=n;v,f=grid_cube(8)
    x=v[:,0]*l/2;y=v[:,1]*w/2;z=v[:,2]*t/2;p=np.stack([x,y,z],1)
    q=np.stack([x*.9+seed*3.1,y*9,z*9],1);no=fbm(q,3,seed)
    c=np.abs(v[:,1])*np.abs(v[:,2]);p[:,1]*=1-.10*c;p[:,2]*=1-.10*c
    p[:,1]+=no*wob*(1+w);p[:,2]+=fbm(q+9,3,seed)*wob
    p[:,1]+=np.sin(x*r.uniform(.4,1)+r.uniform(0,6))*wob*.8
    e=np.abs(v[:,0])>.99;p[e,0]+=r.normal(size=e.sum())*wob*.8
    return p,f
def tube(pts,rad,seg=14,rfun=None,cap=True):
    pts=np.array(pts,float);rad=np.broadcast_to(np.array(rad,float),(len(pts),));T=np.gradient(pts,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9
    a=np.array([0,0,1.]) if abs(T[0,2])<.9 else np.array([1.,0,0]);N=[]
    n=a-T[0]*(a@T[0]);n/=np.linalg.norm(n)
    for t in T: n=n-t*(n@t);n/=np.linalg.norm(n)+1e-9;N.append(n)
    N=np.array(N);B=np.cross(T,N);th=np.linspace(0,2*np.pi,seg,endpoint=False);v=pts[:,None]+(np.cos(th)[None,:,None]*N[:,None]+np.sin(th)[None,:,None]*B[:,None])*rad[:,None,None]
    m=len(pts);i=np.arange((m-1)*seg);j=(i//seg)*seg+(i+1)%seg;f=np.stack([i,j,j+seg,i+seg],1);v=v.reshape(-1,3)
    if rfun is not None: v=rfun(v,np.repeat(pts,seg,0))
    if cap:
        v=np.concatenate([v,pts[:1],pts[-1:]]);k=len(v)-2;a=np.arange(seg);b=(a+1)%seg
        f=np.concatenate([f,np.stack([b,a,np.full(seg,k),np.full(seg,k)],1),np.stack([a+(m-1)*seg,b+(m-1)*seg,np.full(seg,k+1),np.full(seg,k+1)],1)])
    return v,f
def lathe(prof,seg=28):
    prof=np.array(prof,float);th=np.linspace(0,2*np.pi,seg,endpoint=False);m=len(prof)
    v=np.stack([prof[:,0:1]*np.cos(th),prof[:,0:1]*np.sin(th),np.repeat(prof[:,1:2],seg,1)],2).reshape(-1,3)
    i=np.arange((m-1)*seg);j=(i//seg)*seg+(i+1)%seg;return v,np.stack([i,j,j+seg,i+seg],1)
class B:
    """collects many shapes into one mesh with a per-shape random value"""
    all=[]
    def __init__(s,name,mat,smooth=True): s.n=name;s.m=mat;s.v=[];s.f=[];s.r=[];s.w=[];s.b=0;s.sm=smooth;B.all.append(s)
    def add(s,vf,M=None,r=None,sc=None,sway=0):
        v,f=vf;v=np.asarray(v,float)
        if sc is not None:v=v*np.array(sc)
        if M is not None:M=np.array(M);v=v@M[:3,:3].T+M[:3,3]
        s.v.append(v);s.f.append(f+s.b);s.b+=len(v);s.r.append(np.full(len(v),R.random() if r is None else r));s.w.append(np.broadcast_to(np.asarray(sway,float),(len(v),)))
    def build(s):
        if not s.v:return
        v=np.concatenate(s.v);f=np.concatenate(s.f);tri=f[:,2]==f[:,3];ls=np.where(tri,3,4);loops=f.ravel()[np.stack([np.ones_like(tri)]*3+[~tri],1).ravel()]
        m=bpy.data.meshes.new(s.n);m.vertices.add(len(v));m.vertices.foreach_set('co',v.astype(np.float32).ravel());m.loops.add(len(loops));m.loops.foreach_set('vertex_index',loops.astype(np.int32));m.polygons.add(len(f));st=np.concatenate([[0],np.cumsum(ls)[:-1]]);m.polygons.foreach_set('loop_start',st.astype(np.int32))
        m.polygons.foreach_set('use_smooth',np.full(len(f),s.sm));a=m.attributes.new('rnd','FLOAT','POINT');a.data.foreach_set('value',np.concatenate(s.r).astype(np.float32));a=m.attributes.new('sway','FLOAT','POINT');a.data.foreach_set('value',np.concatenate(s.w).astype(np.float32))
        m.materials.append(s.m);m.update(calc_edges=True);o=bpy.data.objects.new(s.n,m);bpy.context.scene.collection.objects.link(o);print(s.n,len(f));return o
def X(x=0,y=0,z=0,yaw=0,pitch=0,roll=0): return Matrix.Translation((x,y,z))@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(pitch,4,'Y')@Matrix.Rotation(roll,4,'X')
def along(a,b,roll=0):
    a=Vector(a);b=Vector(b);d=(b-a);q=d.to_track_quat('X','Z');return Matrix.Translation((a+b)/2)@q.to_matrix().to_4x4()@Matrix.Rotation(roll,4,'X'),d.length
# ---------- materials
def mat(name,c1,c2,rough=.8,scale=3.,bump=.4,wet=.5,metal=0,edge=.35,moss=0,fine=40,streak=None,emit=None,trans=0,wetr=.12,bdist=.02):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;N=t.nodes;L=t.links;p=N['Principled BSDF']
    def nd(k,**kw):
        n=N.new(k)
        for a,b in kw.items():setattr(n,a,b)
        return n
    def mth(op,a,b=None,c=None,clamp=False):
        n=nd('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,q in enumerate((a,b,c)):
            if q is None:continue
            if isinstance(q,(int,float)):n.inputs[i].default_value=q
            else:L.new(q,n.inputs[i])
        return n.outputs[0]
    def mix(f,a,b,mode='MIX'):
        n=nd('ShaderNodeMix',data_type='RGBA',blend_type=mode)
        for i,q in((0,f),(6,a),(7,b)):
            if isinstance(q,(int,float)):n.inputs[i].default_value=q
            elif isinstance(q,tuple):n.inputs[i].default_value=(*q,1)
            else:L.new(q,n.inputs[i])
        return n.outputs[2]
    geo=nd('ShaderNodeNewGeometry');at=nd('ShaderNodeAttribute',attribute_name='rnd');r=at.outputs['Fac']
    pos=geo.outputs['Position']
    # shift the texture for every separate piece
    cmb=nd('ShaderNodeCombineXYZ');L.new(mth('MULTIPLY',r,31.),cmb.inputs[0]);L.new(mth('MULTIPLY',r,17.),cmb.inputs[1]);va=nd('ShaderNodeVectorMath',operation='ADD');L.new(pos,va.inputs[0]);L.new(cmb.outputs[0],va.inputs[1]);P=va.outputs[0]
    if streak: mp=nd('ShaderNodeMapping');mp.inputs['Scale'].default_value=streak;L.new(P,mp.inputs[0]);P=mp.outputs[0]
    def noise(s,d=6,ro=.6):
        n=nd('ShaderNodeTexNoise');n.inputs['Scale'].default_value=s;n.inputs['Detail'].default_value=d;n.inputs['Roughness'].default_value=ro;L.new(P,n.inputs['Vector']);return n.outputs[0]
    big=noise(scale,8,.62);fi=noise(fine,5,.7)
    f=mth('MULTIPLY_ADD',mth('SUBTRACT',big,.5),2.2,.5,True)
    col=mix(f,c1,c2);hsv=nd('ShaderNodeHueSaturation');L.new(col,hsv.inputs['Color']);L.new(mth('MULTIPLY_ADD',r,.75,.6),hsv.inputs['Value']);L.new(mth('MULTIPLY_ADD',r,.03,.485),hsv.inputs['Hue']);col=hsv.outputs[0]
    col=mix(mth('MULTIPLY',mth('SUBTRACT',fi,.45),1.6,None,True),col,mix(1.,col,(1.5,1.47,1.4),'MULTIPLY'))
    pt=geo.outputs['Pointiness'];ed=mth('MULTIPLY',mth('SUBTRACT',pt,.51),9.,None,True);cr=mth('MULTIPLY',mth('SUBTRACT',.495,pt),12.,None,True)
    if edge:
        col=mix(mth('MULTIPLY',ed,edge),col,mix(1.,col,(2.1,2.0,1.85),'MULTIPLY'));col=mix(mth('MULTIPLY',cr,.7),col,(.004,.004,.004))
    sp=nd('ShaderNodeSeparateXYZ');L.new(geo.outputs['Normal'],sp.inputs[0]);up=mth('MULTIPLY_ADD',sp.outputs[2],1.4,-.35,True)
    if moss: col=mix(mth('MULTIPLY',mth('MULTIPLY',up,mth('MULTIPLY',mth('SUBTRACT',noise(2.2,7,.7),.45),6.,None,True)),moss),col,(.022,.030,.010))
    ro=mth('MULTIPLY_ADD',mth('SUBTRACT',fi,.5),.5,rough,True);w=mth('MULTIPLY',mth('MULTIPLY_ADD',up,.75,.25),mth('MULTIPLY',mth('MULTIPLY_ADD',mth('SUBTRACT',noise(1.3,5),.42),4.,.35,True),wet),None,True)
    rr=nd('ShaderNodeMix',data_type='FLOAT');L.new(w,rr.inputs[0]);L.new(ro,rr.inputs[2]);rr.inputs[3].default_value=wetr;ro=rr.outputs[0]
    col=mix(mth('MULTIPLY',w,.5),col,mix(1.,col,(.45,.45,.47),'MULTIPLY'))
    b=nd('ShaderNodeBump');b.inputs['Strength'].default_value=bump;b.inputs['Distance'].default_value=bdist;L.new(mth('ADD',mth('MULTIPLY',big,1.5),mth('MULTIPLY',fi,.5)),b.inputs['Height'])
    L.new(col,p.inputs['Base Color']);L.new(ro,p.inputs['Roughness']);L.new(b.outputs[0],p.inputs['Normal']);p.inputs['Metallic'].default_value=metal
    if trans:
        tr=nd('ShaderNodeBsdfTranslucent');L.new(col,tr.inputs[0]);ms=nd('ShaderNodeMixShader');ms.inputs[0].default_value=trans;L.new(p.outputs[0],ms.inputs[1]);L.new(tr.outputs[0],ms.inputs[2]);L.new(ms.outputs[0],N['Material Output'].inputs[0])
    if emit: L.new(mix(f,emit[0],emit[1]),p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=emit[2]
    ao=nd('ShaderNodeOutputAOV',aov_name='mask');c=nd('ShaderNodeCombineXYZ');L.new(ro,c.inputs[0]);sw=nd('ShaderNodeAttribute',attribute_name='sway');L.new(sw.outputs['Fac'],c.inputs[1]);c.inputs[2].default_value=metal;L.new(c.outputs[0],ao.inputs[0])
    m['h']=(rough,);return m
