"""The start menu: a knight filled with the void, on a mountain above Malachar's castle.
   Rendered once per light, so the game can pulse the void and flash the lightning live.
   python3 knight.py OUT WIDTH SAMPLES [part]"""
import bpy, sys, math, numpy as np
from mathutils import Vector, Matrix
OUT, WID, SPP = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); PART = sys.argv[4] if len(sys.argv) > 4 else 'all'
rnd = np.random.default_rng(11); U = rnd.uniform; TAU = math.tau; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
A = lambda *a: np.array(a, float)
G = rnd.uniform(-1, 1, 4096)
def vn(x, y=0., z=0.):
    x, y, z = np.broadcast_arrays(*[np.asarray(a, float) for a in (x, y, z)]); i, j, k = [np.floor(a).astype(int) for a in (x, y, z)]; f = [a - b for a, b in ((x, i), (y, j), (z, k))]; f = [t * t * (3 - 2 * t) for t in f]; h = lambda a, b, c: G[((i + a) * 73856093 ^ (j + b) * 19349663 ^ (k + c) * 83492791) & 4095]; m = lambda a, b, t: a + (b - a) * t
    return m(m(m(h(0,0,0), h(1,0,0), f[0]), m(h(0,1,0), h(1,1,0), f[0]), f[1]), m(m(h(0,0,1), h(1,0,1), f[0]), m(h(0,1,1), h(1,1,1), f[0]), f[1]), f[2])
def fbm(x, y=0., z=0., o=4): return sum(.5 ** (i + 1) * vn(np.asarray(x) * 2.03 ** i + i * 9.1, np.asarray(y) * 2.03 ** i, np.asarray(z) * 2.03 ** i) for i in range(o))
# ---------------------------------------------------------------- materials
def mat(name, base, rough, metal=0., bump=.0, bs=20., cracks=0., wear=0.):
    M = bpy.data.materials.new(name); M.use_nodes = True; N, L = M.node_tree.nodes, M.node_tree.links; b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; tc = N.new('ShaderNodeTexCoord')
    def noise(sc, det=8, ro=.6): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = ro; L.new(tc.outputs['Object'], n.inputs['Vector']); return n.outputs[0]
    def math_(op, a, v, c=None): m = N.new('ShaderNodeMath'); m.operation = op; m.use_clamp = op in ('MULTIPLY_ADD', 'SUBTRACT'); (L.new(a, m.inputs[0]) if hasattr(a, 'links') else setattr(m.inputs[0], 'default_value', a)); (L.new(v, m.inputs[1]) if hasattr(v, 'links') else setattr(m.inputs[1], 'default_value', v)); c is not None and setattr(m.inputs[2], 'default_value', c); return m.outputs[0]
    n1, n2 = noise(bs), noise(bs * .22, 6)
    if bump: h = math_('ADD', math_('MULTIPLY', n1, .5), n2); B = N.new('ShaderNodeBump'); B.inputs['Strength'].default_value = bump; B.inputs['Distance'].default_value = .02; L.new(h, B.inputs['Height']); L.new(B.outputs[0], b.inputs['Normal'])
    if metal: L.new(math_('MULTIPLY_ADD', n2, .55, rough - .27), b.inputs['Roughness'])
    if wear:
        g = N.new('ShaderNodeNewGeometry'); w = math_('MULTIPLY_ADD', g.outputs['Pointiness'], 16., -8.25); w = math_('MULTIPLY', w, math_('MULTIPLY_ADD', n1, 3., -.9)); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*base, 1); mx.inputs[7].default_value = (wear, wear * .94, wear * .9, 1); L.new(w, mx.inputs[0]); L.new(mx.outputs[2], b.inputs['Base Color'])
    if cracks:
        v = N.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = cracks; mp = N.new('ShaderNodeVectorMath'); mp.operation = 'ADD'; nn = N.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value = 7; nn.inputs['Detail'].default_value = 5; L.new(tc.outputs['Object'], nn.inputs['Vector']); sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs[3].default_value = .16; L.new(nn.outputs[1], sc.inputs[0]); L.new(tc.outputs['Object'], mp.inputs[0]); L.new(sc.outputs[0], mp.inputs[1]); L.new(mp.outputs[0], v.inputs['Vector'])
        line = math_('MULTIPLY_ADD', v.outputs[0], -60., 1.); where = math_('MULTIPLY_ADD', noise(1.7, 2), 9., -5.0); e = math_('MULTIPLY', line, where); b.inputs['Emission Color'].default_value = (.36, .07, 1., 1); L.new(math_('MULTIPLY', e, 11.), b.inputs['Emission Strength'])
    return M
