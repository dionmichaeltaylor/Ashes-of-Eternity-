"""Mobile Greyhaven asset export adapted from owner-approved Packet 017 original source.
Run Blender 4.3.2 -b -t 2 --python export_mobile.py; no third-party project assets.
The per-building original geometry is retained and uniformly rotated/translated into the
native siege map; only LOD decimation and PBR material conversion modify shape/presentation."""
import bpy, sys, math, json, os
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix
P=Path(os.environ.get('GREYHAVEN_SOURCE',Path(__file__).resolve().parent)).resolve()
OUT=Path(os.environ.get('GREYHAVEN_OUT',P.parent/'out')).resolve()
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(P))
sys.argv=['export_mobile.py','none']
import lane
lane.TEX=str(P/'textures')+'/'; lane.OUT=str(OUT)+'/'
S=lane.S
# Use original art tones; source vertex colors encode AO-like shade, individual weathering, moss.
# Texture files remain shared external resources in Godot; GLBs have named material slots.
# Colors here are linear; vertex colors exported in glTF carry this per-piece treatment.
PAL={
 'Stone':((.40,.35,.29),(.78,.73,.65),'rock',.86,0.0,.72),
 'Slate':((.18,.21,.25),(.45,.50,.57),'rock',.79,0.0,.45),
 'Plaster':((.38,.31,.23),(.80,.72,.59),'rock',.92,0.0,.22),
 'Shake':((.30,.20,.14),(.65,.47,.31),'Timber',.91,0.0,.65),
 'Timber':((.32,.22,.15),(.67,.49,.34),'Timber',.88,0.0,.70),
 'Board':((.35,.25,.17),(.74,.56,.40),'Timber',.86,0.0,.60),
 'Bark':((.34,.26,.19),(.62,.48,.35),'Bark',.94,0.0,.78),
 'EndGrain':((.39,.28,.17),(.72,.53,.32),'EndGrain',.84,0.0,.72),
 'Grass':((.11,.12,.034),(.29,.31,.10),None,.95,0.0,0),
 'Fern':((.09,.10,.026),(.25,.29,.077),None,.89,0.0,0),
 'Herb':((.09,.12,.025),(.22,.31,.070),None,.88,0.0,0),
 'Leaf':((.095,.045,.017),(.27,.145,.046),None,.92,0.0,0),
 'Straw':((.13,.095,.037),(.42,.32,.13),None,.92,0.0,0),
 'Canvas':((.23,.33,.39),(.60,.67,.69),'Burlap',.93,0.0,.47),
 'Red':((.24,.055,.04),(.60,.17,.115),'Burlap',.84,0.0,.42),
 'Cloth':((.19,.06,.05),(.47,.18,.14),'Burlap',.90,0.0,.50),
 'Clay':((.115,.055,.027),(.31,.17,.088),None,.84,0.0,0),
 'Iron':((.20,.18,.16),(.48,.45,.40),'ForgedIron',.57,.73,.55),
 'Steel':((.31,.33,.36),(.64,.67,.71),'ForgedIron',.43,.83,.38),
 'Willow':((.23,.16,.09),(.55,.40,.23),'Timber',.87,0.0,.6),
 'Wax':((.28,.23,.16),(.66,.47,.24),None,.57,0.0,0),
 'Apple':((.12,.015,.006),(.36,.057,.021),None,.46,0.0,0),
 'Bread':((.18,.10,.04),(.50,.31,.13),None,.87,0.0,0),
 'Leather':((.15,.075,.036),(.38,.22,.11),None,.72,0.0,0),
 'Soot':((.006,.005,.004),(.040,.028,.020),None,.98,0.0,0),
 'Water':((.009,.018,.024),(.029,.062,.077),None,.13,0.0,0),
 'Glow':((.12,.062,.024),(.17,.080,.020),None,.50,0.0,0),
 'Pane':((.10,.051,.018),(.17,.075,.025),None,.56,0.0,0),
 'Coal':((.12,.017,.004),(.25,.05,.009),None,.72,0.0,0),
}
EMIT={'Glow':(1.0,.38,.09,2.5),'Pane':(.89,.29,.055,1.2),'Coal':(1,.12,.018,2.5)}
MATS={}
def tilepath(key,normal=False):
 if key=='rock': return P/'tiles'/('rock_n.webp' if normal else 'rock.webp')
 return P/'textures'/f'{key}_{"NormalGL" if normal else "BaseColor"}.png'
