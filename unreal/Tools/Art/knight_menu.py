"""The Void Knight as the latest menu paints him: heavy pointed plate in worn steel, a ridged helm, a torn chest full of night.
   The skeleton is the one in tools/knight/model.py, so every recorded movement still fits.
   Every loose fragment has its own bone, so the game can let them drift and pull them apart.
   python3 model.py OUT.glb [preview.png]"""
import bpy, sys, math, numpy as np
OUT = sys.argv[1]; rnd = np.random.default_rng(23); PI, TAU = math.pi, math.tau; A = lambda *a: np.array(a, float)
IRON, TRIM, CLOTH, VOID, MAIL, RED, EDGE = range(7)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
B = {'root': (None, A(0,0,0)), 'pelvis': ('root', A(0,0,1.02)), 'spine_01': ('pelvis', A(0,0,1.12)), 'spine_02': ('spine_01', A(0,0,1.26)), 'spine_03': ('spine_02', A(0,0,1.40)), 'neck_01': ('spine_03', A(0,0,1.61)), 'head': ('neck_01', A(0,-.01,1.69))}
for s, k in ((1, '_l'), (-1, '_r')):
    B.update({'clavicle'+k: ('spine_03', A(s*.04,0,1.55)), 'upperarm'+k: ('clavicle'+k, A(s*.245,.01,1.535)), 'lowerarm'+k: ('upperarm'+k, A(s*.42,.03,1.285)), 'hand'+k: ('lowerarm'+k, A(s*.555,-.03,1.065)), 'thigh'+k: ('pelvis', A(s*.115,0,.99)), 'calf'+k: ('thigh'+k, A(s*.145,-.01,.54)), 'foot'+k: ('calf'+k, A(s*.165,.03,.105)), 'robe'+k: ('pelvis', A(s*.17,0,1.03))})
B.update({'robe_f': ('pelvis', A(0,-.15,1.02)), 'robe_b': ('pelvis', A(0,.14,1.02)), 'cape_1': ('spine_03', A(0,.17,1.52)), 'cape_2': ('cape_1', A(0,.24,1.08)), 'cape_3': ('cape_2', A(0,.31,.64))})
VV, FF, WW, MM, CC = [], [], [], [], []; nv = 0
def add(V, F, w, m, col=(.35, 1., 0.)):
    """w: a bone name, or a function of a point giving {bone: weight}. col: wear, shade, void light"""
    global nv
    V = np.asarray(V, float); VV.append(V); FF.extend([tuple(int(i) + nv for i in f) for f in F]); MM.extend([m] * len(F)); WW.extend([w] * len(V) if isinstance(w, str) else [w(p) for p in V]); c = np.asarray(col, float); CC.append(np.broadcast_to(c, (len(V), 3)).copy()); nv += len(V)
grid = lambda a, b, loop=False: [(i*b+j, (i+1)*b+j, (i+1)*b+(j+1) % b, i*b+(j+1) % b) for i in range(a-1) for j in range(b if loop else b-1)]
def norm(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def rot(rx=0, ry=0, rz=0): cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz); return A((cz,-sz,0),(sz,cz,0),(0,0,1)) @ A((cy,0,sy),(0,1,0),(-sy,0,cy)) @ A((1,0,0),(0,cx,-sx),(0,sx,cx))
def tube(P, R, w, m=IRON, n=8, flat=1., col=(.35,1,0), cap=True, up=(0,1,0), k=0):
    P = np.asarray(P, float); R = np.asarray(R, float)
    if k: t = np.linspace(0, len(P)-1, k); P = np.stack([np.interp(t, range(len(P)), P[:, i]) for i in range(3)], 1); R = np.interp(t, range(len(R)), R)
    T = norm(np.gradient(P, axis=0)); s = norm(np.cross(T, up)); u = np.cross(s, T); a = np.arange(n) / n * TAU; V = P[:, None] + (s[:, None] * np.cos(a)[None, :, None] + u[:, None] * np.sin(a)[None, :, None] * flat) * R[:, None, None]
    F = grid(len(P), n, True)
    if cap: F += [tuple(range(n))[::-1], tuple((len(P)-1)*n + i for i in range(n))]
    add(V.reshape(-1, 3), F, w, m, col)
def spike(p, d, L, r, w, bend=(0,0,0), m=IRON, n=6, flat=.55, k=8, up=(0,1,0)):
    t = np.linspace(0, 1, k); d = norm(d); P = np.asarray(p, float) + d * (L * t)[:, None] + np.asarray(bend, float) * (L * t * t)[:, None]; tube(P, r * (1 - t) ** .8 + .001, w, m, n, flat, np.stack([.25 + .7 * np.repeat(t, n), np.ones(k*n), np.zeros(k*n)], 1), up=up)
def shell(prof, t0, t1, w, m=IRON, n=28, k=8, keel=0., jag=0., teeth=0, c=(0,0,0), R=None, power=2., thick=.010, rim=.0055, top=0., vee=0., skew=0., lip=True):
    pr = np.asarray(prof, float); s = np.linspace(0, 1, len(pr)); z, rx, ry, fy = [np.interp(np.linspace(0, 1, k), s, pr[:, i]) for i in range(4)]; th = np.linspace(t0, t1, n); full = abs(t1 - t0) > 6.2
    def surf(off):
        V = np.empty((k, n, 3))
        for i in range(k):
            e = i / (k-1); cx, sy = np.sin(th), -np.cos(th); q = (np.abs(cx) ** power + np.abs(sy) ** power) ** (-1/power); kk = 1 + keel * np.maximum(0, 1 - np.abs(th) / .42) ** 1.5; to = np.abs(((th - t0) / (t1 - t0) * teeth) % 1 - .5) * 2 if teeth else np.zeros(n)
            V[i, :, 0] = cx * q * (rx[i] - off); V[i, :, 1] = sy * q * (ry[i] - off) * kk - fy[i]; V[i, :, 2] = z[i] + vee * np.abs(th) + skew * th - jag * (1 - to) ** 1.3 * max(0, e - .45) / .55 + top * (1 - to) * max(0, .35 - e) / .35
        return (V if R is None else V @ np.asarray(R).T) + np.asarray(c)
    O, I = surf(0), surf(thick); wear = np.zeros((k, n)) + .25; wear[-1] = .95; wear[-2] = .5; wear[0] = .7; col = np.stack([wear, np.ones_like(wear), np.zeros_like(wear)], -1).reshape(-1, 3)
    add(O.reshape(-1, 3), grid(k, n), w, m, col); add(I.reshape(-1, 3), [f[::-1] for f in grid(k, n)], w, MAIL if m != CLOTH else m, (.1, .5, 0))
    add(np.concatenate([O[-1], I[-1]]), [(j, n+j, n+j+1, j+1) for j in range(n-1)], w, m, (.9, 1, 0))
    if lip and rim: tube(O[-1], [rim] * n, w, EDGE, 5, cap=not full, col=(.85, 1, 0), up=(.01, .02, 1))
    return O

