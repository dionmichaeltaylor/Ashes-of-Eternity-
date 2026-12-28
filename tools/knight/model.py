"""The Void Knight you play: blackened steel, a breastplate that burst outwards, and the void behind it.
   Every loose fragment has its own bone, so the game can let them drift and pull them apart.
   python3 model.py OUT.glb [preview.png]"""
import bpy, sys, math, numpy as np
OUT = sys.argv[1]; rnd = np.random.default_rng(23); PI, TAU = math.pi, math.tau; A = lambda *a: np.array(a, float)
IRON, TRIM, CLOTH, VOID, MAIL, RED = range(6)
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
    if lip and rim: tube(O[-1], [rim] * n, w, TRIM, 5, cap=not full, col=(.85, 1, 0), up=(.01, .02, 1))
    return O
spine = lambda p: {'spine_03': min(1, max(0, (p[2]-1.24)/.12)), 'spine_02': 1 - min(1, max(0, (p[2]-1.24)/.12))}
# ------------------------------------------------ the torso surface, and the hole blown through it
def torso(th, z):
    zz = [1.14, 1.20, 1.28, 1.36, 1.44, 1.52, 1.58]; rx = np.interp(z, zz, [.165, .180, .212, .238, .250, .225, .150]); ry = np.interp(z, zz, [.135, .145, .165, .180, .182, .160, .125]); cx, sy = np.sin(th), -np.cos(th); p = 2.25; q = (np.abs(cx) ** p + np.abs(sy) ** p) ** (-1/p); kk = 1 + .13 * np.maximum(0, 1 - np.abs(th) / .5) ** 1.5; return np.stack([cx * q * rx, sy * q * ry * kk, z], -1)
hc = A(-.20, 1.385)  # hole centre: angle, height
HP = [(0,.60,.05),(28,.46,.085),(55,.62,.115),(80,.34,.135),(104,.52,.150),(130,.70,.115),(158,.62,.090),(180,.98,.045),(200,.80,.00),(226,.95,-.10),(250,.46,-.115),(272,.40,-.165),(292,.22,-.105),(318,.56,-.140),(340,.42,-.050)]
pts = A(*[(math.cos(math.radians(a)) * abs(w) if False else 0, 0) for a, w, _ in HP]); ang = np.radians([h[0] for h in HP]); jr = np.array([h[1] for h in HP])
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
    poly = np.array(poly, float); c = poly.mean(0); poly = c + (poly - c) * (1.28 if th > .01 else 1.); m = []
    for a in range(len(poly)):
        for t in (0, .5): q = poly[a] * (1-t) + poly[(a+1) % len(poly)] * t; m.append(q + rnd.normal(0, 1, 2) * [.012, .002] * (t > 0))
    m = np.array(m); n = len(m); ctr = torso(c[0], c[1]); nr = norm(ctr * [1, 1.4, 0]); T = rot(*turn); at = ctr + nr * push[0] + A(*push[1:]); f = lambda q, o: (torso(q[:, 0], q[:, 1]) - ctr + nr * o) @ T.T + at
    ring = [f(c + (m-c) * .80, .5*th), f(m, 0.), f(m, -.55*th), f(c + (m-c) * .82, -th)]; V = np.concatenate([f(c[None] , .72*th)] + ring + [f(c[None], -th)]); F = [(0, 1+j, 1+(j+1) % n) for j in range(n)] + [(1+k*n+j, 1+(k+1)*n+j, 1+(k+1)*n+(j+1) % n, 1+k*n+(j+1) % n) for k in range(3) for j in range(n)] + [(1+4*n, 1+3*n+(j+1) % n, 1+3*n+j) for j in range(n)]
    cl = np.concatenate([[(.25,1,0)], np.tile((.55,1,0),(n,1)), np.tile((1.,1,0.),(n,1)), np.tile((.5,1,.35),(n,1)), np.tile((.2,1,.9),(n,1)), [(.2,1,.7)]]); add(V, F, bone, IRON, cl); return at
