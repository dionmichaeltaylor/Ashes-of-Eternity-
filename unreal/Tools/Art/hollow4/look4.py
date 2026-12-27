# look4.py OUT mode(tex|clay|night|flat) yaw,pitch[,scale,height] ...
import bpy,sys,math; from mathutils import Matrix,Vector; sys.path.insert(0,'.'); from mesh4 import *; import cv2
A=sys.argv; out,mode,angs=A[1],A[2],[tuple(map(float,a.split(','))) for a in A[3:]]; bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; me,T=make(np.load('skin_mesh.npz')); o=bpy.data.objects.new('h',me); S.collection.objects.link(o); m=bpy.data.materials.new('m'); m.use_nodes=True; n=m.node_tree; b=n.nodes['Principled BSDF']; me.materials.append(m)
def tx(p,data): t=n.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(p); t.image.colorspace_settings.name='Non-Color' if data else 'sRGB'; return t.outputs[0]
if mode!='clay': n.links.new(tx('/tmp/dp/col.png',0),b.inputs['Base Color']); n.links.new(tx('/tmp/dp/rough.png',1),b.inputs['Roughness'])
else: b.inputs[0].default_value=(.42,.40,.38,1); b.inputs['Roughness'].default_value=.7
if mode!='flat': nm=n.nodes.new('ShaderNodeNormalMap'); n.links.new(tx('/tmp/dp/nor_gl.png',1),nm.inputs['Color']); n.links.new(nm.outputs[0],b.inputs['Normal'])
if mode in('tex','night','sheet'): e=n.nodes.new('ShaderNodeEmission'); 
if mode in('tex','night','sheet'):
    mx=n.nodes.new('ShaderNodeMixRGB'); mx.inputs[1].default_value=(0,0,0,1); mx.inputs[2].default_value=(.30,.10,1,1); n.links.new(tx('/tmp/dp/eyes.png',1),mx.inputs[0]); n.links.new(mx.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=9
S.render.engine='CYCLES'; S.cycles.samples=48; S.cycles.use_denoising=False; S.cycles.max_bounces=3; w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; S.view_settings.view_transform='Standard'
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co; cam.type='ORTHO'
def sun(c,e,ang): q=bpy.data.objects.new('k',bpy.data.lights.new('k','SUN')); q.data.energy=e; q.data.color=c; q.data.angle=ang; S.collection.objects.link(q); return q
if mode=='night': bg.inputs[0].default_value=(.05,.07,.11,1); bg.inputs[1].default_value=.7; key=sun((1,.62,.32),5.5,.1); rim=sun((.55,.72,1),3.,.1)
elif mode=='sheet': bg.inputs[0].default_value=(.32,.33,.36,1); bg.inputs[1].default_value=.42; key=sun((1,.95,.88),5.2,.12); rim=sun((1,.94,.86),5.5,.12)
else: bg.inputs[0].default_value=(.32,.34,.38,1); bg.inputs[1].default_value=.55 if mode=='clay' else 1.1; key=sun((1,1,1),3.2 if mode=='clay' else 4.5,.15); rim=None
import os; S.render.resolution_x,S.render.resolution_y=map(int,os.environ.get('SIZE','520,760').split(',')); F=[]
for i,a in enumerate(angs):
    yaw,pit=a[0],a[1]; cam.ortho_scale=a[2] if len(a)>2 else 2.3; d=Vector((math.sin(math.radians(yaw))*math.cos(math.radians(pit)),-math.cos(math.radians(yaw))*math.cos(math.radians(pit)),math.sin(math.radians(pit)))); c=Vector((0,0,a[3] if len(a)>3 else 1.05)); co.location=c+d*6; co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); q=Matrix.Rotation(math.radians(-42),3,'Z')@d+Vector((0,0,.75)); key.rotation_euler=(-q).to_track_quat('-Z','Y').to_euler()
    if rim: q=Matrix.Rotation(math.radians(140),3,'Z')@d+Vector((0,0,.6)); rim.rotation_euler=(-q).to_track_quat('-Z','Y').to_euler()
    S.render.filepath=out+f'_{i}.png'; bpy.ops.render.render(write_still=True); F.append(S.render.filepath)
im=[cv2.imread(f) for f in F]; c=int(os.environ.get('COLS',len(im))); im+=[im[-1]*0]*(-len(im)%c); cv2.imwrite(out,np.vstack([np.hstack(im[i:i+c]) for i in range(0,len(im),c)]))
