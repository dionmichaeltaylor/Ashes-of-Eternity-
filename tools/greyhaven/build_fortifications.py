"""Native Blender 4.3.2. Real hewn masonry modular kit; metres, Blender Z-up -> glTF Y-up.
Runtime exports share material names and texture overrides with existing Greyhaven.
Build with: blender --background --threads 1 --python build_fortifications.py
"""
import bpy, math, random, json, hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
R=random.Random(20261228)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for name in ('GH_Stone','GH_Soot'):
 m=bpy.data.materials.new(name);m.diffuse_color=(.75,.73,.68,1) if name=='GH_Stone' else (.23,.22,.20,1);m.use_nodes=False
MATS=[bpy.data.materials['GH_Stone'],bpy.data.materials['GH_Soot']]
class Pile:
 def __init__(self,name): self.name=name;self.v=[];self.f=[];self.mi=[];self.col=[]
 def add(self,verts,faces,mat=0,tint=(1,1,1,1)):
  base=len(self.v); self.v+=verts
  self.f += [tuple(base+j for j in f) for f in faces];self.mi += [mat]*len(faces);self.col += [tint]*len(verts)
 def stone(self,x,y,z,w,d,h,mat=0,bev=.075,rotation=0,variation=1,fracture=0):
  # Real polygonal chamfer profile. Each block has independently irregular
  # corner cuts and slightly sloped faces rather than identical cuboids.
  w=max(w,.08);d=max(d,.08);h=max(h,.08);b=min(bev,w*.18,h*.20,d*.22)
  hw,hh=w*.5,h*.5
  cuts=[b*R.uniform(.73,1.24)*variation for _ in range(4)]
  pts=[(-hw+cuts[0],-hh),(hw-cuts[1],-hh),(hw,-hh+cuts[1]),(hw,hh-cuts[2]),(hw-cuts[2],hh),(-hw+cuts[3],hh),(-hw,hh-cuts[3]),(-hw,-hh+cuts[0])]
  if fracture: # broken top: tilted and visibly uneven exposed stone edge
   pts=[(u,v+(R.uniform(-fracture,fracture) if v>0 else 0)) for u,v in pts]
  verts=[]
  c,s=math.cos(rotation),math.sin(rotation)
  # inset end facets, raised centre: natural chamfer between surfaces
  for depth,scale in [(-d/2,.91),(-d/2+b*.55,1),(d/2-b*.55,1),(d/2,.91)]:
   for u,v in pts:
    dx=u*scale;dy=depth
    verts.append((x+dx*c-dy*s,y+dx*s+dy*c,z+v*scale))
  fs=[]
  # On x-z polygon, order is CCW in image; normal toward -Y for first ring.
  fs.append(tuple(range(8)));fs.append(tuple(reversed(range(24,32))))
  for ring in range(3):
   k=ring*8
   for j in range(8):
    q=(j+1)%8
    fs.append((k+j,k+8+j,k+8+q,k+q))
  if mat==0:
   n=R.uniform(.68,.98);base=(n*R.uniform(.96,1.025),n*R.uniform(.96,1.02),n*R.uniform(.91,1.025),1)
   if z<.75:base=(base[0]*.84,base[1]*.92,base[2]*.82,1)
  else:base=(.58,.55,.50,1)
  self.add(verts,fs,mat,base)
 def slab(self,x,y,z,w,d,h,mat=1,rot=0):
  # Recessed mortar/structural core, never relied on for visual surface.
  c,s=math.cos(rot),math.sin(rot)
  v=[]
  for a,b,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
   dx=a*w/2;dy=b*d/2;v.append((x+c*dx-s*dy,y+s*dx+c*dy,z+k*h/2))
  self.add(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,(.77,.72,.65,1))
 def row(self,center_y,z,w,d,h,start=-3,rot=0,center_x=0,nom=1.0,mat=0,fracture=0):
  # Non-uniform, staggered courses. Preserve exact edge bounds so seams tile.
  count=max(1,round(w/nom)); cuts=[0]+[w*i/count+R.uniform(-.15,.15)*min(1,w/count) for i in range(1,count)]+[w]
  c,s=math.cos(rot),math.sin(rot)
  for a,b in zip(cuts,cuts[1:]):
   span=b-a;u=start+(a+b)*.5
   px=center_x+u*c;py=center_y+u*s
   self.stone(px,py,z+R.uniform(-.014,.014),span-.024,d*R.uniform(.95,1),h*R.uniform(.94,.99),mat=mat,bev=R.uniform(.04,.075),rotation=rot,fracture=fracture)
 def finish(self):
  me=bpy.data.meshes.new(self.name);me.from_pydata(self.v,[],self.f);me.materials.append(MATS[0]);me.materials.append(MATS[1]);me.update()
  for i,p in enumerate(me.polygons):p.material_index=self.mi[i];p.use_smooth=False
  uv=me.uv_layers.new(name='UVMap')
  for p in me.polygons:
   n=p.normal
   axis=max(range(3),key=lambda i:abs(n[i]))
   for li in p.loop_indices:
    v=me.vertices[me.loops[li].vertex_index].co
    uv.data[li].uv=(v.x,v.z) if axis==1 else ((v.y,v.z) if axis==0 else (v.x,v.y))
  col=me.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='POINT');me.color_attributes.active_color=col
  for i,c in enumerate(self.col):col.data[i].color=c
  obj=bpy.data.objects.new(self.name,me);bpy.context.collection.objects.link(obj)
  bpy.context.view_layer.objects.active=obj;obj.select_set(True)
  mod=obj.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name)
  # Ensure consistent outward normals across independently closed block shells.
  bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
  obj.select_set(False);return obj
