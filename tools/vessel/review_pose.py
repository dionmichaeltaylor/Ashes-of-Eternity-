"""Render exact Godot retargeter pose matrices on the authored Blender rig; no fake image animation.
blender -b source.blend -t 2 --python review_pose.py -- godot_pose.json OUT_DIR
"""
import bpy,sys,json,math,os
from mathutils import Matrix,Vector
from pathlib import Path
poses,out,*args=sys.argv[sys.argv.index('--')+1:]; j=json.load(open(poses)); out=Path(out);out.mkdir(parents=True,exist_ok=True);S=bpy.context.scene
ro=next(o for o in S.objects if o.type=='ARMATURE')
# glTF y-up conversion: Blender (x,y,z) -> Godot (x,z,-y). Apply skin transforms, not local bone-axis assumptions.
C=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
Ci=C.inverted()
def set_pose(clip,k):
    s=j['shots'][clip][k]; q=s['bones']; rest=j['rest']
    for b in ro.pose.bones:
        if b.name not in q:continue
        delta=Ci@Matrix(q[b.name])@Matrix(rest[b.name]).inverted()@C
        b.matrix=delta@b.bone.matrix_local
        bpy.context.view_layer.update()
    return s
S.render.engine='CYCLES';S.cycles.samples=20;S.cycles.use_denoising=False;S.render.threads_mode='FIXED';S.render.threads=2; S.world=bpy.data.worlds.new('Greyhaven soft sky');S.world.use_nodes=True;bg=S.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.13,.15,.17,1);bg.inputs[1].default_value=.45
S.view_settings.view_transform='AgX';S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA';S.render.resolution_percentage=100
# directional moonless dusk day scene, grounded character contrast at project pitch.
def light(name,loc,energy,color,size,target=(0,0,1.1)):
 d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.color=color;d.size=size;o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
light('Overhead key',(-3,-4,6),780,(1,.86,.65),3.5);light('Sky fill',(1,4,5),410,(.59,.72,1),3);light('Front ambient',(4,-4,3),85,(.8,.86,1),3)
bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.006));floor=bpy.context.object;fm=bpy.data.materials.new('Greyhaven neutral ground');fm.diffuse_color=(.10,.09,.075,1);floor.data.materials.append(fm)
cd=bpy.data.cameras.new('ReviewCamera');co=bpy.data.objects.new('ReviewCamera',cd);S.collection.objects.link(co);S.camera=co
# Portrait: real rigged character with the idle capture, transparent, no unrelated illustration.
set_pose('walk',2);floor.hide_render=True;S.render.film_transparent=True;cd.type='ORTHO';cd.ortho_scale=.52
head=ro.pose.bones['head'].head;target=Vector((head.x,head.y-.015,head.z-.045));co.location=target+Vector((.34,-2.0,.14));co.rotation_euler=(target-co.location).to_track_quat('-Z','Y').to_euler();S.render.resolution_x=256;S.render.resolution_y=256;S.render.filepath=str(out/'ui_i_vessel.png');bpy.ops.render.render(write_still=True)
if '--portrait-only' in args:sys.exit(0)

floor.hide_render=False;S.render.film_transparent=False
for clip,k in [('idleA',3),('walk',2),('slash',4),('run',4)]:
 s=set_pose(clip,k)
 # Project's permanent 36deg vertical FOV and 0.96 rad pitch, 17m distance; exact scale.
 cd.type='PERSP';cd.sensor_fit='VERTICAL';cd.angle=math.radians(36.0);pitch=.96;dist=17.0;co.location=(0,-math.cos(pitch)*dist,.90+math.sin(pitch)*dist);co.rotation_euler=(Vector((0,0,.90))-co.location).to_track_quat('-Z','Y').to_euler();S.render.resolution_x=1280;S.render.resolution_y=720;S.render.film_transparent=False;S.render.filepath=str(out/(clip+'_exact_camera.png'));bpy.ops.render.render(write_still=True)
 # Enlarged inspection from the same direction with actual retargeted deformation.
 cd.type='ORTHO';cd.ortho_scale=2.35;co.location=(1.2,-4.7,3.5);co.rotation_euler=(Vector((0,0,.93))-co.location).to_track_quat('-Z','Y').to_euler();S.render.resolution_x=640;S.render.resolution_y=800;S.render.filepath=str(out/(clip+'_pose_detail.png'));bpy.ops.render.render(write_still=True)
