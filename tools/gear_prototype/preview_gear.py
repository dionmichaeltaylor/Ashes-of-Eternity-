"""Render actual equipped meshes from editable source, with neutral studio and game-spec camera."""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector,Matrix
import json
out,*rest=sys.argv[sys.argv.index('--')+1:];out=Path(out);out.mkdir(parents=True,exist_ok=True)
S=bpy.context.scene
# Preview exact shared mobile atlas, not the larger source material.
root=Path(__file__).resolve().parent
names={'albedo':'Gear_Albedo.jpg','normal':'Gear_Normal.png','orm':'Gear_ORM.png'}
m=bpy.data.materials.get('Greyhaven wearable loot PBR atlas')
for n in m.node_tree.nodes:
 if n.bl_idname=='ShaderNodeTexImage' and n.label in names:
  im=bpy.data.images.load(str(root/'output/runtime/gear_textures'/names[n.label]),check_existing=True)
  im.colorspace_settings.name='sRGB' if n.label=='albedo' else 'Non-Color';n.image=im

S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=9;S.cycles.use_denoising=True;S.render.threads_mode='FIXED';S.render.threads=2
S.world=bpy.data.worlds.new('Neutral gear review');S.world.use_nodes=True;S.world.node_tree.nodes['Background'].inputs[0].default_value=(.14,.16,.18,1);S.world.node_tree.nodes['Background'].inputs[1].default_value=.45
def light(name,loc,energy,color,size):
 d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.color=color;d.size=size;o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
light('Warm directional key',(-3,-4,6),770,(1,.90,.79),3.0);light('Cool rim',(2,4,5),470,(.71,.83,1),2.5);light('Soft bounce',(3,-2,2.5),90,(.79,.87,1),3)
bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,.0001));f=bpy.context.object;mat=bpy.data.materials.new('Neutral pavement');mat.diffuse_color=(.09,.095,.094,1);f.data.materials.append(mat)
cd=bpy.data.cameras.new('Gear review');co=bpy.data.objects.new('Gear review',cd);S.collection.objects.link(co);S.camera=co
S.view_settings.view_transform='AgX';S.render.image_settings.file_format='PNG';S.render.resolution_percentage=100
for name,pos,target,scale,w,h in [('front',(-.12,-5,1.10),(0,0,.93),2.16,620,820),('threequarter',(3.4,-5,2.7),(0,0,.94),2.15,620,820),('rear',(.02,5,1.6),(0,0,.94),2.15,620,820),('torso_detail',(1.8,-4,2.1),(0,0,1.46),.78,620,620),('boots_detail',(1.5,-4,1.2),(0,0,.20),.72,620,620)]:
 co.location=pos;co.rotation_euler=(Vector(target)-co.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=scale;S.render.resolution_x=w;S.render.resolution_y=h;S.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
 if '--front-only' in rest:break

# Actual unequipped skin parts, source face partition restores rags.
all_obj=list(S.objects)
wear=[o for o in all_obj if o.type=='MESH' and any(x in o.name for x in ('Leather_Arming_Cap','Ironbound_Travel_Cuirass','Ironbound_Leather_Boots'))]
parts=[o for o in all_obj if o.type=='MESH' and any(x in o.name for x in ('WardrobeHair','WardrobeBareFeet'))]
tucked=[o for o in all_obj if o.type=='MESH' and 'WardrobeBootTuck' in o.name]
for o in wear+tucked:o.hide_render=True
for o in parts:o.hide_render=False;o.hide_set(False)
co.location=(-.12,-5,1.10);co.rotation_euler=(Vector((0,0,.93))-co.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=2.16
S.render.resolution_x=620;S.render.resolution_y=820;S.render.filepath=str(out/'gear_off.png')
bpy.ops.render.render(write_still=True)
for o in wear+tucked:o.hide_render=False
for o in parts:o.hide_render=True;o.hide_set(True)
# Item artwork: actual authored gear meshes, transparent square item renders.
if '--icons' in rest:
 S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA';S.render.resolution_x=512;S.render.resolution_y=512
 for o in all_obj:
  if o.type=='MESH':o.hide_render=True
 for ob in wear:
  ob.hide_render=False
  bounds=[ob.matrix_world@Vector(v) for v in ob.bound_box];mn=Vector((min(v.x for v in bounds),min(v.y for v in bounds),min(v.z for v in bounds)));mx=Vector((max(v.x for v in bounds),max(v.y for v in bounds),max(v.z for v in bounds)));c=(mn+mx)*.5
  size=(mx-mn).length;cd.ortho_scale=max(.27,size*1.18);co.location=c+Vector((1.2,-2.7,1.45));co.rotation_euler=(c-co.location).to_track_quat('-Z','Y').to_euler()
  S.render.filepath=str(out/(ob.name+'_icon.png'));bpy.ops.render.render(write_still=True);ob.hide_render=True
