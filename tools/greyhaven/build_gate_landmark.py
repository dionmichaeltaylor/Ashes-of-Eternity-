"""Preview-proposal open gate landmark, from Packet 017's authored fieldstone/timber/lantern
production methods. Uses the original source Pile/rock/beam/lantern functions and existing
material maps. Individual irregular stones, no cheap block gate; open path stays clear.
GREYHAVEN_SOURCE=/path/to/original/source GREYHAVEN_GATE_OUT=/path/to/gate_flanks.glb blender -b -t 2 --python build_gate_landmark.py
"""
from pathlib import Path
import os,sys,math
import bpy,numpy as np
source=Path(os.environ["GREYHAVEN_SOURCE"]).resolve()
out=Path(os.environ["GREYHAVEN_GATE_OUT"]).resolve()
sys.path.insert(0,str(source));sys.argv=["build_gate_landmark.py","none"]
import lane
lane.R=np.random.default_rng(20261228)
PALT={
 "Stone":((.40,.35,.29),(.78,.73,.65)),
 "Timber":((.32,.22,.15),(.67,.49,.34)),
 "Bark":((.34,.26,.19),(.62,.48,.35)),
 "Board":((.35,.25,.17),(.74,.56,.40)),
 "Iron":((.20,.18,.16),(.48,.45,.40)),
 "GateLantern":((.12,.062,.024),(.17,.08,.02)),
}
mats={}
def material(name):
 name="GateLantern" if name=="Glow" else name
 if name not in mats:
  m=bpy.data.materials.new("GH_"+name);m.use_nodes=False;m.diffuse_color=(1,1,1,1);mats[name]=m
 return mats[name]
lane.material=material
def tint(obj):
 me=obj.data;co=me.color_attributes.get("Color")
 raw=np.zeros(len(me.vertices)*4,dtype=np.float32);co.data.foreach_get("color",raw);raw=raw.reshape(-1,4)
 ids=np.zeros(len(me.vertices),dtype=np.int32)
 for f in me.polygons:ids[list(f.vertices)]=f.material_index
 colors=np.ones((len(me.vertices),4),dtype=np.float32)
 for i,ma in enumerate(me.materials):
  name=ma.name.removeprefix("GH_")
  lo,hi=PALT.get(name,((.24,.22,.19),(.57,.51,.40)))
  q=ids==i;w=np.clip(raw[q,1],0.,1.)[:,None];shade=np.clip(raw[q,0],.22,1.12)[:,None];moss=np.clip(raw[q,2],0,1)[:,None]
  col=np.asarray(lo)[None,:]*(1-w)+np.asarray(hi)[None,:]*w
  if name not in ("GateLantern","Iron"):col=col*(1-moss*.45)+np.asarray((.11,.13,.056))[None,:]*moss*.45
  colors[q,:3]=np.clip(col*shade,0,1)
 me.color_attributes.remove(co);co=me.color_attributes.new(name="Color",type="BYTE_COLOR",domain="POINT")
 co.data.foreach_set("color",np.ascontiguousarray(colors).ravel());me.color_attributes.active_color=co