def image(path,normal=False):
 im=bpy.data.images.load(str(path),check_existing=True)
 if normal: im.colorspace_settings.name='Non-Color'
 return im
def material(name):
 if name in MATS:return MATS[name]
 m=bpy.data.materials.new('GH_'+name);m.use_nodes=True;MATS[name]=m
 n=m.node_tree.nodes;l=m.node_tree.links;b=n.get('Principled BSDF')
 lo,hi,key,r,metal,norm=PAL.get(name,((.15,.14,.13),(.55,.52,.45),'rock',.87,0,.55))
 b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=metal
 vc=n.new('ShaderNodeVertexColor');vc.layer_name='Color'
 if key:
  t=n.new('ShaderNodeTexImage');t.image=image(tilepath(key));uv=n.new('ShaderNodeUVMap');uv.uv_map='UVMap';l.new(uv.outputs[0],t.inputs[0])
  mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.;l.new(vc.outputs[0],mix.inputs[1]);l.new(t.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],b.inputs['Base Color'])
  tn=n.new('ShaderNodeTexImage');tn.image=image(tilepath(key,True),True);l.new(uv.outputs[0],tn.inputs[0])
  nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=norm;l.new(tn.outputs[0],nm.inputs['Color']);l.new(nm.outputs[0],b.inputs['Normal'])
 else: l.new(vc.outputs[0],b.inputs['Base Color'])
 if name in EMIT:
  a=EMIT[name];b.inputs['Emission Color'].default_value=(*a[:3],1);b.inputs['Emission Strength'].default_value=a[3]
 return m
lane.material=material
# Pile source stores vertex arrays per separate shape. Keep only the extra stage piles to
# relocate their entire pieces (not slicing geometry) with each original destination building.
from collections import defaultdict
CAPTURE=defaultdict(list)
OrigPile=lane.Pile
class MobilePile(OrigPile):
 def __init__(self,name):
  super().__init__(name)
  if name in ('Taken','Back','Props'): CAPTURE[name].append(self)
lane.Pile=MobilePile
import village as V
import lane_more as LM
_more=LM.P
import tavern as T
T.shades=lambda:None
print('Original Packet 017 tavern/homes',flush=True)
made=V.build()
lane.R=np.random.default_rng(719)
made['SM_L_Cottage']=lane.join(lane.cottage(),'SM_L_Cottage')
lane.props() # capture original authored fence, cross, broken cart and grave source piles
# Geometry is original source coordinates. Adapt spacing to 7 encounter centers; all source
# house silhouettes are identical apart from explicit decimation budgets.
# x,z target where source y -> glTF z. Facing -source_y rotates inward.
H=V.VP.HOUSES
home_src={f'Home{k}':q for k,q in zip('ABCDE',[q for q in H if q[0]=='Home'])}
from dataclasses import dataclass
@dataclass
class Anchor:
 name:str; sx:float; sz:float; sy:float; source_yaw:float; x:float; z:float; yaw:float; w:float; d:float; radius:float
 def map_xyz(self,arr):
  v=np.array(arr,dtype=float,copy=True);a=math.radians(self.yaw-self.source_yaw);c,s=math.cos(a),math.sin(a);dx=v[...,0]-self.sx;dz=v[...,1]-self.sz;v[...,0]=self.x+c*dx-s*dz;v[...,1]=self.z+s*dx+c*dz;v[...,2]-=self.sy;return v
 def godot(self,p): x,z,y=self.map_xyz(p);return [float(x),float(y),float(z)]
 def move_object(self,o):
  # source Pile.done flips y; rotate in Blender by negative delta and translate into same handedness.
  a=math.radians(self.yaw-self.source_yaw)
  o.matrix_world=Matrix.Translation((self.x,-self.z,0))@Matrix.Rotation(-a,4,'Z')@Matrix.Translation((-self.sx,self.sz,-self.sy))@o.matrix_world
 def box(self,w=None,d=None):
  # Collision rectangles are in global xz; converted from oriented deterministic source footprint.
  ang=math.radians(self.yaw);c,s=abs(math.cos(ang)),abs(math.sin(ang));w=w or self.w;d=d or self.d
  return dict(k='b',x=self.x,z=self.z,w=round(w*c+d*s,3),d=round(w*s+d*c,3),label=self.name)
