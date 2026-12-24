"""Torn flesh and broken bone, true to size. Vertex colour: red shade, green bone, blue fat or skin.
   python3 remains.py out_folder"""
import bpy, bmesh, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.abspath(sys.argv[1])+'/'
from convert import fbx, centimetres
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
def ico(k): b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=k, radius=1); V = np.array([v.co[:] for v in b.verts]); F = [tuple(v.index for v in f.verts) for f in b.faces]; b.free(); return V, F
class Waves:  # smooth noise in space
    def __init__(s, r, f, n=14): s.k, s.p = r.normal(size=(n, 3))*f, r.uniform(0, 6.28, n)
    def __call__(s, V): return np.sin(V@s.k.T+s.p).mean(1)*2.2
def lump(r, size, sub=3, strands=.35):
    V, F = ico(sub); n = V.copy(); a, b, c = Waves(r, 1.6), Waves(r, 4.2), Waves(r, 11); ax = r.normal(size=3); ax /= np.linalg.norm(ax); q = V-np.outer(V@ax, ax)*.92; fibre = Waves(r, 13)(q); V = V*(1+.38*a(V)+.20*b(V)+strands*.22*fibre+.05*c(V))[:, None]; flat = np.clip((V@ax)-.42, 0, None); V = V-np.outer(flat*.85, ax); hollow = np.clip(.62+.5*b(n)+.4*fibre*strands+.35*a(n), .22, 1); fat = np.clip((a(n[:, ::-1])-.45)*3, 0, 1); return V*np.asarray(size), F, np.c_[hollow, fibre*0, fat, np.ones(len(V))]
def shaft(r, L, rad, jag=.35, n=12, rings=13):
    V, C = [], []; t = np.linspace(-1, 1, rings)
    for i, q in enumerate(t):
        a = np.arange(n)*2*math.pi/n; w = rad*(1+.30*q*q+.10*np.sin(a*2+q*2)); z = q*L/2+(jag*L*.35*(np.sin(a*2+1)+.7*r.normal(size=n))*(1 if i in (0, rings-1) else 0)); V.append(np.c_[np.cos(a)*w+.10*L*q*q, np.sin(a)*w, z]); C.append(np.c_[np.full(n, .95 if 0 < i < rings-1 else .5), np.ones(n), np.zeros(n), np.ones(n)])
    V, C = np.concatenate(V), np.concatenate(C); F = [(i*n+j, i*n+(j+1) % n, i*n+n+(j+1) % n, i*n+n+j) for i in range(rings-1) for j in range(n)]
    for e, s in ((0, 1), (rings-1, -1)): V = np.r_[V, [[V[e*n:e*n+n, 0].mean(), 0, V[e*n:e*n+n, 2].mean()+s*rad*1.6]]]; C = np.r_[C, [[.12, .6, 0, 1]]]; k = len(V)-1; F += [((e*n+(j+1) % n, e*n+j, k) if s > 0 else (e*n+j, e*n+(j+1) % n, k)) for j in range(n)]
    return V, F, C
def make(name, parts):
    V, F, C, k = [], [], [], 0
    for v, f, c, *place in parts: v = v@np.asarray(place[1]).T+place[0] if place else v; V.append(v); C.append(c); F += [tuple(i+k for i in q) for q in f]; k += len(v)
    V, C = np.concatenate(V), np.concatenate(C); me = bpy.data.meshes.new(name); me.from_pydata(V/100, [], F); uv = me.uv_layers.new(name='UVMap'); ix = np.array([i for f in F for i in f]); uv.data.foreach_set('uv', np.c_[V[ix, 0]+V[ix, 2]*.5, V[ix, 1]+V[ix, 2]*.5].astype(np.float32).ravel()/12); me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', C.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); m = bpy.data.materials.get('M_Flesh') or bpy.data.materials.new('M_Flesh'); me.materials.append(m); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); centimetres(None, o); fbx([o], OUT+name+'.fbx'); print(name, len(me.polygons))
def turn(a, b): ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b); return np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])@np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]])
g = lambda s: np.random.default_rng(s)
make('SM_Remains0', [lump(g(1), (4.2, 2.8, 2.0))]); make('SM_Remains1', [lump(g(2), (3.1, 2.3, 1.8))]); make('SM_Remains2', [lump(g(3), (5.4, 1.9, 1.3), strands=.8)])
make('SM_Remains3', [(*shaft(g(4), 13, 1.15), [0, 0, 0], turn(.4, 1.45)), (*lump(g(5), (3.6, 2.6, 2.1)), [.8, -2.2, .1], np.eye(3))]); make('SM_Remains4', [(*shaft(g(6), 8.5, .8, .5), [0, 0, 0], turn(1.0, 1.5))])
r = g(9); V, F, C = lump(g(8), (1, 1, .42), 4, .5); C[:, 2] *= .4; edge = np.hypot(V[:, 0], V[:, 1]) > .86; C[edge, 2] = .8
make('SM_Stump', [(V*8, F, C), (*shaft(g(10), 9, 1.5, .5), [.6, .4, 2.4], turn(.2, .12))])  # a wound 8 cm across its half: scaled to the limb in code
