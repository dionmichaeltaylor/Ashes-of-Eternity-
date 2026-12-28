"""Actual fitted wearable loot prototypes for shared Vessel rig. Local Blender only.
Usage: blender -b -t 2 --python wearables.py -- male|female BODY_BLEND MODEL_SRC SOURCE_INPUT ATLAS_DIRECTORY OUTPUT
"""
from __future__ import annotations
import bpy,bmesh,math,sys,json
from pathlib import Path
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
HERE=Path(__file__).resolve().parent
sex,body_path,model_src,source_inputs,atlas_dir,outdir=sys.argv[sys.argv.index('--')+1:]
body_path=Path(body_path).resolve();model_src=Path(model_src).resolve();source_inputs=Path(source_inputs).resolve()
atlas_dir=Path(atlas_dir).resolve();outdir=Path(outdir).resolve();outdir.mkdir(parents=True,exist_ok=True)
# Reproduce exact body anatomy with the independently verified male/female
# production source, using its deterministic source prefix before garment build.
orig=sys.argv[:];sys.argv=['blender','--',str(source_inputs),str(atlas_dir),str(outdir/'unused.glb')]
src_text=model_src.read_text()
marker='# One UV atlas.'
assert src_text.count(marker)==1
ctx={'__name__':'__main__','__file__':str(model_src)}
exec(compile(src_text.split(marker)[0],str(model_src),'exec'),ctx)
sys.argv=orig
raw=ctx['raw'];V=ctx['V'];W=ctx['W'];B=ctx['B'];fit=ctx['fit'];conv=ctx['conv'];loadobj=ctx['loadobj'];collapse=ctx['collapse'];groups=ctx['groups']
def norm(w):
    q=sorted(((n,float(v)) for n,v in w.items() if v>1e-6 and n in B),key=lambda t:t[1],reverse=True)[:4];s=sum(v for n,v in q)
    return {n:v/s for n,v in q} if s else {'pelvis':1.}
# Load actual source rig and mesh, not an approximate humanoid.
bpy.ops.wm.open_mainfile(filepath=str(body_path));S=bpy.context.scene
body=next(o for o in S.objects if o.type=='MESH' and o.data.attributes.get('aeg_slot'))
rig=next(o for o in S.objects if o.type=='ARMATURE')
assert len(rig.data.bones)==28 and set(b.name for b in rig.data.bones)==set(B)
attr=body.data.attributes['aeg_slot'];bodyV=[v.co.copy() for v in body.data.vertices]
bodyW=[{body.vertex_groups[g.group].name:g.weight for g in v.groups} for v in body.data.vertices]
bodyF=[tuple(p.vertices) for p in body.data.polygons]
# Actual fit surface — original tunic and sash surfaces and anatomical head.
torso_ids=[p.index for p in body.data.polygons if attr.data[p.index].value==4]
torso_faces=[bodyF[i] for i in torso_ids]
torso=BVHTree.FromPolygons(bodyV,torso_faces,all_triangles=False)
pants_faces=[bodyF[p.index] for p in body.data.polygons if attr.data[p.index].value==5]
pants_tree=BVHTree.FromPolygons(bodyV,pants_faces,all_triangles=False)
hfaces=[tuple(i for i,t in f) for f in groups['body'] if min(V[i,2] for i,t in f)>1.62]
head_tree=BVHTree.FromPolygons([Vector(v) for v in V],hfaces,all_triangles=False)
# Material: one shared atlas for all pieces; actual CC0 leather/iron, true PBR.
mat=bpy.data.materials.new('Greyhaven wearable loot PBR atlas');mat.use_nodes=True
nodes=mat.node_tree.nodes;links=mat.node_tree.links;p=nodes['Principled BSDF'];p.inputs['Roughness'].default_value=.84;p.inputs['Metallic'].default_value=1.
for name,space in [('albedo','sRGB'),('normal','Non-Color'),('orm','Non-Color')]:
    im=bpy.data.images.load(str(atlas_dir/(name+'.png')),check_existing=True);im.colorspace_settings.name=space;im.pack()
    t=nodes.new('ShaderNodeTexImage');t.image=im;t.label=name
    if name=='albedo':links.new(t.outputs['Color'],p.inputs['Base Color'])
    elif name=='normal':
        n=nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.88;links.new(t.outputs['Color'],n.inputs['Color']);links.new(n.outputs['Normal'],p.inputs['Normal'])
    else:
        sep=nodes.new('ShaderNodeSeparateColor');links.new(t.outputs['Color'],sep.inputs[0]);links.new(sep.outputs['Green'],p.inputs['Roughness']);links.new(sep.outputs['Blue'],p.inputs['Metallic'])