A={}
A['Tavern']=Anchor('Tavern',9.1,9.0,float(lane.G(9.1,9.)+.03),math.degrees(T.YAW),-14,-22,180,12.8,9.2,7.2)
C=lane.HOUSE;A['Cottage']=Anchor('Cottage',float(C['at'][0]),float(C['at'][1]),0.,math.degrees(C['yaw']),-27,-8,90,10.0,5.8,5.6)
target={'HomeA':(27,-22,-90),'HomeB':(-27,7,90),'HomeC':(27,-7,-90),'HomeD':(27,10,-90),'HomeE':(-27,22,90)}
for k,q in home_src.items():
 x,z,yaw=target[k]
 A[k]=Anchor(k,q[1],q[2],float(V.Z(q)),q[7],x,z,yaw,q[3]+.7+(1.5 if k=='HomeC' else 0),q[4]+.7,4.8)
def prop(name,src,dst,yaw,w,d,r,sy=None):
 x,z=src;return Anchor(name,x,z,float(lane.G(x,z) if sy is None else sy),0,dst[0],dst[1],yaw,w,d,r)
P_={
 'Well':prop('Well',(16.15,3.15),(8.9,-25),-90,2.4,2.4,1.6),
 'Merchant':prop('Merchant',(19.3,3.35),(15,-13),-90,3.6,2.4,2.0,float(lane.G(19.3,3.05))),
 'Bench':prop('Bench',(22.15,3.55),(11,-7),-90,2.2,1.5,1.3),
 'Smithy':prop('Smithy',(25.7,3.85),(17,-24),-90,5.2,3.3,2.85,float(lane.G(25.7,2.85))),
 'Board':prop('Board',(1.15,2.2),(-8.8,-8),90,1.6,.5,1.0),
}
# Source "Taken"/"Back" props away from buildings: tipped tables, stakes, spilled goods.
E={
 'RoadsideCross':prop('RoadsideCross',(3.6,float(lane.curve(3.6)+2.75)),(-8.8,17),0,1.7,1.6,1.5),
 'BrokenCart':prop('BrokenCart',(14.6,float(lane.curve(14.6)-3.0)),(10.4,19),0,4.8,2.5,3.8),
 'OldGraves':prop('OldGraves',(1.76,10.5),(-12.5,-36),0,3.6,6.0,3.05),
 'RoadFenceA':prop('RoadFenceA',(-2.3,float(lane.curve(-2.3)-2.35)),(-8.2,28),90,8.0,.8,3.8),
 'RoadFenceB':prop('RoadFenceB',(-2.3,float(lane.curve(-2.3)+2.5)),(8.6,29),90,8.0,.8,3.8),
}
D={
 'StakesA':prop('StakesA',(3.15,-2.9),(-9.7,-5.5),90,2.3,.8,1.55),
 'TableA':prop('TableA',(8.6,-3.35),(-10.6,-12),90,2.4,1.5,1.45),
 'TableB':prop('TableB',(11.3,-3.75),(9.8,-12),-90,2.4,1.5,1.48),
 'Burnt':prop('Burnt',(6.65,-3.15),(-8.5,-4),90,1.6,1.4,1.3),
 'StakesB':prop('StakesB',(17.2,-2.65),(8.5,-5.8),-90,2.3,.8,1.65),
 'Apples':prop('Apples',(18.5,1.75),(14.5,-11.2),-90,3.,1.,1.65),
}
# Source vertex colors -> true linear PBR tint.
def tint_obj(o):
 me=o.data;co=me.color_attributes.get('Color')
 if not co:return
 n=len(me.vertices);raw=np.zeros(n*4,dtype=np.float32);co.data.foreach_get('color',raw);raw=raw.reshape(n,4)
 # per material assignment by mesh vertex. Source Pile material islands don't share verts.
 ids=np.zeros(n,dtype=np.int32)
 for f in me.polygons:
  ids[list(f.vertices)]=f.material_index
 final=np.zeros((n,4),dtype=np.float32);final[:,3]=1.
 for i,m in enumerate(me.materials):
  nm=m.name.removeprefix('GH_').removeprefix('M_L_').split('.')[0];sel=ids==i
  lo,hi,key,r,mt,nn=PAL.get(nm,((.25,.24,.22),(.60,.56,.50),'rock',.87,0.,.4))
  rnd=np.clip(raw[sel,1],0,1)[:,None];shade=np.clip(raw[sel,0],.22,1.12)[:,None];moss=np.clip(raw[sel,2],0,1)[:,None]
  tone=np.asarray(lo)[None,:]*(1-rnd)+np.asarray(hi)[None,:]*rnd
  if nm not in ('Grass','Fern','Leaf','Herb','Canvas','Cloth','Red','Leather','Wax','Apple','Bread','Glow','Pane','Coal','Water'):
   tone=tone*(1-moss*.45)+np.asarray((.11,.13,.056))[None,:]*moss*.45
  if nm in ('Grass','Fern','Herb'): shade=.50+.50*shade
  final[sel,:3]=np.maximum(.001,np.minimum(1,tone*shade))
 # byte color reduces buffer; GLTF stores normalized color accessor.
 me.color_attributes.remove(co);co=me.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
 co.data.foreach_set('color',np.ascontiguousarray(final).ravel())
 me.color_attributes.active_color=co
