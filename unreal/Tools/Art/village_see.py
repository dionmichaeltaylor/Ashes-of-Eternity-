"""The whole lane as laid out for the game, with its people at work, through the game's camera. A check of the plan made outside Unreal: never show it as the game.
   python3 village_see.py OUT samples "x,y,z" [distance] [frame]"""
import sys, os; ARG = sys.argv[1:]; sys.argv = ['lane_more.py', 'none']; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lane_more as M_; from lane_more import *; import re, cv2; from mathutils import Vector, Matrix
R_ = lane.R; lane.R = np.random.default_rng(7); LK = [(n, o) for n, o in (lane.build())[0].items()]; one = [o for o in S.collection.objects if o.name in ('SM_L_Cottage', 'SM_L_Props', 'SM_L_Ground')]; kit = dict(LK); lane.R = R_; looks(); more = lane.join(P.done(), 'SM_L_More'); hung = lane.join(HUNG.done(), 'SM_L_Bucket'); hung.location = (SPOTS['rope'][0], -SPOTS['rope'][1], SPOTS['rope'][2]-.30)
L = json.load(open(OUT+'layout.json')); X = json.load(open(OUT+'more.json')); src = open(HERE+'/../setup_project.py').read(); ns = {'math': __import__('math')}; exec(src[src.index('def add_more'):src.index('\ndef lane():')], ns); ns['add_more'](L, X)
ats = [np.array(eval(a)) for a in ARG[2].split(';')]; at = ats[0]; dist = float(ARG[3]) if len(ARG) > 3 else 18.5; fr = int(ARG[4]) if len(ARG) > 4 else 20
for n, Q in L['scatter'].items():
    for x, y, z, a, s in Q:
        if all(abs(x/100-a_[0]) > 17 or abs(y/100-a_[1]) > 15 for a_ in ats): continue
        o = bpy.data.objects.new(n, kit[n].data); o.location = (x/100, -y/100, z/100); o.rotation_euler = (0, 0, -math.radians(a)); o.scale = (s, s, s); S.collection.objects.link(o)
for o in kit.values(): o.hide_render = True
CH = HERE+'/../../SourceArt/Characters/'
def person(home, who, own, parts, clip, frame, place, turn):
    with bpy.data.libraries.load(clip) as (a, b): b.objects = [n for n in a.objects]; b.actions = list(a.actions)
    src_ = next(o for o in b.objects if o.type == 'ARMATURE'); S.collection.objects.link(src_); S.frame_set(frame); bpy.context.view_layer.update(); pose = {q.name: (tuple(q.rotation_quaternion), tuple(q.location)) for q in src_.pose.bones}; bpy.data.objects.remove(src_); arm = None
    for h_, w_, p_ in parts:
        with bpy.data.libraries.load(f'/home/claude/{h_}/SK_{w_}_{p_}.blend') as (a, b): b.objects = list(a.objects)
        for o in b.objects:
            if o.type == 'ARMATURE' and arm: continue
            S.collection.objects.link(o)
            if o.type == 'ARMATURE': arm = o
        for o in b.objects:
            if o.type != 'MESH': continue
            o.parent = arm; [setattr(m, 'object', arm) for m in o.modifiers if m.type == 'ARMATURE']
            for m in o.data.materials:
                k = m.name.split('.')[0].split('_')[-1]; m.use_nodes = True
                if k in ('Wood', 'Steel', 'Hot'): b_ = m.node_tree.nodes['Principled BSDF']; b_.inputs['Base Color'].default_value = dict(Wood=(.10, .06, .035, 1), Steel=(.10, .10, .105, 1), Hot=(.05, .02, .01, 1))[k]; b_.inputs['Roughness'].default_value = .45; b_.inputs['Metallic'].default_value = float(k == 'Steel'); b_.inputs['Emission Color'].default_value = (1, .2, .03, 1); b_.inputs['Emission Strength'].default_value = 8 if k == 'Hot' else 0; continue
                nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new; u = N('ShaderNodeOutputMaterial'); b_ = N('ShaderNodeBsdfPrincipled')
                def tx(q, cs): t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(CH+f'{w_}/T_{w_}_{k}_{q}.png', check_existing=True); t.image.colorspace_settings.name = cs; return t
                c, r = tx('BaseColor', 'sRGB'), tx('ORM', 'Non-Color'); sp = N('ShaderNodeSeparateColor'); K(r.outputs[0], sp.inputs[0]); K(c.outputs[0], b_.inputs['Base Color']); K(sp.outputs[1], b_.inputs['Roughness']); K(b_.outputs[0], u.inputs[0])
                if k in ('Tunic', 'Trousers', 'Hood', 'Rope'): g_ = N('ShaderNodeMath'); g_.operation = 'GREATER_THAN'; g_.inputs[1].default_value = .4; K(sp.outputs[2], g_.inputs[0]); K(g_.outputs[0], b_.inputs['Alpha'])
    arm.animation_data_clear(); arm.data.pose_position = 'POSE'; k = .01 if max(np.array(b_.head_local)@np.array(b_.head_local) for b_ in arm.data.bones) < 9 else 1.
    for n, (q, l) in pose.items():
        if n in arm.pose.bones: b_ = arm.pose.bones[n]; b_.rotation_mode = 'QUATERNION'; b_.rotation_quaternion = q; b_.location = Vector(l)*k
    bpy.context.view_layer.update(); arm.matrix_world = Matrix.Translation((place[0]/100, -place[1]/100, place[2]/100))@Matrix.Rotation(math.radians(turn), 4, 'Z')@arm.matrix_world
