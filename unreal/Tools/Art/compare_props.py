"""ChatGPT's Refinement2 props beside our own, same materials, same light, the game's camera angle.  python3 compare_props.py OUT [samples]"""
import sys, os; ARG = sys.argv[1:]; sys.argv = ['lane_more.py', 'none']; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lane_more as M_, lane; from lane_more import *; from mathutils import Vector; import cv2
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
P.b.clear(); HUNG.b.clear()
for i, n in enumerate(('StavedBarrel', 'SlattedCrate', 'WovenBasket', 'GrainSacks')): theirs('SM_AOE_'+n+'_R2', 1.15*i, 0.)
for i, n in enumerate(('FirewoodStack', 'SmithWorkstation', 'SiegeBarricade', 'FlatPaverSet')): theirs('SM_AOE_'+n+'_R2', 1.75*i+5.2, 0.)
barrel_(0, 1.3); crate_(1.15, 1.3, .62, .5); basket((2.3, 1.3, 0), .26, .26); [rock(P, (3.45+dx, 1.3+dy, .24), (.50, .40, .56), .30, rot(dy), 3, mat='Canvas', rough=.7) for dx, dy in ((-.24, 0), (.24, .1))]
for r_ in range(4):
    for k in range(7-r_): p = np.array([4.85+.13*k+.065*r_, 1.3, .08+.115*r_]); tube(P, 'Bark', [p+[0, -.24, 0], p, p+[0, .24, 0]], [.062, .066, .060], 9)
T_ = P.done()
b = bpy.data.meshes.new('g'); b.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('g', b); S.collection.objects.link(o); m = bpy.data.materials.new('g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.045, .036, .028, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .95; b.materials.append(m)
def lamp(kind, at, e, col, size): l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('l', l); o.location = (at[0], -at[1], at[2]); S.collection.objects.link(o); (setattr(l, 'angle', size) if kind == 'SUN' else setattr(l, 'shadow_soft_size', size)); return o
k = lamp('SUN', (0, 0, 9), 3.2, (.80, .86, 1.), .05); k.rotation_euler = Vector((-.62, .62, -.60)).to_track_quat('-Z', 'Y').to_euler(); lamp('POINT', (3.5, -2.4, 2.6), 420, (1, .55, .24), .1); lamp('POINT', (9, -2.4, 2.6), 420, (1, .55, .24), .1); S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.24, .30, .42, 1); S.world.node_tree.nodes['Background'].inputs[1].default_value = .9
cam = bpy.data.cameras.new('c'); cam.lens_unit = 'FOV'; cam.angle = math.radians(40); c = bpy.data.objects.new('c', cam); S.collection.objects.link(c); S.camera = c; ims = []; S.render.engine = 'CYCLES'; S.cycles.samples = int(ARG[1]) if len(ARG) > 1 else 32; S.cycles.use_denoising = True; S.cycles.max_bounces = 3; S.render.resolution_x, S.render.resolution_y = 1500, 700; S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = 1.0
for i, at in enumerate(((1.75, .55, .3), (7.6, .4, .4))):
    yaw, pitch = math.radians(90), math.radians(-42); f_ = np.array([math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)]); p = np.array(at)-f_*7.4; c.location = (p[0], -p[1], p[2]); c.rotation_euler = Vector((f_[0], -f_[1], f_[2])).to_track_quat('-Z', 'Y').to_euler(); S.render.filepath = f'{ARG[0]}_{i}.png'; bpy.ops.render.render(write_still=True); ims.append(cv2.imread(S.render.filepath))
cv2.imwrite(ARG[0]+'.jpg', np.vstack(ims), [1, 92])
