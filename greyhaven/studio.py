import os
from lib import *
HERE=os.path.dirname(os.path.abspath(__file__))
def obj(name,v,f,m,sub=1,solid=0,rndv=.5,sway=None,off=0):
    me=bpy.data.meshes.new(name);fl=[list(map(int,q)) if q[2]!=q[3] else list(map(int,q[:3])) for q in f];me.from_pydata([tuple(p) for p in v],[],fl);me.polygons.foreach_set('use_smooth',[True]*len(fl));me.materials.append(m)
    a=me.attributes.new('rnd','FLOAT','POINT');a.data.foreach_set('value',np.broadcast_to(np.asarray(rndv,np.float32),(len(v),)).copy());o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    if solid:q=o.modifiers.new('s','SOLIDIFY');q.thickness=solid;q.offset=off;q.use_even_offset=False
    if sub:q=o.modifiers.new('u','SUBSURF');q.levels=q.render_levels=sub
    return o
def studio(w=1500,h=1000,scale=2.1,center=(0,0,.95),spp=24,elev=8,out='h.png',dusk=False):
    S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.max_bounces=4
    W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(.10,.13,.17,1)
    def ar(loc,e,c,s):
        l=bpy.data.lights.new('a','AREA');l.energy=e;l.color=c;l.size=s;o=bpy.data.objects.new('a',l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(center)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    ar((-4,-5,4),420,(1,.86,.72),1.6);ar((4,4,5),520,(.6,.75,1),2.);ar((5,-4,2),90,(.7,.8,1),3)
    c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=scale;o=bpy.data.objects.new('c',c);S.collection.objects.link(o);S.camera=o;e=math.radians(elev);o.location=Vector(center)+Vector((0,-12*math.cos(e),12*math.sin(e)));o.rotation_euler=(math.pi/2-e,0,0)
    S.render.resolution_x=w;S.render.resolution_y=h;S.view_settings.view_transform='AgX';S.view_settings.exposure=.6;S.render.filepath=os.path.join(HERE,out);bpy.ops.render.render(write_still=True)