def plate(prof, half, w, R=None, c=(0,0,0), n=41, drop=.04, cusps=2, keel=.05, th=.009, m=IRON, up=.0, power=2., bord=.0035, sk=0., bite=0, vee=0.):
    """One lame of heavy plate: a raised, worn border, a ridge down the middle and a lower edge drawn out into points."""
    pr = np.asarray(prof, float); e = np.array([0,.035,.07,.075,.2,.34,.48,.62,.74,.83,.84,.88,.94,1.]); s = np.linspace(0, 1, len(pr)); z, rx, ry, fy = [np.interp(e, s, pr[:, i]) for i in range(4)]; u = np.linspace(-1, 1, n)
    u = np.sort(np.concatenate([u, [-.945, -.94, -.90, .90, .94, .945]])); n = len(u); t = u * half; k = len(e); q = (np.abs(np.sin(t)) ** power + np.abs(np.cos(t)) ** power) ** (-1/power); to = np.abs((((u + 1) / 2 * cusps + .5) % 1) - .5) * 2 if cusps else np.ones(n)
    r_ = np.random.default_rng(int(abs(sum(map(float, np.ravel(c)))) * 1e4) + bite); nick = np.interp(u, np.linspace(-1, 1, 19), r_.uniform(0, 1, 19) ** 6) * .012 * bite
    def surf(off):
        V = np.empty((k, n, 3))
        for i in range(k):
            b = bord if e[i] >= .84 or .0 < e[i] < .072 else 0.; b = np.maximum(b, bord * (np.abs(u) >= .9425)); g = 1 + keel * np.maximum(0, 1 - np.abs(u) / .16) ** 1.2
            V[i, :, 0] = np.sin(t) * q * (rx[i] - off + b); V[i, :, 1] = -np.cos(t) * q * (ry[i] - off + b) * g - fy[i]; V[i, :, 2] = z[i] - (drop * 1.9 * (1 - to) ** 2.1 - nick) * (max(0, e[i] - .12) / .88) ** 1.3 + up * (1 - to) ** 1.7 * max(0, .35 - e[i]) / .35 + sk * u + vee * np.abs(u)
        return (V if R is None else V @ np.asarray(R).T) + np.asarray(c)
    O, I = surf(0), surf(th); wear = np.tile(np.interp(e, [0,.05,.08,.5,.8,.84,1], [.8,.7,.22,.18,.26,.62,1.])[:, None], (1, n)); wear = np.maximum(wear, np.where(np.abs(u) >= .9425, .75, 0)); wear = np.maximum(wear, .55 * np.maximum(0, 1 - np.abs(u) / .035)); dk = np.ones((k, n)); dk[9:10] = .55; dk[3] = .6
    col = np.stack([wear, dk, 0*wear], -1).reshape(-1, 3); add(O.reshape(-1, 3), grid(k, n), w, m, col); add(I.reshape(-1, 3), [f[::-1] for f in grid(k, n)], w, MAIL, (.1, .5, 0))
    for a, b, f in ((O[-1], I[-1], 0), (O[0], I[0], 1), (O[:, 0], I[:, 0], 0), (O[:, -1], I[:, -1], 1)): N_ = len(a); add(np.concatenate([a, b]), [(j, N_+j, N_+j+1, j+1)[::-1 if f else 1] for j in range(N_-1)], w, m, (1., 1, 0))
    return O
def limb(down, out): # local -Y looks outwards, local -Z runs down the limb
    d = norm(down); o = norm(np.asarray(out, float) - d * (np.asarray(out, float) @ d)); return np.stack([np.cross(-o, -d), -o, -d], 1)
def blade(p, d, L, wd, w, face, m=IRON, bend=(0,0,0), k=9, notch=0.): # a flat forged point with a ridge down each side
    t = np.linspace(0, 1, k); d = norm(d); side = norm(np.cross(d, face)); f = norm(np.cross(side, d)); P = np.asarray(p, float) + d * (L*t)[:, None] + np.asarray(bend, float) * (L*t*t)[:, None]; h = wd * (1-t) ** .85 * (1 + notch * np.sin(t*9.)) + .0008; V = np.stack([P + side*h[:, None], P + f*(h*.34)[:, None], P - side*h[:, None], P - f*(h*.34)[:, None]], 1); add(V.reshape(-1, 3), grid(k, 4, True) + [(3, 2, 1, 0)], w, m, np.tile(((.95,1,0),(.45,1,0),(.95,1,0),(.45,1,0)), (k, 1)))
spine = lambda p: {'spine_03': min(1, max(0, (p[2]-1.24)/.12)), 'spine_02': 1 - min(1, max(0, (p[2]-1.24)/.12))}
# ------------------------------------------------ the torso surface, and the hole blown through it
def torso(th, z):
    zz = [1.14, 1.20, 1.28, 1.36, 1.44, 1.52, 1.58]; rx = np.interp(z, zz, [.165, .180, .212, .238, .250, .225, .150]); ry = np.interp(z, zz, [.135, .145, .165, .180, .182, .160, .125]); cx, sy = np.sin(th), -np.cos(th); p = 2.25; q = (np.abs(cx) ** p + np.abs(sy) ** p) ** (-1/p); kk = 1 + .13 * np.maximum(0, 1 - np.abs(th) / .5) ** 1.5; return np.stack([cx * q * rx, sy * q * ry * kk, z], -1)