SH = [([(-.62,1.50),(-.30,1.53),(-.22,1.46),(-.44,1.42)], (.075,-.05,-.02,.02), (.35,.25,-.25)), ([(-1.02,1.46),(-.70,1.47),(-.62,1.39),(-.80,1.34),(-1.06,1.38)], (.10,-.09,-.03,.03), (-.2,.5,.3)), ([(-1.10,1.34),(-.72,1.33),(-.60,1.26),(-.86,1.21),(-1.12,1.27)], (.105,-.08,-.02,-.02), (.3,-.4,-.35)), ([(-.50,1.36),(-.30,1.39),(-.20,1.33),(-.36,1.29)], (.085,-.02,-.05,.0), (-.5,.2,.6)), ([(-.46,1.26),(-.16,1.27),(-.12,1.21),(-.34,1.19)], (.065,-.02,-.03,-.03), (.45,.1,-.2)), ([(.05,1.47),(.26,1.46),(.20,1.40),(.06,1.41)], (.080,.03,-.04,.03), (.2,-.4,.5)), ([(-1.36,1.50),(-1.12,1.53),(-1.04,1.46),(-1.26,1.44)], (.12,-.10,.0,.08), (.5,.4,.1))]
for i, (p, u, t) in enumerate(SH): B[f'shard_{i}'] = ('spine_03', None); B[f'shard_{i}'] = ('spine_03', shard(i, p, u, t, f'shard_{i}'))
for i in range(12):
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
    big = 1.14 if s > 0 else 1.
    for i in range(4): r = .125 + .014*i; z = 1.02 - .092*i; shell([(z+.045, r*.92, r*.95, 0), (z, r*1.06, r*1.06, 0), (z-.075, r*1.15*big, r*1.12, 0)], -1.25, 1.25, 'robe'+kk, n=19, k=6, keel=.10, jag=.045, teeth=1 if i == 3 else 3, c=(s*(.085+.012*i), .0, 0), R=rot(0, 0, s*(1.10)) , rim=.006, thick=.009)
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
cloth(lambda u, v: np.stack([u*.082*(1+.12*v), -.176 - .035*v + .012*np.sin(u*5+v*4), 1.0 - .66*v], -1), 14, 34, 'robe_f', RED, 5, 2)
for x, sd in ((.115, 3), (-.115, 4)): cloth(lambda u, v: np.stack([x + u*.06, -.150 - .03*v + .014*np.sin(u*6+sd), .99 - .56*v], -1), 9, 26, 'robe_f', CLOTH, 3, sd)
cloth(lambda u, v: np.stack([np.sin(u*1.55)*(.185+.07*v), .02 + np.cos(u*1.55)*(.155+.10*v) + .016*np.sin(u*13), 1.0 - .74*v], -1), 40, 30, 'robe_b', CLOTH, 9, 5)
cw = lambda p: (lambda t: {'spine_03': max(0, 1-t*6)} | {'cape_1': min(1, t*6) * max(0, 1 - max(0, t-.20)/.22), 'cape_2': max(0, min((t-.20)/.22, 1 - max(0, t-.52)/.25)), 'cape_3': max(0, (t-.52)/.25) if t < .77 else 1.})(max(0, min(1, (1.56 - p[2]) / 1.36)))
cloth(lambda u, v: np.stack([u*(.215 + .22*v**.8) + .03*np.sin(v*5)*v, .150 + .06*(1-u*u) + .16*v + (.022 + .045*v)*np.sin(u*10.5 + v*1.2) + .016*np.sin(u*23+1+v*2), 1.565 - 1.36*v - .03*np.abs(u)], -1), 52, 60, cw, RED, 16, 8)
# ------------------------------------------------ helm: tall, split by a crest, two horns, narrow burning eyes
hb = 'head'; H = lambda *a, **k: shell(*a, c=(0, -.012, 1.80), **k)
H([(.190,.010,.014,0),(.172,.045,.060,0),(.120,.080,.102,0),(.04,.094,.118,0),(-.04,.094,.116,0),(-.12,.086,.100,0)], -PI, PI, hb, n=36, k=12, keel=.0, rim=0, power=2.1)
H([(.150,.030,.076,.012),(.085,.090,.128,.012),(.030,.101,.140,.014),(.012,.102,.142,.014)], -1.35, 1.35, hb, n=27, k=7, keel=.13, vee=.030, rim=.0050)
H([(-.022,.100,.138,.014),(-.07,.094,.136,.016),(-.12,.076,.126,.016),(-.185,.040,.108,.012)], .10, 1.45, hb, n=15, k=8, keel=.12, vee=.026, jag=.02, teeth=2, rim=.0045); H([(-.022,.100,.138,.014),(-.07,.094,.136,.016),(-.12,.076,.126,.016),(-.185,.040,.108,.012)], -1.45, -.10, hb, n=15, k=8, keel=.12, vee=.026, jag=.02, teeth=2, rim=.0045)
H([(.015,.092,.126,.012),(-.03,.092,.126,.012)], -1.2, 1.2, hb, CLOTH, n=20, k=3, rim=0, vee=.03)
for s in (-1, 1): e = np.array([[s*.026,-.153,1.7985],[s*.050,-.146,1.8080],[s*.072,-.128,1.8165],[s*.052,-.1465,1.8015],[s*.032,-.153,1.7945]]); add(np.concatenate([e, e+[0,.02,0]]), [(0,1,3,4),(1,2,3)] if s > 0 else [(4,3,1,0),(3,2,1)], hb, VOID, (0,1,9.))
spike((0,-.120,1.86), (0,-.10,1), .17, .030, hb, (0,.55,0), TRIM, 4, .5); tube([(0,-.158,1.83),(0,-.168,1.77),(0,-.150,1.70),(0,-.125,1.63)], [.010,.014,.012,.002], hb, TRIM, 6, .8, (.9,1,0), up=(1,0,0))
for s in (-1, 1):
    t = np.linspace(0, 1, 14); P = np.stack([s*(.090 + .088*np.sin(t*PI*.70) - .030*t**2.5), -.035 + .02*t - .06*t*t, 1.79 + .285*t**1.1], 1); tube(P, .040*(1-t)**.70+.002, hb, IRON, 8, .7, np.stack([np.repeat(.3+.6*t, 8), np.ones(112), np.zeros(112)], 1)); spike((s*.098,-.02,1.79), (s*.7,-.35,-.5), .075, .020, hb, m=TRIM, n=5); spike((s*.10,.02,1.84), (s*1,.35,.35), .10, .020, hb, (0,.2,.3), n=5)