def wall(damaged=False):
 p=Pile('CurtainWallDamaged' if damaged else 'CurtainWallIntact')
 # Low recessed continuous mortar body; real masonry is the outer skin.
 p.slab(0,0,1.49,6,1.02,2.98)
 n=6
 for k in range(n):
  p.row(0,.25+k*.5,6,1.25 if k==0 else 1.16,.49,nom=1.2 if k%2==0 else .94)
 # Projecting sculpted coping course.
 if damaged:
  p.row(0,3.08,2.0,1.28,.22,start=-3,nom=1)
  p.row(0,3.04,1.1,1.27,.18,start=1.9,nom=.7,fracture=.08)
  for x,h in [(-2.42,.65),(-1.72,.28),(2.45,.42)]:
   p.stone(x,0,3.18+h*.5,.86,1.17,h,fracture=.10)
  # Fallen fractured stones remain inside module depth/collision footprint.
  for x,zz in [(-.84,3.11),(-.13,3.03),(.62,3.05),(1.25,3.09)]:
   p.stone(x,0,zz,.55,1.06,.22,bev=.08,fracture=.13)
 else:
  p.row(0,3.1,6,1.28,.25,nom=1.15)
  for x in [-2.49,-.84,.84,2.49]:
   p.stone(x,0,3.52,.94,1.09,.66,bev=.065)
   p.stone(x,0,3.92,1.04,1.24,.17,bev=.06)
 return p.finish()
def tower():
 p=Pile('Watchtower')
 # 4.4m nominal footprint. Each wall of shell contains true arrow slit recesses,
 # not a black painted rectangle. Alternate courses and irregular stone lengths.
 sides=[(0,-1.90,0,4.4), (0,1.90,0,4.4),(-1.90,0,math.pi/2,3.29),(1.90,0,math.pi/2,3.29)]
 for cx,cy,rot,w in sides:
  c,s=math.cos(rot),math.sin(rot)
  for k in range(9):
   z=.295+k*.59
   gap=(k in (6,7))
   spans=[(-w/2,w/2)] if not gap else [(-w/2,-.27),(.27,w/2)]
   for a,b in spans:
    u=(a+b)/2
    p.slab(cx+u*c,cy+u*s,z,b-a,.42,.58,rot=rot)
    p.row(cy,z,b-a,.59,.58,start=a,rot=rot,center_x=cx,nom=1.30 if k%2==0 else 1.06)
  p.row(cy,5.40,w,.72,.21,start=-w/2,rot=rot,center_x=cx,nom=1.5)
  # Three proud crenellations at front/rear; two at side.
  positions=[-w*.36,0,w*.36] if w>4 else [-w*.31,w*.31]
  for u in positions:
   x=cx+u*c;y=cy+u*s
   p.stone(x,y,5.87,.96,.60,.67,rotation=rot)
   p.stone(x,y,6.31,1.05,.69,.17,rotation=rot)
 # Dark structural deck below parapet, no hole visible top-down.
 p.slab(0,0,5.15,3.7,3.7,.22)
 return p.finish()
def arch():
 p=Pile('GateArch')
 # True elliptical arch voussoirs open underneath; 13m span, springline 3.10m.
 # Inner radius 6.0x3.15 and outer radius 6.66x3.75. All bricks are solid meshes.
 N=24; spring=3.10
 for i in range(N):
  a=math.pi*i/N+.003;b=math.pi*(i+1)/N-.003
  for layer,(rx,rz,Rx,Rz) in enumerate([(6.05,3.05,6.36,3.38),(6.37,3.39,6.70,3.72)]):
   verts=[]
   for yy in [-.86,.86]:
    for aa,rr,hr in [(a,rx,rz),(b,rx,rz),(b,Rx,Rz),(a,Rx,Rz)]:
     verts.append((rr*math.cos(aa),yy,spring+hr*math.sin(aa)))
   q=R.uniform(.70,.94);p.add(verts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],0,(q,q*.97,q*.92,1))
 # Broad, real stone springing abutments at y>=3.02 to join existing piers.
 for x in [-6.55,6.55]:
  p.stone(x,0,3.30,.55,1.72,.48,bev=.075)
 return p.finish()