def tris(o):return sum(len(f.vertices)-2 for f in o.data.polygons)
R=lane.R
obs=[]
for sg,name in [(-1,"GateLeft"),(1,"GateRight")]:
 P=lane.Pile(name)
 x=sg*6.75;z=14.9
 # Plinth and layered fieldstone pier with irregular mortar joints. The existing source
 # rock function chooses weathered hand-hewn meshes and per-stone UV islands.
 for k in range(11):
  yy=.10+k*.235; taper=1.0-.019*k
  for sx in (-1,1):
   for sz in (-1,1):
    w=R.uniform(.55,.72)*taper;dep=R.uniform(.48,.66)*taper
    c=(x+sx*.28*taper+R.normal(0,.037),z+sz*.29*taper+R.normal(0,.035),yy)
    lane.rock(P,c,(w,dep,R.uniform(.22,.28)),.51,lane.rot(R.normal(0,.10),R.normal(0,.045),R.normal(0,.06)),2,moss=.5 if k<3 else .15,rnd=R.random(),rough=.75,shade=R.uniform(.77,1.0))
  # A few lengthwise binders randomly interrupt the uniform masonry rows.
  if k in (1,4,7):
   lane.rock(P,(x+sg*.20,z,yy),(.84*taper,.31,.19),.45,lane.rot(.04),1,moss=.43,rnd=.5,rough=.75)
 lane.rock(P,(x,z,2.75),(1.45,1.50,.30),.62,lane.rot(.02),2,moss=.35,rnd=.42,rough=.60)
 lane.rock(P,(x,z,2.96),(1.13,1.21,.20),.53,lane.rot(-.04),2,moss=.35,rnd=.59,rough=.6)
 # Short ruined dry-stone cheek wall extends OUTWARD only; the central entry remains open.
 a=7.25
 while a<10.95:
  w=R.uniform(.38,.63);xx=sg*(a+w*.5);high=R.uniform(.84,1.20);h=.11
  while h<high:
   dh=R.uniform(.18,.28)
   for side in (-1,1):
    lane.rock(P,(xx+R.normal(0,.035),z+side*.27+R.normal(0,.05),h),(w*1.02,R.uniform(.38,.50),dh*1.12),.52,lane.rot(R.normal(0,.12),R.normal(0,.05),R.normal(0,.05)),1,moss=R.uniform(.15,.72),rough=.85,shade=R.uniform(.7,1.05))
   h+=dh
  lane.rock(P,(xx,z,high-.02),(w*1.05,.76,.20),.46,lane.rot(R.normal(0,.08)),1,moss=.66,rough=.8)
  a+=w*.96
 # Hewn old gate timber at the pier's inner face. No rail or gate spans between flanks.
 px=sg*6.26
 lane.beam(P,(px,z-.38,-.08),(px+sg*.08,z-.32,3.15),.25,seg=8,rnd=.40,moss=.25)
 lane.beam(P,(px+sg*.08,z-.29,2.73),(x+sg*.27,z-.36,3.1),.17,seg=5,rnd=.48,moss=.2)
 # Iron hinge straps, augered rivets and broken original gate brace remnants.
 for h in (.63,1.49,2.40):
  lane.box(P,"Iron",(px+sg*.07,z-.51,h),(.28,.035,.09),lane.rot(0),seg=2,rnd=.58)
  for dx in (-.09,.09):
   lane.rock(P,(px+sg*.07+dx,z-.534,h),(.05,.028,.05),.22,lane.rot(0),1,mat="Iron",rough=.2)
 lane.beam(P,(sg*6.48,z+.08,.29),(sg*7.81,z+.33,1.77),.11,seg=3,rnd=.55,moss=.35)
 # Lantern hangs on authentic source metal/ember assembly, safely above an edge, not
 # carried by a giant dynamic flame or particle system.
 lamp=(sg*5.95,z-.43,2.55)
 lane.beam(P,(px,z-.31,2.85),(lamp[0],lamp[1],2.80),.085,seg=3,rnd=.4,mat="Iron")
 lane.tube(P,"Iron",[(lamp[0],lamp[1],2.8),(lamp[0],lamp[1],2.68)],[.021,.018],n=6)
 lane.lantern(P,np.asarray(lamp),s=1.28)
 o=lane.join(P.done(),name)
 o.name=name
 before=tris(o)
 bpy.context.view_layer.objects.active=o;o.select_set(True)
 if before>8000:
  m=o.modifiers.new("Mobile gate LOD","DECIMATE");m.ratio=8000/before;m.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier=m.name)
 tr=o.modifiers.new("Triangles","TRIANGULATE");bpy.ops.object.modifier_apply(modifier=tr.name);o.data.validate(verbose=False,clean_customdata=False);o.data.update()
 tint(o);obs.append(o);print(name,before,tris(o))
bpy.ops.object.select_all(action="DESELECT")
for o in obs:o.select_set(True)
bpy.context.view_layer.objects.active=obs[0]
bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB",use_selection=True,export_materials="EXPORT",export_vertex_color="ACTIVE",export_all_vertex_colors=True,export_normals=True,export_tangents=True,export_animations=False,export_cameras=False,export_lights=False)
print("GATE_LANDMARK_EXPORTED",out,out.stat().st_size)