def metal(name, base, rough, rust=.5, cracks=0., mud=0.):
    """Beaten steel: dents, long scratches, pitting, rust where water sits, bright worn edges, ash on top and mud below."""
    M = bpy.data.materials.new(name); M.use_nodes = True; N, L = M.node_tree.nodes, M.node_tree.links; b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord').outputs['Object']; geo = N.new('ShaderNodeNewGeometry')
    def m(op, *a, clamp=False):
        q = N.new('ShaderNodeMath'); q.operation = op; q.use_clamp = clamp
        for k, v in enumerate(a): L.new(v, q.inputs[k]) if hasattr(v, 'links') else setattr(q.inputs[k], 'default_value', v)
        return q.outputs[0]
    def noise(sc, det=6, ro=.6, vec=None, dist=0.): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = ro; n.inputs['Distortion'].default_value = dist; L.new(vec or tc, n.inputs['Vector']); return n.outputs[0]
    def stretch(rx, ry, rz, sx, sy, sz): q = N.new('ShaderNodeMapping'); q.inputs[2].default_value = (rx, ry, rz); q.inputs[3].default_value = (sx, sy, sz); L.new(tc, q.inputs[0]); return q.outputs[0]
    step = lambda v, a, b_: m('DIVIDE', m('SUBTRACT', v, a), b_ - a, clamp=True); mix = lambda f, a, b_: (lambda q: (setattr(q, 'data_type', 'RGBA'), L.new(f, q.inputs[0]), [L.new(v, q.inputs[k]) if hasattr(v, 'links') else setattr(q.inputs[k], 'default_value', (*v, 1)) for k, v in ((6, a), (7, b_))], q.outputs[2])[-1])(N.new('ShaderNodeMix'))
    dent, fine, pits, big = noise(5.5, 2, .4), noise(160, 4), noise(75, 3, .7), noise(3.1, 7, .65)
    scr = m('MAXIMUM', step(noise(9, 3, .6, stretch(.5, .3, .7, 30, 1.2, 30)), .60, .68), step(noise(8, 3, .6, stretch(-.4, .9, -.5, 26, 26, 1.1)), .62, .70)); pit = step(pits, .66, .74); edge = m('MULTIPLY', step(geo.outputs['Pointiness'], .515, .56), step(fine, .30, .62)); crev = step(geo.outputs['Pointiness'], .495, .455)
    ru = m('MULTIPLY', step(m('ADD', big, m('MULTIPLY', crev, .20)), .60 - .10 * rust, .72 - .06 * rust), step(fine, .25, .60)); ru = m('MULTIPLY', ru, rust, clamp=True); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0]); nz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], nz.inputs[0]); ash = m('MULTIPLY', step(nz.outputs[2], .35, .95), step(noise(14, 6, .7), .42, .66)); ash = m('MULTIPLY', ash, .45); md = m('MULTIPLY', step(sep.outputs[2], .62, .06), step(noise(11, 6, .7), .36, .58)); md = m('MULTIPLY', md, mud, clamp=True)
    col = mix(ru, base, (.105, .040, .018)); col = mix(scr, col, tuple(min(1, c * 3.2 + .05) for c in base)); col = mix(edge, col, (.50, .48, .46)); col = mix(ash, col, (.13, .115, .105)); col = mix(md, col, (.060, .042, .030)); L.new(col, b.inputs['Base Color']); dull = m('MAXIMUM', m('MAXIMUM', ru, ash), md); L.new(m('SUBTRACT', 1., m('MULTIPLY', dull, .92)), b.inputs['Metallic'])
    ro = m('ADD', rough, m('MULTIPLY', m('SUBTRACT', big, .5), .42)); ro = m('ADD', ro, m('MULTIPLY', pit, .22)); ro = m('SUBTRACT', ro, m('MULTIPLY', edge, .10)); ro = m('MAXIMUM', ro, m('MULTIPLY', dull, .86)); L.new(m('MINIMUM', m('MAXIMUM', ro, .14), .95), b.inputs['Roughness'])
    h = m('ADD', m('MULTIPLY', dent, .55), m('ADD', m('MULTIPLY', scr, -.035), m('ADD', m('MULTIPLY', pit, -.045), m('ADD', m('MULTIPLY', fine, .012), m('MULTIPLY', m('ADD', ru, md), m('MULTIPLY', fine, .10)))))); B = N.new('ShaderNodeBump'); B.inputs['Strength'].default_value = .55; B.inputs['Distance'].default_value = .022; L.new(h, B.inputs['Height']); L.new(B.outputs[0], b.inputs['Normal'])
    if cracks:
        v = N.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = cracks; nn = N.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value = 9; nn.inputs['Detail'].default_value = 7; L.new(tc, nn.inputs['Vector']); sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs[3].default_value = .20; L.new(nn.outputs[1], sc.inputs[0]); ad = N.new('ShaderNodeVectorMath'); L.new(tc, ad.inputs[0]); L.new(sc.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], v.inputs['Vector']); wh = step(noise(1.9, 2), .56, .70); line = m('MULTIPLY', step(v.outputs[0], .010, .001), wh); halo = m('MULTIPLY', step(v.outputs[0], .055, .0), wh); b.inputs['Emission Color'].default_value = (.34, .06, 1., 1); L.new(m('ADD', m('MULTIPLY', line, 9.), m('MULTIPLY', m('POWER', halo, 3.), .5)), b.inputs['Emission Strength'])
    return M
def mail():
    M = bpy.data.materials.new('mail'); M.use_nodes = True; N, L = M.node_tree.nodes, M.node_tree.links; b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord').outputs['Object']; v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 95; v.inputs['Randomness'].default_value = .12; L.new(tc, v.inputs['Vector']); B = N.new('ShaderNodeBump'); B.inputs['Strength'].default_value = 1.; B.inputs['Distance'].default_value = .006; r = N.new('ShaderNodeMath'); r.operation = 'PINGPONG'; r.inputs[1].default_value = .32; L.new(v.outputs[0], r.inputs[0]); L.new(r.outputs[0], B.inputs['Height']); L.new(B.outputs[0], b.inputs['Normal']); b.inputs['Base Color'].default_value = (.10, .095, .10, 1); b.inputs['Metallic'].default_value = 1.; b.inputs['Roughness'].default_value = .42; return M
def glow(name, col, e): M = bpy.data.materials.new(name); M.use_nodes = True; b = M.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = e; return M
IRON = metal('iron', (.034, .032, .038), .30, .45, 2.6, .9); PLAIN = metal('plain', (.046, .044, .049), .27, .75, 0, .9); STEEL = metal('steel', (.17, .17, .19), .20, .35, 0, .8); TRIM = metal('trim', (.16, .13, .10), .30, .6, 0, .9); MAIL = mail(); CLOTH = mat('cloth', (.026, .015, .024), .95, 0, .85, 95); LEATHER = mat('leather', (.030, .019, .013), .58, 0, .7, 60); ROCK = mat('rock', (.034, .030, .031), .80, 0, 1., 14); VOID = glow('void', (.34, .06, 1.), 7.); RUNE = glow('rune', (.34, .06, 1.), 4.5)
void_mats = [VOID, RUNE]
def mesh(V, F, m, solid=0., bevel=0., sub=0, smooth=True, mir=False):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(v) for v in np.asarray(V, float)], [], [tuple(int(i) for i in f) for f in F]); me.materials.append(m); me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth)); o = bpy.data.objects.new('o', me); S.collection.objects.link(o)
    if mir: q = o.modifiers.new('mi', 'MIRROR'); q.use_axis[0] = True; q.use_mirror_merge = False
    if solid: q = o.modifiers.new('so', 'SOLIDIFY'); q.thickness = solid; q.offset = 0
    if bevel: q = o.modifiers.new('be', 'BEVEL'); q.width = bevel; q.segments = 2; q.limit_method = 'ANGLE'; q.angle_limit = .6
    if sub: q = o.modifiers.new('su', 'SUBSURF'); q.levels = q.render_levels = sub
    return o