shell([(1.685,.105,.110,.0),(1.62,.118,.118,.0),(1.545,.165,.145,.0)], -PI, PI, 'spine_03', n=44, k=6, top=.045, teeth=9, jag=.02, rim=.005)
for s, a in ((1,.55),(-1,.65),(1,1.5),(-1,1.5)): spike((s*math.sin(a)*.125, -math.cos(a)*.125, 1.60), (s*math.sin(a)*1., -math.cos(a), .9), .12, .030, 'spine_03', (0,0,.3), n=4, flat=.35)
# ------------------------------------------------ shoulders: a great one on the left, a broken one on the right
def pauldron(s, scale, lames, w, w2):
    # An articulated pauldron covers the shoulder joint rather than swallowing
    # the entire humerus. Short overlapping lames follow the upper-arm angle.
    R = rot(0, s*.44, 0)
    for i in range(lames)[::-1]:
        r=(.112 + .012*i)*scale
        z=(.080 - .052*i)*scale
        first=i==0
        shell([(z+.050, r*(.13 if first else .83), r*(.20 if first else .86), 0),
               (z+.026, r*(.77 if first else .94), r*(.80 if first else .98), 0),
               (z, r*.97, r*1.06, 0),
               (z-.038*scale, r*1.04, r*1.11, -.006)],
              -PI*.89, PI*.89, w if i<2 else w2, n=32, k=6,
              jag=.015, teeth=3, c=(s*(.252 + .019*i), .008, 1.545),
              R=R,power=2.25,rim=.0042,thick=.008)
