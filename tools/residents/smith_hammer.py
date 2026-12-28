"""Original ordinary smithing tool: forged cross-peen head and worn wooden handle.
Grip origin (0,0,0), local +Z shaft in Blender (+Y in Godot), head across local X.
blender -b -t 2 --python tools/residents/smith_hammer.py -- OUT.glb [preview.png]
"""
import bpy, math, sys
from mathutils import Vector
from pathlib import Path
out,*review=sys.argv[sys.argv.index('--')+1:];bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
tex=Path('crypt/art/greyhaven/textures');assert tex.exists()
def mat(name,prefix,metal):
 m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;b=N['Principled BSDF'];b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=.75
 for kind in ['BaseColor','NormalGL','ORM']:
  im=bpy.data.images.load(str((tex/(prefix+'_'+kind+'.png')).resolve()));im.colorspace_settings.name='sRGB' if kind=='BaseColor' else 'Non-Color';im.pack();t=N.new('ShaderNodeTexImage');t.image=im
  if kind=='BaseColor':L.new(t.outputs['Color'],b.inputs['Base Color'])
  elif kind=='NormalGL':n=N.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.46;L.new(t.outputs['Color'],n.inputs['Color']);L.new(n.outputs['Normal'],b.inputs['Normal'])
  else:
   c=N.new('ShaderNodeSeparateColor');L.new(t.outputs['Color'],c.inputs[0]);L.new(c.outputs['Green'],b.inputs['Roughness'])
 return m
wood=mat('Worn ash wood','Timber',0.0);iron=mat('Forged iron','ForgedIron',.77)
V=[];F=[];U=[];MAT=[]
def add(p,f,uv,mi):
 o=len(V);V.extend(p);F.extend([[o+i for i in q] for q in f]);U.extend(uv);MAT.extend([mi]*len(f))
# Handle has an flattened oval grip, slight taper and swell, no primitive capsule silhouette.
P=[];F0=[];U0=[];n=16;sections=[(-.095,.014,.012),(-.088,.018,.015),(-.055,.020,.015),(.015,.018,.014),(.063,.015,.013),(.133,.014,.012),(.183,.016,.014),(.226,.018,.015),(.252,.014,.012)]
for z,rx,ry in sections:
 for j in range(n):
  th=j/n*math.tau;cx=.003*math.sin((z+.09)*9);P.append((cx+rx*math.cos(th),ry*math.sin(th),z))
for i in range(len(sections)-1):
 for j in range(n):
  k=i*n+j;j2=(j+1)%n;F0.append((k,i*n+j2,(i+1)*n+j2,(i+1)*n+j));U0.append([(j/n,i/(len(sections)-1)),((j+1)/n,i/(len(sections)-1)),((j+1)/n,(i+1)/(len(sections)-1)),(j/n,(i+1)/(len(sections)-1))])
F0.extend([tuple(range(n))[::-1],tuple((len(sections)-1)*n+j for j in range(n))]);U0.extend([[(.5+.45*math.cos(j/n*math.tau),.5+.45*math.sin(j/n*math.tau)) for j in range(n)][::-1],[(.5+.45*math.cos(j/n*math.tau),.5+.45*math.sin(j/n*math.tau)) for j in range(n)]])
add(P,F0,U0,0)
# Cross-peen head: octagonal cross section, distinct flat square strike face with chamfer and blunt peen opposite.
P=[];F0=[];U0=[];n=8;headz=.248
# negative X blunt peen, positive X flat square striking face; shape intentionally small workshop tool.
segs=[(-.069,.011,.019,.004),(-.066,.014,.023,.005),(-.044,.022,.027,.006),(-.021,.028,.029,.006),(.022,.029,.030,.006),(.050,.031,.031,.006),(.060,.030,.029,.006),(.065,.026,.026,.004)]
for x,ry,rz,c in segs:
 for y,z in [(-ry+c,-rz),(ry-c,-rz),(ry,-rz+c),(ry,rz-c),(ry-c,rz),(-ry+c,rz),(-ry,rz-c),(-ry,-rz+c)]:P.append((x,y,headz+z))
for i in range(len(segs)-1):
 for j in range(n):
  j2=(j+1)%n;F0.append((i*n+j,i*n+j2,(i+1)*n+j2,(i+1)*n+j));U0.append([(j/n,i/(len(segs)-1)),((j+1)/n,i/(len(segs)-1)),((j+1)/n,(i+1)/(len(segs)-1)),(j/n,(i+1)/(len(segs)-1))])
F0.extend([tuple(range(n))[::-1],tuple((len(segs)-1)*n+j for j in range(n))]);U0.extend([[(.5+.45*math.cos(j/n*math.tau),.5+.45*math.sin(j/n*math.tau)) for j in range(n)][::-1],[(.5+.45*math.cos(j/n*math.tau),.5+.45*math.sin(j/n*math.tau)) for j in range(n)]])
add(P,F0,U0,1)
me=bpy.data.meshes.new('GreyhavenSmithHammer');me.from_pydata(V,[],F);me.update();ob=bpy.data.objects.new('GreyhavenSmithHammer',me);S.collection.objects.link(ob);me.materials.append(wood);me.materials.append(iron)
for p,mi in zip(me.polygons,MAT):p.material_index=mi;p.use_smooth=mi==0
uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',[x for f in U for q in f for x in q]);bpy.context.view_layer.objects.active=ob;ob.select_set(True)
tri=ob.modifiers.new('Triangulated hard surface','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name);ob.data.calc_tangents(uvmap='UVMap')
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',use_selection=True,export_animations=False,export_tangents=True)
print('Smith tool vertices',len(V),'faces',len(F),'grip origin',ob.location[:])
if review:
 S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False;S.render.threads_mode='FIXED';S.render.threads=2;S.world=bpy.data.worlds.new('World');S.world.use_nodes=True;S.world.node_tree.nodes['Background'].inputs[0].default_value=(.10,.11,.13,1)
 for name,pos,en,color in [('key',(-1,-2,2),30,(1,.87,.71)),('fill',(2,1,1),18,(.8,.9,1))]:
  d=bpy.data.lights.new(name,'AREA');d.energy=en;d.color=color;d.size=.65;o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector((0,0,.1))-o.location).to_track_quat('-Z','Y').to_euler()
 cd=bpy.data.cameras.new('cam');cam=bpy.data.objects.new('cam',cd);S.collection.objects.link(cam);S.camera=cam;cam.location=(.3,-1,.45);cam.rotation_euler=(Vector((0,0,.09))-cam.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=.46;S.render.resolution_x=540;S.render.resolution_y=540;S.render.resolution_percentage=100;S.render.film_transparent=True;S.render.filepath=review[0];bpy.ops.render.render(write_still=True)