TILES={'leather':(0,0),'iron':(1,0),'sole':(0,1),'trim':(1,1)}
def uvmap(tile,uv):
    x,y=TILES[tile];u,v=uv;return (x*.5+.004+.492*float(u),1-(y*.5+.004+.492*(1-float(v))))
class MeshBuilder:
    def __init__(self):self.v=[];self.w=[];self.f=[];self.uv=[];self.tiles=[];self.smooth=[]
    def add(self,P,F,Wt,tile,UV=None,smooth=True):
        off=len(self.v);self.v.extend([tuple(q) for q in P]);self.w.extend([norm(w) for w in Wt])
        for j,f in enumerate(F):
            self.f.append(tuple(off+i for i in f));self.tiles.append(tile);self.smooth.append(smooth)
            if UV is not None:self.uv.append([uvmap(tile,u) for u in UV[j]])
            else:
                q=np.array([P[i] for i in f]);k=np.argmax(np.abs(np.cross(q[1]-q[0],q[2]-q[0])))
                a=q[:,[1,2]] if k==0 else q[:,[0,2]] if k==1 else q[:,[0,1]]
                self.uv.append([uvmap(tile,((x*2.1)%1,(y*2.1)%1)) for x,y in a])
    def build(self,name):
        me=bpy.data.meshes.new(name+' mesh');me.from_pydata(self.v,[],self.f);me.update()
        me.materials.append(mat)
        uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',np.array([q for f in self.uv for q in f],np.float32).ravel())
        me.polygons.foreach_set('use_smooth',self.smooth)
        at=me.attributes.new('wearable_tile','INT','FACE');at.data.foreach_set('value',[list(TILES).index(t) for t in self.tiles])
        o=bpy.data.objects.new(name,me);S.collection.objects.link(o);o.parent=rig
        mod=o.modifiers.new('Skin','ARMATURE');mod.object=rig
        vg={n:o.vertex_groups.new(name=n) for n in B};buckets=defaultdict(list)
        for i,w in enumerate(self.w):
            for n,v in w.items():buckets[n,round(v,7)].append(i)
        for (n,v),ids in buckets.items():vg[n].add(ids,v,'REPLACE')
        me.validate(verbose=False,clean_customdata=False)
        # Triangulate all real shell/trim geometry before GLB tangent generation;
        # bmesh preserves UV and deform layers, no altered rest transforms.
        bm=bmesh.new();bm.from_mesh(me)
        # Geometric seams and fitted boundary rays can meet on the same
        # anatomical surface point. Weld exact duplicates, remove numerically
        # degenerate edges/faces before tangent export. UV seams remain loops.
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-6)
        bmesh.ops.dissolve_degenerate(bm,dist=1.e-6,edges=list(bm.edges))
        bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
        bad=[f for f in bm.faces if f.calc_area()<1.e-10]
        if bad:bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY')
        unused=[v for v in bm.verts if not v.link_faces]
        if unused:bmesh.ops.delete(bm,geom=unused,context='VERTS')
        bm.to_mesh(me);bm.free();me.update()
        return o
def grid(obj,P,Wt,n,m,tile,closed=False,flip=False,smooth=True):
    F=[];uv=[]
    for i in range(m-1):
        for j in range(n-1):
            k=i*n+j;f=(k,k+1,k+n+1,k+n);u=[(j/(n-1),i/(m-1)),((j+1)/(n-1),i/(m-1)),((j+1)/(n-1),(i+1)/(m-1)),(j/(n-1),(i+1)/(m-1))]
            F.append(f[::-1] if flip else f);uv.append(u[::-1] if flip else u)
    obj.add(P,F,Wt,tile,uv,smooth)