pauldron(1, 1.04, 4, 'clavicle_l', 'upperarm_l')
pauldron(-1, .93, 3, 'clavicle_r', 'upperarm_r')
# The largest broken shoulder spine remains a silhouette landmark; secondary
# spikes are deliberately smaller and follow the outer forged plate.
for p,d,L,r,b in (((.290,.015,1.65),(.30,.05,1.),.21,.035,(-.05,.03,.08)),
                  ((.337,.04,1.605),(1.,.10,.70),.105,.023,(-.08,.01,.2)),
                  ((.286,.10,1.615),(.30,.9,.6),.095,.022,(0,0,.2))):
    spike(p,d,L,r,'clavicle_l',b,IRON,5,.44)
for p,d,L,r,b in (((-.29,.02,1.61),(-.55,.2,1.),.12,.025,(.1,0,.15)),
                  ((-.31,-.04,1.58),(-1.,-.2,.5),.07,.018,(0,0,.15))):
    spike(p,d,L,r,'clavicle_r',b,IRON,5,.44)
# ------------------------------------------------ arms, hands closed on a staff, legs
for s, k in ((1,'_l'),(-1,'_r')):
    a, b, c = [B[n+k][1] for n in ('upperarm','lowerarm','hand')]; g = 1.10 if s > 0 else 1.; ax = norm(b-a); d = norm(c-b)
    tube([a, (a+b)/2, b, b+(c-b)*.06], [.066,.062,.050,.048], 'upperarm'+k, MAIL, 12, k=9, col=(.1,.8,0)); tube([b-(c-b)*.05, (b+c)/2, c], [.050,.052,.038], 'lowerarm'+k, MAIL, 12, k=7, col=(.1,.8,0))
    for i in range(3): p = a + (b-a)*(.36+.17*i); tube([p, p+ax*.030, p+ax*.062], [.066*g,.074*g,.080*g], 'upperarm'+k, IRON, 14, cap=False, k=4, col=(.3,1,0)); tube([p+ax*.060, p+ax*.066], [.082*g,.082*g], 'upperarm'+k, TRIM, 14, cap=False, col=(.9,1,0))
    out = norm(A(s*.9,.35,.15)); tube([b-ax*.055, b, b+d*.055], [.060*g,.080*g,.064*g], 'lowerarm'+k, IRON, 12, k=7); spike(b+out*.05, out+A(0,.2,.4), .11*g, .028, 'lowerarm'+k, (0,0,.3), n=4, flat=.5); spike(b+out*.05-d*.01, out*.6-d, .075, .022, 'lowerarm'+k, n=4, flat=.5)
    q = b+d*.055; L = np.linalg.norm(c-b); tube([q, q+d*L*.30, q+d*L*.62], [.060*g,.069*g,.055*g], 'lowerarm'+k, IRON, 14, .92, k=9, col=(.3,1,0)); tube([q+d*L*.50, q+d*L*.68, q+d*L*.78], [.055*g,.070*g,.080*g], 'lowerarm'+k, IRON, 14, .92, cap=False, k=5, col=(.6,1,0)); tube([q+d*L*.775, q+d*L*.795], [.082*g]*2, 'lowerarm'+k, TRIM, 14, .92, cap=False, col=(.95,1,0))
    for i in range(2): spike(q+d*L*(.22+.28*i)+out*.055*g, out-d*.7, .055, .014, 'lowerarm'+k, m=TRIM, n=4, flat=.4)
    side = norm(np.cross(d, out))
    # True wrist-to-palm taper and four different finger lengths. Dorsal plate
    # stops before the gripping knuckles, with flexible dark mail at joints.
    tube([c,c+d*.035,c+d*.067,c+d*.081],[.030,.041,.043,.035], 'hand'+k, MAIL, 12,.58,k=8,col=(.12,.82,0),up=tuple(out))
    tube([c+d*.013,c+d*.035,c+d*.062,c+d*.074],[.034,.043,.045,.036], 'hand'+k, IRON, 12,.60,k=7,up=tuple(out),col=(.37,1,0))
    finger_lengths=[.082,.099,.094,.071]
    for i,Lf in enumerate(finger_lengths):
        P=[c+d*(.071-.006*abs(i-1.5))+side*(i-1.5)*.020]
        h=d.copy()
        for l,an in ((Lf*.42,.75),(Lf*.34,.95),(Lf*.24,1.10)):
            h=norm(h*math.cos(an)-out*math.sin(an));P.append(P[-1]+h*l)
        rr=.0105 if i==3 else .012
        tube(P,[rr,rr*.94,rr*.81,rr*.52], 'hand'+k, MAIL,7,k=8,
             col=(.26,.88,0),up=tuple(side))
        # Forged knuckle scales, following the metacarpal silhouette instead
        # of four identical claws. Still rigid to hand as the original rig.
        tube([P[0]+out*.006,(P[0]+P[1])*.5+out*.005,P[1]+out*.003],
             [rr*.79,rr*1.00,rr*.77], 'hand'+k, IRON,6,.62,k=4,
             col=(.46,1,0),up=tuple(side))
    ts=side*(1 if s>0 else -1)
    tube([c+d*.025+ts*.037,c+d*.046+ts*.052-out*.014,
          c+d*.071+ts*.039-out*.047,c+d*.075+ts*.017-out*.053],
          [.016,.014,.012,.007], 'hand'+k, IRON, 8,.80,k=8,col=(.40,1,0),up=tuple(ts))
    h, n, f = [B[x+k][1] for x in ('thigh','calf','foot')]; t = norm(n-h); u = norm(f-n)
    tube([h+A(0,0,.03),(h+n)/2,n], [.100,.088,.062], 'thigh'+k, MAIL, 14, k=9, col=(.1,.7,0)); tube([n,(n+f)/2,f], [.060,.062,.045], 'calf'+k, MAIL, 12, k=7, col=(.1,.7,0))
    for i in range(3): p = h+(n-h)*(.34+.19*i); tube([p,p+t*.05,p+t*.095], [.100-.007*i,.102-.007*i,.106-.008*i], 'thigh'+k, IRON, 16, cap=False, k=4); tube([p+t*.092,p+t*.099], [.108-.008*i]*2, 'thigh'+k, TRIM, 16, cap=False, col=(.9,1,0))
    tube([n-t*.075,n,n+u*.075], [.074,.090,.074], 'calf'+k, IRON, 14, k=7); spike(n+A(0,-.07,.01),(s*.15,-1,.45),.095,.028,'calf'+k,(0,0,.35),n=4,flat=.6); spike(n+A(s*.07,-.02,0),(s*1,-.1,.3),.06,.020,'calf'+k,(0,0,.3),n=4,flat=.6)
    Lg = np.linalg.norm(f-n); tube([n+u*.06,n+u*Lg*.42,n+u*Lg*.80,n+u*Lg*.92], [.074,.084,.062,.070], 'calf'+k, IRON, 16, k=13); tube([n+u*Lg*.90,n+u*Lg*.925], [.073]*2, 'calf'+k, TRIM, 14, cap=False, col=(.95,1,0)); tube([n+u*.08+A(0,-.080,0),n+u*Lg*.45+A(0,-.090,0),n+u*Lg*.86+A(0,-.066,0)], [.004,.012,.004], 'calf'+k, TRIM, 6, col=(.9,1,0), up=(1,0,0), k=7)
    tube([f+A(0,.075,-.050),f+A(0,.0,-.030),f+A(s*.012,-.09,-.040),f+A(s*.02,-.17,-.062),f+A(s*.026,-.245,-.082)], [.050,.064,.058,.046,.012], 'foot'+k, IRON, 12, .78, k=16, up=(0,0,1), col=(.5,1,0))
    for i in range(4): p = f+A(s*.004*i, -.01-.047*i, -.026-.010*i); tube([p,p+A(0,-.010,-.002)], [.066-.004*i]*2, 'foot'+k, TRIM, 12, .78, cap=False, up=(0,0,1), col=(.85,1,0))
    # Flat boot sole: heel, arch, ball, and tapered toe. Physically grounded
    # contact points prevent the original rounded sabot from reading as a toy.
    profile=A((-.037,.070),(.037,.070),(.049,.022),(.051,-.079),
              (.058,-.156),(.045,-.217),(.019,-.244),(-.027,-.237),
              (-.051,-.186),(-.044,-.086),(-.035,-.006))
    profile[:,0] *= s
    sole=[]
    for z,fac in ((.013,.92),(.019,1.),(.037,.97)):
        sole.append(np.stack([f[0]+profile[:,0]*fac, f[1]+profile[:,1],
                              np.full(len(profile),z)],1))
    Q=np.concatenate(sole); nsole=len(profile)
    faces=grid(3,nsole,True)+[tuple(range(nsole))[::-1],tuple(2*nsole+j for j in range(nsole))]
    if s<0: faces=[q[::-1] for q in faces]
    add(Q,faces,'foot'+k,MAIL,(.12,.82,0))
