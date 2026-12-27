"""The first lane of Greyhaven, built for the isometric camera. Written in Unreal's directions, in metres:
   x along the lane, y to the right of it, z up. Every stone, shingle, beam and blade is its own shape.
   python3 lane.py preview [samples] | export"""
import bpy, bmesh, sys, math, os, json, numpy as np
TEX, OUT = '/home/claude/lane/tex/', '/home/claude/ashes-of-eternity-/unreal/SourceArt/World/Lane/'
R = np.random.default_rng(7); PI = math.pi; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
def smooth(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def lattice(seed): return np.random.default_rng(seed).random((64, 64))
LT = [lattice(i) for i in range(8)]
def noise(x, y, k=0):
    x, y = np.asarray(x, float), np.asarray(y, float); i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x-i, y-j; u, v = u*u*(3-2*u), v*v*(3-2*v); L = LT[k % 8]; g = lambda a, b: L[(a) % 64, (b) % 64]; return (g(i, j)*(1-u)+g(i+1, j)*u)*(1-v)+(g(i, j+1)*(1-u)+g(i+1, j+1)*u)*v
def fbm(x, y, k=0): return noise(x, y, k)*.55+noise(x*2.1+5, y*2.1, k+1)*.28+noise(x*4.3, y*4.3+9, k+2)*.17
def rot(yaw=0, pitch=0, roll=0):  # turn about z, then y, then x
    a, b, c = yaw, pitch, roll; ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])@np.array([[cb, 0, -sb], [0, 1, 0], [sb, 0, cb]])@np.array([[1, 0, 0], [0, cc, -sc], [0, sc, cc]])
# ---- the lie of the land
curve = lambda x: .9*np.sin((np.asarray(x)+2)*.16)+.35*np.sin(np.asarray(x)*.41)
HOUSE = dict(at=np.array([9.6, 6.6, 0]), yaw=-.10, L=7.4, W=5.0)
def parts(x, y):
    d = np.abs(y-curve(x)+(fbm(x*.9, y*.9, 3)-.5)*1.3); lane = 1-smooth(1.25, 2.2, d); yard = 1-smooth(2.2, 4.2, np.hypot((x-9.2)*.72, y-3.0)+(fbm(x, y, 5)-.5)*2.2); return d, lane, yard
PUDDLES = [(16.4, -.25, 1.15, .55, .3), (20.6, 1.35, 1.0, .5, -.2), (5.6, .95, 1.1, .42, .25), (11.2, 1.5, .9, .5, .1), (-1.5, -.2, 1.2, .5, .2), (24.6, -.4, 1.3, .5, .3)]
def puddle(x, y):  # standing water: 1 in the middle, 0 outside an uneven edge
    q = np.zeros(np.broadcast(x, y).shape)
    for a, b, l, w, t in PUDDLES: u, v = (x-a)*math.cos(t)+(y-b)*math.sin(t), -(x-a)*math.sin(t)+(y-b)*math.cos(t); q = np.maximum(q, 1-smooth(.62, 1.15, np.hypot(u/l, v/w)+(fbm(x*1.7, y*1.7, 5)-.5)*.9))
    return q
PADS = [] # (x, y, half long, half deep, yaw, z): under a building the ground stays below the floor
PAVE = None # x, y -> 0..1: cobbles laid on top of what the lane has. See village.py
def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); d, lane, yard = parts(x, y); s = y-curve(x); w = np.maximum(lane, yard); z = (fbm(x*.22, y*.22, 1)-.5)*.9+(fbm(x*1.3, y*1.3, 4)-.5)*.14; z = z*(1-.8*w)-.10*lane
    rut = np.exp(-((np.abs(s)-.72)/.17)**2); z -= rut*lane*(.075+.07*noise(x*.7, y*.2, 6)); z += .045*np.exp(-((np.abs(s)-1.05)/.2)**2)*lane+(fbm(x*5, y*5, 2)-.5)*.05
    far = smooth(9, 17, np.hypot((x-11)*.62, y-2)); z += far*2.0*fbm(x*.13, y*.13, 6)+.9*smooth(1.6, 3.4, -s)*fbm(x*.4, y*.3, 7)*.5
    z = z-.075*puddle(x, y)
    h = HOUSE['at']; f = 1-smooth(3.6, 5.6, np.hypot((x-h[0])*.8, y-h[1])); return z*(1-f)
# ---- shapes
class Pile:
    def __init__(s, name): s.name, s.b, s.n = name, {}, 0
    def add(s, mat, V, F, U, moss=0., rnd=None, shade=1.):
        q = s.b.setdefault(mat, [[], [], [], [], 0]); V = np.asarray(V, float); n = len(V); rnd = R.random() if rnd is None else rnd; q[0].append(V); q[1] += [tuple(i+q[4] for i in f) for f in F]; q[2] += list(np.asarray(U, float)); q[3].append(np.c_[np.broadcast_to(shade, n), np.full(n, rnd), np.broadcast_to(moss, n), np.ones(n)]); q[4] += n
    def mark(s): return {m: (len(q[0]), len(q[1]), len(q[2]), len(q[3]), q[4]) for m, q in s.b.items()}
    def back(s, k): # undo what was added since: the dice have rolled as they always did, so nothing else in the village moves
        for m, q in list(s.b.items()):
            a = k.get(m, (0, 0, 0, 0, 0)); [q[i].__delitem__(slice(a[i], None)) for i in range(4)]; q[4] = a[4]
            if not q[4]: del s.b[m]
    def done(s, smooth_=()):
        obs = []
        for m, (V, F, U, C, _) in s.b.items():
            V, C = np.concatenate(V), np.concatenate(C); V = V*[1, -1, 1]; F = [f[::-1] for f in F]; me = bpy.data.meshes.new(f'{s.name}_{m}'); me.from_pydata(V, [], F); uv = me.uv_layers.new(name='UVMap'); fu = []; k = 0
            for f in F: fu += U[k:k+len(f)][::-1]; k += len(f)
            uv.data.foreach_set('uv', np.array(fu, np.float32).ravel()); me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', C.astype(np.float32).ravel()); me.materials.append(material(m)); o = bpy.data.objects.new(me.name, me); S.collection.objects.link(o); me.polygons.foreach_set('use_smooth', [True]*len(F))
            if m not in ('Ground', 'Grass', 'Leaf', 'Bark', 'Fern', 'Herb'): bpy.context.view_layer.objects.active = o; me.set_sharp_from_angle(angle=math.radians(38))
            obs.append(o)
        return obs
def box(P, mat, c, size, R_=np.eye(3), seg=1, wob=0., bev=.12, moss=0., rnd=None, scale=1., along=0, shade=1.):
    """A worked piece of wood or stone: chamfered edges, slight bends, its own patch of texture."""
    s = np.asarray(size, float)/2; ax = [along, (along+1) % 3, (along+2) % 3]; a, b, d = s[ax[0]], s[ax[1]], s[ax[2]]; e = bev*min(b, d); ring = np.array([(b-e, d), (b, d-e), (b, -d+e), (b-e, -d), (-b+e, -d), (-b, -d+e), (-b, d-e), (-b+e, d)]); peri = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[ring, ring[:1]], axis=0), axis=1))]; V = []; ts = np.linspace(-1, 1, seg+1); u0, v0 = R.uniform(0, 7, 2); bx, by = R.normal(size=2)*wob
    for i, t in enumerate(ts):
        q = np.zeros((8, 3)); q[:, ax[0]] = t*a; k = 1+(R.normal()*wob*.6/max(b, .02) if seg > 1 else 0); q[:, ax[1]] = ring[:, 0]*k+bx*(1-t*t)+R.normal()*wob*.3; q[:, ax[2]] = ring[:, 1]*k+by*(1-t*t)+R.normal()*wob*.3; V.append(q)
    V = np.concatenate(V); F, U = [], []
    for i in range(seg):
        for j in range(8): j2 = (j+1) % 8; F.append((i*8+j, i*8+j2, i*8+8+j2, i*8+8+j)); y0, y1 = (ts[i]+1)*a+v0, (ts[i+1]+1)*a+v0; U += [(peri[j]+u0, y0), (peri[j+1]+u0, y0), (peri[j+1]+u0, y1), (peri[j]+u0, y1)]
    for i, sg in ((0, -1), (seg, 1)): f = tuple(range(i*8, i*8+8)); f = f[::-1] if sg < 0 else f; F.append(f); U += [(V[k][ax[1]]*.6+u0, V[k][ax[2]]*.6+v0) for k in f]
    if np.linalg.det(np.eye(3)[ax]) > 0: pass
    W = V@R_.T+np.asarray(c); F = fix(W, F, np.asarray(c)); P.add(mat, W, F[0], [U[k] for k in F[1]], moss, rnd, shade); return W
def fix(V, F, c):
    G, I = [], []; k = 0
    for f in F:
        n = np.zeros(3); p = V[list(f)]
        for i in range(1, len(f)-1): n += np.cross(p[i]-p[0], p[i+1]-p[0])
        ix = list(range(k, k+len(f))); k += len(f); m = p.mean(0)-c
        if len(f) == 4:  # along a long piece compare sideways only
            pass
        if np.dot(n, m) < 0: f, ix = f[::-1], ix[::-1]
        G.append(tuple(f)); I += ix
    return G, I
