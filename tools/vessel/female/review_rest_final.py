import bpy,math,sys
from pathlib import Path
from mathutils import Vector
S=bpy.context.scene
p=Path(sys.argv[sys.argv.index("--")+1])
S.render.engine='CYCLES';S.cycles.samples=8;S.cycles.use_denoising=True;S.render.threads_mode='FIXED';S.render.threads=2
S.world=bpy.data.worlds.new('world');S.world.use_nodes=True;S.world.node_tree.nodes['Background'].inputs[0].default_value=(.10,.115,.13,1);S.world.node_tree.nodes['Background'].inputs[1].default_value=.6
def light(name,loc,energy,color,size,target=(0,0,1.2)):
    d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.color=color;d.size=size;o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
light('Key above',(-3,-4,6),650,(1,.9,.78),3);light('Neutral rim',(2,3,4.5),330,(.70,.81,1),2);light('Soft bounce',(3,-2,2.0),85,(.88,.91,1),3)
# neutral studio floor, only in reviews
bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.006)); floor=bpy.context.object;fm=bpy.data.materials.new('neutral floor');fm.diffuse_color=(.10,.105,.11,1);floor.data.materials.append(fm)
cd=bpy.data.cameras.new('ReviewCamera');co=bpy.data.objects.new('ReviewCamera',cd);S.collection.objects.link(co);S.camera=co;cd.type='ORTHO';S.view_settings.view_transform='AgX';S.render.image_settings.file_format='PNG'
for name,pos,target,scale,w,h in [('front',(-.10,-5,1.04),(0,0,.95),2.2,620,880),('threequarter',(3,-5,2.10),(0,0,.97),2.2,620,880),('rear',(0,5,1.60),(0,0,.95),2.2,620,880),('head',(-.25,-3,2.0),(0,0,1.65),.54,440,440)]:
    co.location=pos;co.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler();cd.ortho_scale=scale;S.render.resolution_x=w;S.render.resolution_y=h;S.render.resolution_percentage=100;S.render.filepath=str(p/(name+'.png'));bpy.ops.render.render(write_still=True)