hc = A(-.20, 1.385)  # hole centre: angle, height
HP = [(0,.60,.05),(28,.46,.085),(55,.62,.115),(80,.34,.135),(104,.52,.150),(130,.70,.115),(158,.62,.090),(180,.98,.045),(200,.80,.00),(226,.95,-.10),(250,.46,-.115),(272,.40,-.165),(292,.22,-.105),(318,.56,-.140),(340,.42,-.050)]
pts = A(*[(math.cos(math.radians(a)) * abs(w) if False else 0, 0) for a, w, _ in HP]); ang = np.radians([h[0] for h in HP]); jr = np.array([h[1] for h in HP]) * 1.22
edge = np.stack([np.cos(ang) * jr * 1.02 + hc[0], np.sin(ang) * jr * .205 + hc[1]], 1); E = []
for i in range(len(edge)):
    a, b = edge[i], edge[(i+1) % len(edge)]
    for t in np.linspace(0, 1, 9)[:-1]: E.append(a * (1-t) + b * t + rnd.normal(0, 1, 2) * [.012, .0022] * (t > 0))
E = np.array(E); N = len(E); ph = np.arctan2((E[:, 1] - hc[1]) / .2, E[:, 0] - hc[0])
outb = []
for a in ph:  # where the front plate meets the sides
    c, s = math.cos(a), math.sin(a) * .2; r = min(((1.52 * (1 if c > 0 else -1)) - hc[0]) / c if abs(c) > 1e-6 else 99, ((1.575 if s > 0 else 1.165) - hc[1]) / s if abs(s) > 1e-6 else 99); outb.append((hc[0] + c * r, hc[1] + s * r))
outb = np.array(outb); K = 13; G = []; col = []
for i, e in enumerate(np.linspace(0, 1, K) ** 1.5):
    q = E * (1-e) + outb * e; p = torso(q[:, 0], q[:, 1]); n_ = norm(p * [1, 1.4, 0]); curl = .020 * math.exp(-e * 9) * (1 + .6 * np.sin(np.arange(N) * .8)); rib = .007 * np.exp(-((q[:, 1] - 1.50 + .10 * np.abs(q[:, 0])) / .012) ** 2) + .007 * np.exp(-((q[:, 1] - 1.255 - .03 * np.abs(q[:, 0])) / .010) ** 2); G.append(p + n_ * (curl + rib)[:, None]); col.append(np.stack([np.clip(.22 + .8 * math.exp(-e * 14) + rib * 70, 0, 1), np.ones(N), np.full(N, .55 * math.exp(-e * 60))], 1))
G = np.array(G); add(G.reshape(-1, 3), grid(K, N, True), spine, IRON, np.array(col).reshape(-1, 3))
inn = G[0] - norm(G[0] * [1, 1.4, 0]) * .022; add(np.concatenate([G[0], inn]), [(j, N+j, N+(j+1) % N, (j+1) % N) for j in range(N)], spine, IRON, np.concatenate([np.tile((1., 1., .35), (N, 1)), np.tile((.6, 1., 3.4), (N, 1))]))
back = torso(*np.meshgrid(np.linspace(1.50, TAU-1.50, 34), np.linspace(1.575, 1.165, 12))); add(back.reshape(-1, 3), grid(12, 34), spine, IRON, (.3, 1, 0))
sph = lambda c, r, n=20, k=12: (np.array([[c[0]+r[0]*math.sin(b)*math.cos(a), c[1]+r[1]*math.sin(b)*math.sin(a), c[2]+r[2]*math.cos(b)] for b in np.linspace(.02, PI-.02, k) for a in np.arange(n)/n*TAU]), grid(k, n, True))
v, f = sph((0, .045, 1.37), (.205, .150, .215)); add(v, [q[::-1] for q in f], spine, VOID)
# ------------------------------------------------ the fragments
def shard(i, poly, push, turn, bone, th=.016):
    """poly in (angle, height) on the breastplate, pushed out from the chest and turned"""
    poly = np.array(poly, float); c = poly.mean(0); poly = c + (poly - c) * (1.62 if th > .01 else .8); m = []
    for a in range(len(poly)):
        for t in (0, .5): q = poly[a] * (1-t) + poly[(a+1) % len(poly)] * t; q = c + (q - c) * (1.12 if t == 0 else .70 + .16*rnd.random()) if th > .01 else q; m.append(q + rnd.normal(0, 1, 2) * [.012, .002] * (t > 0))
    m = np.array(m); n = len(m); ctr = torso(c[0], c[1]); nr = norm(ctr * [1, 1.4, 0]); T = rot(*(np.array(turn) * (.55 if th > .01 else 1))); at = ctr + nr * push[0] * (.52 if th > .01 else .9) + A(*push[1:]) * .55; f = lambda q, o: (torso(q[:, 0], q[:, 1]) - ctr + nr * o) @ T.T + at
    ring = [f(c + (m-c) * .80, .5*th), f(m, 0.), f(m, -.55*th), f(c + (m-c) * .82, -th)]; V = np.concatenate([f(c[None] , .72*th)] + ring + [f(c[None], -th)]); F = [(0, 1+j, 1+(j+1) % n) for j in range(n)] + [(1+k*n+j, 1+(k+1)*n+j, 1+(k+1)*n+(j+1) % n, 1+k*n+(j+1) % n) for k in range(3) for j in range(n)] + [(1+4*n, 1+3*n+(j+1) % n, 1+3*n+j) for j in range(n)]
    cl = np.concatenate([[(.25,1,0)], np.tile((.55,1,0),(n,1)), np.tile((1.,1,0.),(n,1)), np.tile((.5,1,.35),(n,1)), np.tile((.2,1,.9),(n,1)), [(.2,1,.7)]]); add(V, F, bone, IRON, cl); return at
