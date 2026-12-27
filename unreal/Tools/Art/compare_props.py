"""ChatGPT's Refinement2 props beside our own, same materials, same light, the game's camera angle.  python3 compare_props.py OUT [samples]"""
import sys, os; ARG = sys.argv[1:]; sys.argv = ['lane_more.py', 'none']; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lane_more as M_, lane; from lane_more import *; from mathutils import Vector; import cv2, glob
M_.looks(); M_.g = lambda x, y: 0.; KIT = HERE+'/GreyhavenOpeningKit/Refinement2/Meshes/'; MAP = dict(Wood='Timber', WoodDark='Timber', Iron='Iron', Bark='Bark', EndGrain='Timber', Cloth='Canvas', Rope='Canvas', Wicker='Straw', Stone='Stone')
def theirs(name, x, y, yaw=.5):
    V, part, mat = [], {}, None
    for l in open(KIT+name+'.obj'):
        q = l.split()
        if not q: continue
        if q[0] == 'v': V.append([float(v) for v in q[1:4]])
        elif q[0] == 'usemtl': mat = q[1]
        elif q[0] == 'f': part.setdefault(mat, []).append(tuple(int(k.split('/')[0])-1 for k in q[1:]))
    V = np.array(V); R_ = rot(yaw)
    for m, F in part.items():
        U = []
        for f in F: n = np.abs(np.cross(V[f[1]]-V[f[0]], V[f[2]]-V[f[0]])); k = int(np.argmax(n)); a, b = [(1, 2), (0, 2), (0, 1)][k]; U += [(V[i, a], V[i, b]) for i in f]
        P.add(MAP[m], V@R_.T+np.array([x, y, 0]), F, U, 0., .35 if m != 'WoodDark' else .15, 1. if m != 'WoodDark' else .75)
import props3 as p3
def kitlook(): # ChatGPT's own R3 materials, made at 1024
    for k in ('Timber', 'EndGrain', 'Bark', 'Burlap', 'ForgedIron'):
        m = bpy.data.materials.new('R3_'+k); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; uv = N.new('ShaderNodeUVMap'); f = lambda n, d: (lambda t: (setattr(t, 'image', bpy.data.images.load(glob.glob('/tmp/kit/r3/**/T_AOE_R3_'+k+'_'+n+'.png', recursive=True)[0])), setattr(t.image.colorspace_settings, 'name', 'Non-Color' if d else 'sRGB'), K.new(uv.outputs[0], t.inputs[0])) and t)(N.new('ShaderNodeTexImage')); c, o, n = f('BaseColor', 0), f('ORM', 1), f('NormalGL', 1); K.new(c.outputs[0], b.inputs['Base Color']); q = N.new('ShaderNodeSeparateColor'); K.new(o.outputs[0], q.inputs[0]); K.new(q.outputs[1], b.inputs['Roughness']); K.new(q.outputs[2], b.inputs['Metallic']); nm = N.new('ShaderNodeNormalMap'); K.new(n.outputs[0], nm.inputs[1]); K.new(nm.outputs[0], b.inputs['Normal']); M_.MATS['R3_'+k] = m; lane.MATS['R3_'+k] = m
import glob; kitlook(); R3 = dict(Wood='R3_Timber', WoodDark='R3_Timber', Iron='R3_ForgedIron', Bark='R3_Bark', EndGrain='R3_EndGrain', Cloth='R3_Burlap', Rope='R3_Burlap', Wicker='R3_Burlap', Stone='Stone')
def kit(folder, name, x, y, yaw=.5):
    V, T, part, mat = [], [], {}, None
    for l in open(HERE+'/GreyhavenOpeningKit/'+folder+'/Meshes/'+name+'.obj'):
        q = l.split()
        if not q: continue
        if q[0] == 'v': V.append([float(v) for v in q[1:4]])
        elif q[0] == 'vt': T.append([float(v) for v in q[1:3]])
        elif q[0] == 'usemtl': mat = q[1]
        elif q[0] == 'f': part.setdefault(mat, []).append([[int(i)-1 for i in k.split('/')[:2]] for k in q[1:]])
    V = np.array(V)@rot(yaw).T+np.array([x, y, 0])
    for m, F in part.items(): P.add(R3[m], V, [tuple(i[0] for i in f) for f in F], [T[i[1]] for f in F for i in f], 0., .5, 1.)