def tri(o):return sum(len(f.vertices)-2 for f in o.data.polygons)
def decimate(o,budget):
 before=tri(o)
 if before>budget:
  bpy.context.view_layer.objects.active=o
  old=o.select_get();o.select_set(True)
  m=o.modifiers.new('Mobile screen-space LOD','DECIMATE');m.ratio=budget/before;m.use_collapse_triangulate=True
  bpy.ops.object.modifier_apply(modifier=m.name)
  o.select_set(old)
 # Explicitly triangulate and validate all mesh islands before tangent export.
 bpy.context.view_layer.objects.active=o
 sel=o.select_get();o.select_set(True);tg=o.modifiers.new('Triangulate for glTF tangents','TRIANGULATE')
 bpy.ops.object.modifier_apply(modifier=tg.name);o.select_set(sel)
 corrected=o.data.validate(verbose=False,clean_customdata=False)
 if corrected:print('Validated source mesh:',o.name,flush=True)
 o.data.update()
 return [before,tri(o)]
def pick_pieces(pile, anchors):
 result={name:OrigPile(name) for name in anchors}
 for mat,(vlist,flist,ulist,clist,_) in pile.b.items():
  offset=0;fi=0;ui=0
  for v,col in zip(vlist,clist):
   n=len(v);end=offset+n;f0=fi;u0=ui
   while fi<len(flist) and max(flist[fi])<end:
    ui+=len(flist[fi]);fi+=1
   faces=flist[f0:fi];uv=ulist[u0:ui]
   if faces:
    cen=np.mean(v,axis=0)
    points=[(np.hypot(cen[0]-a.sx,cen[1]-a.sz)/a.radius,k,a) for k,a in anchors.items()]
    _,k,a=min(points,key=lambda q:q[0])
    # Ignore disconnected fragments far outside the logical original footprint.
    if np.hypot(cen[0]-a.sx,cen[1]-a.sz)<a.radius*1.15:
     p=result[k];q=p.b.setdefault(mat,[[],[],[],[],0]);q[0].append(a.map_xyz(v));q[1].extend(tuple(j-offset+q[4] for j in face) for face in faces);q[2].extend(uv);q[3].append(col);q[4]+=n
   offset=end
 return {name:lane.join(p.done(),name) for name,p in result.items() if p.b}
