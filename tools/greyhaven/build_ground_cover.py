"""Original low-profile field flora and leaf litter for optional Greyhaven R3.
Authored with Packet 017's mesh Pile format and weighted vegetation shapes. No billboard
photographs, AI generation, fake blobs or collider meshes. All models low triangles, repeatable.
GREYHAVEN_SOURCE=/path/to/packet017/source GREYHAVEN_COVER_OUT=/path/to/ground_cover.glb blender -b -t 2 --python build_ground_cover.py
"""
from pathlib import Path
import os,sys,math
import bpy,numpy as np
source=Path(os.environ["GREYHAVEN_SOURCE"]).resolve()
out=Path(os.environ["GREYHAVEN_COVER_OUT"]).resolve()
sys.path.insert(0,str(source));sys.argv=["build_ground_cover.py","none"]
import lane
lane.R=np.random.default_rng(281220263)
R=lane.R
pal={"FieldGrass":((.045,.067,.019),(.156,.205,.069)),
     "DryGrass":((.078,.050,.020),(.248,.180,.076)),
     "LeafLitter":((.042,.027,.013),(.174,.107,.037))}
mats={}
def material(name):
 if name not in mats:
  m=bpy.data.materials.new("GH_"+name);m.use_nodes=False;m.diffuse_color=(1,1,1,1);mats[name]=m
 return mats[name]
lane.material=material
def blade(P,mat,c,length,width,yaw,lean):
 # Tapered blade silhouette with genuine curved 3D profile; root-to-tip vertex shading.
 t=np.array([0,.32,.68,1.]);d=np.array([math.cos(yaw),math.sin(yaw)])
 side=np.array([-d[1],d[0]])*width*.5
 z=length*t*(1-.18*t);offset=lean*t*t
 center=np.c_[c[0]+offset*d[0],c[1]+offset*d[1],c[2]+z]
 V=[]
 for i in range(3):
  k=1-.28*i
  V.extend([center[i]-np.array([side[0]*k,side[1]*k,0]),
            center[i]+np.array([side[0]*k,side[1]*k,0])])
 V.append(center[-1]);F=[(0,1,3,2),(2,3,5,4),(4,5,6)]
 uv=np.array([[0,0],[1,0],[0,.32],[1,.32],[0,.68],[1,.68],[.5,1]])
 shade=np.array([.32,.32,.59,.59,.84,.84,1.])
 P.add(mat,np.array(V),F,[uv[k] for f in F for k in f],0.,float(R.random()),shade)
def leaf(P,mat,c,L,W,yaw,tilt,z0):
 d=np.array([math.cos(yaw),math.sin(yaw)])
 q=np.array([-d[1],d[0]])
 # Unequal curved outline and lifted center rib, not a flat disc.
 pts=[(0,0,0),(.25,.37,.03),(.62,.48,.05),(1.,0,.10),(.67,-.42,.04),(.28,-.33,.025),(.45,0,.095)]
 V=np.array([(c[0]+d[0]*a*L+q[0]*b*W,c[1]+d[1]*a*L+q[1]*b*W,z0+c[2]+a*tilt+z*L) for a,b,z in pts])
 F=[(0,1,6),(1,2,6),(2,3,6),(3,4,6),(4,5,6),(5,0,6)]
 uv=[(a,b+.5) for a,b,z in pts]
 shades=np.array([.58,.68,.78,.95,.79,.61,.9])
 P.add(mat,V,F,[uv[i] for f in F for i in f],0,float(R.random()),shades)
def tint(o):
 me=o.data;var=me.color_attributes.get("Color")
 raw=np.zeros(len(me.vertices)*4,dtype=np.float32);var.data.foreach_get("color",raw);raw=raw.reshape(-1,4)
 ids=np.zeros(len(me.vertices),dtype=np.int32)
 for f in me.polygons:ids[list(f.vertices)]=f.material_index
 col=np.ones((len(me.vertices),4),np.float32)
 for i,m in enumerate(me.materials):
  nm=m.name.removeprefix("GH_")
  sel=ids==i;lo,hi=pal[nm];r=np.clip(raw[sel,1],0,1)[:,None]
  shade=np.clip(raw[sel,0],.15,1.0)[:,None]
  col[sel,:3]=np.clip((np.asarray(lo)*(1-r)+np.asarray(hi)*r)*shade,.001,1)
 me.color_attributes.remove(var);var=me.color_attributes.new(name="Color",type="BYTE_COLOR",domain="POINT")
 var.data.foreach_set("color",np.ascontiguousarray(col).ravel());me.color_attributes.active_color=var
def finish(P,name):
 o=lane.join(P.done(),name);o.name=name
 bpy.context.view_layer.objects.active=o;o.select_set(True)
 m=o.modifiers.new("Triangulate cover","TRIANGULATE");bpy.ops.object.modifier_apply(modifier=m.name)
 o.data.validate(verbose=False,clean_customdata=False);o.data.update();tint(o)
 obs.append(o);print(name,len(o.data.polygons),"triangles")
obs=[]
# Tuft mats: each comprises several grouped low grass families rather than uniformly spaced neon blades.
P=lane.Pile("FieldGrassMat")
for group in range(7):
 angle=R.uniform(0,math.tau);dist=R.uniform(.02,.30);center=np.array([math.cos(angle)*dist,math.sin(angle)*dist,0])
 for k in range(R.integers(5,9)):
  c=center+np.array([R.normal(0,.055),R.normal(0,.060),0])
  mat="DryGrass" if R.random()<.27 else "FieldGrass"
  blade(P,mat,c,R.uniform(.075,.18),R.uniform(.010,.019),R.uniform(0,math.tau),R.uniform(.025,.11))
finish(P,"FieldGrassMat")
# Dry herbaceous stalks and pointed leaves with real silhouette. Low enough for mobs to walk over.
P=lane.Pile("DryWeedPatch")
for k in range(8):
 a=R.uniform(0,math.tau);r=R.uniform(.025,.22);c=np.array([math.cos(a)*r,math.sin(a)*r,0])
 h=R.uniform(.11,.26);d=np.array([math.cos(a),math.sin(a),0])
 pts=[c,c+np.array([0,0,h*.48])+d*.013,c+np.array([0,0,h])+d*R.uniform(.018,.057)]
 lane.tube(P,"DryGrass",pts,[.005,.0035,.0014],n=4,rnd=.75)
 for j in range(2,4):
  a2=a+j*2.21;at=c+(pts[-1]-c)*(j*.20);length=R.uniform(.035,.095)
  leaf(P,"FieldGrass" if R.random()<.3 else "DryGrass",at,length,length*.24,a2,R.uniform(.02,.06),0.)
finish(P,"DryWeedPatch")
# Curled faded leaves with raised central ribs and irregular proportions, not alpha-card confetti.
P=lane.Pile("LeafLitter")
for k in range(16):
 a=R.uniform(0,math.tau);r=R.uniform(.045,.37);c=(math.cos(a)*r,math.sin(a)*r,0)
 L=R.uniform(.045,.095);leaf(P,"LeafLitter",c,L,L*R.uniform(.48,.82),R.uniform(0,math.tau),R.uniform(0,.013),.002)
finish(P,"LeafLitter")
bpy.ops.object.select_all(action="DESELECT")
for o in obs:o.select_set(True)
bpy.context.view_layer.objects.active=obs[0]
bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB",use_selection=True,export_materials="EXPORT",export_vertex_color="ACTIVE",export_all_vertex_colors=True,export_normals=True,export_tangents=True,export_animations=False,export_cameras=False,export_lights=False)
print("COVER_KIT_EXPORTED",out,out.stat().st_size)