PI = math.pi
grid = lambda nu, nv: [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]
def shell(prof, t0, t1, m=IRON, n=33, keel=0., jag=0., teeth=0, solid=.014, c=(0, 0, 0), R=None, power=2., bevel=.004, mir=False, jagtop=0., vee=0., ridge=0., rim=.0048, rivets=0):
    """A curved plate. prof: (z, half width, half depth, forward). jag turns the lower edge into teeth."""
    pr = np.asarray(prof, float); k = max(10, len(pr) * 3); s = np.linspace(0, 1, len(pr)); z, rx, ry, fy = [np.interp(np.linspace(0, 1, k), s, pr[:, i]) for i in range(4)]; th = np.linspace(t0, t1, n); V = []
    for i in range(k):
        for t in th:
            cx, sy = math.sin(t), -math.cos(t); q = (abs(cx) ** power + abs(sy) ** power) ** (-1 / power); kk = 1 + keel * max(0, 1 - abs(t) / .42) ** 1.6; e = i / (k - 1); tooth = abs(((t - t0) / (t1 - t0) * teeth) % 1 - .5) * 2 if teeth else 0
            V.append((cx * q * rx[i], sy * q * ry[i] * kk - fy[i], z[i] + vee * abs(t) + ridge * max(0, 1 - abs(abs(t) - math.pi / 2) / .5) - jag * (1 - tooth) * max(0, e - .55) / .45 + jagtop * (1 - tooth) * max(0, .3 - e) / .3))
    V = np.array(V); V = V if R is None else V @ np.asarray(R).T; V = V + np.asarray(c)
    if bevel and rim:
        Q = V.reshape(k, n, 3); limb(Q[-1], [rim] * n, TRIM if m in (IRON, PLAIN) and teeth and jag > .05 else m, 7, k=n, mir=mir)
        if rivets:
            cc = Q.reshape(-1, 3).mean(0)
            for a in range(2, n - 2, rivets): p = Q[int(k * .74)][a]; q = p - cc; q[2] *= .2; q /= np.linalg.norm(q) + 1e-9; stud(p + q * (solid * .5 + .001), .0058, mir)
    return mesh(V, grid(k, n), m, solid, bevel, 0, True, mir)
def stud(p, r, mir=False): u = [(math.sin(a) * math.cos(t), math.sin(a) * math.sin(t), math.cos(a)) for a in np.linspace(0, PI, 7) for t in np.linspace(0, TAU, 10)]; mesh(np.array(u) * r + np.asarray(p), grid(7, 10), TRIM, mir=mir)
def spike(p, d, L, r, bend=(0, 0, 0), m=IRON, n=8, flat=.6, k=9, mir=False):
    d = np.asarray(d, float); d /= np.linalg.norm(d); b = np.asarray(bend, float); up = A(0, 0, 1) if abs(d[2]) < .9 else A(0, 1, 0); P = [np.asarray(p, float) + d * L * t + b * L * t * t for t in np.linspace(0, 1, k)]; V = []
    for i, q in enumerate(P):
        T = P[min(i + 1, k - 1)] - P[max(i - 1, 0)]; T /= np.linalg.norm(T); s = np.cross(T, up); s /= np.linalg.norm(s) + 1e-9; u = np.cross(s, T); rr = r * (1 - i / (k - 1)) ** .85 + .0008
        for a in range(n): t = a / n * TAU; V.append(q + (s * math.cos(t) * flat + u * math.sin(t)) * rr)
    F = [(i * n + a, i * n + (a + 1) % n, (i + 1) * n + (a + 1) % n, (i + 1) * n + a) for i in range(k - 1) for a in range(n)]; return mesh(V, F, m, mir=mir, smooth=False if n < 6 else True)
def limb(P, R, m=IRON, n=20, flat=1., lames=0, mir=False, sub=0, k=0):
    P = np.asarray(P, float); k = k or max(8, 6 * len(P)); t = np.linspace(0, len(P) - 1, k); Q = np.stack([np.interp(t, range(len(P)), P[:, i]) for i in range(3)], 1); r = np.interp(t, range(len(P)), R); V = []
    for i in range(k):
        T = Q[min(i + 1, k - 1)] - Q[max(i - 1, 0)]; T /= np.linalg.norm(T) + 1e-9; s = np.cross(T, (0, 1, 0)); s /= np.linalg.norm(s) + 1e-9; u = np.cross(s, T); lr = r[i] * (1 + (.07 * (1 - ((i / k * lames) % 1)) if lames else 0))
        for a in range(n): h = a / n * TAU; V.append(Q[i] + (s * math.cos(h) + u * math.sin(h) * flat) * lr)
    F = [(i * n + a, (i + 1) * n + a, (i + 1) * n + (a + 1) % n, i * n + (a + 1) % n) for i in range(k - 1) for a in range(n)] + [tuple(range(n))[::-1], tuple((k - 1) * n + a for a in range(n))]; return mesh(V, F, m, mir=mir, bevel=.003 if lames else 0)