# Fixed source architecture objects moved as rigid art assets.
static=[]
for k,a in A.items():
 o=made['SM_L_'+k];o.name=k;a.move_object(o);static.append(o)
# Original cottage asset is the pre-move model. Stage overlays were authored against the moved cottage.
cm=V.COT;A['CottageTaken']=Anchor('CottageTaken',cm[1],cm[2],-.02,math.degrees(C['yaw']),A['Cottage'].x,A['Cottage'].z,A['Cottage'].yaw,A['Cottage'].w,A['Cottage'].d,5.7)
# tavern/village build changed LM.P, but source "More" pile saved in pre-build variable (below).
props=pick_pieces(_more,P_)
props.update(pick_pieces(CAPTURE['Props'][0],E))
static+=list(props.values())
# The two mutually exclusive stage meshes are true source geometry, relocated along with houses.
overanchors={k:a for k,a in A.items() if k!='Cottage'}
overanchors['CottageTaken']=A['CottageTaken'];overanchors.update(D)
taken=pick_pieces(CAPTURE['Taken'][0],overanchors);back=pick_pieces(CAPTURE['Back'][0],overanchors)
# Preserve source material slot name for runtime. Source geometry generated earlier has
# duplicate temporary objects; only explicitly listed final assets go into render/export.
keep=set(static+list(taken.values())+list(back.values()))
for o in list(bpy.data.objects):
 if o not in keep: bpy.data.objects.remove(o,do_unlink=True)
print('Scene source assets',[(o.name,tri(o)) for o in static],flush=True)
stats={}; budget={'Tavern':58000,'Cottage':32000,'HomeA':21000,'HomeB':21000,'HomeC':21000,'HomeD':21000,'HomeE':21000,'Well':8500,'Merchant':9500,'Bench':4000,'Smithy':14500,'Board':2500,'RoadsideCross':2500,'BrokenCart':6000,'OldGraves':3800,'RoadFenceA':2000,'RoadFenceB':2000}
for o in static:
 name=o.name.split('.')[0];stats[name]=decimate(o,budget.get(name,6500));tint_obj(o)
for label,group in [('Taken',taken),('Back',back)]:
 for name,o in group.items():
  o.name=label+'_'+name;stats[o.name]=decimate(o,2600 if name in A else 1300);tint_obj(o)
# foliage: source-derived deciduous tree shapes, grass blades; shader/runtime instancing.
foliage=[]
for n,s,h in [('TreeA',11,8.5),('TreeB',23,7.2),('TreeC',38,9.5)]:
 o=lane.join(lane.tree(n,s,h),n);o.name=n;stats[n]=decimate(o,3800);tint_obj(o);foliage.append(o)
for n,s,c,h,k in [('GrassA',1,65,.34,'fine'),('GrassB',2,55,.50,'wild'),('GrassC',3,38,.17,'fine')]:
 o=lane.join(lane.clump(n,s,c,h,k),n);o.name=n;stats[n]=decimate(o,320);tint_obj(o);foliage.append(o)