def nearest_w(point,idx):
    if idx is None:return {'spine_02':.6,'spine_03':.4}
    poly=torso_faces[idx];p=Vector(point);q=defaultdict(float);total=0
    for i in poly:
        w=1./max(.002,(bodyV[i]-p).length)**2;total+=w
        for n,x in bodyW[i].items():q[n]+=w*x
    return norm({n:x/total for n,x in q.items()})
_width_cache={}
def fit_width(z,side,sign):
    key=(round(z,3),side,sign)
    if key in _width_cache:return _width_cache[key]
    last=.025
    for width in np.linspace(.025,.255,48):
        hit,n,i,dist=torso.ray_cast(Vector((sign*width,side*.65,z)),Vector((0,-side,0)),1.3)
        if hit is None and width>.055:break
        if hit is not None:last=width
    _width_cache[key]=last*.965
    return _width_cache[key]
def torso_at(x,z,side,offset):
    loc=Vector((x,side*.65,z));d=Vector((0,-side,0));hit,n,i,dist=torso.ray_cast(loc,d,1.3)
    if hit is None:
        # Conservative interpolation if edge just outside source tunic.
        for factor in (.94,.86,.75,.62,.48,.25,0.):
            loc.x=x*factor;hit,n,i,dist=torso.ray_cast(loc,d,1.3)
            if hit is not None:break
        if hit is None:raise RuntimeError(f'No actual torso support at {x:.3f},{z:.3f}')
    w=nearest_w(hit,i);p=hit+Vector((0,side*offset,0));return p,w
def tube(M,points,radius,tile,weights,segments=6):
    # Small geometry for seams, rims and narrow raised edge piping.
    if len(points)<2:return
    P=[];WW=[];U=[];F=[]
    for i,p in enumerate(points):
        p=Vector(p);t=(Vector(points[min(i+1,len(points)-1)])-Vector(points[max(0,i-1)])).normalized()
        d=t.cross(Vector((0,0,1)))
        if d.length<.1:d=t.cross(Vector((0,1,0)))
        d.normalize();up=t.cross(d).normalized()
        for j in range(segments+1):
            a=j/segments*math.tau;P.append(p+radius*(d*math.cos(a)+up*math.sin(a)));WW.append(weights[i])
    grid(M,P,WW,segments+1,len(points),tile,False,False,True)
def rivet(M,p,axis,r,w,tile='iron',height=.004):
    p=Vector(p);axis=Vector(axis).normalized();d=axis.cross(Vector((0,0,1)))
    if d.length<.1:d=axis.cross(Vector((0,1,0)))
    d.normalize();u=axis.cross(d);P=[];n=10
    for t,rr in ((0.,r),(.60,r*.88),(1.,r*.52)):
        for k in range(n):
            a=math.tau*k/n;P.append(p+axis*(height*t)+rr*(math.cos(a)*d+math.sin(a)*u))
    F=[]
    for j in range(2):
        for k in range(n):F.append((j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k))
    F.append(tuple(range(2*n,3*n)))
    M.add(P,F,[w]*len(P),tile,smooth=True)