E_ = lambda n: f'/tmp/en/A_Res_{n}.blend'; sp_ = X['spots']; sm, me, ve = ('smith', 'Smith'), ('merchant', 'Merchant'), ('vessel', 'Vessel')
person(0, 0, 0, [(*sm, p) for p in ('Body', 'Hair', 'Tunic', 'Trousers', 'Boots', 'Apron', 'Tools')], E_('Hammer'), fr, sp_['work'], 180); person(0, 0, 0, [(*me, p) for p in ('Body', 'Hair', 'Tunic', 'Trousers', 'Boots', 'Hood')], E_('Tend'), 95, sp_['merchant'], 180); person(0, 0, 0, [('villager', 'Villager', p) for p in ('Body', 'Tunic', 'Boots', 'Hood', 'Apron')], E_('Warm'), 30, (sp_['well'][0]+10, sp_['well'][1]-20, sp_['well'][2]), 190)
def lamp(kind, p, e, col, size): l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('l', l); o.location = (p[0], -p[1], p[2]); S.collection.objects.link(o); (setattr(l, 'angle', size) if kind == 'SUN' else setattr(l, 'shadow_soft_size', size)); return o
k = lamp('SUN', (0, 0, 9), 1.5, (.62, .74, 1.), .05); k.rotation_euler = Vector((-.62, .62, -.60)).to_track_quat('-Z', 'Y').to_euler(); [lamp('POINT', (l[0]/100, l[1]/100, l[2]/100), dict(window=230, lantern=130, candle=45, stall=80, forge=300, iron=35, hearth=0)[l[3]], (1, .40, .12) if l[3] in ('forge', 'iron') else (1, .47, .16), .06) for l in L['lights']]
S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.20, .27, .40, 1); S.world.node_tree.nodes['Background'].inputs[1].default_value = .42; cam = bpy.data.cameras.new('c'); cam.lens_unit = 'FOV'; cam.angle = math.radians(40); c = bpy.data.objects.new('c', cam); S.collection.objects.link(c); S.camera = c
bpy.context.view_layer.update(); print([(o.name, [round(v, 2) for v in o.matrix_world.translation], round(o.matrix_world.to_scale()[0], 3), [round(d, 2) for d in o.dimensions]) for o in S.collection.objects if o.type in ('ARMATURE',) or 'Body' in o.name], (c.name,)); yaw, pitch = math.radians(42), math.radians(-50); f = np.array([math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)]); c.rotation_euler = Vector((f[0], -f[1], f[2])).to_track_quat('-Z', 'Y').to_euler(); S.render.engine = 'CYCLES'; S.cycles.samples = int(ARG[1]); S.cycles.use_denoising = True; S.cycles.max_bounces = 4; S.render.resolution_x, S.render.resolution_y = 1600, 900; S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = 1.0; S.render.image_settings.file_format = 'PNG'; S.render.filepath = ARG[0]+'.png'
for k_, a_ in enumerate(ats): p = a_-f*dist; c.location = (p[0], -p[1], p[2]); bpy.ops.render.render(write_still=True); cv2.imwrite(ARG[0]+('_%d' % k_ if len(ats) > 1 else '')+'.jpg', cv2.imread(ARG[0]+'.png'), [1, 92]); print('seen', k_)