o=lane.join(lane.fern('Fern',5), 'Fern');stats['Fern']=decimate(o,300);tint_obj(o);foliage.append(o)
for name,sz,sb in [('StoneA',(.24,.19,.13),2),('StoneB',(.16,.13,.09),2),('StoneC',(.52,.40,.30),2)]:
 pp=lane.Pile(name);lane.rock(pp,(0,0,sz[2]*.28),sz,.38,lane.rot(0),sb,moss=.4,rnd=.63);o=lane.join(pp.done(),name);stats[name]=decimate(o,120);tint_obj(o);foliage.append(o)
o=lane.join(lane.twigs('Twigs',8),'Twigs');stats['Twigs']=decimate(o,180);tint_obj(o);foliage.append(o)
# Use material name only in GLB, then actual tiles via one shared Godot material cache.
def export(name,obs):
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0]
 # Temporarily ensure visible selection. No material textures embedded (resolved by runtime).
 used={m for o in obs for m in o.data.materials}
 for m in used:
  m.use_nodes=False;m.diffuse_color=(1.,1.,1.,1.)
 # Preserve actual named slots and attributes, omit embedded maps (runtime reuses shared textures).
 try:
  bpy.ops.export_scene.gltf(filepath=str(OUT/f'{name}.glb'),export_format='GLB',use_selection=True,
   export_materials='EXPORT',export_vertex_color='ACTIVE',export_all_vertex_colors=True,
   export_normals=True,export_tangents=True,export_animations=False,export_cameras=False,export_lights=False)
 finally:
  for m in used:m.use_nodes=True
 print('Exported',name,(OUT/f'{name}.glb').stat().st_size,flush=True)
export('tavern',[o for o in static if o.name=='Tavern'])
for name in ['Cottage','HomeA','HomeB','HomeC','HomeD','HomeE']:
 export(name.lower(),[o for o in static if o.name==name])
for name,o in props.items():export(name.lower(),[o])
export('occupation',list(taken.values()))
export('liberated',list(back.values()))
export('foliage',foliage)
solids=[a.box() for k,a in A.items() if k!='CottageTaken']
# Props with accessible open fronts; don't mark benches/board as full roofs.
for n in ('Well','Merchant','Bench','Smithy','Board'): solids.append(P_[n].box())
for a in E.values():solids.append(a.box())
# Explicit validation against gameplay staging and route. Collision AABB exact footprint incl. porch.
centers=[(0,34),(0,25),(0,15),(-15,0),(15,0),(0,-15),(0,-30)]
def dist_rect(x,z,r): return math.hypot(max(abs(x-r['x'])-r['w']/2,0),max(abs(z-r['z'])-r['d']/2,0))
for x,z in centers:
 for r in solids:
  assert dist_rect(x,z,r)>=6-.001,(x,z,r,dist_rect(x,z,r))
hub={'innkeeper':[-14,0,-15.0], 'blacksmith':[13.5,0,-23], 'merchant':[12,0,-13], 'well':[7.0,0,-25]}
for name,(x,_,z) in hub.items():
 for r in solids: assert dist_rect(x,z,r)>.5,(name,r)
assets=[p.stem for p in sorted(OUT.glob('*.glb'))]
mats={}
for n,(lo,hi,key,r,mt,norm) in PAL.items():
 mats['GH_'+n]=dict(texture=key,roughness=r,metallic=mt,normal_strength=norm,emission=EMIT.get(n))
manifest=dict(schema=2,source='Packet 017 source rebuild, original geometry & authored textures; adapted open native siege placement',bounds=[-42,-50,42,44],solid=solids,hub_points=hub,assets=assets,material=mats,triangles=stats,centers=centers)
(OUT/'greyhaven.json').write_text(json.dumps(manifest,indent=2))
# Blender actual assets render evidence: terrain tessellation colors use authored tiling maps,
# landscape placement and strong directional overhead dusk-light, not imagegen.
# Render separate afterwards to avoid heavy memory pressure during exports.
for o in foliage:o.hide_render=True;o.hide_set(True)
for o in back.values():o.hide_render=True
# terrain at flat native game height; shader macro masks correspond to Godot implementation.
nx,nz=80,88
verts=[];uvs=[];F=[]
for j in range(nz+1):
 for i in range(nx+1):
  x=-43+86*i/nx;z=-51+96*j/nz;verts.append((x,-z,-.05));uvs.append((x*.46,z*.46))