SH = [([(-.62,1.50),(-.30,1.53),(-.22,1.46),(-.44,1.42)], (.075,-.05,-.02,.02), (.35,.25,-.25)), ([(-1.02,1.46),(-.70,1.47),(-.62,1.39),(-.80,1.34),(-1.06,1.38)], (.10,-.09,-.03,.03), (-.2,.5,.3)), ([(-1.10,1.34),(-.72,1.33),(-.60,1.26),(-.86,1.21),(-1.12,1.27)], (.105,-.08,-.02,-.02), (.3,-.4,-.35)), ([(-.50,1.36),(-.30,1.39),(-.20,1.33),(-.36,1.29)], (.085,-.02,-.05,.0), (-.5,.2,.6)), ([(-.46,1.26),(-.16,1.27),(-.12,1.21),(-.34,1.19)], (.065,-.02,-.03,-.03), (.45,.1,-.2)), ([(.05,1.47),(.26,1.46),(.20,1.40),(.06,1.41)], (.080,.03,-.04,.03), (.2,-.4,.5)), ([(-1.36,1.50),(-1.12,1.53),(-1.04,1.46),(-1.26,1.44)], (.12,-.10,.0,.08), (.5,.4,.1))]
for i, (p, u, t) in enumerate(SH): B[f'shard_{i}'] = ('spine_03', None); B[f'shard_{i}'] = ('spine_03', shard(i, p, u, t, f'shard_{i}'))
for i in range(9):
    b = f'shard_{7 + i % 3}'; c = A(rnd.uniform(-1.3, .35), rnd.uniform(1.20, 1.56)); s = rnd.uniform(.5, 1.1); a = np.sort(rnd.uniform(0, TAU, 4)); at = shard(i, np.stack([c[0] + np.cos(a) * .085 * s, c[1] + np.sin(a) * .017 * s], 1), (rnd.uniform(.05, .21), rnd.uniform(-.07, .0), rnd.uniform(-.04, .02), rnd.uniform(-.02, .07)), rnd.uniform(-1, 1, 3), b, .008)
    B.setdefault(b, ('spine_03', A(-.16, -.20, 1.42)))
# ------------------------------------------------ waist, belt, skirt of plates
for i, (z, r) in enumerate(((1.16, .168), (1.11, .172), (1.06, .184))): shell([(z+.035, r-.01, (r-.01)*.84, 0), (z, r+.004, (r+.004)*.84, 0), (z-.03, r+.012, (r+.012)*.86, 0)], -PI, PI, 'spine_01' if i < 2 else 'pelvis', n=40, k=4, keel=.06, jag=.016, teeth=10, rim=.004)
shell([(1.055, .192, .165, 0), (1.005, .200, .172, 0)], -PI, PI, 'pelvis', CLOTH, n=36, k=3, rim=0)
bk = lambda a, r, y, z0: (math.sin(a)*r, y, z0 + math.cos(a)*r)
D = [(0,.075),(.4,.030),(.8,.052),(1.2,.022),(PI/2,.062),(2.0,.024),(2.45,.045),(2.8,.035),(PI,.150)]; D += [(TAU-a, r) for a, r in D[-2:0:-1]]
fr_ = np.array([bk(a, r, -.186, 1.03) for a, r in D]); add(np.concatenate([[(0,-.215,1.03)], fr_, fr_ + [0,.02,0]]), [(0,1+(j+1) % 16,1+j) for j in range(16)] + [(1+j,1+(j+1) % 16,17+(j+1) % 16,17+j) for j in range(16)], 'pelvis', TRIM, np.concatenate([[(.5,1,0)], np.tile((1.,1,0),(16,1)), np.tile((.3,.7,0),(16,1))]))
for j, (x, z, r) in enumerate(((.085,1.0,.020),(.092,.965,.020),(.096,.915,.036),(.096,.868,.016),(.097,.84,.016))): a = np.linspace(0, TAU, 13)[:-1]; P = np.stack([x + np.cos(a)*r*(1 if j % 2 == 0 else .45), -.185 + .012*np.sin(a*1.)*(j % 2), z + np.sin(a)*r], 1); tube(np.concatenate([P, P[:1]]), [.0052]*13, 'robe_f' if j > 1 else 'pelvis', TRIM, 5, cap=False, col=(.6,1,0), up=(0,1,.01))
spike((.097,-.187,.83), (0,-.03,-1), .13, .020, 'robe_f', m=TRIM, n=4)
for s, kk in ((1,'_l'),(-1,'_r')):
    for i in range(4)[::-1]:
        r = .150 + .011*i; z = 1.035 - .098*i
        plate([(z+.050, r*.90, r*.92, 0), (z, r*1.04, r*1.06, 0), (z-.070, r*1.13, r*1.12, 0), (z-.098, r*1.20, r*1.18, 0)], 1.18, 'robe'+kk, rot(0, s*(.05+.03*i), s*1.02), (s*(.075+.010*i), -.005, 0), drop=.052, cusps=2, keel=.07, bite=1)
        if i < 3: plate([(z+.040, r*.92, r*.92, 0), (z-.080, r*1.12, r*1.12, 0)], .62, 'robe'+kk, rot(0, 0, s*2.45), (s*.055, .01, 0), n=21, drop=.04, cusps=1, bite=1)
