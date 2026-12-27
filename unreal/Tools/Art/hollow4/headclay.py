# headclay.py OUT yaw,pitch,scale,height ... : the reduced mesh in grey, nothing painted
import bpy,sys,numpy as np,math,cv2; from mathutils import Matrix,Vector
A=sys.argv; D=np.load('low.npz'); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; K=2.265e-3
m=bpy.data.materials.new('m'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.75; b.inputs[0].default_value=(.42,.40,.38,1)
for nm in D['names']:
    V,T=D[nm+'_V'],D[nm+'_T']; me=bpy.data.meshes.new(nm); me.from_pydata(np.stack([(V[:,0]-505)*K,(V[:,1]-508)*K,(975-V[:,2])*K],1).tolist(),[],T.tolist()); me.materials.append(m); me.polygons.foreach_set('use_smooth',np.ones(len(T),bool)); S.collection.objects.link(bpy.data.objects.new(nm,me))
S.render.engine='CYCLES'; S.cycles.samples=24; S.cycles.use_denoising=False; S.cycles.max_bounces=2; w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(.32,.34,.38,1); bg.inputs[1].default_value=.55; S.view_settings.view_transform='Standard'
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co; cam.type='ORTHO'; q=bpy.data.objects.new('k',bpy.data.lights.new('k','SUN')); q.data.energy=3.2; q.data.angle=.15; S.collection.objects.link(q); S.render.resolution_x=S.render.resolution_y=620; F=[]
for i,a in enumerate(A[2:]):
    yaw,pit,sc,h=map(float,a.split(',')); cam.ortho_scale=sc; d=Vector((math.sin(math.radians(yaw))*math.cos(math.radians(pit)),-math.cos(math.radians(yaw))*math.cos(math.radians(pit)),math.sin(math.radians(pit)))); c=Vector((0,0,h)); co.location=c+d*6; co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); r=Matrix.Rotation(math.radians(-42),3,'Z')@d+Vector((0,0,.75)); q.rotation_euler=(-r).to_track_quat('-Z','Y').to_euler(); S.render.filepath='/tmp/dp/hc%d.png'%i; bpy.ops.render.render(write_still=True); F.append(cv2.imread(S.render.filepath))
n=3; F+=[F[-1]*0]*(-len(F)%n); cv2.imwrite(A[1],np.vstack([np.hstack(F[i:i+n]) for i in range(0,len(F),n)]))
