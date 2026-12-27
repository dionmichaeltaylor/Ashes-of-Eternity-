"""Creatures from a real human body.
The body, its shapes and its skeleton are MakeHuman's, released into the public domain (CC0): github.com/makehumancommunity/mpfb2, src/mpfb/data.
Everything that is done to it afterwards is ours. Metres; x is his left, -y the front, z up."""
import bpy, numpy as np, ctypes, gzip, json, math, os, sys, time
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE+'/../../../tools/enemies'); from forge import noise, cells, L as FL, fp, f32, sample
MH = os.environ.get('MPFB', '/home/claude/mh/mpfb2/src/mpfb/data')+'/'
C = ctypes.CDLL('/tmp/prim.so'); PI, TAU = math.pi, math.tau; A = lambda *v: np.array(v, float)
norm = lambda v: np.asarray(v, float)/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-12)
def sm(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def rot(axis, deg): a = norm(axis); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
class Human:
    def __init__(s, targets):
        V, F, g = [], [], ''; groups = {}
        for l in open(MH+'3dobjs/base.obj'):
            if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('g '): g = l.split()[1]
            elif l.startswith('f '): i = [int(x.split('/')[0])-1 for x in l.split()[1:]]; groups.setdefault(g, set()).update(i); g == 'body' and F.append(i)
        V = np.array(V)
        for name, w in targets.items():
            for l in gzip.open(MH+'targets/'+name+'.target.gz', 'rt'):
                q = l.split()
                if len(q) == 4 and q[0] != '#': V[int(q[0])] += w*np.array([float(x) for x in q[1:]])
        V = V[:, [0, 2, 1]]*[1, -1, 1]*.1; s.nb = max(max(f) for f in F)+1; s.F = F; J = json.load(open(MH+'rigs/standard/rig.game_engine.json')); W = json.load(open(MH+'rigs/standard/weights.game_engine.json'))['weights']
        cube = lambda n: V[sorted(groups[n])].mean(0); z0 = V[:s.nb, 2].min(); s.joint, s.tail, s.par = {}, {}, {}
        for b, d in J.items():
            if b == 'Root': continue
            e = lambda k: cube(d[k]['cube_name']) if d[k].get('strategy') == 'CUBE' else V[d[k]['vertex_index']] if 'vertex_index' in d[k] else A(*d[k]['default_position'])
            s.joint[b] = e('head')-[0, 0, z0]; s.tail[b] = e('tail')-[0, 0, z0]; s.par[b] = d['parent'] if d['parent'] != 'Root' else None
        s.V = V[:s.nb]-[0, 0, z0]; s.names = sorted(s.joint); s.W = np.zeros((s.nb, len(s.names)), np.float32)
        for i, b in enumerate(s.names):
            for v, w in W.get(b, []):
                if v < s.nb: s.W[v, i] = w
        s.W /= np.maximum(s.W.sum(1, keepdims=True), 1e-6); s.eye = {k: V[sorted(groups[f'helper-{k}-eye'])].mean(0)-[0, 0, z0] for k in 'lr'}
    def subdivide(s, n=2): # the same cut through shape, weights and rest position, so they stay together
        me = bpy.data.meshes.new('h'); me.from_pydata(s.V.tolist(), [], s.F); o = bpy.data.objects.new('h', me); bpy.context.scene.collection.objects.link(o); keep = np.argsort(-s.W, 1)[:, :4]
        ids = me.attributes.new('w0', 'FLOAT_COLOR', 'POINT'); cols = []
        for k in range((len(s.names)+3)//4): a = me.attributes.new(f'w{k}_', 'FLOAT_COLOR', 'POINT'); q = np.zeros((len(s.V), 4), np.float32); part = s.W[:, k*4:k*4+4]; q[:, :part.shape[1]] = part; a.data.foreach_set('color', q.ravel())
        m = o.modifiers.new('s', 'SUBSURF'); m.levels = n; dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg).to_mesh(); N = len(e.vertices); V = np.empty(N*3, np.float32); e.vertices.foreach_get('co', V); e.calc_loop_triangles(); T = np.empty(len(e.loop_triangles)*3, np.int32); e.loop_triangles.foreach_get('vertices', T); W = np.zeros((N, len(s.names)), np.float32)
        for k in range((len(s.names)+3)//4): q = np.empty(N*4, np.float32); e.attributes[f'w{k}_'].data.foreach_get('color', q); q = q.reshape(-1, 4); part = W[:, k*4:k*4+4]; part[:] = q[:, :part.shape[1]]
        s.V, s.T, s.W = V.reshape(-1, 3), T.reshape(-1, 3), W/np.maximum(W.sum(1, keepdims=True), 1e-6); s.rest = s.V.copy(); bpy.data.objects.remove(o); return s
    def pose(s, turns, stretch={}, lift=None, thick={}):
        """turns: bone -> list of (axis, degrees) in the world. stretch: bone -> how much longer. thick: bone -> how much fatter."""
        M = {}; order = []
        def add(b):
            if b in order: return
            if s.par[b]: add(s.par[b])
            order.append(b)
        [add(b) for b in s.names]
        for b in order:
            h = s.joint[b]; R = np.eye(3)
            for ax, d in turns.get(b, []): R = rot(ax, d)@R
            k, f = stretch.get(b, 1.), thick.get(b, 1.)
            if k != 1 or f != 1: a = norm(s.tail[b]-h); Q = np.eye(3)*f+np.outer(a, a)*(k-f)
            else: Q = np.eye(3)
            P, t, S = M[s.par[b]] if s.par[b] else (np.eye(3), lambda x: x, np.eye(3)); nh = t(h); P2 = P@R; M[b] = (P2, (lambda x, P2=P2, Q=Q, h=h, nh=nh: nh+(np.asarray(x)-h)@Q.T@P2.T), Q)
        V = np.zeros_like(s.V, float)
        for i, b in enumerate(s.names):
            m = s.W[:, i] > 0
            if m.any(): V[m] += s.W[m, i:i+1]*M[b][1](s.V[m])
        s.M = M; s.J = {b: M[b][1](s.joint[b]) for b in s.names}; s.Tl = {b: M[b][1](s.tail[b]) for b in s.names}; s.R = {b: M[b][0] for b in s.names}; s.eyeP = {k: M['head'][1](s.eye[k]) for k in 'lr'}; s.V = V.astype(np.float32); return s
    def at(s, bone, p): return s.M[bone][1](np.asarray(p, float))
def normals(V, T): a, b, c = [V[T[:, i]] for i in range(3)]; n = np.cross(b-a, c-a); N = np.zeros((len(V), 3)); [np.add.at(N, T[:, i], n) for i in range(3)]; return norm(N).astype(np.float32)
class Volume:
    """Solid flesh round a skinned surface. Each place remembers which spot of the living body it came from."""
    def __init__(s, V, T, res, pad=.05, deep=.05, box=None):
        t0 = time.time(); s.res = res; s.lo = V.min(0)-pad if box is None else np.minimum(V.min(0)-pad, box[0]); hi = V.max(0)+pad if box is None else np.maximum(V.max(0)+pad, box[1]); s.n = np.ceil((hi-s.lo)/res).astype(int)+1; s.N = normals(V, T); s.V = V; s.tree = cKDTree(V); k = 4; cn = (s.n+k-1)//k+1; ci = np.stack(np.meshgrid(*[np.arange(v) for v in cn], indexing='ij'), -1).reshape(-1, 3)
        cp = ci*res*k+s.lo; d, i = s.tree.query(cp, workers=-1); sg = ((cp-V[i])*s.N[i]).sum(1); cd = np.where(sg < 0, -d, d).reshape(cn).astype(np.float32); from scipy.ndimage import zoom, label
        out, _ = label(cd > .004); s.D = np.repeat(np.repeat(np.repeat(cd, k, 0), k, 1), k, 2)[:s.n[0], :s.n[1], :s.n[2]].copy(); near = (s.D > -deep-res*k*2) & (s.D < .030+res*k*2); s.idx = np.flatnonzero(near.ravel()); q = np.stack(np.unravel_index(s.idx, s.n), 1); s.P = (q*res+s.lo).astype(np.float32)
        d, i = s.tree.query(s.P, k=3, workers=-1); w = 1/(d+.001)**2; w = (w/w.sum(1, keepdims=True)).astype(np.float32); s.i = i; s.w = w; e = sum(((s.P-V[i[:, j]])*s.N[i[:, j]]).sum(1)*w[:, j] for j in range(3)); far = d[:, 0] > .02; s.d = np.where(far, np.sign(e)*d[:, 0], e).astype(np.float32); print('volume', s.n, len(s.idx)//1000, 'k near the skin', round(time.time()-t0), 's')
    def carry(s, a): return sum(a[s.i[:, j]]*(s.w[:, j] if a.ndim == 1 else s.w[:, j:j+1]) for j in range(3))
    def write(s): s.D.ravel()[s.idx] = s.d; return s
    def empty(s, v=.05): return np.full(s.n, v, np.float32)
    def cones(s, D, P, pad=.03): P = f32(P); C.cones(fp(P), ctypes.c_long(len(P)), fp(D), *[int(v) for v in s.n], fp(f32(s.lo)), ctypes.c_float(s.res), ctypes.c_float(pad)); return D
    def mesh(s, D): V, T, _, _ = marching_cubes(D, 0., spacing=(s.res,)*3); return (V+s.lo).astype(np.float32), T.astype(np.int32) # facing outward: below nought is inside, and that is how this skimage winds them
def cone(a, b, ra, rb, k=.004, flat=1., f=(0, 0, 1)): return [*a, *b, ra, rb, k, flat, *norm(f)]
def horn(p, d, L, r, curl=(0, 0, 0), n=14, k=.003, flat=.8, rough=.10, seed=0, tip=.0012, root=1.5, f=None):
    """Bone that grew too far: a flared root, uneven thickness, bent as it went, broken or sharp at the end."""
    R = np.random.default_rng(seed); t = np.linspace(0, 1, n+1); d = norm(d); c = np.asarray(curl, float); P = np.asarray(p)+d*(L*t)[:, None]+c*(L*t**2)[:, None]+np.cumsum(R.normal(0, .010*L, (n+1, 3)), 0)*t[:, None]*.6; rr = r*((1-t)**.72*(1+(root-1)*np.exp(-t*16)))*(1+R.normal(0, rough, n+1))+tip; f = np.cross(d, c+[.01, .02, .03]) if f is None else f; return [cone(P[i], P[i+1], rr[i], rr[i+1], k, flat, f) for i in range(n)], P, rr
def clean(V, T, keep=400): # crumbs that float free are thrown away
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; n, l = connected_components(coo_matrix((np.ones(len(T)*2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (len(V),)*2), directed=False); c = np.bincount(l); ok = c[l] > keep; re = np.cumsum(ok)-1; return V[ok], re[T[ok[T].all(1)]]
def relax(V, T, it=2, k=.5):
    for _ in range(it): q = np.zeros_like(V); w = np.zeros(len(V), np.float32); [(np.add.at(q, T[:, i], V[T[:, j]]), np.add.at(w, T[:, i], 1)) for i, j in ((0, 1), (1, 2), (2, 0))]; V = V*(1-k)+q/np.maximum(w, 1)[:, None]*k
    return V.astype(np.float32)
# ---------------------------------------------------------------- seeing it
def material(name, kind):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; k = n.links.new; N = lambda t, **q: (lambda x: ([setattr(x, a, v) for a, v in q.items()], x)[1])(n.nodes.new(t)); at = lambda a: N('ShaderNodeAttribute', attribute_name=a)
    c = at('col'); k(c.outputs['Color'], b.inputs['Base Color']); d = at('dat'); s = N('ShaderNodeSeparateColor'); k(d.outputs['Color'], s.inputs[0]); tc = N('ShaderNodeTexCoord')
    def math_(op, a, v): x = N('ShaderNodeMath', operation=op); (k(a, x.inputs[0]) if not isinstance(a, (int, float)) else setattr(x.inputs[0], 'default_value', a)); (k(v, x.inputs[1]) if not isinstance(v, (int, float)) else setattr(x.inputs[1], 'default_value', v)); return x.outputs[0]
    def tx(t, sc, **q): x = N(t); x.inputs['Scale'].default_value = sc; [setattr(x.inputs[a], 'default_value', v) for a, v in q.items()]; k(tc.outputs['Object'], x.inputs['Vector']); return x
    if kind == 'flesh': # dat: roughness, how much of it is raw, wetness
        pore = tx('ShaderNodeTexVoronoi', 620); fine = tx('ShaderNodeTexNoise', 260, Detail=6., Roughness=.65); fold = tx('ShaderNodeTexVoronoi', 95); fold.feature = 'DISTANCE_TO_EDGE'; fib = at('fib'); wv = N('ShaderNodeMath', operation='SINE'); k(math_('ADD', math_('MULTIPLY', fib.outputs['Fac'], 1900.), math_('MULTIPLY', fine.outputs[0], 3.5)), wv.inputs[0])
        skin = math_('ADD', math_('ADD', math_('MULTIPLY', pore.outputs[0], .38), math_('MULTIPLY', fine.outputs[0], .75)), math_('MULTIPLY', math_('MINIMUM', fold.outputs[0], .10), 1.1)); raw = math_('ADD', math_('MULTIPLY', wv.outputs[0], .42), math_('MULTIPLY', fine.outputs[0], .9)); mx = N('ShaderNodeMix'); k(s.outputs[1], mx.inputs[0]); k(skin, mx.inputs[2]); k(raw, mx.inputs[3]); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .85; bp.inputs['Distance'].default_value = .0011; k(mx.outputs[0], bp.inputs['Height']); k(bp.outputs[0], b.inputs['Normal'])
        dk = N('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); dk.inputs[0].default_value = 1; k(c.outputs['Color'], dk.inputs[6]); rp = N('ShaderNodeMapRange'); k(mx.outputs[0], rp.inputs[0]); rp.inputs[1].default_value = -.1; rp.inputs[2].default_value = .9; rp.inputs[3].default_value = .55; rp.inputs[4].default_value = 1.18; k(rp.outputs[0], dk.inputs[7]); k(dk.outputs[2], b.inputs['Base Color'])
        k(math_('ADD', s.outputs[0], math_('MULTIPLY', math_('SUBTRACT', fine.outputs[0], .5), .30)), b.inputs['Roughness']); b.inputs['Subsurface Weight'].default_value = .30; b.inputs['Subsurface Radius'].default_value = (1., .28, .14); b.inputs['Subsurface Scale'].default_value = .0065; k(math_('MULTIPLY', s.outputs[2], .75), b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = .16; b.inputs['Specular IOR Level'].default_value = .42
    elif kind == 'bone':
        g = tx('ShaderNodeTexNoise', 95, Detail=9., Roughness=.7); p = tx('ShaderNodeTexVoronoi', 330); h = math_('ADD', math_('MULTIPLY', g.outputs[0], 1.), math_('MULTIPLY', p.outputs[0], .30)); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .0014; k(h, bp.inputs['Height']); k(bp.outputs[0], b.inputs['Normal']); k(s.outputs[0], b.inputs['Roughness']); b.inputs['Subsurface Weight'].default_value = .12; b.inputs['Subsurface Scale'].default_value = .003; k(math_('MULTIPLY', s.outputs[2], .6), b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = .2
    elif kind == 'eye': k(s.outputs[0], b.inputs['Roughness']); b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .04
    elif kind == 'cloth':
        w = tx('ShaderNodeTexNoise', 420, Detail=4.); w2 = tx('ShaderNodeTexNoise', 40, Detail=8.); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .0016; k(math_('ADD', w.outputs[0], w2.outputs[0]), bp.inputs['Height']); k(bp.outputs[0], b.inputs['Normal']); b.inputs['Roughness'].default_value = .93; b.inputs['Sheen Weight'].default_value = .25
    return m
def put(name, V, T, col, dat, kind, fib=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); me.loops.add(len(T)*3); me.loops.foreach_set('vertex_index', np.asarray(T, np.int32).ravel()); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T)*3, 3, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
    for n, a in (('col', col), ('dat', dat)): x = me.attributes.new(n, 'FLOAT_COLOR', 'POINT'); x.data.foreach_set('color', np.concatenate([np.asarray(a, np.float32), np.ones((len(V), 1), np.float32)], 1).ravel())
    if fib is not None: x = me.attributes.new('fib', 'FLOAT', 'POINT'); x.data.foreach_set('value', np.asarray(fib, np.float32))
    me.materials.append(material(name, kind)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def studio(out, views, size=(1200, 1600), spp=64, tall=2., scale=1.):
    """The same light for every creature: one large soft key, a cool rim behind, a trace of warmth, a dark neutral room."""
    import mathutils; S = bpy.context.scene; w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.011, .011, .012, 1)
    n = 40; me = bpy.data.meshes.new('room'); V, F = [], []; prof = [(-9, 0)]+[(3.2+math.sin(t)*2.5, 2.5-math.cos(t)*2.5) for t in np.linspace(0, PI/2, 14)]+[(5.7, 12)]
    for y, z in prof: V += [(-14, y*scale, z*scale), (14, y*scale, z*scale)]
    me.from_pydata(V, [], [(i*2, i*2+1, i*2+3, i*2+2) for i in range(len(prof)-1)]); [setattr(p, 'use_smooth', True) for p in me.polygons]; o = bpy.data.objects.new('room', me); S.collection.objects.link(o); m = bpy.data.materials.new('room'); me.materials.append(m); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.036, .036, .038, 1); b.inputs['Roughness'].default_value = .62
    def lamp(p, t, e, c, sz, sy=None):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e*scale**2; l.color = c; l.size = sz*scale; l.shape = 'RECTANGLE'; l.size_y = (sy or sz)*scale; q = bpy.data.objects.new('l', l); S.collection.objects.link(q); q.location = np.array(p)*scale; q.rotation_euler = (mathutils.Vector(np.array(t)*scale)-q.location).to_track_quat('-Z', 'Y').to_euler()
    lamp((-2.1, -2.5, 3.1), (0, 0, 1.15), 165, (1., .965, .92), .9, 1.5); lamp((2.6, 1.9, 2.5), (0, 0, 1.1), 210, (.74, .84, 1.), .5, 1.9); lamp((-2.7, 2.1, 1.7), (0, 0, 1.), 85, (1., .72, .52), .4, 1.6); lamp((2.4, -3.2, 1.1), (0, 0, .9), 16, (.82, .88, 1.), 2.2)
    c = bpy.data.cameras.new('c'); q = bpy.data.objects.new('c', c); S.collection.objects.link(q); S.camera = q; S.render.engine = 'CYCLES'; S.cycles.samples = spp; S.cycles.use_denoising = True; S.cycles.max_bounces = 5; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .25; S.render.resolution_x, S.render.resolution_y = size; S.render.image_settings.file_format = 'PNG'
    for name, p, t, lens, sz in views: q.location = p; q.rotation_euler = (mathutils.Vector(t)-q.location).to_track_quat('-Z', 'Y').to_euler(); c.lens = lens; S.render.resolution_x, S.render.resolution_y = sz or size; S.render.filepath = f'{out}_{name}.png'; bpy.ops.render.render(write_still=True)