def export(obj,name):
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
 bpy.ops.export_scene.gltf(filepath=str(ROOT/(name+'.glb')),export_format='GLB',use_selection=True,export_materials='EXPORT',export_vertex_color='ACTIVE',export_all_vertex_colors=True,export_normals=True,export_tangents=True,export_animations=False,export_cameras=False,export_lights=False)
 obj.select_set(False)
def review_material(mat,source,shade=False):
 mat.use_nodes=True;nd=mat.node_tree.nodes;lk=mat.node_tree.links;bs=nd.get('Principled BSDF');bs.inputs['Roughness'].default_value=.84
 tex=nd.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(source/'albedo.jpg'));tex.image.pack()
 norm=nd.new('ShaderNodeTexImage');norm.image=bpy.data.images.load(str(source/'normal_gl.png'));norm.image.colorspace_settings.name='Non-Color';norm.image.pack()
 rou=nd.new('ShaderNodeTexImage');rou.image=bpy.data.images.load(str(source/'roughness.png'));rou.image.colorspace_settings.name='Non-Color';rou.image.pack()
 nmap=nd.new('ShaderNodeNormalMap');nmap.inputs['Strength'].default_value=.6;lk.new(norm.outputs['Color'],nmap.inputs['Color']);lk.new(nmap.outputs['Normal'],bs.inputs['Normal']);lk.new(rou.outputs['Color'],bs.inputs['Roughness'])
 attr=nd.new('ShaderNodeVertexColor');attr.layer_name='Color'
 mix=nd.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;lk.new(tex.outputs['Color'],mix.inputs[1]);lk.new(attr.outputs['Color'],mix.inputs[2]);lk.new(mix.outputs['Color'],bs.inputs['Base Color'])
def point(obj,at):obj.rotation_euler=(Vector(at)-obj.location).to_track_quat('-Z','Y').to_euler()
def review_scene(objs):
 # Actual physically textured offline Blender asset preview.
 root=ROOT.parent/'Greyhaven_Custom_PBR'/'runtime_1k'
 review_material(MATS[0],root/'Lichen_Grey_Stone');review_material(MATS[1],root/'Soot_Stained_Masonry',True)
 for obj,loc in zip(objs,[(-3.05,0,0),(3.05,0,0),(8,1.5,0),(0,6.0,0)]):obj.location=loc
 # Show three wall kit components; gate arch preview uses separate crop later.
 objs[-1].hide_render=True
 bpy.ops.mesh.primitive_plane_add(size=200);ground=bpy.context.object;ground.name='ReviewGround';ground.location.z=-.03
 gm=bpy.data.materials.new('ReviewGround');gm.diffuse_color=(.14,.13,.10,1);ground.data.materials.append(gm)
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=14;scene.cycles.use_denoising=True
 scene.render.resolution_x=1400;scene.render.resolution_y=800;scene.render.resolution_percentage=100
 scene.render.threads_mode='FIXED';scene.render.threads=1
 scene.world.color=(.14,.14,.14)
 bpy.ops.object.light_add(type='AREA',location=(-8,-14,15));key=bpy.context.object;key.data.energy=2700;key.data.shape='DISK';key.data.size=10;point(key,(0,0,2.5))
 bpy.ops.object.light_add(type='AREA',location=(12,6,10));fill=bpy.context.object;fill.data.energy=1200;fill.data.color=(.75,.84,1);fill.data.size=8;point(fill,(2,0,3))
 bpy.ops.object.camera_add(location=(15,-24,15));cam=bpy.context.object;point(cam,(2,0,2.8));cam.data.type='ORTHO';cam.data.ortho_scale=23;scene.camera=cam
 scene.view_settings.view_transform='AgX';scene.render.filepath=str(ROOT/'fortifications_review.png')
 bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Fortification_Kit.blend'));bpy.ops.render.render(write_still=True)
def main():
 objs=[wall(False),wall(True),tower(),arch()]
 for obj,name in zip(objs,['curtain_wall_intact','curtain_wall_damaged','watchtower','gate_arch']):export(obj,name)
 print('EXPORTED',[(o.name,len(o.data.polygons)) for o in objs],flush=True)
 review_scene(objs)
if __name__=='__main__':main()