for i in range(2): plate([(1.075-.05*i, .186+.012*i, .160+.012*i, 0), (1.0-.05*i, .205+.012*i, .182+.012*i, 0)], 1.15, 'pelvis', None, (0,0,0), drop=.03, cusps=2, keel=.05)
def cloth(f, nu, nv, w, m, torn, seed=0):
    nu = nu * 2 - 1; u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij'); r2 = np.random.default_rng(seed); ph_ = r2.uniform(0, 6, 8); uu = u[:, 0]; tri = lambda x: np.abs((x % 1) - .5) * 2; L = 1 - .17*tri(uu*1.7+ph_[0]) - .13*tri(uu*4.3+ph_[1])**1.5 - .07*tri(uu*9.7+ph_[2]) - .05*r2.random(nu)
    for _ in range(torn // 2): c0, a, d = r2.uniform(-.9, .9), r2.uniform(.02, .05), r2.uniform(.15, .45); L = L * (1 - d * np.clip(1 - np.abs(uu - c0) / a, 0, 1))
    v = v * L[:, None]; P = f(u, v); hole = np.zeros_like(u)
    for _ in range(torn): c0, c1, a, b = r2.uniform(-.8, .8), r2.uniform(.45, .85), r2.uniform(.015, .05), r2.uniform(.05, .15); hole = np.maximum(hole, 1 - np.abs((u-c0-.25*(v-c1))/a) - np.abs((v-c1)/b))
    Q = P.reshape(-1, 3); h = hole.reshape(-1); F = []
    for a, b, c, d in grid(nu, nv):
        for t in ((a, b, c), (a, c, d)):
            if min(h[list(t)]) <= .15: F.append(t)
    edge_ = np.clip((v / L[:, None] - .93) / .07, 0, 1); c = np.stack([.2 + .5*edge_, 1 - .45*v, 0*v], -1).reshape(-1, 3); add(Q, F, w, m, c); add(Q + [0,.004,0], [q[::-1] for q in F], w, m, c*[1,.6,1])
def tail(ang, L, wd, w, z0=1.0, r0=.200, tilt=.16):
    o = A(math.sin(ang), -math.cos(ang), 0); sd = A(math.cos(ang), math.sin(ang), 0); k, n = 26, 11; v = np.linspace(0, 1, k); u = np.linspace(-1, 1, n); half = wd * np.interp(v, [0,.12,.45,.72,1], [.62,.86,1.,.80,.015]); V = np.empty((k, n, 3))
    for i in range(k): V[i] = o * (r0*(.90 if abs(math.cos(ang)) > .7 else 1.) + tilt*v[i]*L + .040*np.sin(v[i]*PI)) + sd * (u * half[i])[:, None] + o * (.030*(1 - np.abs(u)**1.4)*(1 - .5*v[i]) + .0035*(np.abs(u) > .9))[:, None] + A(0, 0, z0 - L*v[i])
    wr = np.tile(.16 + .8*(np.abs(u) > .95) + .5*(np.abs(u) < .05), (k, 1)); cl = np.stack([wr, np.where(np.abs(np.abs(u) - .8) < .05, .6, 1.) * np.ones((k, 1)), 0*wr], -1).reshape(-1, 3); add(V.reshape(-1, 3), grid(k, n), w, IRON, cl); add((V - o*.007).reshape(-1, 3), [q[::-1] for q in grid(k, n)], w, MAIL, (.1,.5,0))
for s in (1, -1):
    kk = '_l' if s > 0 else '_r'
    for a_, L_, wd_, z_ in ((.62,.52,.052,.99), (1.28,.70,.066,.97), (1.80,.80,.070,.98), (2.30,.86,.070,.98), (2.82,.80,.062,.99)): tail(s*a_, L_, wd_, 'robe'+kk if a_ < 2.2 else 'robe_b', z_)
cloth(lambda u, v: np.stack([u*.082*(1+.12*v), -.176 - .035*v + .012*np.sin(u*5+v*4), 1.0 - .66*v], -1), 14, 34, 'robe_f', RED, 5, 2)
for x, sd in ((.115, 3), (-.115, 4)): cloth(lambda u, v: np.stack([x + u*.06, -.150 - .03*v + .014*np.sin(u*6+sd), .99 - .56*v], -1), 9, 26, 'robe_f', CLOTH, 3, sd)
cloth(lambda u, v: np.stack([np.sin(u*1.55)*(.185+.07*v), .02 + np.cos(u*1.55)*(.155+.10*v) + .016*np.sin(u*13), 1.0 - .74*v], -1), 40, 30, 'robe_b', CLOTH, 9, 5)
cw = lambda p: (lambda t: {'spine_03': max(0, 1-t*6)} | {'cape_1': min(1, t*6) * max(0, 1 - max(0, t-.20)/.22), 'cape_2': max(0, min((t-.20)/.22, 1 - max(0, t-.52)/.25)), 'cape_3': max(0, (t-.52)/.25) if t < .77 else 1.})(max(0, min(1, (1.56 - p[2]) / 1.36)))
cloth(lambda u, v: np.stack([u*(.215 + .22*v**.8) + .03*np.sin(v*5)*v, .150 + .06*(1-u*u) + .16*v + (.022 + .045*v)*np.sin(u*10.5 + v*1.2) + .016*np.sin(u*23+1+v*2), 1.565 - 1.36*v - .03*np.abs(u)], -1), 52, 60, cw, RED, 16, 8)
# ------------------------------------------------ helm: tall, split by a crest, two horns, narrow burning eyes
hb = 'head'; H = lambda *a, **k: shell(*a, c=(0, -.012, 1.80), **k)
H([(.150,.030,.040,0),(.120,.074,.094,0),(.04,.088,.110,0),(-.04,.088,.108,0),(-.12,.078,.092,0),(-.17,.066,.080,0)], -PI, PI, hb, CLOTH, n=36, k=12, rim=0)
hp = lambda *a, **k: plate(*a, hb, None, (0, -.012, 1.80), th=.007, **k)
# the skull: two sheets that meet in a sharp comb and rise to a point
for s in (-1, 1): shell([(.236,.004,.020,-.012),(.205,.030,.060,-.004),(.150,.066,.098,0),(.085,.090,.122,0),(.030,.098,.130,0),(-.045,.099,.126,0),(-.120,.092,.112,0),(-.165,.098,.116,0)], *((.0, PI) if s > 0 else (-PI, .0)), hb, c=(0, -.004, 1.80), n=22, k=16, keel=.0, rim=0, power=1.75, lip=False) if False else None
def skull():
    zz = [-.165,-.12,-.045,.03,.075,.108,.138,.164,.188,.203]; th = np.linspace(.0, TAU, 57); V = []; C_ = []
    for z in np.interp(np.linspace(0, 1, 26), np.linspace(0, 1, 10), zz):
        rx, ry = np.interp(z, zz, [.104,.100,.106,.106,.099,.085,.064,.040,.016,.002]), np.interp(z, zz, [.118,.112,.126,.130,.124,.110,.088,.060,.030,.004]); p = 1.45; cx, sy = np.sin(th), -np.cos(th); q = (np.abs(cx)**p + np.abs(sy)**p) ** (-1/p); V.append(np.stack([cx*q*rx, sy*q*ry*(1 + .10*np.exp(-(cx/.16)**2)) - .012 - .020*max(0, z)/.25, 0*cx + 1.80 + z], -1)); C_.append(np.stack([.22 + .7*np.exp(-(cx/.10)**2), np.ones(57), np.zeros(57)], -1))
    V, C_ = np.array(V), np.array(C_); F = [f for f in grid(26, 57) if not (V.reshape(-1,3)[list(f)][:, 2].mean() < 1.862 and V.reshape(-1,3)[list(f)][:, 1].mean() < -.030)]; add(V.reshape(-1, 3), F, hb, IRON, C_.reshape(-1, 3))
skull()
for i_ in range(2): hp([(.075-.045*i_,.100+.006*i_,.138+.008*i_,.004),(.040-.040*i_,.107+.004*i_,.148+.006*i_,.007),(.000-.020*i_,.108+.003*i_,.150+.005*i_,.009)], 1.55, n=45, drop=.004, cusps=0, keel=.16, up=0, bord=.003, vee=.052)
for s in (-1, 1): plate([(.050,.112,.150,.006),(.004,.112,.150,.006)], .36, hb, rot(0,0,s*1.02), (0,-.008,1.812), n=15, drop=.030, cusps=1, keel=.10, th=.006, sk=.020)
blade((0,-.166,1.812), (0,.16,1), .185, .036, hb, (0,-1,0), EDGE, (0,.42,0)); blade((0,-.166,1.835), (0,.16,-1), .185, .021, hb, (0,-1,0), EDGE, (0,.10,0))
for s in (-1, 1): # cheeks: long, folded, meeting at the chin and leaving a black slit either side of the nose
    zc = [-.018,-.03,-.075,-.12,-.165,-.200]; a0 = [.30,.25,.21,.17,.10,.02]; a1 = [1.72,1.72,1.66,1.50,1.10,.50]; rx = [.101,.102,.100,.094,.082,.066]; ry = [.142,.144,.143,.138,.130,.120]; K_, N_ = 13, 15; G_ = np.empty((K_, N_, 3)); W_ = np.empty((K_, N_, 3))
    for i, e in enumerate(np.linspace(0, 1, K_)):
        f = lambda a: np.interp(e, np.linspace(0, 1, 6), a); t = np.linspace(f(a0), f(a1), N_); uu = np.linspace(0, 1, N_); fold = .015*np.exp(-((uu-.30)/.09)**2) + .004*(uu < .08) + .004*(uu > .93); q = (np.abs(np.sin(t))**1.9 + np.abs(np.cos(t))**1.9) ** (-1/1.9); G_[i] = np.stack([s*np.sin(t)*q*(f(rx)+fold), -np.cos(t)*q*(f(ry)+fold) - .012, 1.80 + f(zc) + (.045*(1-e)+.020)*uu - .018*(e > .99)*0], -1); W_[i] = np.stack([.2 + .75*(uu < .08) + .45*np.exp(-((uu-.30)/.05)**2) + .6*(uu > .93) + .7*(e > .93), np.ones(N_), np.zeros(N_)], -1)
    F = grid(K_, N_); F = F if s > 0 else [q[::-1] for q in F]; add(G_.reshape(-1, 3), F, hb, IRON, W_.reshape(-1, 3)); add((G_*[.94,.95,1]).reshape(-1, 3), [q[::-1] for q in F], hb, MAIL, (.1,.4,0))
for s in (-1, 1): e = np.array([[s*.020,-.1600,1.7985],[s*.052,-.1530,1.8130],[s*.088,-.1230,1.8310],[s*.056,-.1530,1.8010],[s*.024,-.1605,1.7885]]); add(np.concatenate([e, e+[0,.02,0]]), [(0,1,3,4),(1,2,3)] if s > 0 else [(4,3,1,0),(3,2,1)], hb, VOID, (0,1,9.))
for s in (-1, 1): # horns: slim, ridged, rising from the temples and closing over him
    t = np.linspace(0, 1, 22); P = np.stack([s*(.098 + .050*np.sin(t*PI*.62) - .020*t**3), -.030 + .010*t - .035*t*t, 1.815 + .300*t], 1); rr = (.021*(1-t)**.75+.0012) * (1 + .07*np.sin(t*46)); tube(P, rr, hb, IRON, 8, .72, np.stack([np.repeat(.35+.6*t, 8), np.ones(176), np.zeros(176)], 1))
    plate([(.030,.030,.040,0),(-.030,.030,.040,0)], 1.3, hb, rot(0,0,s*PI/2), (s*.082,-.020,1.815), n=13, drop=.028, cusps=1, up=.040, keel=.25, th=.005); blade((s*.100,-.01,1.800), (s*.55,.55,.62), .070, .020, hb, (s,-.6,0), bend=(0,0,.3))
shell([(1.660,.098,.105,.0),(1.60,.118,.118,.0),(1.535,.170,.148,.0)], -PI, PI, 'spine_03', CLOTH, n=44, k=6, rim=0)
for i in range(2): plate([(1.665-.045*i,.104+.018*i,.112+.014*i,0),(1.60-.045*i,.128+.022*i,.128+.018*i,0)], PI*.97, 'spine_03', rot(0,0,PI), (0,0,0), n=49, drop=.024, cusps=6, up=.012, keel=0)
# ------------------------------------------------ shoulders: a great one on the left, a broken one on the right
def pauldron(s, g, w, w2, lames):
    R = rot(0, s*.36, 0) @ rot(0, 0, s*1.22); c = A(s*.232, .0, 1.515)
    for i in range(lames)[::-1]:
        r = (.132 + .010*i)*g; z = (.022 - .098*i)*g; f = i == 0
        plate([(z+.100*g, r*(.16 if f else .84), r*(.20 if f else .84), 0), (z+.076*g, r*(.62 if f else .92), r*(.66 if f else .92), 0), (z+.030*g, r*(.94 if f else 1.), r*(.97 if f else 1.02), 0), (z-.030*g, r*1.10, r*1.12, 0), (z-.072*g, r*1.27, r*1.27, 0)], 2.25 - .15*i, w if i < 2 else w2, R, c + A(s*.012*i, 0, 0), n=71, drop=.050*g, cusps=4, keel=.09, th=.012, bite=2, bord=.0050)
    return R, c
R, c = pauldron(1, 1.24, 'clavicle_l', 'upperarm_l', 3)
# a standing collar of forged plate over his left shoulder, rising to one broad curved point
for t_, h_, w_, l_ in ((0.,.175,.066,.10), (-.62,.095,.042,.06), (.62,.105,.044,.06)): blade(c + A(.018 + .02*abs(t_), t_*.105, .096 - .02*abs(t_)), (.34, t_*.35, 1), h_, w_, 'clavicle_l', (1,0,-.3), bend=(-.55,0,.1), k=12)
R, c = pauldron(-1, .98, 'clavicle_r', 'upperarm_r', 2); blade(c + A(-.020,.02,.075), (-.5,.2,1), .105, .044, 'clavicle_r', (1,0,.3), bend=(.6,0,0), k=10)
# ------------------------------------------------ arms, hands closed on a staff, legs
for s, k in ((1,'_l'),(-1,'_r')):
    a, b, c = [B[n+k][1] for n in ('upperarm','lowerarm','hand')]; g = 1.10 if s > 0 else 1.; ax = norm(b-a); d = norm(c-b)
    tube([a, (a+b)/2, b, b+(c-b)*.06], [.066,.062,.050,.048], 'upperarm'+k, MAIL, 12, k=9, col=(.1,.8,0)); tube([b-(c-b)*.05, (b+c)/2, c], [.050,.052,.038], 'lowerarm'+k, MAIL, 12, k=7, col=(.1,.8,0))
    out = norm(A(s*.9,.12,.15)); RU, RL = limb(ax, out), limb(d, out); Lu, L = np.linalg.norm(b-a), np.linalg.norm(c-b)
    for i in range(3)[::-1]: r = (.079 + .004*i)*g; plate([(.030,r*.93,r*.93,0),(-.020,r,r,0),(-.060,r*1.10,r*1.10,0)], 2.0, 'upperarm'+k, RU, a + (b-a)*(.50+.17*i), n=31, drop=.030, cusps=2, keel=.06, th=.007, bite=1)
    plate([(.078,.052*g,.052*g,0),(.030,.082*g,.088*g,0),(-.030,.086*g,.092*g,0),(-.080,.066*g,.070*g,0)], 1.75, 'lowerarm'+k, RL, b + d*.004, n=35, drop=.045, cusps=1, up=.050, keel=.16, th=.008, bite=1); blade(b + out*.066*g + d*.03, out*.42 - d, .150*g, .046, 'lowerarm'+k, out, bend=tuple(-out*.30), k=10)
    plate([(.02,.064*g,.062*g,0),(-L*.30,.070*g,.067*g,0),(-L*.62,.058*g,.056*g,0),(-L*.80,.060*g,.058*g,0)], 2.75, 'lowerarm'+k, RL, b + d*.050, n=41, drop=.012, cusps=2, keel=.10, th=.007, bite=1); plate([(0,.060*g,.058*g,0),(-.050,.076*g,.072*g,0)], 2.5, 'lowerarm'+k, RL, b + d*L*.80, n=35, drop=.030, cusps=2, keel=.08, th=.006)
    for u_ in (-1, 1): sd = norm(np.cross(d, out))*u_; blade(b + d*L*.30 + out*.058*g + sd*.028, d, L*.42, .010, 'lowerarm'+k, out, EDGE); 
    plate([(.0,.050,.044,0),(-.050,.052,.046,0),(-.085,.044,.040,0)], 1.5, 'hand'+k, RL, c + d*.005, n=21, drop=.020, cusps=2, keel=.10, th=.005)
    side = norm(np.cross(d, out)); tube([c, c+d*.045, c+d*.085], [.040,.050,.044], 'hand'+k, IRON, 10, .75, k=5)
    for i in range(4):
        P = [c + d*.080 + side*(i-1.5)*.023]; h = d.copy()
        for l, an in ((.036,.9),(.030,1.0),(.024,1.0)): h = norm(h*math.cos(an) - out*math.sin(an)); P.append(P[-1]+h*l)
        tube(P, [.0145,.0145,.012,.006], 'hand'+k, IRON, 6, k=8, col=(.7,1,0), up=tuple(side))
    tube([c+d*.03+side*.045, c+d*.065+side*.060-out*.02, c+d*.080+side*.040-out*.055], [.017,.015,.008], 'hand'+k, IRON, 6, col=(.6,1,0))
    h, n, f = [B[x+k][1] for x in ('thigh','calf','foot')]; t = norm(n-h); u = norm(f-n)
    tube([h+A(0,0,.03),(h+n)/2,n], [.100,.088,.062], 'thigh'+k, MAIL, 14, k=9, col=(.1,.7,0)); tube([n,(n+f)/2,f], [.060,.062,.045], 'calf'+k, MAIL, 12, k=7, col=(.1,.7,0))
    fr = A(s*.25,-1,0); RT, RC = limb(t, fr), limb(u, fr); Lg = np.linalg.norm(f-n); Lt = np.linalg.norm(n-h)
    for i in range(2)[::-1]: r = .098 - .006*i; plate([(.045,r*.98,r*.98,0),(-.075,r*1.05,r*1.05,0)], 1.9, 'thigh'+k, RT, h+(n-h)*(.55+.22*i), n=35, drop=.035, cusps=1, keel=.07, th=.007, bite=1)
    plate([(.095,.062,.066,0),(.040,.086,.092,0),(-.030,.088,.096,0),(-.095,.068,.072,0)], 1.55, 'calf'+k, RC, n+A(0,-.004,0), n=33, drop=.050, cusps=1, up=.060, keel=.20, th=.008, bite=1); plate([(.05,.050,.050,0),(-.05,.050,.050,0)], 1.2, 'calf'+k, limb(u, A(s,-.1,0)), n+A(s*.045,.0,0), n=15, drop=.035, cusps=1, up=.045, keel=.3, th=.006)
    plate([(-Lg*.12,.076,.078,0),(-Lg*.38,.086,.088,0),(-Lg*.72,.066,.070,0),(-Lg*.93,.068,.074,0)], 2.85, 'calf'+k, RC, n, n=45, drop=.030, cusps=2, keel=.14, th=.007, bite=1)
    tube([f+A(0,.075,-.050),f+A(0,.0,-.030),f+A(s*.012,-.09,-.040),f+A(s*.02,-.17,-.062),f+A(s*.026,-.245,-.082)], [.050,.064,.058,.046,.012], 'foot'+k, IRON, 12, .78, k=16, up=(0,0,1), col=(.5,1,0))
    for i in range(4): p = f+A(s*.004*i, -.01-.047*i, -.026-.010*i); tube([p,p+A(0,-.010,-.002)], [.066-.004*i]*2, 'foot'+k, EDGE, 12, .78, cap=False, up=(0,0,1), col=(.85,1,0))
# ------------------------------------------------ into Blender: skeleton, skin, shade, export
V = np.concatenate(VV); C = np.concatenate(CC)
# nothing forged by hand is perfectly round: every plate is beaten out of true, and shared points move together
sys.path.insert(0, __file__.rsplit('/', 1)[0] + '/../../../tools/enemies'); from forge import noise as nz_
mf = np.zeros(len(V), int); [mf.__setitem__(list(f), m_) for f, m_ in zip(FF, MM)]; hard = np.isin(mf, (IRON, EDGE, MAIL)) & ((V[:, 2] < 1.77) | (V[:, 2] > 1.83)); D_ = np.stack([nz_(V, 13, 2, i) * .0062 + nz_(V, 42, 2, 9+i) * .0026 for i in range(3)], 1); V = V + D_ * hard[:, None]
print('vertices', len(V), 'faces', len(FF)); me = bpy.data.meshes.new('Knight'); me.from_pydata(V.tolist(), [], FF); me.update(); ob = bpy.data.objects.new('Knight', me); S.collection.objects.link(ob); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li); fn = np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal', fn); fn = np.abs(fn.reshape(-1, 3)); lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt); pi_ = np.repeat(np.arange(len(lt)), lt); ax = fn.argmax(1)[pi_]; P = V[li]; uv = np.where((ax == 0)[:, None], P[:, [1, 2]], np.where((ax == 1)[:, None], P[:, [0, 2]], P[:, [0, 1]]))
l1 = me.uv_layers.new(name='uv'); l1.data.foreach_set('uv', uv.ravel()); l2 = me.uv_layers.new(name='id'); l2.data.foreach_set('uv', np.stack([np.array(MM)[pi_] / 8 + .0625, np.zeros(len(pi_))], 1).ravel())
S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.world = bpy.data.worlds.new('w'); S.world.light_settings.distance = .16; ao = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = ao; S.render.bake.target = 'VERTEX_COLORS'; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); a = np.empty(len(V)*4); ao.data.foreach_get('color', a); a = np.clip(a.reshape(-1, 4)[:, 0] * 1.25, 0, 1); me.color_attributes.remove(ao)
q = np.ones((len(V), 4)); q[:, 0] = np.clip(C[:, 0], 0, 1); q[:, 1] = C[:, 1] * (.25 + .75 * a); q[:, 2] = np.sqrt(np.clip(C[:, 2], 0, 9) / 9); at = me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT'); at.data.foreach_set('color', q.ravel()); me.color_attributes.active_color = at
arm = bpy.data.armatures.new('rig'); ro = bpy.data.objects.new('Armature', arm); S.collection.objects.link(ro); ob.select_set(False); ro.select_set(True); bpy.context.view_layer.objects.active = ro; bpy.ops.object.mode_set(mode='EDIT'); eb = {}
for n, (p, h) in B.items(): b = arm.edit_bones.new(n); b.head = h; b.tail = h + A(0, 0, .08); b.parent = eb.get(p); eb[n] = b
bpy.ops.object.mode_set(mode='OBJECT'); gr = {n: ob.vertex_groups.new(name=n) for n in B}; by = {}
for i, w in enumerate(WW):
    for n, x in ({w: 1.} if isinstance(w, str) else w).items():
        if x > .001: by.setdefault((n, round(x, 2)), []).append(i)