# ------------------------------------------------ into Blender: skeleton, skin, shade, export
V = np.concatenate(VV); C = np.concatenate(CC); print('vertices', len(V), 'faces', len(FF)); me = bpy.data.meshes.new('Knight'); me.from_pydata(V.tolist(), [], FF); me.update(); ob = bpy.data.objects.new('Knight', me); S.collection.objects.link(ob); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li); fn = np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal', fn); fn = np.abs(fn.reshape(-1, 3)); lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt); pi_ = np.repeat(np.arange(len(lt)), lt); ax = fn.argmax(1)[pi_]; P = V[li]; uv = np.where((ax == 0)[:, None], P[:, [1, 2]], np.where((ax == 1)[:, None], P[:, [0, 2]], P[:, [0, 1]]))
l1 = me.uv_layers.new(name='uv'); l1.data.foreach_set('uv', uv.ravel()); l2 = me.uv_layers.new(name='id'); l2.data.foreach_set('uv', np.stack([np.array(MM)[pi_] / 8 + .0625, np.zeros(len(pi_))], 1).ravel())
S.render.engine = 'CYCLES'; S.cycles.samples = 12; S.render.threads_mode = "FIXED"; S.render.threads = 2; S.world = bpy.data.worlds.new('w'); S.world.light_settings.distance = .16; ao = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = ao; S.render.bake.target = 'VERTEX_COLORS'; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); a = np.empty(len(V)*4); ao.data.foreach_get('color', a); a = np.clip(a.reshape(-1, 4)[:, 0] * 1.25, 0, 1); me.color_attributes.remove(ao)
q = np.ones((len(V), 4)); q[:, 0] = np.clip(C[:, 0], 0, 1); q[:, 1] = C[:, 1] * (.25 + .75 * a); q[:, 2] = np.sqrt(np.clip(C[:, 2], 0, 9) / 9); at = me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT'); at.data.foreach_set('color', q.ravel()); me.color_attributes.active_color = at
arm = bpy.data.armatures.new('rig'); ro = bpy.data.objects.new('Armature', arm); S.collection.objects.link(ro); ob.select_set(False); ro.select_set(True); bpy.context.view_layer.objects.active = ro; bpy.ops.object.mode_set(mode='EDIT'); eb = {}
for n, (p, h) in B.items(): b = arm.edit_bones.new(n); b.head = h; b.tail = h + A(0, 0, .08); b.parent = eb.get(p); eb[n] = b
bpy.ops.object.mode_set(mode='OBJECT'); gr = {n: ob.vertex_groups.new(name=n) for n in B}; by = {}
for i, w in enumerate(WW):
    for n, x in ({w: 1.} if isinstance(w, str) else w).items():
        if x > .001: by.setdefault((n, round(x, 2)), []).append(i)