def ico(k): b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=k, radius=1); V = np.array([v.co[:] for v in b.verts]); F = [tuple(v.index for v in f.verts) for f in b.faces]; b.free(); return V, F
ICO = {k: ico(k) for k in (1, 2, 3)}
def rock(P, c, size, sq=.35, R_=None, sub=2, moss=0., rnd=None, rough=1., mat='Stone', shade=1.):
    V, F = ICO[sub]; V = np.sign(V)*np.abs(V)**(1-sq); 
    for f, a in ((1.5, .10), (3.3, .06), (7, .03)): p, w = R.uniform(0, 6.28, 3), R.normal(size=(3, 3))*f; V = V*(1+rough*a*np.sin(V@w.T+p).mean(1, keepdims=True)*1.7)
    s = np.asarray(size, float)/2; Q = V*s; R_ = rot(R.uniform(0, 6.28)) if R_ is None else R_; W = Q@R_.T+np.asarray(c); u0 = R.uniform(0, 5, 2); U = []
    for f in F:
        n = np.abs(np.cross(Q[f[1]]-Q[f[0]], Q[f[2]]-Q[f[0]])); k = int(np.argmax(n)); a, b = [(1, 2), (0, 2), (0, 1)][k]; U += [(Q[i, a]+u0[0], Q[i, b]+u0[1]) for i in f]
    P.add(mat, W, F, U, np.clip(moss*(V[:, 2]*.9+.35), 0, 1) if moss else 0., rnd, shade); return W
def tube(P, mat, pts, rad, n=7, moss=0., rnd=None, scale=1.):
    pts, rad = np.asarray(pts, float), np.asarray(rad, float); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-9; up = np.array([.13, .22, .97]) if abs(t[0][2]) < .9 else np.array([1., .1, 0]); V = []; U = []; v = R.uniform(0, 5); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; ang = np.linspace(0, 2*PI, n, endpoint=False)
    for i in range(len(pts)): a = np.cross(t[i], up); a /= np.linalg.norm(a)+1e-9; b = np.cross(a, t[i]); V.append(pts[i]+(np.cos(ang)[:, None]*a+np.sin(ang)[:, None]*b)*rad[i])
    V = np.concatenate(V); F = []; w = max(1, round(2*PI*rad.max()*1.0*scale*2)/2)
    for i in range(len(pts)-1):
        for j in range(n): j2 = (j+1) % n; F.append((i*n+j2, i*n+j, i*n+n+j, i*n+n+j2)); U += [((j+1)/n*w, v+L[i]*scale), (j/n*w, v+L[i]*scale), (j/n*w, v+L[i+1]*scale), ((j+1)/n*w, v+L[i+1]*scale)]
    f = tuple((len(pts)-1)*n+j for j in range(n)); F.append(f[::-1]); U += [(math.cos(a)*.1, math.sin(a)*.1) for a in ang]; P.add(mat, V, F, U, moss, rnd)