for j in range(nz):
 for i in range(nx):
  p=j*(nx+1)+i; F.append((p,p+nx+1,p+nx+2,p+1))
me=bpy.data.meshes.new('TerrainReview');me.from_pydata(verts,[],F);o=bpy.data.objects.new('TerrainReview',me);S.collection.objects.link(o)
uv=me.uv_layers.new(name='UVMap')
for l in me.loops:uv.data[l.index].uv=uvs[l.vertex_index]
# Generate a genuine painted PBR diffuse mix in Blender for the render; runtime shader uses
# texture tiling and distance-to-path masks (same palette, no unrendered image).
m=bpy.data.materials.new('GroundReview');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;b=n.get('Principled BSDF');b.inputs['Roughness'].default_value=.93
uvn=n.new('ShaderNodeUVMap');uvn.uv_map='UVMap'
def tx(path):
 q=n.new('ShaderNodeTexImage');q.image=image(path);l.new(uvn.outputs[0],q.inputs['Vector']);return q.outputs[0]
co=me.color_attributes.new(name='GroundMasks',type='FLOAT_COLOR',domain='POINT')
for i,(x,yn,_) in enumerate(verts):
 z=-yn; a=abs(x)-2.65; p=max(0.,min(1.,(a+.6)/2.5))
 sq=max(0.,min(1.,(math.hypot(x*.78,z+15.)-7.)/5.))
 lane_side=min(abs(z),abs(z+15.))
 side=max(0.,min(1.,(lane_side-1.2)/3.1)) if abs(x)<28 else 1.
 grass=min(1.,max(0.,min(p,sq,side)+.1*math.sin(x*2.1)*math.cos(z*1.4)))
 flagstone=(1-sq)*max(0.,min(1.,(10-z)/10.))*(.32+.45*lane.fbm(x*.25,z*.25,2))
 co.data[i].color=(grass,flagstone,1,1)
vc=n.new('ShaderNodeVertexColor');vc.layer_name='GroundMasks';sep=n.new('ShaderNodeSeparateColor');l.new(vc.outputs[0],sep.inputs[0])
q=n.new('ShaderNodeMixRGB');l.new(sep.outputs[0],q.inputs[0]);l.new(tx(P/'tiles/dirt.webp'),q.inputs[1]);l.new(tx(P/'tiles/grass.webp'),q.inputs[2])
r=n.new('ShaderNodeMixRGB');l.new(sep.outputs[1],r.inputs[0]);l.new(q.outputs[0],r.inputs[1]);l.new(tx(P/'tiles/crack.webp'),r.inputs[2]);l.new(r.outputs[0],b.inputs['Base Color']);me.materials.append(m)
rng=np.random.default_rng(42)
# Exact same deterministic place positions consumed by Godot. Keep camera/route clear.
placements=[]
def add_scatter(key,x,z,scale,yaw):
 proto=next(o for o in foliage if o.name==key)
 o=bpy.data.objects.new('Review_'+key,proto.data);S.collection.objects.link(o);o.location=(x,-z,0);o.scale=(scale,scale,scale);o.rotation_euler.z=-yaw
 placements.append([key,float(x),float(z),float(scale),float(yaw)])
for i in range(125):
 x=rng.uniform(-40,40);z=rng.uniform(-48,42)
 if abs(x)<30 and z<25:continue
 if any(math.hypot(x-a,z-b)<10 for a,b in centers) or any(dist_rect(x,z,r)<3 for r in solids) or any(q[0].startswith("Tree") and math.hypot(x-q[1],z-q[2])<3.2 for q in placements):continue
 add_scatter(['TreeA','TreeB','TreeC'][i%3],x,z,rng.uniform(.8,1.25),rng.uniform(0,math.tau))