def rot(rx=0, ry=0, rz=0): return np.array(Matrix.Rotation(rz, 3, 'Z') @ Matrix.Rotation(ry, 3, 'Y') @ Matrix.Rotation(rx, 3, 'X'))
if PART in ('all', 'knight'):
    # ================================================================ the knight, facing -Y
    PI = math.pi
    shell([(1.62, .16, .13, 0), (1.56, .23, .17, .01), (1.44, .275, .20, .025), (1.32, .27, .205, .03), (1.22, .235, .18, .02)], -PI, PI, n=65, keel=.16, power=2.3)
    shell([(1.40, .24, .222, .03), (1.28, .262, .23, .035), (1.17, .232, .205, .02), (1.12, .215, .19, .01)], -1.9, 1.9, n=49, keel=.20, jag=-.10, teeth=7, power=2.2, jagtop=.07, rivets=6)
    for i, (z, w) in enumerate(((1.15, .225), (1.07, .245), (.99, .27), (.90, .30))): shell([(z + .06, w - .02, w * .80, 0), (z, w + .005, w * .86, 0), (z - .07, w + .03, w * .92, 0)], -PI, PI, n=81, jag=.030, teeth=14, keel=.07, m=PLAIN if i % 2 else IRON, rivets=5)
    shell([(1.60, .17, .15, .0), (1.68, .150, .145, .0), (1.78, .185, .18, .01)][::-1], -PI, PI, n=73, jag=0, teeth=11, jagtop=.10, m=PLAIN)  # collar
    # shoulders: four overlapping plates each side, the last one torn into teeth, and horns
    for i in range(5):  # outermost plate last underneath: each one shows only its lower lip
        r = .118 + .026 * i; zt = .175 - .066 * i; shell([(zt + .055, .012 if i == 0 else r * .80, .012 if i == 0 else r * .78, 0), (zt + .035, r * .72 if i == 0 else r * .92, r * .70 if i == 0 else r * .9, 0), (zt - .010, r * 1.06, r * 1.02, 0), (zt - .062, r * 1.20, r * 1.12, 0)], -PI, PI, n=65, jag=.028 + .012 * i, teeth=9 + 2 * i, c=(.345 + .020 * i, 0, 1.50), R=rot(0, .50, 0), mir=True, rivets=6, m=IRON if i % 2 == 0 else PLAIN, solid=.012, power=1.75, ridge=.030)
    limb([(.35, 0, 1.49), (.44, 0, 1.44)], [.125, .11], PLAIN, mir=True)
    for (p, d, L, r, b) in (((.40, .02, 1.66), (.55, .05, 1.), .44, .036, (-.32, .02, .10)), ((.47, -.05, 1.60), (.9, -.12, .75), .33, .031, (-.22, 0, .22)), ((.50, .08, 1.56), (1., .22, .45), .27, .028, (-.15, .05, .28)), ((.30, .05, 1.68), (.12, .10, 1.), .30, .030, (-.14, .02, 0))): spike(p, d, L, r, b, mir=True, m=PLAIN)
    # helm: tall, closed, split by a narrow burning slit; around the crown, a broken ring of iron
    hc = A(0, -.01, 1.90); Rh = rot(.10, 0, -.12)
    H = lambda *a, **k: shell(*a, c=hc, R=Rh, **k)
    H([(.235, .012, .012, 0), (.215, .060, .075, 0), (.150, .108, .130, 0), (.05, .124, .148, 0), (-.05, .120, .143, 0), (-.13, .104, .122, .0)], -PI, PI, n=65, power=2.1)
    H([(.13, .110, .146, .012), (.07, .127, .168, .016), (.006, .132, .176, .018)], -1.55, 1.55, n=41, keel=.16, solid=.012, vee=.022)
    H([(-.016, .130, .176, .018), (-.07, .122, .182, .022), (-.14, .098, .170, .022), (-.215, .050, .140, .02)], -1.45, 1.45, n=61, keel=.26, jag=.05, teeth=5, solid=.012, vee=.022)
    H([(.000, .1225, .163, .016), (-.0105, .1225, .163, .016)], -.66, .66, n=33, m=VOID, solid=.002, bevel=0, vee=.022)
    for s in (-1, 1):
        for i in range(3): p = Rh @ A(s * (.022 + i * .017), -.216 + i * .010, -.085 - i * .004) + hc; spike(p + A(0, .004, .035), (0, -.02, -1), .060 - .008 * i, .0030, m=VOID, n=6)
    for i in range(15):
        a = -2.55 + i * 5.1 / 14
        if i in (4, 11): continue
        d = A(math.sin(a), 0, math.cos(a)); L = (.20 + .15 * (i % 2) + .10 * math.exp(-(a / .5) ** 2)) * (.55 if abs(a) > 2.2 else 1); p = Rh @ (d * A(.205, 0, .235) + A(0, .10, .06)) + hc; spike(p - (Rh @ d) * .03, Rh @ (d + A(0, .22, 0)), L, .026, (0, .12, 0), m=IRON, n=4, flat=.42)
    ring = [Rh @ (A(math.sin(a) * .208, .10, math.cos(a) * .238 + .06)) + hc for a in np.linspace(-2.5, 2.5, 60)]
    for a, b in ((0, 21), (24, 47), (49, 60)): limb(ring[a:b][::2], [.017] * len(ring[a:b][::2]), PLAIN, 8, .7)
    for s in (-1, 1): spike(Rh @ A(s * .11, .02, .02) + hc, (s * .8, .5, .35), .16, .024, (0, .2, .4), n=5)
    # arms: right hand on the pommel, left hand open with the void in it
    Rsh, Rel, Rwr = A(-.36, 0, 1.46), A(-.585, -.13, 1.235), A(-.645, -.36, 1.335); Lsh, Lel, Lwr = A(.36, 0, 1.46), A(.545, .03, 1.16), A(.56, -.27, 1.01)
    for a, b, c in ((Rsh, Rel, Rwr), (Lsh, Lel, Lwr)):
        limb([a, (a + b) / 2, b], [.088, .082, .066], PLAIN, lames=5); limb([b, b * .55 + c * .45, c], [.070, .080, .056], IRON, lames=4); n_ = b - (a + c) / 2; spike(b, n_, .24, .046, (0, 0, .25), m=PLAIN); limb([b - A(0, 0, .05), b + A(0, 0, .05)], [.082, .082], IRON); d = c - b; limb([b + d * .62, b + d * .98], [.074, .112], PLAIN, flat=.85)
        for k in range(3): spike(b + d * (.45 + .17 * k) + n_ / np.linalg.norm(n_) * .05, n_ * 1.2 - d * .8, .11, .016, m=IRON, n=5)
    def fist(c, fwd, side, down, curl):
        fwd, side, down = [np.asarray(v, float) / np.linalg.norm(v) for v in (fwd, side, down)]; limb([c, c + fwd * .055, c + fwd * .10], [.048, .056, .048], IRON, 12, .72)
        for i in range(4):
            q = c + fwd * .095 + side * (i - 1.5) * .025; P = [q]; d = fwd.copy()
            for L, a in ((.042, curl), (.034, curl), (.028, curl)): cc, ss = math.cos(a), math.sin(a); d = d * cc + down * ss; d /= np.linalg.norm(d); P.append(P[-1] + d * L)
            limb(P, [.0155, .015, .013, .006], PLAIN, 8, lames=3)
        limb([c + fwd * .04 - side * .05, c + fwd * .075 - side * .078 + down * .025, c + fwd * .105 - side * .06 + down * .055], [.018, .015, .007], PLAIN, 8)
    fist(Rwr + A(0, -.01, .01), (-.10, -1, -.20), (1, 0, 0), (0, -.1, -1), .85); fist(Lwr, (.05, -1, -.12), (1, 0, .15), (0, .05, 1), .42)
    # legs
    for s, hip, kn, an in ((-1, A(-.145, 0, .93), A(-.215, -.09, .52), A(-.245, .02, .10)), (1, A(.145, 0, .93), A(.235, -.03, .52), A(.285, .09, .13))):
        limb([hip, (hip + kn) / 2, kn], [.128, .120, .082], IRON, lames=4); limb([kn, kn * .62 + an * .38, an], [.080, .098, .060], IRON, lames=3); limb([kn - A(0, 0, .07), kn, kn + A(0, 0, .08)], [.085, .104, .088], PLAIN); spike(kn + A(0, -.07, .02), (s * .18, -1, .35), .20, .040, (0, 0, .35), m=PLAIN); 
        for k in range(3): spike(kn + (an - kn) * (.22 + .22 * k) + A(0, -.085, 0), (0, -1, .7), .085, .017, m=PLAIN, n=5)
        an = an + A(0, 0, -.01); toe = an + A(s * .06, -.25, -.058); limb([an + A(0, .075, -.045), an + A(s * .01, -.05, -.040), an + A(s * .035, -.15, -.050), toe], [.060, .070, .056, .030], PLAIN, flat=.80, lames=4); spike(toe + A(0, .02, 0), (s * .1, -1, .15), .12, .030, (0, 0, .3), m=IRON)
        for i in range(3): shell([(.0, .12, .13, 0), (-.10, .135, .145, 0), (-.17, .14, .15, 0)], -1.25, 1.25, n=25, keel=.12, jag=.06, teeth=3, c=(s * (.150 + .012 * i), -.035 - .006 * i, .96 - i * .115), R=rot(0, -s * .10, s * .35), m=IRON if i % 2 else PLAIN)
    shell([(1.56, .20, .15, 0), (1.30, .232, .175, .01), (1.06, .205, .165, 0), (.90, .235, .19, 0), (.74, .27, .22, 0)], -PI, PI, n=65, m=MAIL, solid=.004, rim=0, jag=.03, teeth=22)
    for a, b in ((Rsh, Rel), (Lsh, Lel)): limb([a * .92 + b * .08, b], [.084, .064], MAIL); limb([b - (b - a) * .10, b + A(0, -.02, -.03)], [.066, .064], MAIL)
    for s in (-1, 1): limb([A(s * .145, 0, .90), A(s * .205, -.05, .60)], [.122, .092], MAIL); limb([A(s * .10, -.215, 1.60), A(s * .17, -.245, 1.44), A(s * .19, -.235, 1.30)], [.013, .015, .013], LEATHER, 8, .45)
    shell([(1.095, .238, .205, .01), (1.045, .246, .212, .01)], -PI, PI, n=65, m=LEATHER, solid=.012, rivets=4); shell([(1.10, .05, .02, .222), (1.04, .05, .02, .222)], -1.4, 1.4, n=17, m=TRIM, solid=.010)
    for x in (-.17, .15): limb([(x, -.215, 1.06), (x * 1.15, -.255, .90), (x * 1.2, -.262, .74)], [.012, .015, .010], LEATHER, 8, .45)
    # hanging cloth and the cloak, torn and blown toward the right
    def cloth(f, nu, nv, torn, m=CLOTH, seed=0.):
        V = np.array([f(u, v) for u in np.linspace(-1, 1, nu) for v in np.linspace(0, 1, nv)]); F = grid(nu, nv); uv = [(u, v) for u in np.linspace(-1, 1, nu) for v in np.linspace(0, 1, nv)]
        keep = [q for q in F if (lambda u, v: v + abs(float(fbm(u * 3.2 + seed, v * 1.1, 2., 4))) * 1.5 * v + (.10 * abs(math.sin(u * 17 + seed)) * v) < 1.12 and not (float(fbm(u * 2.4 + seed + 5, v * 3.2, 7., 3)) > torn and v > .32))(*np.mean([uv[i] for i in q], 0))]; return mesh(V, keep, m, .004, sub=1)
    def cape(u, v): w = .30 + .52 * v ** .8; fold = .085 * math.sin(u * 9.5 + v * 1.6) * (.25 + v) + .034 * math.sin(u * 21 + 1 + v * 2.5) * (.3 + v) + .016 * float(vn(u * 14, v * 5., 3.)) + .010 * float(vn(u * 31, v * 11., 8.)); x = u * w + 1.02 * v ** 1.9 + .06 * math.sin(v * 6 + u * 2) * v; y = .17 + .10 * (1 - u * u) + fold + .55 * v ** 1.6 + .10 * float(fbm(u * 2, v * 3, 1.)) * v; z = 1.60 - 1.62 * v + .42 * v ** 2.6 * (1 + .5 * u) + .05 * math.sin(u * 7 + v * 4) * v; return x, y, z
    cloth(cape, 150, 150, .30, seed=3.)
    for x0, w, L, sd in ((0, .125, .78, 1.), (-.23, .07, .52, 4.), (.24, .07, .58, 9.)): cloth(lambda u, v: (x0 + u * w * (1 + .1 * v) + .16 * v * v, -.262 - .05 * v + .030 * math.sin(u * 5 + v * 5 + sd) + .012 * float(vn(u * 6 + sd, v * 9., 2.)) - .02 * abs(u), .93 - L * v), 26, 60, .33, seed=sd)
    # the sword, driven into the dirt
    sx, sy = -.655, -.475; Rs = rot(.035, .03, .20); sc = A(sx, sy, 0.); SP = lambda V: (np.asarray(V, float) @ Rs.T) + sc
    zz = np.linspace(-.30, 1.02, 40); V = []
    for z in zz:
        t = (z + .30) / 1.32; w = .058 * (.62 + .38 * t) * (1 + .16 * max(0, math.sin(z * 21)) ** 6) if z > -.12 else .036 * (z + .30) / .18 + .001; e = .012
        for a, b in ((-1, 0), (-.34, 1), (-.16, .45), (.16, .45), (.34, 1), (1, 0), (.34, -1), (.16, -.45), (-.16, -.45), (-.34, -1)): V.append((a * w, b * e, z))
    mesh(SP(V), [(i * 10 + a, i * 10 + (a + 1) % 10, (i + 1) * 10 + (a + 1) % 10, (i + 1) * 10 + a) for i in range(39) for a in range(10)], STEEL, smooth=False)
    for i in range(9): z = .14 + i * .098; h = .055 + .012 * math.sin(i * 2.3); q = [(-.004, -.0068, z), (.004, -.0068, z), (.0055 * (1 if i % 2 else -1), -.0068, z + h), (-.0055, -.0068, z + h * .8)]; mesh(SP(q), [(0, 1, 2, 3)], RUNE, .003)
    G_ = lambda P, R, m=IRON, **k: limb(SP(P), R, m, 10, **k); G_([(0, 0, 1.00), (0, 0, 1.06)], [.052, .046], flat=.6); G_([(0, 0, 1.04), (0, 0, 1.33)], [.019, .017], LEATHER, lames=11); G_([(0, 0, 1.32), (0, 0, 1.36), (0, 0, 1.40)], [.024, .040, .018], PLAIN)
    for s in (-1, 1): spike(SP([(s * .02, 0, 1.04)])[0], Rs @ A(s, 0, .10), .27, .034, (0, 0, -.35), m=IRON, n=6); spike(SP([(s * .09, 0, 1.05)])[0], Rs @ A(s * .6, 0, .9), .10, .017, m=PLAIN, n=5); spike(SP([(s * .04, 0, 1.00)])[0], Rs @ A(s * .5, 0, -1), .17, .020, (s * .2, 0, 0), m=PLAIN, n=5)
    # ================================================================ the summit
    nx, ny = 620, 330; gx, gy = np.linspace(-5.6, 4.6, nx), np.linspace(-3.6, 2.6, ny); X, Y = np.meshgrid(gx, gy, indexing='ij'); d = np.hypot((X + .15) / 1.35, Y / 1.05); w1, w2 = fbm(X * .7, Y * .7, 3., 3) * .8, fbm(X * .7 + 9, Y * .7, 6., 3) * .8; rid = 1 - np.abs(fbm((X + w1) * 1.1 + 4, (Y + w2) * 1.1, 2., 6)) * 2.2; st = fbm((X + w2) * .8 + 2, (Y + w1) * .8, 8., 3); strata = np.round(st * 9) / 9; k = np.clip((d - .45) / 1.0, 0, 1.3)
    Z = .010 - .07 * d ** 1.8 - .42 * np.clip(d - 1.3, 0, 9) ** 1.25 + (.30 * (rid - .74) + .62 * strata * .8 + .16 * fbm(X * 3.1, Y * 3.1, 5., 5)) * k + .040 * fbm(X * 6, Y * 6, 1., 5) + .020 * fbm(X * 19, Y * 19, 1., 3)
    Z += .060 * np.exp(-((X - sx) ** 2 + (Y - sy) ** 2) / .012) * (1 + fbm(X * 30, Y * 30, 2., 2)) - .06 * np.exp(-((X - sx) ** 2 + (Y - sy) ** 2) / .0010)
    mesh(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1), grid(nx, ny), ROCK)
    def stone(x, y, r):
        i = min(nx - 1, max(0, int((x + 5.6) / 10.2 * nx))); j = min(ny - 1, max(0, int((y + 3.6) / 6.2 * ny))); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5 if r > .06 else 3, radius=r, location=(x, y, Z[i, j] + r * .2)); o = bpy.context.object; v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); u = v / r; s = U(0, 90); pl = np.stack([u @ (lambda q: q / np.linalg.norm(q))(rnd.normal(0, 1, 3)) for _ in range(11)], 1).max(1); f = .92 / np.maximum(pl, .55) * (1 + .10 * fbm(u[:, 0] * 2 + s, u[:, 1] * 2, u[:, 2] * 2) + .05 * fbm(u[:, 0] * 9 + s, u[:, 1] * 9, u[:, 2] * 9)); o.data.vertices.foreach_set('co', (v * f[:, None] * A(1.2, 1, .75)).ravel()); o.data.materials.append(ROCK)
    for i in range(170): a = U(0, TAU); q = U(.35, 2.7); stone(math.cos(a) * q * 1.5 - .3, math.sin(a) * q, U(.012, .06) if q < 1.1 or U() < .6 else U(.06, .24))