# ---- how it looks here, close to how it will look there
MATS = {}
LOOK = dict(Stone=(.52, .9), Timber=(.8, .9), Shake=(1.1, .95), Plaster=(.45, .93), Bark=(1., .95), Iron=(1., .55), Straw=(1., .95), Board=(1., .82), EndGrain=(1., .9))
def material(name):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new('M_L_'+name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; MATS[name] = m; b.inputs['Roughness'].default_value = .9
    def img(f, uv, data=False): t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX+f'T_L_{f}.png', check_existing=True); t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; L.new(uv, t.inputs[0]); return t
    def mix(kind, f, a, c, clamp=False):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = kind
        for sock, v in ((x.inputs[0], f), (x.inputs[6], a), (x.inputs[7], c)):
            if hasattr(v, 'links'): L.new(v, sock)
            else: sock.default_value = v
        return x.outputs[2]
    def math_(op, a, c=0., d=0.):
        x = N.new('ShaderNodeMath'); x.operation = op
        for i, v in enumerate((a, c, d)):
            if hasattr(v, 'links'): L.new(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    uv = N.new('ShaderNodeUVMap'); vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'; sp = N.new('ShaderNodeSeparateColor'); L.new(vc.outputs[0], sp.inputs[0]); mp = N.new('ShaderNodeMapping'); L.new(uv.outputs[0], mp.inputs[0])
    if name == 'Glow': b.inputs['Emission Color'].default_value = (1, .42, .12, 1); b.inputs['Emission Strength'].default_value = 9; return m
    if name == 'Ground':
        sc = N.new('ShaderNodeMapping'); sc.inputs['Scale'].default_value = (.25, .25, 1); L.new(uv.outputs[0], sc.inputs[0]); t = {k: (img(k+'_BaseColor', sc.outputs[0]), img(k+'_Normal', sc.outputs[0], True), img(k+'_AOH', sc.outputs[0], True)) for k in ('mud', 'litter', 'cobble')}; h = {}
        for k in t: q = N.new('ShaderNodeSeparateColor'); L.new(t[k][2].outputs[0], q.inputs[0]); h[k] = q.outputs[1]
        w1 = math_('MULTIPLY', math_('ADD', math_('SUBTRACT', math_('MULTIPLY', sp.outputs[0], 1.7), .35), math_('MULTIPLY', math_('SUBTRACT', h['mud'], h['litter']), .8)), 3.); w1 = math_('MINIMUM', math_('MAXIMUM', w1, 0.), 1.); w2 = math_('MULTIPLY', math_('SUBTRACT', math_('ADD', math_('MULTIPLY', sp.outputs[1], 1.5), math_('MULTIPLY', h['cobble'], .7)), .95), 4.); w2 = math_('MINIMUM', math_('MAXIMUM', w2, 0.), 1.)
        c = mix('MIX', w2, mix('MIX', w1, t['litter'][0].outputs[0], t['mud'][0].outputs[0]), t['cobble'][0].outputs[0]); n = mix('MIX', w2, mix('MIX', w1, t['litter'][1].outputs[0], t['mud'][1].outputs[0]), t['cobble'][1].outputs[0]); wet = math_('MINIMUM', math_('MAXIMUM', math_('MULTIPLY', math_('SUBTRACT', math_('MULTIPLY', sp.outputs[2], 1.3), math_('MULTIPLY', h['mud'], .8)), 2.5), 0.), 1.); c = mix('MULTIPLY', wet, c, (.42, .42, .45, 1)); L.new(c, b.inputs['Base Color']); L.new(math_('SUBTRACT', .92, math_('MULTIPLY', wet, .78)), b.inputs['Roughness']); nm = N.new('ShaderNodeNormalMap'); sep = N.new('ShaderNodeSeparateColor'); L.new(n, sep.inputs[0]); com = N.new('ShaderNodeCombineColor'); L.new(sep.outputs[0], com.inputs[0]); L.new(sep.outputs[2], com.inputs[2]); L.new(math_('SUBTRACT', 1., sep.outputs[1]), com.inputs[1]); L.new(com.outputs[0], nm.inputs[1]); nm.inputs[0].default_value = 1.; L.new(nm.outputs[0], b.inputs['Normal']); return m
    if name in ('Fern', 'Herb'): a_, b_ = {'Fern': ((.13, .05, .018, 1), (.26, .13, .045, 1)), 'Herb': ((.035, .055, .018, 1), (.12, .14, .045, 1))}[name]; L.new(mix('MIX', sp.outputs[0], (.02, .017, .009, 1), mix('MIX', sp.outputs[1], a_, b_)), b.inputs['Base Color']); return m
    if name == 'Grass': rmp = mix('MIX', sp.outputs[1], (.10, .085, .035, 1), (.30, .23, .11, 1)); L.new(mix('MULTIPLY', 1., rmp, vc.outputs[0]) if 0 else mix('MIX', sp.outputs[0], (.035, .028, .015, 1), rmp), b.inputs['Base Color']); return m
    if name == 'Leaf': t = img('Leaf', uv.outputs[0]); h = N.new('ShaderNodeHueSaturation'); h.inputs[1].default_value = .1; L.new(t.outputs[0], h.inputs['Color']); L.new(mix('MULTIPLY', 1., h.outputs[0], mix('MIX', sp.outputs[1], (2.4, .75, .22, 1), (2.6, 1.6, .7, 1))), b.inputs['Base Color']); L.new(t.outputs[1], b.inputs['Alpha']); return m
    if name in ('Iron', 'Steel', 'Willow'): # forged and handled, never one flat colour
        tc = N.new('ShaderNodeNewGeometry'); q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = dict(Iron=26, Steel=34, Willow=60)[name]; q.inputs['Detail'].default_value = 6; L.new(tc.outputs['Position'], q.inputs['Vector']); a_, b_, r0, r1, me = dict(Iron=((.020, .018, .017, 1), (.070, .048, .034, 1), .48, .80, .55), Steel=((.055, .052, .050, 1), (.20, .19, .18, 1), .28, .60, .9), Willow=((.055, .036, .019, 1), (.235, .160, .085, 1), .72, .85, 0.))[name]; c = mix('MIX', math_('MINIMUM', math_('MAXIMUM', math_('MULTIPLY', math_('SUBTRACT', q.outputs[0], .36), 3.4), 0.), 1.), a_, b_); c = mix('MULTIPLY', 1., c, mix('MIX', sp.outputs[1], (.72, .72, .72, 1), (1.25, 1.25, 1.25, 1))); sh = N.new('ShaderNodeCombineColor'); [L.new(sp.outputs[0], sh.inputs[i]) for i in range(3)]; L.new(mix('MULTIPLY', 1., c, sh.outputs[0]), b.inputs['Base Color']); L.new(math_('ADD', r0, math_('MULTIPLY', q.outputs[0], r1-r0)), b.inputs['Roughness']); b.inputs['Metallic'].default_value = me; return m
    if name in ('Cloth', 'Wax'): b.inputs['Base Color'].default_value = {'Cloth': (.055, .012, .012, 1), 'Iron': (.035, .032, .030, 1), 'Wax': (.6, .5, .35, 1)}[name]; b.inputs['Roughness'].default_value = .6; return m
    s, r = LOOK[name]; mp.inputs['Scale'].default_value = (s, s*(.5 if name in ('Timber', 'Shake', 'Bark') else 1), 1); f = {'Shake': 'Timber', 'Plaster': 'Stone', 'Straw': 'Timber'}.get(name, name); t, n = img(f+'_BaseColor', mp.outputs[0]), img(f+'_Normal', mp.outputs[0], True)
    lo, hi = dict(Stone=((.42, .40, .37, 1), (1.0, .95, .86, 1)), Timber=((.34, .25, .18, 1), (.75, .62, .50, 1)), Shake=((.55, .48, .42, 1), (1.45, 1.36, 1.24, 1)), Plaster=((1.5, 1.32, 1.05, 1), (1.7, 1.52, 1.25, 1)), Bark=((.6, .55, .5, 1), (1, .95, .9, 1)), Straw=((.9, .7, .4, 1), (1.3, 1.0, .6, 1)), Board=((.42, .37, .32, 1), (1.02, .93, .80, 1)), EndGrain=((.55, .50, .44, 1), (1.05, .96, .84, 1)))[name]
    c = mix('MULTIPLY', 1., t.outputs[0], mix('MIX', sp.outputs[1], lo, hi)); c = mix('MIX', math_('MINIMUM', math_('MULTIPLY', sp.outputs[2], .85), 1.), c, (.055, .062, .020, 1)); sh = N.new('ShaderNodeCombineColor'); [L.new(sp.outputs[0], sh.inputs[i]) for i in range(3)]; c = mix('MULTIPLY', 1., c, sh.outputs[0]); L.new(c, b.inputs['Base Color']); nm = N.new('ShaderNodeNormalMap'); L.new(n.outputs[0], nm.inputs[1]); nm.inputs[0].default_value = .9; L.new(nm.outputs[0], b.inputs['Normal']); b.inputs['Roughness'].default_value = r; return m
# ---- pieces of the place
PLACE, LIGHTS, SCATTER, SOLID = {}, [], {}, []
def G(x, y): return float(ground(x, y))
def cottage():
    P = Pile('Cottage'); h = HOUSE; M = rot(h['yaw']); o = h['at']+[0, 0, .02]; T = lambda p: np.asarray(p, float)@M.T+o; L, W, base, H = h['L']/2, h['W']/2, .75, 2.75; RY = lambda *a: M@rot(*a)
    # a footing of field stones, course on course
    for side in range(4):
        n = [np.array([0, -1.]), np.array([1., 0]), np.array([0, 1.]), np.array([-1., 0])][side]; t = np.array([-n[1], n[0]]); half, off = ((L, W) if side % 2 == 0 else (W, L)); z = -.18
        while z < base-.03:
            hh = min(R.uniform(.19, .30), base-z+.03); u = -half-.1
            while u < half+.1:
                w = R.uniform(.24, .60); c = t*(u+w/2)+n*(off+.02+R.normal()*.018); rock(P, T([*c, z+hh/2]), (w*1.03, .42, hh*1.07), .62, M@rot(math.atan2(t[1], t[0]), 0, R.normal()*.03), 2, moss=.55*(R.random() < .35)+.25*(z < .1), shade=.75 if z < .1 else 1.); u += w
            z += hh
    # frame
    B = lambda a, b, s=.20, **k: beam(P, T(a), T(b), s, **k); ov = .02
    for x in (-L, -L*.36, L*.30, L):
        for y in (-W, W): B((x, y, base-.02), (x, y, H), .22, seg=4)
    for y in (-W, W): B((-L-.18, y, H), (L+.18, y, H+.02), .24, seg=8); B((-L-.12, y, base+.06), (L+.12, y, base+.05), .22, seg=8)
    for x in (-L, L):
        for z, s in ((base+.05, .22), (H, .24), (1.75, .16)): B((x, -W-.12, z), (x, W+.12, z), s, seg=6)
        B((x, 0, base), (x, 0, H+1.9), .19, seg=5); 
        for s in (-1, 1): B((x, s*W*.96, base+.1), (x, s*W*.45, H-.1), .15, seg=3); B((x, s*(W+.35), H-.2), (x, 0, H+2.42), .19, seg=6)
    for y in (-W, W):
        B((-L+.12, y, base+.12), (-L*.5, y, H-.12), .15, seg=3); B((L-.12, y, base+.12), (L*.5, y, H-.12), .15, seg=3); B((-L, y, 1.8), (-L*.36, y, 1.8), .14, seg=3); B((L*.30, y, 1.8), (L, y, 1.8), .14, seg=3)
    # daub between the timbers: uneven, stained, fallen off in places with the wattle showing
    def panel(a, b, z0, z1, n, holes, top=None):
        a, b = np.asarray(a, float), np.asarray(b, float); nx, nz = int(np.linalg.norm(b-a)/.09), int((z1-z0)/.09); keep = {}; V = []; u, v = np.meshgrid(np.linspace(0, 1, nx+1), np.linspace(0, 1, nz+1)); p = a+(b-a)*u[..., None]; z = z0+(z1-z0)*v; k = p[..., 0]*1.0+p[..., 1]*1.7; bump = (fbm(k*1.1+3, z*1.1, 2)-.5)*.10+(fbm(k*5, z*5, 5)-.5)*.03; hole = fbm(k*.85+11, z*1.0+4, 6); thr = .335+holes; q = p+np.asarray(n)[None, None]*(bump-.05)[..., None]; V = T(np.c_[q.reshape(-1, 2), z.ravel()]); rim = np.clip((hole-thr)/.05, 0, 1); F, U = [], []
        for j in range(nz):
            for i in range(nx):
                f = [j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i]
                if hole.ravel()[f].min() < thr or (top is not None and z.ravel()[f].max() > top(p.reshape(-1, 2)[f]).min()): continue
                F.append(tuple(f)); U += [(k.ravel()[g], z.ravel()[g]) for g in f]
        n3 = np.array([*n, 0])@M.T; G_, I = fix(V, F, V.mean(0)-n3*5) if F else ([], []); stain = np.clip(.42+.75*smooth(z0-.05, z0+.7, z)*(.75+.5*fbm(k*1.6, z*.6, 1)), .3, 1.)*(.55+.45*rim); P.add('Plaster', V, G_, [U[i] for i in I], np.clip(1.1-(z-z0)*2.2, 0, .5).ravel()*.6, .5, stain.ravel())
        for j in range(int((z1-z0)/.11)):
            zz = z0+.05+j*.11; s = np.linspace(0, 1, 9); pp = a+(b-a)*s[:, None]-np.asarray(n)*(.10+.02*np.sin(s*28+j*PI))[:, None]
            if top is None or zz < top(pp).min(): tube(P, 'Bark', T(np.c_[pp, np.full(9, zz)]), np.full(9, .017), 5, scale=2)
    for y, s in ((-W, -1), (W, 1)):
        for x0, x1 in ((-L, -L*.36), (-L*.36, L*.30), (L*.30, L)): 
            if not (s < 0 and x0 == -L*.36): panel((x0, y), (x1, y), base+.1, H-.05, (0, s), .05*R.random())
    for x, s in ((-L, -1), (L, 1)): panel((x, -W), (x, W), base+.1, H+2.3, (s, 0), .04, top=lambda p: H+2.25-np.abs(p[:, 1])*2.45/(W+.35)*1.0+.05)
    # front: door of planks, step, window with light behind
    x = -L*.36+.35
    for i in range(6): box(P, 'Timber', T((x+i*.19, -W-.02, base-.42+1.02)), (.18, .06, 2.05+R.normal()*.02), M, 3, .003, along=2, rnd=.25+R.random()*.35)
    for z in (.65, 1.95): box(P, 'Iron', T((x+.42, -W-.065, z)), (.95, .02, .07), M)
    B((x-.18, -W-.02, .1), (x-.18, -W-.02, 2.62), .17, seg=4); B((x+1.13, -W-.02, .1), (x+1.13, -W-.02, 2.62), .17, seg=4); rock(P, T((x+.48, -W-.45, .02)), (1.25, .62, .24), .55, M, 3, moss=.3, rough=1.3)
    wx = L*.30-.62; box(P, 'Glow', T((wx, -W+.03, 1.78)), (.82, .02, .92), M)
    for a in (-.45, 0, .45): B((wx+a, -W-.03, 1.28), (wx+a, -W-.03, 2.28), .075 if a == 0 else .12)
    for z in (1.27, 1.78, 2.29): B((wx-.5, -W-.03, z), (wx+.5, -W-.03, z), .06 if z == 1.78 else .13)
    for s in (-1, 1):
        for i in range(3): box(P, 'Timber', T((wx+s*(.60+i*.15), -W-.10-(i*.03), 1.78)), (.14, .035, 1.02), M@rot(s*-.2), 2, .003, along=2, rnd=.3)
    LIGHTS.append((*T((wx, -W-.55, 1.7)), 'window')); LIGHTS.append((*T((x+1.55, -W-.42, 2.2)), 'lantern')); B((x+1.42, -W, 2.45), (x+1.42, -W-.55, 2.5), .07); lantern(P, T((x+1.42, -W-.48, 2.05)))
    SOLID.append((*T((0, 0, 1.6)), h['L']+.4, h['W']+.4, 3.2, h['yaw']))
    # roof: hand-split shakes, each one its own, on a ridge that has settled
    ridge, eave, over = H+2.45, H-.22, .55; sag = lambda x: -.17*np.cos(x/L*1.3)**2-.05*np.sin(x*1.9)
    for s in (-1, 1):
        run = W+over; slope = math.atan2(ridge-eave, run); ln = math.hypot(run, ridge-eave); courses = int(ln/.235)
        V = [T((x, s*y, eave+(ridge-eave)*(1-y/run)+sag(x)-.05)) for x in np.linspace(-L-.42, L+.42, 12) for y in (0, run)]; F = [(i*2, i*2+1, i*2+3, i*2+2) for i in range(11)]; g, I = fix(np.array(V), F, T((0, 0, 0))); uu = [(V[k][0], V[k][1]) for f in F for k in f]; P.add('Timber', V, g, [uu[i] for i in I], 0, .0, .22)
        for c in range(courses+1):
            d = ln-c*.235-.02; xx = -L-.45+R.uniform(-.05, .05)
            while xx < L+.45:
                w = R.uniform(.085, .23); m = fbm(xx*.8+s*7, c*.23, 4); gone = fbm(xx*.75+20*s, c*.32+3, 7) < .23 or R.random() < .012
                if not gone:
                    lng = .46*R.uniform(.85, 1.1); y = (d-lng*.28)*math.cos(slope); z = ridge-(d-lng*.28)*math.sin(slope)+sag(xx)+.035; lift = max(0, R.normal())*.05+.055; Q = M@np.array([[1, 0, 0], [0, s*math.cos(slope), s*math.sin(slope)], [0, -math.sin(slope), math.cos(slope)]]); Q = Q@rot(R.normal()*.035, 0, -lift if 1 else 0)@rot(0, R.normal()*.03)
                    box(P, 'Shake', T((xx+w/2, s*y, z)), (w*.96, lng, R.uniform(.014, .03)), Q, 1, 0, .2, moss=float(np.clip((m-.50)*3.4+(c < 3)*.25, 0, .95))*R.uniform(.5, 1), rnd=R.random()**1.5, along=1, shade=R.uniform(.7, 1.05))
                xx += w
    for i in range(17): xx = -L-.42+i*(2*L+.84)/17; [box(P, 'Shake', T((xx+.25, s*.10, ridge+sag(xx)+.06)), (.54, .27, .03), M@rot(R.normal()*.03, R.normal()*.03, -s*.62), 1, 0, .2, moss=.5*R.random(), along=1) for s in (-1, 1)]
    # chimney
    cx, cy = L*.52, .95; z = 2.6
    while z < 6.1:
        hh = R.uniform(.17, .26); k = .50 if z < 5.8 else .58
        for a in range(4):
            n = rot(a*PI/2)
            for q in (-.5, .5): rock(P, T(np.array([cx, cy, z+hh/2])+n@np.array([k*.9+R.normal()*.01, q*k*.98, 0])), (.34, k*1.02, hh*1.05), .62, M@n, 2, moss=.3*(R.random() < .3), shade=.8 if z < 5.7 else .45)
        z += hh
    PLACE['smoke'] = [round(float(v), 2) for v in T((cx, cy, 6.2))]
    # lean-to with firewood at the near end
    ax = -L-1.7
    for y in (-W+.3, W-.6): B((ax, y, -.1), (ax, y, 1.75), .17, seg=4)
    B((ax, -W+.1, 1.8), (ax, W-.4, 1.8), .16, seg=6)
    for i in range(13): yy = -W+.05+i*.355; box(P, 'Shake', T((-L-.85, yy, 2.12)), (2.25, .37, .035), M@rot(R.normal()*.02, .245, R.normal()*.05), 4, .012, along=0, moss=.5*R.random(), rnd=R.random()*.6)
    for j in range(7):
        for i in range(12-j % 2):
            if R.random() < .06+.05*j: continue
            r = R.uniform(.075, .105); p = T((-L-.62+R.normal()*.03, -W+.55+i*.30+(j % 2)*.14, .10+j*.175)); a = M@rot(R.normal()*.05)@np.array([.38, 0, 0]); tube(P, 'Bark', [p-a, p, p+a], [r*1.3]*3, 7, moss=.2*R.random())
    return P.done()
def beam(P, a, b, s, seg=2, rnd=None, mat='Timber', moss=0.):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b-a; ln = np.linalg.norm(d); d /= ln; u = np.array([0, 0, 1.]) if abs(d[2]) < .9 else np.array([0, 1., 0]); v = np.cross(u, d); v /= np.linalg.norm(v); w = np.cross(d, v); return box(P, mat, (a+b)/2, (ln, s*R.uniform(.92, 1.06), s), np.stack([d, v, w], 1), seg, s*.045 if seg > 1 else 0, .16, moss, R.random()*.6 if rnd is None else rnd)
def lantern(P, c, s=1.):
    c = np.asarray(c, float)
    for x in (-1, 1):
        for y in (-1, 1): box(P, 'Iron', c+[x*.075*s, y*.075*s, 0], (.016*s, .016*s, .26*s))
    box(P, 'Iron', c+[0, 0, .14*s], (.20*s, .20*s, .025*s)); rock(P, c+[0, 0, .18*s], (.15*s, .15*s, .10*s), 0, sub=1, mat='Iron'); box(P, 'Iron', c-[0, 0, .14*s], (.20*s, .20*s, .025*s)); box(P, 'Glow', c-[0, 0, .03*s], (.07*s, .07*s, .15*s))
def props():
    P = Pile('Props')
    # fences: split rails between leaning posts, some fallen
    def fence(pts, gap=(), broken=(), out=()): # out: posts taken away for the square, with what hung on them.
        #  broken: the rails are down, and one can walk through. The dice are thrown all the same, so nothing else in the lane moves
        nonlocal P
        prev = None; P_ = P; gone = Pile('gone')
        for i, (x, y) in enumerate(pts):
            P = gone if i in out or i-1 in out else P_; Q_ = P if i in out else P_
            z = G(x, y); l = R.normal(size=2)*.07; tp = np.array([x+l[0], y+l[1], z+R.uniform(1.0, 1.25)]); tube(Q_, 'Bark', [(x, y, z-.2), ((x+tp[0])/2+R.normal()*.01, (y+tp[1])/2, (z+tp[2])/2), tp], [.085, .075, .06], 7, moss=.25); i in out or SOLID.append((x, y, z+.5, .3, .3, 1.4, 0))
            if prev is not None and i not in gap:
                for f in (.40, .82):
                    a = prev[0]*(1-f)+prev[1]*f+[0, 0, R.normal()*.04]; b = np.array([x, y, z])*(1-f)+tp*f+[0, 0, R.normal()*.04]; d = (b-a)*.06
                    if R.random() < .14: b = b*.25+np.array([b[0], b[1], G(b[0], b[1])+.05])*.75
                    m = (a+b)/2+[0, 0, -.05]; beam(Pile('gone') if i in broken else P, a-d, b+d, .085, 4, moss=.25*R.random())
                if i in broken:
                    kept = R.bit_generator.state; c = (prev[0]+[x, y, z])/2
                    for u, v, t in (((-.95, .30), (.55, .62), .06), ((-.30, -.75), (.62, -1.35), .05)): q = [np.array([c[0]+k[0], c[1]+k[1], G(c[0]+k[0], c[1]+k[1])+t]) for k in (u, v)]; beam(P, q[0], q[1], .085, 4, moss=.3)
                    R.bit_generator.state = kept
            prev = (np.array([x, y, z]), tp); P = P_
    fence([(x, curve(x)-2.35+.25*math.sin(x*1.3)) for x in np.arange(-6, 7.2, 1.9)], out=(5, 6)); fence([(x, curve(x)-2.5+.2*math.sin(x)) for x in np.arange(12.2, 27, 2.0)], (3,), out=(0, 1, 2)); fence([(x, curve(x)+2.5) for x in np.arange(-6, 3.6, 1.95)], broken=(2,)); fence([(4.2+.15*i, 4.0+1.75*i) for i in range(4)], out=(0, 1, 2, 3))
    # a dry stone wall, half down. Open at both ends: the side lane from the square to the smithy runs behind it
    WALL = (17.6, 22.9); P_ = P; gone = Pile('gone')
    for x0, x1 in ((15.6, 24.),):
        x = x0
        while x < x1:
            P = P_ if WALL[0] < x < WALL[1]-.3 else gone
            y = 4.1+.35*math.sin(x*.5); full = 1.05*float(np.clip(fbm(x*.5, 3, 5)*2.1-.25, .15, 1)); z = G(x, y)-.12; w = R.uniform(.28, .55); top = z
            while top < z+full: hh = R.uniform(.15, .25); [rock(P, (x+w/2+R.normal()*.03, y+q*.19+R.normal()*.03, top+hh/2), (w*1.05, .42, hh*1.1), .55, rot(R.normal()*.08, R.normal()*.04, R.normal()*.05), 2, moss=.7*(R.random() < .5)) for q in (-1, 1)]; top += hh
            if R.random() < .5: q = R.uniform(-1, 1); rock(P, (x, y-.75+q*.4, G(x, y-.75+q*.4)+.05), R.uniform(.18, .4, 3)*[1, 1, .7], .45, moss=.4)
            x += w*.92
        P = P_; SOLID.append((sum(WALL)/2, 4.15, .4, WALL[1]-WALL[0], .7, 1.6, 0))
    # wayside cross with candles, where the lane begins
    cx, cy = 3.6, curve(3.6)+2.75; z = G(cx, cy); 
    for i in range(3): rock(P, (cx, cy, z+.02+i*.19), (1.5-.36*i, 1.3-.34*i, .27), .7, rot(.3+.1*i), 3, moss=.6)
    beam(P, (cx, cy, z+.4), (cx-.10, cy+.06, z+2.75), .20, 5, rnd=.1); beam(P, (cx-.60, cy-.32, z+2.10), (cx+.50, cy+.30, z+2.02), .15, 4, rnd=.1); beam(P, (cx-.62, cy-.32, z+2.12), (cx-.06, cy+.03, z+2.95), .05); beam(P, (cx+.50, cy+.28, z+2.05), (cx-.08, cy+.03, z+2.95), .05); SOLID.append((cx, cy, z+1, .9, .9, 2.4, 0))
    for i in range(13): a, r = R.uniform(2.6, 6.4), R.uniform(.36, .62); q = (cx+math.cos(a)*r, cy+math.sin(a)*r); hh = R.uniform(.05, .17); zz = z+(.20 if r > .55 else .38); tube(P, 'Wax', [(*q, zz-.05), (*q, zz+hh)], [.030, .026], 7); i % 2 == 0 and rock(P, (*q, zz+hh+.028), (.022, .022, .055), 0, rot(0), 1, mat='Glow', rough=0)
    LIGHTS.append((cx-.25, cy-.6, z+.75, 'candle')); rag = np.linspace(0, 1, 7); 
    V = [(cx-.02+(u-.5)*.5+.03*math.sin(v*9), cy-.10-.05*math.sin(v*5+u*3), z+2.05-v*.75*(1-.25*abs(math.sin(u*11)))) for v in rag for u in rag]; F = [(j*7+i, j*7+i+1, j*7+i+8, j*7+i+7) for j in range(6) for i in range(6)]; P.add('Cloth', V, F, [(0, 0)]*4*36)
    # broken cart
    c = np.array([14.6, curve(14.6)-3.0, 0]); c[2] = G(c[0], c[1])+.62; M = rot(.5, .13, .20)
    for i in range(7): box(P, 'Timber', c+M@np.array([0, -.62+i*.205, 0]), (2.5+R.normal()*.05, .19, .05), M, 4, .006, along=0, moss=.15*R.random())
    for s in (-1, 1): 
        for k in range(2): box(P, 'Timber', c+M@np.array([0, s*.75, .16+k*.23]), (2.45, .045, .2), M, 4, .008, along=0)
        for x in (-1.1, 0, 1.1): beam(P, c+M@np.array([x, s*.79, -.1]), c+M@np.array([x, s*.81, .55]), .07)
        beam(P, c+M@np.array([1.2, s*.45, 0]), c+M@np.array([2.9, s*.36, -.32]), .09, 4)
    def wheel(p, Q, r=.62):
        a = np.linspace(0, 2*PI, 21); tube(P, 'Timber', [p+Q@np.array([math.cos(t)*r, 0, math.sin(t)*r]) for t in a], [.055]*21, 6, scale=2); tube(P, 'Timber', [p+Q@np.array([0, -.13, 0]), p+Q@np.array([0, .13, 0])], [.10, .10], 8); [beam(P, p, p+Q@np.array([math.cos(t)*r, 0, math.sin(t)*r]), .05) for t in np.linspace(0, 2*PI, 10, endpoint=False)]
    wheel(c+M@np.array([-.3, .98, -.05]), M); q = c+np.array([-1.6, .55, 0]); q[2] = G(q[0], q[1])+.09; wheel(q, rot(.4, 0, 1.45)); SOLID.append((*c, 2.6, 1.7, 1.3, .5))
    # barrels, crates, sacks, chopping block by the house
    def barrel(x, y, lying=False, s=1.):
        import props3; k_ = P.mark(); z = G(x, y); t = np.linspace(-1, 1, 7); rr = .29*(1-.22*t*t)*s; Q = rot(R.uniform(0, 6), 0, PI/2 if lying else R.normal()*.03); c = np.array([x, y, z+(.27*s if lying else .42*s)])
        for i in range(14): a0, a1 = i*2*PI/14+.012, (i+1)*2*PI/14-.012; V = [c+Q@np.array([math.cos(a)*r*k, math.sin(a)*r*k, h*.43*s]) for h, r in zip(t, rr) for a, k in ((a0, 1), ((a0+a1)/2, 1.02), (a1, 1))]; F = [(j*3+q, j*3+q+1, j*3+q+4, j*3+q+3) for j in range(6) for q in (0, 1)]; u0 = R.uniform(0, 5, 2); U = [(u0[0]+(k % 3)*.06, u0[1]+(k//3)*.14) for f in F for k in f]; g, I = fix(np.array(V), F, c); P.add('Timber', V, g, [U[k] for k in I], .1, .2+R.random()*.4)
        for h in (-.62, .62, -.93, .93): r = .29*(1-.22*h*h)*s+.008; a = np.linspace(0, 2*PI, 17); tube(P, 'Iron', [c+Q@np.array([math.cos(q)*r, math.sin(q)*r, h*.43*s]) for q in a], [.014]*17, 4)
        a = np.linspace(0, 2*PI, 14, endpoint=False); V = [c+Q@np.array([math.cos(q)*.23*s, math.sin(q)*.23*s, .38*s]) for q in a]; P.add('Timber', V, [tuple(range(14))], [(math.cos(q)*.3, math.sin(q)*.3) for q in a], 0, .1, .5); P.back(k_); props3.barrel(P, (x, y, z), s, lying=lying); SOLID.append((x, y, z+.4, .6, .6, 1.2, 0))
    def crate(x, y, s, yaw, z0=0.):
        import props3; k_ = P.mark(); z = G(x, y)+z0+s*.42; M = rot(yaw, R.normal()*.02, R.normal()*.02); c = np.array([x, y, z])
        for ax in range(2):
            for sg in (-1, 1): 
                for i in range(3): box(P, 'Timber', c+M@(rot(ax*PI/2)@np.array([sg*s*.47, 0, (i-1)*s*.27])), (.03, s*.97, s*.25), M@rot(ax*PI/2), 2, .003, along=1)
                [box(P, 'Timber', c+M@(rot(ax*PI/2)@np.array([sg*s*.50, q*s*.42, 0])), (.03, .09, s*.86), M@rot(ax*PI/2), 1, along=2) for q in (-1, 1)]
        [box(P, 'Timber', c+M@np.array([0, (i-1.5)*s*.25, s*.42]), (s*.98, s*.235, .03), M, 2, .003, along=0) for i in range(4)]; P.back(k_); props3.crate(P, (x, y, z-s*.42), s, yaw); SOLID.append((x, y, z, s, s, s, yaw))
    hx, hy = HOUSE['at'][:2]; barrel(hx+2.6, hy-3.25); barrel(hx+3.25, hy-3.0, s=.9); barrel(hx+3.0, hy-3.95, True, .85); crate(hx+1.55, hy-3.15, .62, .1); crate(hx+1.50, hy-3.12, .45, .5, .54); crate(hx-3.3, hy-3.1, .55, -.3)
    import props3; k_ = P.mark(); c = np.array([5.2, 3.6]); z = G(*c); tube(P, 'Bark', [(*c, z-.1), (*c, z+.42)], [.30, .27], 12, scale=1); box(P, 'Timber', (c[0]+.28, c[1]-.10, z+.72), (.75, .045, .045), rot(.4, .75), 3, .004); box(P, 'Iron', (c[0]+.04, c[1]-.20, z+.47), (.20, .025, .13), rot(.4, .75)); SOLID.append((*c, z+.3, .6, .6, .8, 0))
    for i in range(16): a, r = R.uniform(0, 6.28), R.uniform(.45, 1.3); p = np.array([c[0]+math.cos(a)*r, c[1]+math.sin(a)*r]); d = rot(R.uniform(0, 6))@np.array([.19, 0, 0]); q = np.array([*p, G(*p)+.07]); tube(P, 'Bark', [q-d, q+d], [.075, .07], 5)
    P.back(k_); props3.stump(P, (*c, z), .42, .28); props3.axe(P, (c[0]+.05, c[1]-.04, z+.42), .5); d_ = props3.dice(c, 20) # wood being split, and where it fell
    for i in range(15): a, r = d_.uniform(0, 6.28), d_.uniform(.46, 1.25); p = c+np.array([math.cos(a), math.sin(a)])*r; props3.split_log(P, (*p, G(*p)+.05), d_.uniform(.36, .44), d_.uniform(.07, .10), rot(d_.uniform(0, 6))@np.array([1., 0, d_.normal()*.08]), d_)
    for i in range(5): x, y = hx-1.9+i*.0+R.uniform(-.5, .5), hy-3.3+R.uniform(-.5, .1); rock(P, (x, y, G(x, y)+.17), (.62, .42, .36), .25, sub=3, mat='Cloth', rough=.6) if 0 else None
    # the old graves, moved together into the walled yard between the wayside cross and the tavern: the cottage stands where they were
    for i, (x, y) in enumerate([(1.30, 8.95), (2.22, 8.7), (1.36, 10.75), (2.26, 10.6), (1.28, 12.3), (2.2, 12.2)]): SOLID.append((x, y, G(x, y)+.4, .6, .3, 1.2, 0)); z = G(x, y); Q = rot(-1.5+R.normal()*.15, 0, 0)@rot(0, R.normal()*.13, R.normal()*.10); rock(P, np.array([x, y, z+.38]), (.17, .56, 1.15), .72, Q, 3, moss=.7, rough=.8); rock(P, (x-.1, y-.9, z+.02), (.9, 1.7, .3), .35, rot(.1), 2, mat='Stone', moss=1., shade=.6)
    # a post with a lantern at the bend
    x, y = 13.4, curve(13.4)+1.9; z = G(x, y); beam(P, (x, y, z-.2), (x+.05, y-.05, z+2.7), .15, 5); beam(P, (x+.05, y, z+2.5), (x-.05, y-.75, z+2.62), .09, 3); lantern(P, (x-.04, y-.66, z+2.25), 1.25); LIGHTS.append((x-.04, y-.75, z+2.1, 'lantern')); SOLID.append((x, y, z+1.2, .3, .3, 2.6, 0))
    return P.done()
def pads(x, y, z):
    for a, b, l, d, yaw, h in PADS: dx, dy, c, s = x-a, y-b, math.cos(yaw), math.sin(yaw); z = np.where((np.abs(dx*c+dy*s) < l) & (np.abs(-dx*s+dy*c) < d), np.minimum(z, h), z)
    return z
def terrain():
    P = Pile('Ground'); nx, ny = 460, 380; x, y = np.meshgrid(np.linspace(-16, 38, nx+1), np.linspace(-20, 25, ny+1)); z = ground(x, y); d, lane, yard = parts(x, y); s = y-curve(x); V = np.c_[x.ravel(), y.ravel(), pads(x, y, z).ravel()]; F = [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]; U = V[np.array(F).ravel()][:, :2]
    mud = np.clip(np.maximum(lane, yard*.9)-.35*np.exp(-(s/.28)**2)*lane*fbm(x*.9, y*.9, 2)*1.6, 0, 1); cob = np.clip(1.5*yard*smooth(.40, .62, fbm(x*.33+4, y*.33, 1))+.95*lane*smooth(.50, .66, fbm(x*.27+9, y*.35, 0)), 0, 1); wet = np.clip(np.exp(-((np.abs(s)-.72)/.24)**2)*lane*smooth(.35, .6, noise(x*.5, y*.15, 3))*1.2+.35*lane+.2*yard*smooth(.5, .7, fbm(x*.6, y*.6, 6)), 0, .78); wet = np.maximum(wet, puddle(x, y)); mud = np.maximum(mud, puddle(x, y)*.8); cob = np.maximum(cob, PAVE(x, y)) if PAVE else cob; cob = cob*(1-.55*puddle(x, y)); surface_map(mud, cob, x, y)
    P.add('Ground', V, F, U, wet.ravel(), 0., mud.ravel()); P.b['Ground'][3][0][:, 1] = cob.ravel(); return P.done()
def surface_map(mud, cob, x, y):
    """What the ground is made of, every 20 cm, for blood, fire and feet: 0 earth, 1 leaves, 2 stone, 4 water."""
    step = 2; w = puddle(x, y); lit = mud*1.7-.35 < .42; k = np.where(lit, 1, 0); k = np.where(cob*1.5+.35-.95 > .12, 2, k); k = np.where(w > .55, 4, k); X0, Y0, D, NX, NY = -14., -18., .2, 250, 205; gx, gy = np.meshgrid(X0+(np.arange(NX)+.5)*D, Y0+(np.arange(NY)+.5)*D); i = np.clip(((gx+16)/54*(x.shape[1]-1)).round().astype(int), 0, x.shape[1]-1); j = np.clip(((gy+20)/45*(x.shape[0]-1)).round().astype(int), 0, x.shape[0]-1)
    PLACE['surface'] = dict(corner=[X0*100, Y0*100], square=D*100, columns=NX, squares=''.join(map(str, k[j, i].ravel())))
def fern(name, seed, n=9, L0=.62):
    global R; keep, R = R, np.random.default_rng(seed); P = Pile(name)
    for i in range(n):
        a = i*6.283/n+R.normal()*.3; L = L0*R.uniform(.65, 1.15); up = R.uniform(.45, 1.0); m = 11; t = np.linspace(0, 1, m); d = np.array([math.cos(a), math.sin(a)]); s_ = np.array([-d[1], d[0]]); r = L*t*(1-.12*t); z = L*up*(1.25*t-1.15*t*t)+.02; rnd = R.random(); wilt = R.uniform(0, .5)
        for k in range(1, m):
            w = L*.30*math.sin(min(1., (1.08-t[k])*1.25)*1.57)*R.uniform(.8, 1.1); wide = L/m*.44; c = np.array([*(d*r[k]), z[k]])
            for q in (-1, 1): e = c+np.array([*(s_*q*w+d*w*.35), -w*(.25+wilt)]); f = np.array([*(d*wide), 0]); mid = (c+e)/2+[0, 0, w*.10]; V = [c-f*.7, c+f*.7, mid+f, mid-f, e]; F = [(0, 1, 2, 3), (3, 2, 4)]; h = float(np.clip(.35+.65*t[k], 0, 1)); P.add('Fern', V, F, [(0, 0)]*7, 0, float(np.clip(rnd+R.normal()*.12, 0, 1)), np.array([h*.75, h*.75, h, h, h]))
    R = keep; return P.done()
def herb(name, seed, n=30):
    global R; keep, R = R, np.random.default_rng(seed); P = Pile(name)
    for i in range(n):
        a, r = R.uniform(0, 6.283), abs(R.normal())*.13; L = R.uniform(.035, .075); b = R.uniform(0, 6.283); d = np.array([math.cos(b), math.sin(b)]); s_ = np.array([-d[1], d[0]])*L*.42; z = R.uniform(.025, .11)*max(.35, 1-r*2.2); tilt = R.uniform(-.2, .75)*L; c = np.array([math.cos(a)*r, math.sin(a)*r]); V = [(*c, z), (*(c+d*L*.45+s_), z+tilt*.6+L*.10), (*(c+d*L*.5), z+tilt*.45), (*(c+d*L*.45-s_), z+tilt*.6+L*.10), (*(c+d*L*1.05), z+tilt*.55)]; h = .45+.55*min(1, z/.09); P.add('Herb', V, [(0, 2, 1), (0, 3, 2), (1, 2, 4), (2, 3, 4)], [(0, 0)]*12, 0, R.random(), np.array([h*.45, h, h*.7, h, h]))
    R = keep; return P.done()
def bramble(name, seed):
    global R; keep, R = R, np.random.default_rng(seed); P = Pile(name)
    for i in range(9):
        a = R.uniform(0, 6.283); L = R.uniform(.6, 1.35); t = np.linspace(0, 1, 8); b = a+R.normal()*.8*t; x = np.cumsum(np.cos(b))*L/8; y = np.cumsum(np.sin(b))*L/8; z = L*.62*np.sin(t*2.5)*R.uniform(.5, 1)+.01; pts = np.c_[x, y, z]; tube(P, 'Bark', pts, .009*(1.25-t), 4, rnd=.2, scale=2)
        for k in range(1, 8):
            for q in range(2):
                if R.random() < .35: continue
                l = R.uniform(.04, .075); w = R.uniform(0, 6.283); d = np.array([math.cos(w), math.sin(w), R.uniform(-.6, .3)])*l; s_ = np.array([-d[1], d[0], 0])*.42; p = pts[k]; P.add('Herb', [p, p+d*.5+s_, p+d*.5-[0, 0, l*.1], p+d*.5-s_, p+d*1.1], [(0, 2, 1), (0, 3, 2), (1, 2, 4), (2, 3, 4)], [(0, 0)]*12, 0, R.random()**.5, np.full(5, .9))
    R = keep; return P.done()
def twigs(name, seed):
    global R; keep, R = R, np.random.default_rng(seed); P = Pile(name)
    for i in range(8): L = R.uniform(.12, .62); a = R.uniform(0, 6.283); t = np.linspace(0, 1, 5); b = a+np.cumsum(R.normal(size=5)*.22); c = np.c_[np.cumsum(np.cos(b)), np.cumsum(np.sin(b))]*L/5+R.normal(size=2)*.22; r = L*.016+.003; tube(P, 'Bark', np.c_[c, np.full(5, r*1.1+R.uniform(0, .02))+t*R.uniform(0, .05)], r*(1.1-.6*t), 4, moss=.3*R.random(), scale=2)
    R = keep; return P.done()
def log(name, seed):
    global R; keep, R = R, np.random.default_rng(seed); P = Pile(name); t = np.linspace(-1, 1, 12); pts = np.c_[t*1.65, .10*np.sin(t*2.1), .20+.03*np.sin(t*5)]; rad = .23*(1-.16*t)*(1+R.normal(size=12)*.035); tube(P, 'Bark', pts, rad, 14, moss=.85, rnd=.3, scale=1)
    for sg in (0, -1): c = pts[sg]; a = np.linspace(0, 2*PI, 14, endpoint=False); V = [c+np.array([.05*R.normal(), math.cos(q)*rad[sg]*.97, math.sin(q)*rad[sg]*.97]) for q in a]+[c+[(.14 if sg == 0 else -.14), 0, 0]]; F = [((i+1) % 14, i, 14) if sg == 0 else (i, (i+1) % 14, 14) for i in range(14)]; P.add('Timber', V, F, [(V[i][1]*2, V[i][2]*2) for f in F for i in f], 0, .1, np.r_[np.full(14, .9), .25])
    for x, a in ((-.7, .9), (.35, -.7), (.9, .4)): d = np.array([.35, math.sin(a), math.cos(a)]); p = np.array([x, 0, .25]); L = R.uniform(.25, .75); tube(P, 'Bark', [p, p+d*L*.5, p+d*L+[0, 0, .05]], [.07, .05, .028], 6, moss=.4)
    for i in range(16):  # shelves of fungus
        x = R.uniform(-1.3, 1.2); q = R.uniform(.5, 1.5)*(1 if R.random() < .5 else -1); c = np.array([x, math.sin(q)*.225, .20+math.cos(q)*.225]); r = R.uniform(.03, .08); a = np.linspace(-1.5, 1.5, 7)+(PI/2 if q > 0 else -PI/2); V = [c]+[c+np.array([math.cos(u)*r, math.sin(u)*r, .012]) for u in a]+[c+np.array([math.cos(u)*r*.9, math.sin(u)*r*.9, -.012]) for u in a]; F = [(0, k, k+1) for k in range(1, 7)]+[(k, k+7, k+8, k+1) for k in range(1, 7)]; P.add('Plaster', V, F, [(0, 0)]*(18+24), 0, .4, np.r_[.5, np.full(7, .85), np.full(7, .4)])
    R = keep; return P.done()
def tree(name, seed, h=8., lean=.1):
    global R; keep, R = R, np.random.default_rng(seed); P = Pile(name)
    def grow(p, d, r, ln, lv):
        n = max(4, int(ln/.35)); pts, rad = [p], [r]
        for i in range(n):
            d = d+R.normal(size=3)*(.10+.07*lv)+np.array([0, 0, .035 if lv else .05]); d /= np.linalg.norm(d); p = p+d*ln/n; t = (i+1)/n; pts.append(p); rad.append(r*(1-.62*t)*(1+.05*R.normal()))
            if lv < 4 and t > (.28 if lv == 0 else .2) and R.random() < (.62 if lv == 0 else .75): a = R.normal(size=3); a -= d*a@d; a /= np.linalg.norm(a); grow(p, d*.55+a*.85, rad[-1]*R.uniform(.45, .68), ln*R.uniform(.40, .62)*(1-.3*t), lv+1)
        if rad[0] > .004: tube(P, 'Bark', pts, rad, 11 if lv == 0 else 7 if lv == 1 else 5 if lv == 2 else 3, moss=.35 if lv == 0 else .1, scale=.8)
    grow(np.array([0, 0, -.3]), np.array([lean, lean*.5, 1.]), h*.034, h, 0)
    for i in range(7): a = i*.9+R.random()*.5; q = np.array([math.cos(a), math.sin(a), 0]); L = R.uniform(.7, 1.4); tube(P, 'Bark', [np.array([0, 0, .55]), q*h*.036+[0, 0, .22], q*L*.6+[0, 0, .05], q*L+[0, 0, -.12]], [h*.022, h*.017, h*.011, h*.004], 7, moss=.6, scale=.8)
    R = keep; return P.done()
def clump(name, seed, n, h, kind):
    global R; keep, R = R, np.random.default_rng(seed); P = Pile(name)
    for i in range(n):
        a, r = R.uniform(0, 6.28), abs(R.normal())*.085; L = h*R.uniform(.55, 1.2); w = R.uniform(.0035, .0075)*(1.3 if kind == 'wild' else 1); b = R.uniform(0, 6.28) if R.random() < .3 else a+R.normal()*.5; out = R.uniform(.15, 1.25); t = np.array([0, .3, .62, 1.]); d = np.array([math.cos(b), math.sin(b)]); s = np.array([-d[1], d[0]])*w; hz = L*out*t**1.7*.8; z = L*t*(1-.42*out*t*.9); c = np.c_[math.cos(a)*r+d[0]*hz, math.sin(a)*r+d[1]*hz, z]
        V = []; [V.extend([c[k]-[*(s*(1-.25*k)), 0], c[k]+[*(s*(1-.25*k)), 0]]) for k in range(3)]; V.append(c[3]); P.add('Grass', V, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)], [(0, 0)]*11, 0, R.random(), np.array([.0, .0, .55, .55, .9, .9, 1.]))
    R = keep; return P.done()
def litter_leaf(): 
    P = Pile('SM_L_LeafDrift'); import cv2; im = cv2.imread(TEX+'T_L_Leaf.png', -1); n, _, st, _ = cv2.connectedComponentsWithStats((im[..., 3] > 100).astype(np.uint8)); bx = [s[:4]/1024 for s in st[1:] if s[4] > 3500 and s[2] > s[3]*1.2]
    for i in range(26): x0, y0, w, h = bx[R.integers(len(bx))]; L = R.uniform(.05, .10); g = np.array([(x, y) for y in (-.5, .5) for x in (-.5, 0, .5)]); V = np.c_[g[:, 0]*L, g[:, 1]*L*h/w, L*.45*np.abs(g[:, 0])*R.uniform(0, 1.4)]@rot(R.uniform(0, 6), R.normal()*.3, R.normal()*.3).T+[*(R.normal(size=2)*.24), .02+R.random()*.02]; F = [(0, 1, 4, 3), (1, 2, 5, 4)]; P.add('Leaf', V, F, [(x0+(g[k, 0]+.5)*w, 1-(y0+(.5-g[k, 1])*h)) for f in F for k in f])
    return P.done()
def join(obs, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; len(obs) > 1 and bpy.ops.object.join(); obs[0].name = name; obs[0].data.name = name; return obs[0]
def scatter():
    """name -> list of (x, y, z, yaw, scale)"""
    def lay(name, n, ok, zoff=0., s=(.8, 1.3), box_=(-14, 36, -18, 23)):
        L = SCATTER.setdefault(name, []); 
        X, Y = R.uniform(box_[0], box_[1], n), R.uniform(box_[2], box_[3], n); d, lane, yard = parts(X, Y); w = np.maximum(lane, yard); f = ok(X, Y, w, np.abs(Y-curve(X))); hx, hy = HOUSE['at'][:2]; inside = (np.abs(X-hx+.5) < 4.9) & (np.abs(Y-hy) < 2.75); z = ground(X, Y)
        for i in np.nonzero((R.random(n) < f) & ~inside)[0]: L.append((round(float(X[i]), 3), round(float(Y[i]), 3), round(float(z[i]+zoff), 3), round(float(R.uniform(0, 6.283)), 3), round(float(R.uniform(*s)), 3)))
    edge = lambda w: np.exp(-((w-.25)/.22)**2)
    lay('SM_L_GrassA', 26000, lambda X, Y, w, d: (1-smooth(.12, .5, w))*np.clip(fbm(X*.35, Y*.35, 2)*2.6-.75, .04, 1)*.75, -.01, (.7, 1.35)); lay('SM_L_GrassB', 15000, lambda X, Y, w, d: (1-smooth(.1, .4, w))*np.clip(fbm(X*.30+7, Y*.30, 5)*3.2-1.25, .0, 1)*.8, -.01, (.8, 1.5)); lay('SM_L_GrassC', 9000, lambda X, Y, w, d: (1-smooth(.35, .8, w))*.30+edge(w)*.35, -.01, (.6, 1.2))
    lay('SM_L_GrassC', 9000, lambda X, Y, w, d: (1-smooth(.25, .6, w))*np.clip(fbm(X*.5+3, Y*.5, 7)*2.4-.7, 0, 1), -.01, (.8, 1.5))
    trunks = [(1.5, 6.8), (-5, 5.5), (5.2, -6.2), (-3.5, -6.5), (13.5, -6.), (20.5, -5.2), (25, 7.5), (15.3, 10.8), (4.5, 12.5), (22, 12.)]
    def shade(X, Y): return np.max([np.exp(-((X-a)**2+(Y-b)**2)/5.) for a, b in trunks], axis=0)
    lay('SM_L_Fern', 5200, lambda X, Y, w, d: (1-smooth(.02, .22, w))*np.clip(.75*shade(X, Y)+np.clip(fbm(X*.42+11, Y*.42, 1)*3.4-1.65, 0, .55), 0, .8)*.55, -.01, (.7, 1.3))
    lay('SM_L_Herb', 13000, lambda X, Y, w, d: (1-smooth(.30, .75, w))*np.clip(fbm(X*.6+2, Y*.6, 4)*3.0-1.05, .02, 1)*.62+edge(w)*.16, 0, (.7, 1.5))
    lay('SM_L_Bramble', 1500, lambda X, Y, w, d: (1-smooth(.02, .12, w))*np.clip(fbm(X*.25+20, Y*.25, 3)*4-2.15, 0, 1)*.32, -.02, (.7, 1.3))
    lay('SM_L_Twigs', 1500, lambda X, Y, w, d: .12+.42*shade(X, Y)+.10*edge(w), 0, (.8, 1.5))
    for x, y, a, s_ in ((1.6, -4.3, .5, 1.), (24.6, 13.2, 2.9, 1.1), (23.5, -3.4, -.35, .95), (-4.2, 3.9, 1.2, .85)): SCATTER.setdefault('SM_L_Log', []).append((x, y, round(G(x, y)-.03, 3), a, s_)); SOLID.append((x, y, G(x, y)+.2, 3.2*s_, .5, .7, a))
    lay('SM_L_LeafDrift', 4200, lambda X, Y, w, d: .35+.5*(fbm(X*.5, Y*.5, 3) > .55), 0, (.8, 1.3))
    lay('SM_L_StoneA', 900, lambda X, Y, w, d: .25*edge(w)+.05, -.02, (.4, 1.4)); lay('SM_L_StoneB', 900, lambda X, Y, w, d: .25*edge(w)+.05, -.02, (.4, 1.3)); lay('SM_L_StoneC', 500, lambda X, Y, w, d: .10*edge(w)+.03, -.05, (.5, 2.0))
    T_ = [(1.5, 6.8, 0), (-5, 5.5, 1), (5.2, -6.2, 2), (-3.5, -6.5, 0), (13.5, -6.0, 1), (20.5, -5.2, 0), (25, 7.5, 2), (15.3, 10.8, 1), (4.5, 12.5, 2), (22, 12, 0), (-8, 11, 2), (28, -3.8, 1), (10, -11, 0), (0, -11.5, 1), (18.5, -11, 2), (29, 13, 1), (31, 3.5, 0), (10, 15.5, 0), (-10, -3.8, 2)]
    for x, y, k in T_: SCATTER.setdefault('SM_L_Tree'+'ABC'[k], []).append((x, y, round(G(x, y), 3), round(float(R.uniform(0, 6.28)), 3), round(float(R.uniform(.85, 1.2)), 3))); SOLID.append((x, y, G(x, y)+1.5, .6, .6, 3.4, 0))
def build():
    kit = {}
    for n, s, c, h, k in (('SM_L_GrassA', 1, 95, .34, 'fine'), ('SM_L_GrassB', 2, 70, .55, 'wild'), ('SM_L_GrassC', 3, 45, .17, 'fine')): kit[n] = join(clump(n, s, c, h, k), n)
    for n, s, h in (('SM_L_TreeA', 11, 8.5), ('SM_L_TreeB', 23, 7.2), ('SM_L_TreeC', 38, 9.5)): kit[n] = join(tree(n, s, h), n)
    for n, z in (('SM_L_StoneA', (.24, .19, .13)), ('SM_L_StoneB', (.16, .13, .09)), ('SM_L_StoneC', (.52, .40, .30))): P = Pile(n); rock(P, (0, 0, z[2]*.28), z, .38, rot(0), 3 if n[-1] == 'C' else 2, moss=.5 if n[-1] == 'C' else .2, rnd=.6); kit[n] = join(P.done(), n)
    for n, f in (('SM_L_Fern', lambda n: fern(n, 5)), ('SM_L_Herb', lambda n: herb(n, 6)), ('SM_L_Bramble', lambda n: bramble(n, 7)), ('SM_L_Twigs', lambda n: twigs(n, 8)), ('SM_L_Log', lambda n: log(n, 9))): kit[n] = join(f(n), n)
    kit['SM_L_LeafDrift'] = join(litter_leaf(), 'SM_L_LeafDrift'); one = {'SM_L_Cottage': join(cottage(), 'SM_L_Cottage'), 'SM_L_Props': join(props(), 'SM_L_Props'), 'SM_L_Ground': terrain()[0]}; one['SM_L_Ground'].name = 'SM_L_Ground'; scatter(); return kit, one
if __name__ == '__main__':
    kit, one = build(); tri = lambda o: sum(len(p.vertices)-2 for p in o.data.polygons); print({n: tri(o) for n, o in {**kit, **one}.items()}); print({n: len(v) for n, v in SCATTER.items()}, 'scattered triangles', sum(tri(kit[n])*len(v) for n, v in SCATTER.items()))
    if sys.argv[1] == 'preview':
        for n, L in SCATTER.items():
            for x, y, z, a, s in L: o = bpy.data.objects.new(n, kit[n].data); o.location = (x, -y, z); o.rotation_euler = (0, 0, -a); o.scale = (s, s, s); S.collection.objects.link(o)
        for o in kit.values(): o.hide_render = True
        def lamp(kind, at, e, col, size): l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('l', l); o.location = (at[0], -at[1], at[2]); S.collection.objects.link(o); (setattr(l, 'angle', size) if kind == 'SUN' else setattr(l, 'shadow_soft_size', size)); return o
        from mathutils import Vector
        k = lamp('SUN', (0, 0, 9), 1.5, (.62, .74, 1.), .05); k.rotation_euler = Vector((-.62, .62, -.60)).to_track_quat('-Z', 'Y').to_euler()  # cold light from beyond the house, towards the viewer
        for x, y, z, kind in LIGHTS: lamp('POINT', (x, y, z), {'window': 230, 'lantern': 130, 'candle': 45}[kind], (1, .47, .16), .06)
        S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.20, .27, .40, 1); S.world.node_tree.nodes['Background'].inputs[1].default_value = .42
        cam = bpy.data.cameras.new('c'); cam.lens_unit = 'FOV'; cam.angle = math.radians(40); c = bpy.data.objects.new('c', cam); S.collection.objects.link(c); S.camera = c
        yaw, pitch, dist = math.radians(42), math.radians(-50), 19.; f = np.array([math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)]); at = np.array(eval(sys.argv[3]) if len(sys.argv) > 3 else (7., 1.6, .9)); p = at-f*dist; c.location = (p[0], -p[1], p[2]); c.rotation_euler = Vector((f[0], -f[1], f[2])).to_track_quat('-Z', 'Y').to_euler()
        S.render.engine = 'CYCLES'; S.cycles.samples = int(sys.argv[2]); S.cycles.use_denoising = True; S.cycles.max_bounces = 4; S.render.resolution_x, S.render.resolution_y = 1280, 720; S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = 1.0; S.render.image_settings.file_format = 'PNG'; S.render.filepath = '/tmp/lane.png'; bpy.ops.render.render(write_still=True)

    if sys.argv[1] == 'export':
        import shutil; from convert import fbx, centimetres
        os.makedirs(OUT+'Textures', exist_ok=True); w = bpy.data.worlds.new('w'); S.world = w; S.render.engine = 'CYCLES'; S.cycles.samples = 48
        w.light_settings.distance = 1.1
        for o in kit.values(): o.location.x -= 500  # out of the way while the shade is worked out
        for n in ('SM_L_Cottage', 'SM_L_Props', 'SM_L_Ground'):
            o = one[n]; me = o.data; a = me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a; me.attributes.active_color_name = 'AO'; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
            c = me.color_attributes['Color']; k = np.empty(len(me.vertices)*4, np.float32); q = k.copy(); c.data.foreach_get('color', k); me.color_attributes['AO'].data.foreach_get('color', q); k, q = k.reshape(-1, 4), q.reshape(-1, 4); print(n, 'shade', q[:, 0].mean())
            if n == 'SM_L_Ground': k[:, 3] = np.clip(q[:, 0], .15, 1)
            else: k[:, 0] *= np.clip(q[:, 0]*1.05, .12, 1)
            c.data.foreach_set('color', k.ravel()); me.color_attributes.remove(me.color_attributes['AO']); me.color_attributes.active_color = me.color_attributes['Color']
        for o in kit.values(): o.location.x += 500
        for n, o in {**kit, **one}.items(): centimetres(None, o); fbx([o], OUT+n+'.fbx')
        for f in os.listdir(TEX): shutil.copy(TEX+f, OUT+'Textures/'+f)
        cm = lambda p: [round(float(v)*100, 1) for v in p[:3]]; st = (-3., float(curve(-3.)))
        json.dump(dict(meshes=list(one), kit=list(kit), start=cm((*st, G(*st))), lights=[cm(l)+[l[3]] for l in LIGHTS], smoke=cm(PLACE['smoke']), surface=PLACE['surface'], solid=[cm(q)+[round(float(v)*100, 1) for v in q[3:6]]+[round(math.degrees(q[6]), 1)] for q in SOLID],
            film=[cm((x, y, G(x, y)+.95)) for x, y in [(3.4, float(curve(3.4))+.5), (8.2, 2.6), (12.2, float(curve(12.2))), (14.6, 1.6), (14.5, 6.0), (13.9, 9.4), (12.2, 9.6), (6.9, 10.1), (12.2, 9.6), (13.9, 9.4), (14.5, 6.0), (14.6, 1.8), (17.5, 1.2)]], arena=cm((17.5, 1.0, G(17.5, 1.0)+.95)), scatter={n: [[round(a*100, 1), round(b*100, 1), round(c*100, 1), round(math.degrees(d), 1), e] for a, b, c, d, e in L] for n, L in SCATTER.items()}), open(OUT+'layout.json', 'w')); print(sorted((f, os.path.getsize(OUT+f)//1000) for f in os.listdir(OUT) if f[-3:] in ('fbx', 'son')))