for i in range(2650):
 x=rng.uniform(-42,42);z=rng.uniform(-50,44)
 if abs(x)<4.5 or (abs(z)<2.3 and abs(x)<28) or (abs(z+15)<5 and abs(x)<12):continue
 if any(math.hypot(x-a,z-b)<4.5 for a,b in centers) or any(dist_rect(x,z,r)<.75 for r in solids):continue
 if rng.random()>.65+.25*math.sin(x*.2)*math.sin(z*.2):continue
 add_scatter(['GrassA','GrassB','GrassC','Fern'][i%4],x,z,rng.uniform(.6,1.5),rng.uniform(0,math.tau))
for i in range(210):
 x=rng.uniform(-14,14);z=rng.uniform(-45,42)
 if any(dist_rect(x,z,r)<.65 for r in solids):continue
 if abs(x)<1.75 and rng.random()<.65:continue
 add_scatter(['StoneA','StoneB','StoneC','Twigs'][i%4],x,z,rng.uniform(.55,1.25),rng.uniform(0,math.tau))
manifest['scatter']=placements
manifest['scatter_count']=len(placements)
# Concentric post-siege fire effects (camera-friendly) pinned near source props; no hazard in center.
manifest['fires']=[[-9.8,.8,-16.9],[-8.5,.6,-4.0],[15.5,.4,-11.8]]
manifest['occupation_solids']=[D[k].box() for k in ('StakesA','TableA','TableB','Burnt','StakesB')]
manifest['liberated_solids']=[D[k].box() for k in ('TableA','TableB')]
for r in manifest['occupation_solids']:
 for x,z in centers: assert dist_rect(x,z,r)>=6-.001,(x,z,r)
(OUT/'greyhaven.json').write_text(json.dumps(manifest,indent=2))
sun=bpy.data.lights.new('Cold overhead key','SUN');sun.energy=2.1;sun.color=(.73,.81,1.0);sun.angle=.18;so=bpy.data.objects.new('Cold overhead key',sun);S.collection.objects.link(so);so.rotation_euler=Vector((.34,.19,-.94)).to_track_quat('-Z','Y').to_euler()
world=bpy.data.worlds.new('Greyhaven overcast');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.17,.23,.31,1);world.node_tree.nodes['Background'].inputs[1].default_value=.55;S.world=world
cam=bpy.data.cameras.new('Native viewpoint');cam.lens_unit='FOV';cam.angle=math.radians(36);c=bpy.data.objects.new('Native viewpoint',cam);S.collection.objects.link(c);S.camera=c
def camera(at,dist):
 pitch=.96
 t=Vector((at[0],-at[1],1.15));d=Vector((0,-math.cos(pitch),math.sin(pitch)));c.location=t+d*dist;c.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
camera((-11.8,-19.0),38)
for name in ('Glow','Pane','Coal'):
 if name in MATS:MATS[name].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=EMIT[name][3]*.035
for x,y,z in manifest['fires']:
 l=bpy.data.lights.new('Warm occupation fire','POINT');l.energy=170;l.color=(1,.40,.10);l.shadow_soft_size=.35
 lobj=bpy.data.objects.new('Warm occupation fire',l);S.collection.objects.link(lobj);lobj.location=(x,-z,y+.6)
S.render.engine='CYCLES';S.cycles.samples=24;S.cycles.use_denoising=True;S.cycles.max_bounces=3;S.render.threads_mode='FIXED';S.render.threads=2;S.render.resolution_x=1280;S.render.resolution_y=720;S.render.resolution_percentage=100;S.view_settings.view_transform='AgX';S.view_settings.exposure=.35
S.render.image_settings.file_format='PNG'
# State preview source can be reproduced, saved only for internal proof.
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'greyhaven_mobile_review.blend'))
print('MOBILE EXPORT READY',json.dumps(stats),flush=True)
