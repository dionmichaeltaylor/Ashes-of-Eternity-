"""Resident actual Godot pose skin-matrix review. Source blend already has real mesh and packed atlas.
blender -b resident.blend -t 2 --python tools/residents/review_pose.py -- POSES.json MODEL ROLE_POSE_INDEX OUT_DIR
"""
import bpy,sys,json,math
from mathutils import Matrix,Vector
from pathlib import Path
inp,model,spec,out=sys.argv[sys.argv.index('--')+1:];clip,k=spec.split(':');k=int(k);o=Path(out);o.mkdir(parents=True,exist_ok=True);j=json.load(open(inp))['models'][model];q=j['shots'][clip][k]['bones'];r=j['rest'];S=bpy.context.scene;ro=next(a for a in S.objects if a.type=='ARMATURE');C=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)));Ci=C.inverted()
for b in ro.pose.bones:
 if b.name in q:
  b.matrix=Ci@Matrix(q[b.name])@Matrix(r[b.name]).inverted()@C@b.bone.matrix_local;bpy.context.view_layer.update()
S.render.engine='CYCLES';S.cycles.samples=18;S.cycles.use_denoising=False;S.render.threads_mode='FIXED';S.render.threads=2;S.world=bpy.data.worlds.new('Overcast neutral sky');S.world.use_nodes=True;S.world.node_tree.nodes['Background'].inputs[0].default_value=(.11,.12,.14,1);S.world.node_tree.nodes['Background'].inputs[1].default_value=.55;S.render.image_settings.file_format='PNG';S.render.resolution_percentage=100;S.view_settings.view_transform='AgX'
for name,loc,en,color,size in [('key',(-3,-4,6),710,(1,.88,.74),3),('rim',(3,3,4),350,(.63,.76,1),2)]:
 d=bpy.data.lights.new(name,'AREA');d.energy=en;d.color=color;d.size=size;a=bpy.data.objects.new(name,d);S.collection.objects.link(a);a.location=loc;a.rotation_euler=(Vector((0,0,1.1))-a.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=1000,location=(0,0,-.006));plane=bpy.context.object;mat=bpy.data.materials.new('Neutral Ground');mat.diffuse_color=(.10,.095,.080,1);plane.data.materials.append(mat)
cd=bpy.data.cameras.new('cam');cam=bpy.data.objects.new('cam',cd);S.collection.objects.link(cam);S.camera=cam
for name,pos,tgt,typ,scale,w,h in [('pose_detail',(1.3,-4.6,2.85),(0,0,.92),'ORTHO',2.25,540,720),('exact_camera',(0,-math.cos(.96)*17,.9+math.sin(.96)*17),(0,0,.9),'PERSP',math.radians(36),960,540)]:
 cd.type=typ
 if typ=='ORTHO':cd.ortho_scale=scale
 else:cd.sensor_fit='VERTICAL';cd.angle=scale
 cam.location=pos;cam.rotation_euler=(Vector(tgt)-cam.location).to_track_quat('-Z','Y').to_euler();S.render.resolution_x=w;S.render.resolution_y=h;S.render.filepath=str(o/(name+'.png'));bpy.ops.render.render(write_still=True)