# ---------------------------- leather skull cap
def build_cap():
    M=MeshBuilder();center=Vector((0,-.027,1.755));N=56;R=15
    def sample(theta,t,off=.009):
        s=math.sin(theta);rim=1.68+.35*max(s,0)-.40*max(-s,0)
        phi=.025+(rim-.025)*t
        d=Vector((math.sin(phi)*math.cos(theta),math.sin(phi)*math.sin(theta),math.cos(phi)))
        hit,n,idx,dist=head_tree.ray_cast(center+d*.35,-d,.38)
        if hit is None:raise RuntimeError(f'cap fit missing actual head surface: {theta},{t}')
        # Quilted gores and sewn seam contours — continuous geometry, no spikes.
        gore=.0036*(1-abs(math.sin(theta*3.)))*math.sin(phi)**.8
        return hit+d*(off+gore)
    P=[];WW=[]
    for i in range(R):
        t=i/(R-1)
        for j in range(N+1):P.append(sample(j/N*math.tau,t));WW.append({'head':1})
    grid(M,P,WW,N+1,R,'leather',smooth=True)
    # Rounded crown closure and thick folded leather edge.
    q=[sample(j/N*math.tau,0) for j in range(N)];M.add(q,[tuple(range(N))],[{'head':1}]*N,'leather',smooth=True)
    Q=[];Wq=[]
    for i in range(4):
        t=.923+i*.025
        for j in range(N+1):Q.append(sample(j/N*math.tau,t,.0125));Wq.append({'head':1})
    grid(M,Q,Wq,N+1,4,'trim',smooth=True)
    tube(M,[sample(j/N*math.tau,1,.011) for j in range(N+1)],.004,'sole',[{'head':1}]*(N+1),8)
    for theta in (0,math.pi/3,2*math.pi/3,math.pi,4*math.pi/3,5*math.pi/3):
        pts=[sample(theta,t,.0115) for t in np.linspace(.07,.925,12)]
        tube(M,pts,.0020,'trim',[{'head':1}]*len(pts),5)
        # Small spaced seam stitches hand-placed across gore seams.
        for t in np.linspace(.13,.84,8):
            p=sample(theta-.014,t,.014);q=sample(theta+.014,t,.014)
            tube(M,[p,q],.00125,'sole',[{'head':1}]*2,5)
    # Front brow leather strip carries two weathered rivets, not a steel helmet.
    for theta in (-2.37,-.77):
        p=sample(theta,.955,.016);axis=(p-center).normalized();rivet(M,p,axis,.005,{'head':1},height=.0026)
    return M.build('Leather_Arming_Cap_'+sex)
# ---------------------------- leather/iron fitted torso protection
def armored_pattern(M,side,z0,z1,widths,tile,off,ridge=.0,neck_drop=0,edge='trim',thick=.005):
    n=23;m=13;P=[];WW=[]
    for i in range(m):
        t=i/(m-1);width=float(np.interp(t,np.linspace(0,1,len(widths)),widths))
        for j in range(n):
            u=j/(n-1)*2-1;x=width*u
            z=z0+(z1-z0)*t-neck_drop*max(0,1-abs(u))*(t**3)
            x=u*min(width,fit_width(z,side,1 if u>=0 else -1)*(.93 if tile=='iron' else 1))
            # Subtle beveled stamped plate edge and longitudinal crease.
            bulge=ridge*max(0,1-abs(u))**1.3*math.sin(math.pi*(.14+t*.72))
            q,w=torso_at(x,z,side,off+bulge)
            P.append(q);WW.append(w)
    flip=(side>0)
    grid(M,P,WW,n,m,tile,flip=flip,smooth=True)
    # Real thickness along the edge, stitched piping for leather and flanged lip for iron.
    ring=list(range(n))+[i*n+n-1 for i in range(1,m)]+list(range(m*n-2,(m-1)*n-1,-1))+[i*n for i in range(m-2,0,-1)]
    outer=[P[i] for i in ring];inner=[P[i]-Vector((0,side*thick,0)) for i in ring];wt=[WW[i] for i in ring]
    E=outer+inner;F=[(i,(i+1)%len(ring),(i+1)%len(ring)+len(ring),i+len(ring)) for i in range(len(ring))]
    if flip:F=[tuple(reversed(f)) for f in F]
    M.add(E,F,wt+wt,edge,smooth=False)
    tube(M,outer+[outer[0]],.0035 if tile=='iron' else .0038,edge,wt+[wt[0]],6)
    return P,WW,n,m