# ================================================================ camera, lights, one picture per light
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = SPP; S.cycles.max_bounces = 4; S.cycles.use_denoising = True; S.cycles.sample_clamp_indirect = 4; S.render.film_transparent = True; S.render.resolution_x = WID; S.render.resolution_y = WID // 2; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_depth = '16'; S.render.image_settings.color_mode = 'RGBA'
W = bpy.data.worlds.new('W'); S.world = W; W.use_nodes = True; BG = W.node_tree.nodes['Background']; BG.inputs[1].default_value = 0
def storm(col_low, col_high, hot, e):
    N, L = W.node_tree.nodes, W.node_tree.links
    for q in list(BG.inputs[0].links) + list(BG.inputs[1].links): L.remove(q)
    BG.inputs[1].default_value = e
    if e == 0: return
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0]); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.6; n.inputs['Detail'].default_value = 7; n.inputs['Distortion'].default_value = .8; mp = N.new('ShaderNodeMapping'); mp.inputs[3].default_value = (1, 1, 2.6); L.new(tc.outputs['Generated'], mp.inputs[0]); L.new(mp.outputs[0], n.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .36; cr.color_ramp.elements[0].color = (*col_low, 1); cr.color_ramp.elements[1].position = .66; cr.color_ramp.elements[1].color = (*col_high, 1); L.new(n.outputs[0], cr.inputs[0]); hz = N.new('ShaderNodeValToRGB'); E = hz.color_ramp.elements; E[0].position = .0; E[0].color = (.004, .003, .003, 1); E[1].position = 1.; E[1].color = (.25, .25, .25, 1); q = E.new(.47); q.color = (.05, .04, .04, 1); q = E.new(.515); q.color = (hot, hot, hot, 1); q = E.new(.62); q.color = (.45, .45, .45, 1); mr = N.new('ShaderNodeMath'); mr.operation = 'MULTIPLY_ADD'; mr.inputs[1].default_value = .5; mr.inputs[2].default_value = .5; L.new(sp.outputs[2], mr.inputs[0]); L.new(mr.outputs[0], hz.inputs[0]); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.; L.new(cr.outputs[0], mx.inputs[6]); L.new(hz.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], BG.inputs[0])
def cam(p, look, fov, sx=0., sy=0.): c = bpy.data.cameras.new('c'); c.sensor_fit = 'HORIZONTAL'; c.angle = fov; c.shift_x = sx; c.shift_y = sy; c.clip_end = 5000; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(look) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); S.camera = o
LIT = {}
def light(g, kind, p, look, col, e, **k): d = bpy.data.lights.new(g, kind); d.color = col; d.energy = e; o = bpy.data.objects.new(g, d); o.location = p; S.collection.objects.link(o); o.rotation_euler = (Vector(look) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); [setattr(d, a, b) for a, b in k.items()]; LIT.setdefault(g, []).append((d, e)); return o
def shoot(name, groups):
    glow_nodes = [(m, m.node_tree.nodes['Principled BSDF']) for m in bpy.data.materials if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes]; saved = []
    for m, b in glow_nodes:
        s = b.inputs['Emission Strength']; saved.append((s, s.default_value, s.links[0].from_socket if s.links else None, m))
    for g in groups:
        if name == 'knight': storm(*{'red': ((.10, .022, .012), (1., .30, .13), 1.7, .85), 'void': ((0, 0, 0), (0, 0, 0), 0, 0), 'flash': ((.10, .12, .17), (.9, .97, 1.), 1., 1.1)}[g])
        for k, l in LIT.items():
            for d, e in l: d.energy = e if k == g else 0
        for s, v, src, m in saved:
            on = m.get('group', 'void') == g
            for q in list(s.links): m.node_tree.links.remove(q)
            s.default_value = v if on else 0
            if on and src: m.node_tree.links.new(src, s)
        S.render.filepath = f'{OUT}/{name}_{g}.exr'; bpy.ops.render.render(write_still=True); print(name, g, flush=True)