for (n, x), l in by.items(): gr[n].add(l, x, 'REPLACE')
ob.parent = ro; md = ob.modifiers.new('a', 'ARMATURE'); md.object = ro; es = ob.modifiers.new('e', 'EDGE_SPLIT'); es.split_angle = .55; ob.modifiers.move(1, 0); m = bpy.data.materials.new('armour'); me.materials.append(m); ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=False, export_animations=False, export_skins=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_influences=False)
# the exporter may put an empty white colour layer first: point the game at the painted one
import json, struct
d = open(OUT, 'rb').read(); l = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20+l]); at_ = j['meshes'][0]['primitives'][0]['attributes']
if 'COLOR_1' in at_: at_['COLOR_0'] = at_.pop('COLOR_1')
q_ = json.dumps(j).encode(); q_ += b' ' * (-len(q_) % 4); d = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(q_) + len(d) - 20 - l) + struct.pack('<I', len(q_)) + b'JSON' + q_ + d[20+l:]; open(OUT, 'wb').write(d)
if len(sys.argv) > 2:
    m.use_nodes = True; N_, L_ = m.node_tree.nodes, m.node_tree.links; b = N_['Principled BSDF']; vc = N_.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'; sp = N_.new('ShaderNodeSeparateColor'); L_.new(vc.outputs[0], sp.inputs[0]); uvn = N_.new('ShaderNodeUVMap'); uvn.uv_map = 'id'; sx = N_.new('ShaderNodeSeparateXYZ'); L_.new(uvn.outputs[0], sx.inputs[0]); r = N_.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; cs = [(.20,.20,.215),(.34,.25,.16),(.02,.017,.02),(.01,0,.03),(.05,.05,.055),(.14,.012,.014),(.52,.51,.51)]; e = r.color_ramp.elements; e[0].color = (*cs[0], 1); e[1].position = .125; e[1].color = (*cs[1], 1)
    for i in range(2, 7): z = e.new(i/8); z.color = (*cs[i], 1)
    L_.new(sx.outputs[0], r.inputs[0]); L_.new(r.outputs[0], b.inputs['Base Color']); b.inputs['Metallic'].default_value = .75; b.inputs['Roughness'].default_value = .36; b.inputs['Emission Color'].default_value = (.35,.07,1,1); pw = N_.new('ShaderNodeMath'); pw.operation = 'MULTIPLY'; pw.inputs[1].default_value = 5; L_.new(sp.outputs[2], pw.inputs[0]); L_.new(pw.outputs[0], b.inputs['Emission Strength'])
    S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.10,.11,.14,1)
    for p, en, c, z in (((-2.5,-3,4),260,(1,.9,.82),1.2),((3,1.5,3),320,(1,.35,.16),1.),((-3,2,2),130,(.5,.35,1),1.)): l = bpy.data.lights.new('l','AREA'); l.energy = en; l.color = c; l.size = z; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; import mathutils; o.rotation_euler = (mathutils.Vector((0,0,1.2))-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; cam.lens = 60; S.render.resolution_x = 620; S.render.resolution_y = 900; S.cycles.samples = 24; S.cycles.use_denoising = True
    for i, (p, t) in enumerate((((-.9,-3.9,1.6),(0,0,1.05)), ((-.45,-1.75,1.75),(0,0,1.48)), ((2.0,3.2,2.2),(0,0,1.05)))): co.location = p; co.rotation_euler = (mathutils.Vector(t)-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler(); S.render.filepath = f'{sys.argv[2]}_{i}.png'; bpy.ops.render.render(write_still=True)