def build_cuirass():
    M=MeshBuilder()
    # Leather jerkin protecting front/rear with open arms. Shoulder yoke and
    # side belts below arm line keep articulated arm movement free.
    for s in (-1,1):
        armored_pattern(M,s,1.105,1.532,[.142,.170,.198,.190,.152,.112],'leather',.017,.005,.035,edge='sole',thick=.005)
    # Two anatomically contoured torso plates overlap like articulated lamellae.
    # Keeps waist flexible and leaves cloth exposed beneath arm/neck edges.
    for s in (-1,1):
        if s<0:
            layers=[(1.176,1.305,[.121,.153,.168,.158],.029,.014,.009),
                    (1.272,1.465,[.154,.181,.174,.136],.041,.021,.027)]
        else:
            layers=[(1.183,1.305,[.119,.155,.161,.148],.026,.009,0),
                    (1.270,1.455,[.145,.166,.155,.12],.038,.012,.018)]
        for z0,z1,ws,off,ridge,neck in layers:
            pts,weights,n,m=armored_pattern(M,s,z0,z1,ws,'iron',off,ridge,neck,edge='iron',thick=.007)
            for zz in (z0+.027,z1-.036-neck):
                for sign in (-1,1):
                    x=sign*.107;q,w=torso_at(x,zz,s,off+.008)
                    rivet(M,q,(0,s,0),.008,w,'iron',.0048)
    # Fitted shoulder leather straps arch from actual front surface over
    # actual shoulder geometry to rear surface. Fixed to source skin weights.
    for sign in (-1,1):
        P=[];WW=[];m=20;n=8
        for i in range(m):
            t=i/(m-1);yy=(2*t-1)*.120
            for j in range(n):
                u=j/(n-1)-.5;x=sign*(.132+.036*u)
                # Top-down on actual tunic shoulder; clamp to anatomical yoke.
                loc=Vector((x,yy,1.8));hit,normal,k,dist=torso.ray_cast(loc,Vector((0,0,-1)),.45)
                if hit is None:
                    sd=-1 if yy<0 else 1;hit,w=torso_at(x,1.487,sd,.020)
                else:w=nearest_w(hit,k);hit.z+=.013
                P.append(hit);WW.append(w)
        grid(M,P,WW,n,m,'sole',smooth=True)
    # Side wrap straps: two actual bands across both torso sides, conform to
    # authored tunic via radial rays; narrow metal clasp rivets.
    for z in (1.17,1.32):
        for sign in (-1,1):
            P=[];WW=[];m=13;n=5
            for i in range(m):
                t=i/(m-1);theta=sign*.0+(-.75+1.50*t)+(0 if sign>0 else math.pi)
                d=Vector((math.cos(theta),math.sin(theta),0))
                for j in range(n):
                    zz=z+(j/(n-1)-.5)*.031;loc=Vector((0,-.012,zz))+d*.65
                    hit,nrm,k,dist=torso.ray_cast(loc,-d,1.3)
                    if hit is None:raise RuntimeError('side strap missing torso fit')
                    P.append(hit+d*.026);WW.append(nearest_w(hit,k))
            grid(M,P,WW,n,m,'sole',smooth=True)
            x=sign*fit_width(z,-1,sign)*.87
            point,w=torso_at(x,z,-1,.043)
            rivet(M,point,(0,-1,0),.006,w,'iron',.003)
    return M.build('Ironbound_Travel_Cuirass_'+sex)