if PART in ('all', 'knight'):
    cam((-1.02, -6.3, .70), (-1.02, 0, 1.17), .80); C = A(-.05, 0, 1.2)
    light('red', 'AREA', (-3.4, 3.6, 2.7), C, (1., .22, .07), 620, size=1.5); light('red', 'AREA', (3.4, 3.0, 2.0), C, (1., .16, .05), 230, size=1.3); light('red', 'AREA', (-4.8, -2.6, 2.6), C, (1., .46, .28), 95, size=3.); light('red', 'AREA', (2.2, -5., 5.), C, (.46, .52, .70), 170, size=3.)
    light('void', 'POINT', (-.02, -.50, 1.86), C, (.42, .13, 1.), 2.4, shadow_soft_size=.10); light('void', 'POINT', (.62, -.62, 1.16), C, (.42, .12, 1.), 7.5, shadow_soft_size=.14); light('void', 'POINT', (.05, .62, 1.1), C, (.38, .10, 1.), 75, shadow_soft_size=.35); light('void', 'POINT', (-.70, -.66, .30), C, (.40, .10, 1.), 3.2, shadow_soft_size=.08); light('void', 'POINT', (.1, -1.0, .16), C, (.38, .09, 1.), 4., shadow_soft_size=.30)
    light('flash', 'AREA', (-3.2, -2.2, 6.), C, (.70, .78, 1.), 520, size=.8); light('flash', 'AREA', (3.5, 2.4, 5.), C, (.66, .74, 1.), 520, size=.8)
    shoot('knight', sys.argv[5].split(',') if len(sys.argv) > 5 else ['red', 'void', 'flash'])