for (n, x), l in by.items(): gr[n].add(l, x, 'REPLACE')
ob.parent = ro; md = ob.modifiers.new('a', 'ARMATURE'); md.object = ro; es = ob.modifiers.new('e', 'EDGE_SPLIT'); es.split_angle = .75; ob.modifiers.move(1, 0); m = bpy.data.materials.new('armour'); me.materials.append(m); ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=False, export_animations=False, export_skins=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_influences=False)
# the exporter may put an empty white colour layer first: point the game at the painted one
import json, struct
d = open(OUT, 'rb').read(); l = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20+l]); at_ = j['meshes'][0]['primitives'][0]['attributes']
if 'COLOR_1' in at_: at_['COLOR_0'] = at_.pop('COLOR_1')
q_ = json.dumps(j).encode(); q_ += b' ' * (-len(q_) % 4); d = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(q_) + len(d) - 20 - l) + struct.pack('<I', len(q_)) + b'JSON' + q_ + d[20+l:]; open(OUT, 'wb').write(d)
if len(sys.argv) > 2:
    m.use_nodes = True; N_, L_ = m.node_tree.nodes, m.node_tree.links; b = N_['Principled BSDF']; vc = N_.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'; sp = N_.new('ShaderNodeSeparateColor'); L_.new(vc.outputs[0], sp.inputs[0]); uvn = N_.new('ShaderNodeUVMap'); uvn.uv_map = 'id'; sx = N_.new('ShaderNodeSeparateXYZ'); L_.new(uvn.outputs[0], sx.inputs[0]); r = N_.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; cs = [(.10,.10,.115),(.34,.31,.28),(.02,.017,.02),(.01,0,.03),(.05,.05,.055),(.14,.012,.014)]; e = r.color_ramp.elements; e[0].color = (*cs[0], 1); e[1].position = .125; e[1].color = (*cs[1], 1)
    for i in range(2, 6): z = e.new(i/8); z.color = (*cs[i], 1)
    L_.new(sx.outputs[0], r.inputs[0]); L_.new(r.outputs[0], b.inputs['Base Color']); b.inputs['Metallic'].default_value = .75; b.inputs['Roughness'].default_value = .36; b.inputs['Emission Color'].default_value = (.35,.07,1,1); pw = N_.new('ShaderNodeMath'); pw.operation = 'MULTIPLY'; pw.inputs[1].default_value = 5; L_.new(sp.outputs[2], pw.inputs[0]); L_.new(pw.outputs[0], b.inputs['Emission Strength'])
    S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.10,.11,.14,1)
    for p, en, c, z in (((-2.5,-3,4),260,(1,.9,.82),1.2),((3,1.5,3),320,(1,.35,.16),1.),((-3,2,2),130,(.5,.35,1),1.)): l = bpy.data.lights.new('l','AREA'); l.energy = en; l.color = c; l.size = z; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; import mathutils; o.rotation_euler = (mathutils.Vector((0,0,1.2))-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; cam.lens = 60; S.render.resolution_x = 620; S.render.resolution_y = 900; S.cycles.samples = 40; S.cycles.use_denoising = True
    for i, (p, t) in enumerate((((-.9,-3.9,1.6),(0,0,1.05)), ((-.45,-1.75,1.75),(0,0,1.48)), ((2.0,3.2,2.2),(0,0,1.05)))): co.location = p; co.rotation_euler = (mathutils.Vector(t)-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler(); S.render.filepath = f'{sys.argv[2]}_{i}.png'; bpy.ops.render.render(write_still=True)
