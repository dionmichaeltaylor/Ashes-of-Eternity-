"""Convert verified Poly Haven source model variants to compact source-faithful
Greyhaven dressing. Run Blender --background --python script -- source_dir out.glb.
Each source scene is imported intact, transforms baked, low foliage and stones
recentered and physically normalized, then decimated without remeshing.
Existing layout remains authoritative; no new colliders or rig changes."""
import bpy, math, sys, json, os, hashlib
from mathutils import Vector, Matrix
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]);out=Path(args[1])
# Exact source node names (Poly Haven's published glTF, checked locally).
selected={
 'grass_medium_01':[
 ('grass_medium_01_tall_a_LOD0','GrassA',(.47,.52,.40),300),
 ('grass_medium_01_tall_b_LOD0','GrassB',(.56,.62,.49),300),
 ('grass_medium_01_small_b_LOD0','GrassC',(.42,.44,.20),260)],
 'fern_02':[('fern_02_d','Fern',(.86,.85,.32),440)],
 'rock_moss_set_02':[
 ('rock_moss_set_02_rock08','StoneA',(.30,.25,.15),420),
 ('rock_moss_set_02_rock09','StoneB',(.23,.19,.12),300),
 ('rock_moss_set_02_rock13','StoneC',(.57,.48,.25),500)]
}
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
kept=[];qa={}
def triangles(o):
 o.data.calc_loop_triangles()
 return len(o.data.loop_triangles)
def mesh_bounds(o):
 return [Vector(tuple(min(v.co[i] for v in o.data.vertices) for i in range(3))),Vector(tuple(max(v.co[i] for v in o.data.vertices) for i in range(3)))]
for asset,entries in selected.items():
 before=set(bpy.data.objects)
 bpy.ops.import_scene.gltf(filepath=str(root/asset/(asset+'_1k.gltf')))
 new=set(bpy.data.objects)-before
 for name,key,dim,budget in entries:
  o=next(x for x in new if x.type=='MESH' and x.name==name)
  o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4);o.parent=None
  lo,hi=mesh_bounds(o);size=hi-lo;mid=(lo+hi)*.5;mid.z=lo.z
  # Blender's X/Y horizontal and Z up. Natural dimensions in metres.
  # Keep source UVs, preserve leaf and stone silhouettes.
  sc=Vector((dim[0]/size.x,dim[1]/size.y,dim[2]/size.z))
  for v in o.data.vertices:
   v.co = Vector(((v.co.x-mid.x)*sc.x,(v.co.y-mid.y)*sc.y,(v.co.z-mid.z)*sc.z))
  count=triangles(o)
  if count>budget:
   m=o.modifiers.new('Budgeted source decimation','DECIMATE')
   m.ratio=budget/count;m.use_collapse_triangulate=True
   bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=m.name)
  o.name=key;o.data.name=key;kept.append(o)
  assert len(o.data.uv_layers)>0 and triangles(o)>0 and triangles(o)<=budget*1.07
  qa[key]={'source':asset+'/'+name,'source_triangles':count,'triangles':triangles(o),'dimensions_m':dim,'uv_layers':len(o.data.uv_layers),'materials':len(o.data.materials)}
 for o in new:
  if o not in kept:bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for o in kept:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_yup=True)
qa['license']='CC0 https://polyhaven.com/license';qa['source_urls']={x:'https://polyhaven.com/a/'+x for x in selected}
qa['sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
out.with_suffix('.qa.json').write_text(json.dumps(qa,indent=2)+'\n')
print('DRESSING:',json.dumps(qa))