if PART in ('all', 'castle'):
    # ================================================================ Malachar's castle, far off, on a burning peak
    BLACK = mat('black', (.030, .026, .028), .85, 0, .8, .35); WIN = glow('win', (1., .20, .03), 26.); LAVA = glow('lava', (1., .13, .015), 9.); WIN['group'] = LAVA['group'] = 'red'
    def tower(x, y, z, r, h, n=8, crown=True, spire=1.):
        k = 9; t = np.linspace(0, 1, k); V = []; rr = [r * (1.25 - .30 * a) * (1 + .10 * math.sin(a * 9)) for a in t] ; rows = [(z + h * a, q) for a, q in zip(t, rr)] + ([(z + h * 1.01, r * 1.28), (z + h * 1.06, r * 1.34), (z + h * 1.065, r * .95)] if crown else []) + [(z + h * 1.07, r * .80), (z + h * 1.07 + r * 4.4 * spire, .01)]
        for zz, q in rows:
            for a in range(n): b = a / n * TAU + .39; e = 1 + (.16 if a % 2 else 0); V.append((x + math.cos(b) * q * e, y + math.sin(b) * q * e, zz))
        mesh(V, [(i * n + a, i * n + (a + 1) % n, (i + 1) * n + (a + 1) % n, (i + 1) * n + a) for i in range(len(rows) - 1) for a in range(n)], BLACK, smooth=False)
        if crown:
            for a in range(n): b = a / n * TAU + .39; spike((x + math.cos(b) * r * 1.3, y + math.sin(b) * r * 1.3, z + h * 1.04), (math.cos(b) * .5, math.sin(b) * .5, 1), r * 1.3, r * .16, (-math.cos(b) * .3, 0, .2), m=BLACK, n=4, k=5)
        for i in range(int(h / 9)):
            if U() < .62: a = U(-.9, .9); w = U(.35, .6); zz = z + U(.15, .95) * h; q = r * 1.33; X = x + math.sin(a) * q; Y = y - math.cos(a) * q - .15; mesh([(X - w, Y, zz), (X + w, Y, zz), (X + w, Y, zz + w * 4), (X, Y, zz + w * 5.6), (X - w, Y, zz + w * 4)], [(0, 1, 2, 3, 4)], WIN)
    n = 420; gx, gy = np.linspace(-420, 420, n), np.linspace(-150, 170, 220); X, Y = np.meshgrid(gx, gy, indexing='ij'); w1 = fbm(X * .010, Y * .010, 3., 3) * 50; rid = 1 - np.abs(fbm((X + w1) * .013 + 4, (Y - w1) * .013, 2., 6)) * 2.1; pk = np.exp(-((X / 95) ** 2 + (Y / 80) ** 2)) * 92; Z = pk * (.80 + .38 * rid) + 74 * rid * np.clip(.35 + (np.abs(X) / 260) ** 1.3, 0, 1.5) - 30 + 8 * fbm(X * .06, Y * .06, 1., 4) - np.clip(-Y - 40, 0, 200) * .35; mesh(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1), grid(n, 220), BLACK)
    top = lambda x, y: float(np.interp(x, gx, Z[:, int(np.interp(y, gy, range(220)))]))
    tower(0, 14, top(0, 14) - 14, 11, 104, 10, spire=1.25); tower(-15, 6, top(-15, 6) - 14, 6.5, 78); tower(16, 8, top(16, 8) - 14, 7, 86); tower(5, 0, top(5, 0) - 14, 4.6, 66, spire=1.5)
    for i in range(30): a = U(-1, 1); x = a * 66; y = U(-14, 26); tower(x, y, top(x, y) - 12, U(2.2, 5.), U(20, 62) * (1.1 - .62 * abs(a)), int(rnd.choice([6, 8])), U() < .75, U(.7, 1.7))
    for a, b, h in ((-62, -30, 17), (-30, 0, 24), (0, 32, 24), (32, 64, 16)):
        P = np.linspace(a, b, 15); yy = -12 - .004 * P ** 2 * -1; V = []
        for x, y in zip(P, yy): z = top(x, y); V += [(x, y, z - 14), (x, y - 1, z + h * .5), (x, y - 1.6, z + h * .52), (x, y + 2, z + h * .52), (x, y + 3, z - 14)]
        mesh(V, grid(15, 5), BLACK, smooth=False)
        for x, y in zip(P, yy): spike((x, y - 1.2, top(x, y) + h * .5), (U(-.1, .1), -.12, 1), U(3, 6), .9, m=BLACK, n=4, k=5)
    # burning cracks run down the mountain
    for x0 in (-44, -19, 9, 30, 52):
        x, y = x0, -14.; P = []
        while y > -148: P.append((x, y, top(x, y) + .5)); y -= 2.6; x += float(vn(y * .06, x0)) * 3.4 + x0 * .012
        P = np.array(P); w = 1.0 + 1.5 * np.abs(vn(np.arange(len(P)) * .3, x0)); V = np.concatenate([P - np.stack([w, w * 0, w * 0], 1), P + np.stack([w, w * 0, w * 0], 1)]); m_ = len(P); mesh(V, [(i, i + 1, m_ + i + 1, m_ + i) for i in range(m_ - 1)], LAVA)
    cam((0, -640, 74), (0, 0, 84), .92); C = A(0, 0, 60)
    light('red', 'POINT', (0, 60, 40), C, (1., .16, .03), 9e6, shadow_soft_size=20); light('red', 'POINT', (-30, -34, 62), C, (1., .20, .04), 3e5, shadow_soft_size=5); light('red', 'POINT', (34, -34, 58), C, (1., .18, .03), 3e5, shadow_soft_size=5); light('red', 'POINT', (-150, -120, 30), C, (1., .15, .03), 1.6e6, shadow_soft_size=30)
    light('flash', 'SUN', (-60, -40, 90), C, (.7, .78, 1.), 5., angle=.02)
    shoot('castle', ['red', 'flash'])