P.b.clear(); HUNG.b.clear(); X = dict(StavedBarrel=0, SlattedCrate=1.12, GrainSacks=2.25, SplitFirewood=3.35, SmithWorkstation=4.75, SiegeBarricade=6.5)
for n, x in X.items(): kit('Refinement2', 'SM_AOE_'+n.replace('SplitFirewood', 'FirewoodStack')+'_R2', x, 0.); kit('Refinement3', 'SM_AOE_'+n+'_R3', x, 1.75)
y = 3.55; p3.barrel(P, (0, y, 0), 1.03, .4); p3.crate(P, (1.12, y, 0), .66, .5); p3.basket(P, (1.12-.02, y+.02, .605), .20, .19); p3.sack(P, (2.10, y+.05, 0), 1., .3, .05); p3.sack(P, (2.47, y-.10, 0), .92, 2., -.06); p3.woodpile(P, (3.35, y, 0), .95, .62, .5); p3.bench(P, (4.75, y, 0), .5)
r_ = p3.dice((6.5, y)); M__ = rot(.5)
for k in range(8): c = np.array([6.5, y, 0])+M__@np.array([(k-3.5)*.23, 0, 0]); p3.stake(P, c+M__@np.array([0, .34, -.05]), c+M__@np.array([r_.normal()*.05, -.34, 1.05+r_.normal()*.08]), .050, r_)
for z_, o in ((.36, .13), (.74, -.10)): a_, b_ = [np.array([6.5, y, 0])+M__@np.array([s*.98, o+.055, z_+s*.03]) for s in (-1, 1)]; p3.tube(P, 'Bark', [a_, (a_+b_)/2+[0, 0, .02], b_], [.058, .053, .049], 10, .4, r_); [p3.lashing(P, a_*(1-t)+b_*t, b_-a_, M__@np.array([0, -.68, 1.1]), .044, r_) for t in (.12, .5, .88)]
T_ = P.done()
b = bpy.data.meshes.new('g'); b.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('g', b); S.collection.objects.link(o); m = bpy.data.materials.new('g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.045, .036, .028, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .95; b.materials.append(m)
def lamp(kind, at, e, col, size): l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('l', l); o.location = (at[0], -at[1], at[2]); S.collection.objects.link(o); (setattr(l, 'angle', size) if kind == 'SUN' else setattr(l, 'shadow_soft_size', size)); return o
k = lamp('SUN', (0, 0, 9), 3.2, (.80, .86, 1.), .05); k.rotation_euler = Vector((-.62, .62, -.60)).to_track_quat('-Z', 'Y').to_euler(); [lamp('POINT', (x_, y_, 2.6), 170, (1, .55, .24), .1) for x_ in (1.2, 5.8) for y_ in (-1.5, .3, 2.1)]; S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.24, .30, .42, 1); S.world.node_tree.nodes['Background'].inputs[1].default_value = .9
cam = bpy.data.cameras.new('c'); cam.lens_unit = 'FOV'; cam.angle = math.radians(40); c = bpy.data.objects.new('c', cam); S.collection.objects.link(c); S.camera = c; ims = []; S.render.engine = 'CYCLES'; S.cycles.samples = int(ARG[1]) if len(ARG) > 1 else 32; S.cycles.use_denoising = True; S.cycles.denoising_prefilter = 'FAST'; S.cycles.denoising_input_passes = 'RGB'; S.cycles.use_auto_tile = True; S.cycles.tile_size = 512; S.cycles.max_bounces = 3; S.render.resolution_x, S.render.resolution_y = 1500, 1150; S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = 1.0
VIEWS = ARG[2] if len(ARG) > 2 else '01'
for i, at in enumerate(((1.65, 1.75, .3), (5.35, 1.75, .3))):
    if str(i) not in VIEWS: continue
    yaw, pitch = math.radians(90), math.radians(-42); f_ = np.array([math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)]); p = np.array(at)-f_*9.2; c.location = (p[0], -p[1], p[2]); c.rotation_euler = Vector((f_[0], -f_[1], f_[2])).to_track_quat('-Z', 'Y').to_euler(); S.render.filepath = f'{ARG[0]}_{i}.png'; bpy.ops.render.render(write_still=True); ims.append(cv2.imread(S.render.filepath))
cv2.imwrite(ARG[0]+f'_{VIEWS}.jpg', np.vstack(ims), [1, 92])