# ---------------------------- fitted boot pair (CC0 anatomical boot source)
def build_boots():
    M=MeshBuilder();folder=HERE/'source/clothes/shoes03';cv,uv,F=loadobj(folder/'shoes03.obj');allf=[f for fs in F.values() for f in fs]
    refs=[];started=False
    for line in open(folder/'shoes03.mhclo'):
        t=line.split()
        if not t or t[0].startswith('#'):continue
        if t[0]=='verts':started=True;continue
        if t[0]=='delete_verts':break
        if started and t[0].isdigit():refs.append(t)
    assert len(refs)==len(cv),(len(refs),len(cv))
    # Exact CC0 authored reference weights, collapsed to shared rig by original
    # skeleton semantics; not autogenerated crude skin binding.
    sw=json.load(open(folder/'shoes03.mhw'))['weights'];CW=[defaultdict(float) for _ in cv]
    for n,items in sw.items():
        for i,w in items:CW[i][collapse(n)]+=w
    CW=[norm(w) for w in CW]
    scale=np.array([np.linalg.norm(raw[12839]-raw[12860])/.7045,np.linalg.norm(raw[12828]-raw[12888])/.5875,np.linalg.norm(raw[11609]-raw[12442])/2.5390]);scale=np.clip(scale,.72,1.26)
    Ps=[]
    for j,q in enumerate(refs):
        if len(q)==1:p0=raw[int(q[0])]
        else:
            ii=list(map(int,q[:3]));ww=np.array(list(map(float,q[3:6])))
            p0=np.sum(raw[ii]*ww[:,None],axis=0)+np.array(list(map(float,q[6:9])))*scale
        Ps.append(fit(conv(p0),CW[j]))
    P=np.array(Ps)
    # Each real left/right outsole has an actual sole anchor; align only its
    # bottom contact, preserving the foot rig rest and toe/arch shape.
    for sign in (-1,1):
        ix=P[:,0]*sign>0
        P[ix,2]-=float(np.min(P[ix,2]))-.0003
    # Fit the boot upper over the already-authored trouser cuff, rather than
    # put a standard shoe over a stretched anatomical foot.
    for j,q in enumerate(P):
        side='_l' if q[0]>0 else '_r';a=B['calf'+side][1];b=B['foot'+side][1]
        d=b-a;t=np.clip(np.dot(q-a,d)/np.dot(d,d),0,1);rad=q-(a+t*d)
        k=np.clip((q[2]-.075)/.10,0,1)
        if q[2]>.075:
            center=a+t*d
            radial=rad/(np.linalg.norm(rad)+1e-9)
            P[j]+=radial*(.011*k)
            # Tuck actual worn breeches beneath the boot shaft. The upper
            # leather shell is fitted over the source garment radius, with
            # clearance and no shaft/wrap poking through trousers.
            if q[2]>.155:
                c=Vector((center[0],center[1],q[2]));u=Vector((radial[0],radial[1],0))
                if u.length>.1:
                    u.normalize();hit,normal,kp,dist=pants_tree.ray_cast(c+u*.22,-u,.22)
                    if hit is not None and (hit-c).length<.12:
                        rad_hit=(hit-c).length;rad_now=(Vector(P[j])-c).dot(u)
                        clearance=.007+.005*np.clip((q[2]-.17)/.08,0,1)
                        if rad_hit+clearance>rad_now:P[j]+=np.array(u)*(rad_hit+clearance-rad_now)
    # Brown waxed leather upper, dark robust outsole and toe cap. Use authored
    # UV mapping, discard source modern boot diffuse entirely.
    for tile,choose in [('sole',lambda z:z<.027),('leather',lambda z:.027<=z<.112),('leather',lambda z:z>=.112)]:
        fs=[f for f in allf if choose(np.mean([P[i,2] for i,t in f]))]
        inds=sorted(set(i for f in fs for i,t in f));rem={i:j for j,i in enumerate(inds)}
        UV=[]
        for f in fs:
            if np.mean([P[i,2] for i,t in f])<.112:
                UV.append([uv[t] for i,t in f]);continue
            # Tall leather shaft has its own cylindrical UV so actual
            # 0.4m grain scale looks fine, not stretched across a small
            # modern source texture strip.
            side='_l' if np.mean([P[i,0] for i,t in f])>0 else '_r';a=B['calf'+side][1];b=B['foot'+side][1]
            U=[]
            for i,_ in f:
                q=P[i];k=np.clip((q[2]-b[2])/(a[2]-b[2]),0,1);c=b+(a-b)*k
                phi=math.atan2(q[1]-c[1],q[0]-c[0]);u=(phi/math.tau+.5)%1;v=np.clip((q[2]-.105)/.23,.02,.98);U.append([u,v])
            if max(x[0] for x in U)-min(x[0] for x in U)>.5:
                # Move seam endpoints to same atlas edge per polygon; no
                # interpolated sample across neighboring tiles.
                if np.mean([x[0] for x in U])>.5:
                    for x in U:
                        if x[0]<.5:x[0]=.998
                else:
                    for x in U:
                        if x[0]>.5:x[0]=.002
            UV.append(U)
        M.add([P[i] for i in inds],[[rem[i] for i,t in f] for f in fs],[CW[i] for i in inds],tile,UV,True)
    # Closed upper cuff welt fitted by radial raycast on actual transformed boot.
    tree=BVHTree.FromPolygons([Vector(q) for q in P],[[i for i,t in f] for f in allf],all_triangles=False)
    for side in ('_l','_r'):
        sign=1 if side=='_l' else -1;sel=P[P[:,0]*sign>0];high=float(sel[:,2].max());z0=max(.14,high-.044);a=B['calf'+side][1];b=B['foot'+side][1]
        def around(theta,z,offset=.004):
            t=np.clip((z-b[2])/(a[2]-b[2]),0,1);c=Vector(b+(a-b)*t);c.z=z
            d=Vector((math.cos(theta),math.sin(theta),0));h,n,k,dist=tree.ray_cast(c+d*.21,-d,.42)
            if h is None:return c+d*.061
            return h+d*offset
        Q=[];WW=[];m=5;n=40
        for i in range(m):
            z=z0+(i/(m-1)-.5)*.030
            for j in range(n+1):Q.append(around(j/n*math.tau,z));WW.append(norm({'calf'+side:.86,'foot'+side:.14}))
        grid(M,Q,WW,n+1,m,'trim',smooth=True)
        pts=[around(j/n*math.tau,z0+.012,.007) for j in range(n+1)]
        tube(M,pts,.0033,'sole',[norm({'calf'+side:.9,'foot'+side:.1})]*len(pts),6)
        # Two simple iron studs anchored into the actual outer leather cuff.
        for a0 in (0,math.pi):
            p=around(a0,z0,.008);rivet(M,p,(math.cos(a0),math.sin(a0),0),.006,{'calf'+side:1},'iron',.003)
    return M.build('Ironbound_Leather_Boots_'+sex)
cap=build_cap();cuirass=build_cuirass();boots=build_boots();pieces=[cap,cuirass,boots]
# Save garment inventory of individual true mesh assets + collision/occlusion contract.
def export(objects,name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects+[rig]:o.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.export_scene.gltf(filepath=str(outdir/(name+'.glb')),export_format='GLB',
        use_selection=True,export_animations=False,export_skins=True,export_tangents=True,export_all_influences=False)
for key,o in zip(('LeatherArmingCap','IronboundTravelCuirass','IronboundLeatherBoots'),pieces):export([o],key+'_'+sex)
# Reversible independently switchable body slot masks. Hair and covered
# feet are their own source skin slices, not recreated geometry. These
# precisely partition original body faces, so individual gear slots can
# visibly toggle independently without missing skin or stale rags.
# Based on measured boot upper geometry: calf trousers remain visible above
# the shaft, lower cuff polys form a removable coverage slice.
boot_cut=min(.255,float(max(v.co.z for v in boots.data.vertices))-.052)
def region(face,layer):
    tag=face[layer];zmax=max(v.co.z for v in face.verts)
    if tag==2:return 'hair'
    if tag in (10,11) or (tag==1 and zmax<boot_cut) or (tag==5 and min(v.co.z for v in face.verts)<boot_cut):return 'feet'
    return 'base'
def source_partition(label):
    o=body.copy();o.data=body.data.copy();S.collection.objects.link(o)
    o.name={'base':'WardrobeBodyBase_'+sex,'hair':'WardrobeHair_'+sex,'feet':'WardrobeBareFeet_'+sex}[label]
    bm=bmesh.new();bm.from_mesh(o.data);layer=bm.faces.layers.int.get('aeg_slot')
    drop=[f for f in bm.faces if region(f,layer)!=label]
    bmesh.ops.delete(bm,geom=drop,context='FACES_ONLY')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(o.data);bm.free();return o
masked=source_partition('base');hair=source_partition('hair');feet=source_partition('feet')
# Long source trouser triangles can cross the boot cuff. Use an alternate
# actual tucked trouser geometry slice above the fitted cuff, clipping
# source geometry with UV/skin interpolation. This avoids cloth patches
# emerging through the shaft and restores original trousers when unequipped.
tuck=body.copy();tuck.data=body.data.copy();S.collection.objects.link(tuck);tuck.name='WardrobeBootTuck_'+sex
bm=bmesh.new();bm.from_mesh(tuck.data);layer=bm.faces.layers.int.get('aeg_slot')
drop=[f for f in bm.faces if not (f[layer]==5 and min(v.co.z for v in f.verts)<boot_cut and max(v.co.z for v in f.verts)>boot_cut)]
bmesh.ops.delete(bm,geom=drop,context='FACES_ONLY')
unused=[v for v in bm.verts if not v.link_faces]
if unused:bmesh.ops.delete(bm,geom=unused,context='VERTS')
bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1.e-6,plane_co=(0,0,boot_cut),plane_no=(0,0,1),clear_inner=True,clear_outer=False)
bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
bad=[f for f in bm.faces if f.calc_area()<1.e-10]
if bad:bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY')
unused=[v for v in bm.verts if not v.link_faces]
if unused:bmesh.ops.delete(bm,geom=unused,context='VERTS')
bm.to_mesh(tuck.data);bm.free();tuck.data.update();assert len(tuck.data.polygons)>0
# BMesh-generated cut vertices have interpolated original deform weights;
# guarantee exactly normalized max-four influence skin data before export.
groups0={g.index:g for g in tuck.vertex_groups}
for v in tuck.data.vertices:
    weights=sorted(((g.group,g.weight) for g in v.groups if g.weight>1.e-7),key=lambda t:t[1],reverse=True)[:4]
    total=sum(w for i,w in weights)
    for g in list(v.groups):groups0[g.group].remove([v.index])
    for k,w in weights:groups0[k].add([v.index],w/total,'REPLACE')

# Exact original face partition, so unequipping cap/boots restores precisely
# the original visible skin/wrap/hair. Armor remains a separate overlay.
assert sum(len(o.data.polygons) for o in (masked,hair,feet))==len(body.data.polygons)
masked.name='WardrobeBodyBase_'+sex;body.hide_render=True;body.hide_set(True)
mask_count=len(hair.data.polygons)+len(feet.data.polygons)
export([masked,tuck]+pieces,'GearLoadout_'+sex)
# Future wardrobe harness has seven independent skinned MeshInstances; native
# test selects actual visibility and paired occlusion masks per gear slot.
export([masked,hair,feet,tuck]+pieces,'WardrobePrototype_'+sex)
hair.hide_set(True);hair.hide_render=True;feet.hide_set(True);feet.hide_render=True
# Save actual editable source with independent skinned pieces, compatible rig,
# original body preserved and reversible masked review body.
bpy.ops.wm.save_as_mainfile(filepath=str(outdir/('Wearable_Loot_'+sex+'.blend')))
report={'gender':sex,'rest_rig':{n:{'parent':pn,'head_m':list(h)} for n,(pn,h) in B.items()},'slots':{'head_outer':{'new_tag':12,'hide_source_slots':[2]},'torso_armor':{'new_tag':13,'overlay_source_slots':[4,6,7]},'feet_outer':{'new_tag':14,'hide_source_slots':[10,11],'covered_skin_mask':f'source slot 1/5 face maximum z<{boot_cut:.4f} for skin; affected pants face min z below cutoff uses reversible clipped tucked version while boots equipped'}},'piece_meshes':{o.name:{'verts':len(o.data.vertices),'faces':len(o.data.polygons),'weights_max':max(len(v.groups) for v in o.data.vertices)} for o in pieces},'covered_body_faces':mask_count,'original_body_face_count':len(body.data.polygons),'mask_partition_faces':{'permanent':len(masked.data.polygons),'hair_when_cap_off':len(hair.data.polygons),'feet_when_boots_off':len(feet.data.polygons),'tucked_pant_faces_when_boots_on':len(tuck.data.polygons)},'proposal_only':True}
(outdir/'gear_contract.json').write_text(json.dumps(report,indent=2))
print('WEARABLES BUILT',report,flush=True)
