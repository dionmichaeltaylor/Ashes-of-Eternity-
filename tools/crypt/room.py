"""Builds the Chapel Crypt entrance stone by stone, bakes its light, and writes it for Godot.
   python3 room.py OUT_DIR [samples] [lightmap size]"""
import sys, os, json, math, numpy as np
OUT = sys.argv[1]; SPP = int(sys.argv[2]) if len(sys.argv) > 2 else 96; LM = int(sys.argv[3]) if len(sys.argv) > 3 else 2048
os.makedirs(OUT, exist_ok=True); rnd = np.random.default_rng(7); U = rnd.uniform; TAU = math.tau
X0, X1, Y0, Y1, WALL = -12., 12., -9., 10., 5.2
# ---------------------------------------------------------------- noise
P = rnd.permutation(512); P = np.concatenate([P, P, P]); GV = rnd.uniform(-1, 1, 512)
def vn(x, y, z):
    x, y, z = [np.asarray(a, float) for a in np.broadcast_arrays(x, y, z)]; xi, yi, zi = [np.floor(a).astype(int) for a in (x, y, z)]; f = [a - b for a, b in ((x, xi), (y, yi), (z, zi))]; f = [t * t * (3 - 2 * t) for t in f]; h = lambda i, j, k: GV[P[P[P[(xi + i) & 511] + ((yi + j) & 511)] + ((zi + k) & 511)] & 511]
    m = lambda a, b, t: a + (b - a) * t; return m(m(m(h(0,0,0), h(1,0,0), f[0]), m(h(0,1,0), h(1,1,0), f[0]), f[1]), m(m(h(0,0,1), h(1,0,1), f[0]), m(h(0,1,1), h(1,1,1), f[0]), f[1]), f[2])
def fbm(p, s, o=3): a, r = .5, 0; p = np.asarray(p) * s; return sum((.5 ** (i + 1)) * vn(*(p * 2.03 ** i + i * 7.3).T) for i in range(o))
# ---------------------------------------------------------------- pieces: every piece is one rectangle in the light map
MATS = ['floor', 'wall', 'flesh', 'cloth', 'metal', 'wax', 'bone']; pieces = []
def add(mat, V, F, uv, luv, size, tint, dens=1., floor=False): pieces.append(dict(mat=mat, V=np.asarray(V, float), F=np.asarray(F, int), uv=np.asarray(uv, float), luv=np.clip(np.asarray(luv, float), 0, 1), size=size, tint=tint, dens=dens, floor=floor))
def gridF(nu, nv, flip=False):
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); a = (i * nv + j).ravel(); q = np.stack([a, a + nv, a + nv + 1, a + 1], 1); return q[:, ::-1] if flip else q
def slab(c, u, v, w, h, mat='wall', seg=5, bev=.035, rough=.014, gap=.07, tint=1., dens=1., chip=.35, floor=False, seed=None):
    """One dressed stone, seen from the front: worn edges, a bumpy face and the odd broken corner."""
    c, u, v = [np.asarray(a, float) for a in (c, u, v)]; n = np.cross(u, v); s = seed if seed is not None else U(0, 500)
    def line(L): k = max(2, seg); inner = np.linspace(-L / 2 + bev, L / 2 - bev, k); return np.concatenate([[-L / 2 + .004, -L / 2 + .006 + bev * .25], inner, [L / 2 - .006 - bev * .25, L / 2 - .004]])
    a, b = line(w), line(h); A, B = np.meshgrid(a, b, indexing='ij'); A, B = A.ravel(), B.ravel(); e = np.minimum(w / 2 - np.abs(A), h / 2 - np.abs(B)); H = np.where(e < .005, -gap, np.where(e < bev * .6, -bev * .42, 0.))
    q = np.stack([A, B, np.full_like(A, s)], 1); nn = fbm(q + s, 2.3); H = H + (nn * rough * 3 + fbm(q + s * 2, 7., 2) * rough) * (e > .005)
    if U() < chip: k = np.array([rnd.choice([-1, 1]) * w / 2, rnd.choice([-1, 1]) * h / 2]); d = np.hypot(A - k[0], B - k[1]); r = U(.08, .24) * min(1, min(w, h) / .5); H -= np.clip(1 - d / r, 0, 1) * U(.03, .06) * (e > .005)
    jit = (np.abs(A) < w / 2 - bev * .5) & (np.abs(B) < h / 2 - bev * .5); A2 = A + jit * fbm(q + 9 + s, 3., 1) * .02; V = c + np.outer(A2, u) + np.outer(B, v) + np.outer(H, n); th = U(0, TAU) if mat == 'floor' else rnd.choice([0, math.pi]); of = U(0, 9, 2); uv = np.stack([A * math.cos(th) - B * math.sin(th), A * math.sin(th) + B * math.cos(th)], 1) + of
    add(mat, V, gridF(len(a), len(b)), uv, np.stack([A / w + .5, B / h + .5], 1), (w, h), tint, dens, floor)
def lathe(c, prof, mat='wall', n=14, flute=0, rough=.02, tint=1., tilt=(0, 0), dens=.9, yaw=0., squash=1.):
    """A turned shape: pillars, bases, candles, bowls."""
    pr = np.asarray(prof, float); s = U(0, 500); a = np.linspace(0, TAU, n + 1); R, Z = pr[:, 0], pr[:, 1]; L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(R), np.diff(Z)))]); V = []; uv = []; lu = []; rm = max(R.max(), .01)
    for i in range(len(pr)):
        for k, t in enumerate(a): t2 = t % TAU if k < n else 0.; r = R[i] * (1 + flute * (abs(math.cos(t2 * 4)) - .6)); d = float(vn(math.cos(t2) * 2 + s, math.sin(t2) * 2, Z[i] * 1.7 + s)) * rough + float(vn(math.cos(t2) * 6 + s, math.sin(t2) * 6, Z[i] * 5)) * rough * .5; r = max(0, r + d * min(1, R[i] / .08)); V.append((math.cos(t2 + yaw) * r, math.sin(t2 + yaw) * r * squash, Z[i])); uv.append((k / n * TAU * rm, L[i])); lu.append((k / n, L[i] / max(L[-1], 1e-6)))
    V = np.array(V); V[:, 0] += V[:, 2] * tilt[0]; V[:, 1] += V[:, 2] * tilt[1]; add(mat, V + np.asarray(c), gridF(len(pr), n + 1, True), uv, lu, (TAU * rm, max(L[-1], .02)), tint, dens)
def dome(c, r, mat='wall', n=9, sc=(1, 1, .8), rough=.35, yaw=0, tint=1., shape=None, dens=.8, lean=0.):
    """The upper side of a loose lump. What faces down is never seen, so it is left out."""
    g = np.linspace(-1, 1, n); A, B = np.meshgrid(g, g, indexing='ij'); A, B = A.ravel(), B.ravel(); m = np.maximum(np.abs(A), np.abs(B)); rr = np.hypot(A, B); k = np.where(rr > 1e-6, m / np.maximum(rr, 1e-6), 1); x, y = A * k, B * k; q = np.hypot(x, y); ph = q * (math.pi * .60); d = np.stack([np.where(q > 1e-6, x / np.maximum(q, 1e-6), 0) * np.sin(ph), np.where(q > 1e-6, y / np.maximum(q, 1e-6), 0) * np.sin(ph), np.cos(ph)], 1); s = U(0, 500)
    f = 1 + rough * (np.round(fbm(d + s, 1.5, 2) * 5) / 5 * .6 + fbm(d + s, 1.4, 3)); V = d * f[:, None]; V = shape(d, V) if shape else V; V = V * np.asarray(sc) * r; ca, sa = math.cos(lean), math.sin(lean); V = V @ np.array([[1, 0, 0], [0, ca, sa], [0, -sa, ca]]); ca, sa = math.cos(yaw), math.sin(yaw); V = V @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]])
    add(mat, V + np.asarray(c), gridF(n, n), np.stack([x, y], 1) * r * 1.3 + U(0, 9, 2), np.stack([A, B], 1) * .5 + .5, (2.6 * r, 2.6 * r), tint, dens)
def tube(pts, rad, mat='flesh', n=7, tint=1., dens=.6, lumps=.25):
    p = np.asarray(pts, float); r = np.asarray(rad, float); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; up = np.array([0, 0, 1.]); S = np.cross(T, up); S /= np.linalg.norm(S, axis=1)[:, None] + 1e-6; Q = np.cross(S, T); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s = U(0, 500); V = []; uv = []; lu = []; rm = r.max()
    for i in range(len(p)):
        for k in range(n + 1): t = (k % n) / n * TAU; q = r[i] * (1 + lumps * float(vn(math.cos(t) * 1.3 + s, math.sin(t) * 1.3, L[i] * 5 + s))); V.append(p[i] + (S[i] * math.cos(t) + Q[i] * math.sin(t)) * q); uv.append((k / n * TAU * rm * 2, L[i])); lu.append((k / n, L[i] / L[-1]))
    add(mat, V, gridF(len(p), n + 1), uv, lu, (TAU * rm, L[-1]), tint, dens)
ex, ey, ez = np.eye(3); lights = []; solid = []
def circle(x, y, r): solid.append(dict(k='c', x=x, z=-y, r=r))
def box(x, y, w, d): solid.append(dict(k='b', x=x, z=-y, w=w, d=d))
def seg_noise(x, y): return float(fbm(np.array([[x, y, 3.]]), .35, 3)[0])
def block(c, w, d, h, tint=1., lid=.10, over=.08, yaw=0., mat='wall', dens=1.1):
    ca, sa = math.cos(yaw), math.sin(yaw); u, v = np.array([ca, sa, 0]), np.array([-sa, ca, 0]); c = np.asarray(c, float); t = lambda: tint * U(.9, 1.05)
    slab(c + ez * h, u, v, w + over * 2, d + over * 2, mat, 7, tint=t(), dens=dens, bev=.05); hh = h - lid
    for s, a, b, L, o in ((-1, u, v, w, d), (1, -u, v, w, d), (1, v, u, d, w), (-1, -v, u, d, w)):
        f = b * s * o / 2; slab(c + f + ez * hh / 2, a, ez, L, hh, mat, 6, tint=t(), dens=dens, bev=.045); slab(c + f + b * s * over + ez * (h - lid / 2), a, ez, L + over * 2, lid, mat, 5, tint=t(), dens=dens, bev=.03)
# ---------------------------------------------------------------- floor: uneven rows of slabs, sunk and cracked in places
y = Y0; sink = lambda x, y: seg_noise(x, y) * .07
while y < Y1 - .05:
    d = min(U(.72, 1.12), Y1 - y); d = Y1 - y if Y1 - y - d < .4 else d; x = X0 + U(-.5, 0)
    while x < X1 - .05:
        w = min(U(.75, 1.5), X1 - x); w = X1 - x if X1 - x - w < .4 else w; cx, cy = x + w / 2, y + d / 2; z = sink(cx, cy) + U(-.012, .012); t = U(-.012, .012, 2); u = np.array([1, 0, t[0]]); v = np.array([0, 1, t[1]]); tn = U(.72, 1.12) * (.85 if abs(cx) > 9.5 or cy > 7.5 else 1)
        if U() < .10 and w > .9: k = U(.35, .65); slab((x + w * k / 2, cy, z), u, v, w * k, d, 'floor', 4, gap=.09, tint=tn, chip=.8, floor=True); slab((x + w * (k + 1) / 2, cy, z - .03), u + ez * U(-.05, .05), v, w * (1 - k), d, 'floor', 4, gap=.09, tint=tn, chip=.8, floor=True)
        else: slab((cx, cy, z), u, v, w, d, 'floor', 5, gap=.09, tint=tn, floor=True)
        x += w
    y += d
slab((0, .5, -.10), ex, ey, 26, 22, 'floor', 2, gap=0, rough=0, tint=.22, dens=.2, chip=0)
# ---------------------------------------------------------------- walls
niches = []
def wall(o, u, L, hole=None, H=WALL, base=0., broken=None):
    """Courses of blocks along u. hole(a, z) says where stones are left out. broken(a) is how high the wall still stands."""
    u = np.asarray(u, float); n = np.cross(u, ez); z = base - .14; row = 0
    while z < H - .02:
        h = min(U(.30, .46), H - z); a = -U(0, .5)
        while a < L - .02:
            w = min(U(.45, .95), L - a); w = L - a if L - a - w < .22 else w; m = max(a, 0); w2 = a + w - m
            if w2 > .1 and not (hole and hole(m + w2 / 2, z + h / 2)) and z + h * .5 < (broken(m + w2 / 2) if broken else 99): slab(np.asarray(o) + u * (m + w2 / 2) + ez * (z + h / 2) + n * U(-.02, .045), u, ez, w2, h, 'wall', 4 if w2 > .5 else 3, tint=U(.62, 1.1) * (.8 + .2 * min(1, z / 1.2)), dens=.86 if z < 3 else .5)
            a += w
        z += h; row += 1
door = lambda a, z: abs(a - 12) < 1.25 and z < 2.5 + math.sqrt(max(0, 1.25 ** 2 - (a - 12) ** 2)) * .8
NY = [-5.5, -1.5, 2.5, 6.5]; nic = lambda a, z, off: any(abs(a - (c - off)) < .62 for c in NY) and .75 < z < 1.95 + math.sqrt(max(0, .62 ** 2 - min((a - (c - off)) ** 2 for c in NY)))
wall((X0, Y1, 0), (1, 0, 0), 24, door); wall((X0, Y0, 0), (0, 1, 0), 19, lambda a, z: nic(a, z, Y0)); wall((X1, Y1, 0), (0, -1, 0), 19, lambda a, z: nic(19 - a, z, Y0), broken=lambda a: 5.2 if a > 7.5 else 1.4 + a * .42 + .6 * seg_noise(a * 3, 1))
for s in (-1, 1): wall((s * 7 - 5 if s < 0 else 2., Y0 - .35, 0), (1, 0, 0), 10, H=1.1, broken=lambda a: .55 + .8 * abs(seg_noise(a * 2, s * 9)) + .15); wall((s * 7 + 5 if s < 0 else 12., Y0 - .75, 0), (-1, 0, 0), 10, H=.8)
for s in (-1, 1):
    for k in range(18): slab((s * 7 - 4.8 + k * .56, Y0 - .55, .72 + .25 * abs(seg_noise(k, s))), ex, ey, .56, .46, 'wall', 3, tint=U(.7, 1.))
def arch(c, u, r, depth, z0, n=9, w=.30, tint=1.):
    u = np.asarray(u, float); f = np.cross(u, ez)
    for i in range(n): t = math.pi * (i + .5) / n; R = r + w / 2; d = u * math.cos(t) + ez * math.sin(t); tt = -u * math.sin(t) + ez * math.cos(t); slab(np.asarray(c) + ez * z0 + d * R + f * .09, -tt, d, math.pi * R / n * .97, w, 'wall', 3, tint=tint * U(.85, 1.1))
for sx in (-1, 1):
    for c in NY:
        if sx > 0 and c > 5: continue
        x = sx * 12; u = ey if sx < 0 else -ey; n = np.cross(u, ez); arch((x, c, 0), u, .62, .3, 1.95); q = np.array([x, c, 0]) - n * .55
        slab(q + ez * 1.45, u, ez, 1.3, 1.6, 'wall', 4, tint=.42, dens=.7); slab(q + n * .28 + ez * .78, u, n, 1.24, .56, 'wall', 4, tint=.75, dens=.9)
        for e in (-1, 1): slab(q + n * .28 + u * e * .62 + ez * 1.4, -n * e, ez, .56, 1.3, 'wall', 3, tint=.6, dens=.8)
        niches.append((q + n * .34 + ez * .80, n, u))
arch((0, Y1, 0), ex, 1.25, .3, 2.5, 13, .42); slab((0, Y1 + 1.6, 1.8), ex, ez, 3, 4.4, 'wall', 2, tint=.03, dens=.2)
for i in range(6): slab((0, Y1 + .2 + i * .3, -.18 * i - .02), ex, ey, 2.5, .3, 'floor', 4, tint=.5 - i * .07)
for s in (-1, 1):
    for z in np.arange(0, 2.5, .42): slab((s * 1.42, Y1 - .10, z + .21), ex, ez, U(.40, .50), .41, 'wall', 3, tint=U(.85, 1.1))
# half pillars against the walls
prof = lambda h, r=.42, cap=True: [(r * 1.75, 0), (r * 1.75, .16), (r * 1.62, .20), (r * 1.55, .30), (r * 1.62, .36), (r * 1.4, .42), (r * 1.12, .50), (r, .58)] + [(r * (1 - .05 * t), .58 + (h - 1.25) * t) for t in np.linspace(.12, 1, 7)] + ([(r * 1.1, h - .60), (r * 1.18, h - .52), (r * 1.05, h - .46), (r * 1.35, h - .26), (r * 1.7, h - .10), (r * 1.7, h), (0, h)] if cap else [])
for yy in (-7.5, -3.5, .5, 4.5, 8.5):
    lathe((X0 + .05, yy, 0), prof(4.9, .34), n=33, rough=.008, flute=.15, tint=U(.8, 1.)); 
    if yy < 4: lathe((X1 - .05, yy, 0), prof(4.9, .34), n=33, rough=.008, flute=.15, tint=U(.8, 1.))
for xx in (-8, -4, 4, 8): lathe((xx, Y1 - .05, 0), prof(4.9, .34), n=33, rough=.008, flute=.15, tint=U(.8, 1.))
# standing and broken pillars down the nave
for sx in (-1, 1):
    for j, yy in enumerate((-5., 0., 5.)):
        r = .52; h = 4.4 if (sx, j) not in ((1, 1), (-1, 2)) else (1.9 if j == 1 else 2.7); full = h > 4; pr = prof(h, r, full)
        if not full: pr = [p for p in pr if p[1] < h - .5] + [(r * .97, h - .35), (r * .7, h - .12), (r * .3, h - .22), (0, h - .10)]
        x = sx * 5.4; circle(x, yy, .82); lathe((x, yy, -.02), [q for q in prof(4.4, r) if q[1] <= .5] + [(r * .55, .505)], n=28, rough=.008, tint=U(.85, 1.), dens=1.); z = .48; top_ = h - (.62 if full else .30)
        while z < top_ - .05:
            hh = min(U(.55, .80), top_ - z); hh = top_ - z if top_ - z - hh < .25 else hh; t0, t1 = [r * (1 - .07 * (q - .48) / 3.3) for q in (z, z + hh)]; lathe((x + U(-.012, .012), yy + U(-.012, .012), z), [(t0 * .94, -.01), (t0 * .995, .018), (t0, .04)] + [(t0 + (t1 - t0) * q, hh * q) for q in (.25, .5, .75)] + [(t1, hh - .04), (t1 * .995, hh - .018), (t1 * .94, hh + .01)], n=40, flute=.15, rough=.010, tint=U(.80, 1.08), dens=1., yaw=U(-.03, .03)); z += hh
        if full: lathe((x, yy, h - .62), [(r * .90, 0), (r * 1.0, .02), (r * 1.04, .07), (r * .94, .11), (r * 1.0, .16), (r * 1.22, .27), (r * 1.36, .36)], n=28, rough=.008, tint=U(.9, 1.05)); block((x, yy, h - .27), 1.42, 1.42, .27, 1., lid=.09, over=.05, yaw=U(-.03, .03))
        else: lathe((x, yy, top_), [(r * .93, -.02), (r * .92, .05), (r * .72, .20), (r * .34, .10), (0, .16)], n=28, rough=.10, tint=.95)
        slab((x, yy, .03), ex, ey, 2.1, 2.1, 'wall', 6, gap=.12, tint=.9)
# the piece that fell off one of them
def drum(c, L, r, yaw, tint=1.):
    a = np.array([math.cos(yaw), math.sin(yaw), 0]); s = U(0, 99); n = 16; V = []; uv = []; lu = []; zs = np.linspace(-L / 2, L / 2, 6); S = np.array([-a[1], a[0], 0])
    rows = [(-L / 2, 0)] + [(z, 1) for z in zs] + [(L / 2, 0)]
    for i, (z, k) in enumerate(rows):
        for j in range(n + 1): t = (j % n) / n * TAU; q = r * k * (1 + .12 * (abs(math.cos(t * 4)) - .6) + .06 * float(vn(math.cos(t) * 2 + s, math.sin(t) * 2, z * 2))); V.append(np.asarray(c) + a * z + (S * math.cos(t) + ez * math.sin(t)) * q); uv.append((j / n * TAU * r, z)); lu.append((j / n, i / (len(rows) - 1)))
    add('wall', V, gridF(len(rows), n + 1, True), uv, lu, (TAU * r, L + 2 * r), tint)
drum((7.1, 1.1, .42), 1.5, .47, .5); drum((8.7, 1.9, .42), 1.0, .46, 1.1); drum((-7.4, 6.2, .42), 1.3, .47, 2.6); circle(7.1, 1.1, .75); circle(8.7, 1.9, .65); circle(-7.4, 6.2, .75)
# ---------------------------------------------------------------- altar on three steps
for i, (w, d) in enumerate(((8.2, 4.0), (6.8, 3.2), (5.4, 2.4))):
    z = .17 * (i + 1); cy = 7.0; nx = int(w / .95); ny = max(2, int(d / .85))
    for a in range(nx):
        for b in range(ny): ww, dd = w / nx, d / ny; X, Y = -w / 2 + (a + .5) * ww, cy - d / 2 + (b + .5) * dd; inner = (5.4 if i < 2 else 0); nxt = ((6.8, 3.2), (5.4, 2.4), (0, 0))[i]; 
        # keep only what the next step leaves uncovered
    for a in range(nx):
        for b in range(ny):
            ww, dd = w / nx, d / ny; X, Y = -w / 2 + (a + .5) * ww, cy - d / 2 + (b + .5) * dd; nxt = ((6.8, 3.2), (5.4, 2.4), (0, 0))[i]
            if abs(X) + ww / 2 < nxt[0] / 2 - .05 and abs(Y - cy) + dd / 2 < nxt[1] / 2 - .05: continue
            slab((X, Y, z + U(-.006, .006)), ex, ey, ww, dd, 'floor', 4, gap=.05, tint=U(.8, 1.05), floor=True)
        slab((-w / 2 + (a + .5) * w / nx, cy - d / 2, z - .085), ex, ez, w / nx, .17, 'wall', 3, bev=.02, tint=U(.8, 1.))
    for b in range(ny):
        for s in (-1, 1): slab((s * w / 2, cy - d / 2 + (b + .5) * d / ny, z - .085), ey * s, ez, d / ny, .17, 'wall', 3, bev=.02, tint=U(.8, 1.))
block((0, 7.2, .5), 2.6, 1.05, 1.0, 1.05); box(0, 7.0, 3.0, 1.5)
# ---------------------------------------------------------------- tombs
def tomb(x, y, yaw, open_=False, tint=1.):
    block((x, y, .16), 2.3, 1.05, .78, tint * .95, lid=.07, over=.03, yaw=yaw); block((x, y, 0), 2.6, 1.35, .17, tint * .85, lid=.05, over=.02, yaw=yaw); ca, sa = math.cos(yaw), math.sin(yaw); R = np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]]); at = lambda a, b, z: np.array([x, y, 0]) + np.array([a, b, z]) @ R
    if open_: slab(at(0, 0, .955), np.array([ca, sa, 0]), np.array([-sa, ca, 0]), 2.0, .78, 'floor', 3, tint=.05, dens=.6); block(at(.35, .62, .72), 2.3, 1.05, .22, tint, lid=.1, over=.05, yaw=yaw + .22)
    else:
        block(at(0, 0, .94), 2.35, 1.10, .20, tint, lid=.1, over=.05, yaw=yaw)
        # a worn figure lies on the lid
        def body(d, V): t = d[:, 0]; V = V.copy(); V[:, 1] *= .62 + .22 * np.cos(t * 2.4); V[:, 2] *= .55 + .18 * np.cos(t * 4 + .6); return V
        dome(at(-.12, 0, 1.10), .62, sc=(1.25, .62, .55), rough=.10, yaw=yaw, tint=tint * 1.05, shape=body, n=13, dens=1.4); dome(at(.80, 0, 1.13), .19, sc=(1.1, .9, .9), rough=.10, yaw=yaw, tint=tint * 1.05, dens=1.6); block(at(.82, 0, 1.13), .42, .56, .07, tint, lid=.03, over=.01, yaw=yaw)
    box(x, y, 2.6 if abs(ca) > .7 else 1.35, 1.35 if abs(ca) > .7 else 2.6)
tomb(-9.1, -5.4, 0.); tomb(-9.1, -1.4, .04, True, .95); tomb(-9.1, 2.6, -.03); tomb(9.1, -5.4, math.pi, True); tomb(9.1, -1.6, math.pi - .05)
# ---------------------------------------------------------------- rubble where the roof came in, and dust-sized bits everywhere
for i in range(190):
    a = abs(rnd.normal(0, 1.)); x = 11.4 - abs(rnd.normal(0, 1.9)); yy = 8.6 - abs(rnd.normal(0, 2.4)); d = math.hypot(11.4 - x, 9. - yy); r = U(.10, .52) * max(.35, 1.2 - d * .16); dome((x, yy, max(0, 1.5 - d * .52) * U(.3, 1.) + r * .12 + sink(x, yy)), r, 'wall', 8 if r > .2 else 6, (1, U(.7, 1.1), U(.6, .95)), .42, U(0, 6), U(.7, 1.1), lean=U(-.5, .5))
circle(10.6, 8.0, 1.9); circle(11.3, 5.8, 1.1)
for i in range(230):
    x, yy = U(X0 + .3, X1 - .3), U(Y0 + .3, Y1 - .5); near = min(abs(x - X0), abs(X1 - x), abs(abs(x) - 5.4) + .4); 
    if U() > math.exp(-near * .8) + .10: continue
    if abs(x) < 4.4 and yy > 4.7: continue
    r = U(.03, .13); dome((x, yy, sink(x, yy) + r * .2), r, 'wall', 5, (1, U(.7, 1), U(.6, .9)), .4, U(0, 6), U(.65, 1.05), dens=.7)
# ---------------------------------------------------------------- skulls and bones
def skull(c, yaw, s=.115, lean=0.):
    def f(d, V):
        V = V.copy(); x, y, z = d.T; V[:, 1] *= .80; V[:, 0] *= 1.12; jaw = np.clip(-z - .05, 0, 1) * (x > .1); V[:, 1] *= 1 - .35 * jaw
        for e in (-1, 1): q = np.exp(-((x - .80) ** 2 / .05 + (y - e * .38) ** 2 / .022 + (z - .10) ** 2 / .03)); V[:, 0] -= q * .55; V[:, 2] -= q * .10
        q = np.exp(-((x - .95) ** 2 / .05 + y ** 2 / .006 + (z + .18) ** 2 / .02)); V[:, 0] -= q * .3; return V
    dome(c, s, 'bone', 12, (1, 1, 1), .05, yaw, U(.8, 1.1), f, dens=2.2, lean=lean)
def bone(c, L, yaw, r=.022): a = np.array([math.cos(yaw), math.sin(yaw), U(-.05, .05)]); t = np.linspace(-.5, .5, 7); tube([np.asarray(c) + a * L * q + ez * .01 * math.sin(q * 5) for q in t], [r * k for k in (1.7, 1.9, 1., .85, 1., 1.9, 1.6)], 'bone', 6, U(.75, 1.05), 1.2, .2)
for q, n, u in niches:
    for i in range(int(U(2, 6))): skull(q + u * U(-.45, .45) + n * U(-.1, .1) + ez * (.07 + (.13 if i > 3 else 0)), math.atan2(n[1], n[0]) + U(-.6, .6))
    if U() < .75: lights.append(('c', q + u * U(-.3, .3) + n * .12))
for (x, y, n) in ((-6.9, 8.3, 16), (6.8, 8.0, 9), (-11., 5.0, 9), (3.4, -7.6, 7)):
    for i in range(n): d = abs(rnd.normal(0, .45)); a = U(0, TAU); (skull if U() < .55 else lambda c, w: bone(c, U(.28, .5), w))((x + math.cos(a) * d, y + math.sin(a) * d, max(.09, .34 - d * .45)), U(0, TAU))
for i in range(34): bone((U(-10, 10), U(-8, 5), .03), U(.2, .42), U(0, TAU), .017)
# ---------------------------------------------------------------- cloth: a rotten carpet down the middle, and banners
def cloth(o, u, v, w, L, nu, nv, wave, tint=1., torn=.35, dens=1.):
    a = np.linspace(-.5, .5, nu); b = np.linspace(0, 1, nv); A, B = np.meshgrid(a, b, indexing='ij'); A, B = A.ravel(), B.ravel(); s = U(0, 99); n = np.cross(u, v); q = np.stack([A * w, B * L, np.full_like(A, s)], 1); edge = 1 + fbm(q, 2.2, 2) * .16; V = np.asarray(o) + np.outer(A * w * edge, u) + np.outer(B * L, v) + np.outer(wave(A, B, q), n); F = gridF(nu, nv); c = q[F].mean(1); keep = fbm(c + 30, 1.15, 3) * 1.2 + .5 > torn * (.35 + .65 * np.abs(c[:, 0] / w * 2) ** 3 + (.6 * (c[:, 1] / L) ** 3 if abs(v[2]) > .5 else 0)); add('cloth', V, F, np.stack([A + .5, B * L / w], 1), np.stack([A + .5, B], 1), (w, L), tint, dens)
cloth((0, -9.4, .045), ex, ey, 2.7, 14.4, 16, 80, lambda A, B, q: .025 + .03 * np.abs(fbm(q, 1.4, 2)) + np.array([sink(0, -9.4 + b * 14.4) for b in B]) * .9, 1., .52)
for s in (-1, 1): cloth((s * 6., Y1 - .18, 4.5), ex, -ez, 1.5, 3.3, 14, 26, lambda A, B, q: .09 * np.sin(A * 13 + q[:, 2]) * (.3 + B) + .05 * fbm(q, 2., 2), .95, .62); tube([(s * 6 - .9, Y1 - .2, 4.52), (s * 6, Y1 - .2, 4.52), (s * 6 + .9, Y1 - .2, 4.52)], [.03, .03, .03], 'metal', 6)
cloth((0, 6.62, 1.52), ex, -ez, 1.5, .85, 12, 10, lambda A, B, q: -.03 - .03 * np.sin(A * 11), 1., .5)
# ---------------------------------------------------------------- the growth that spreads from the altar
def creep(p, yaw, r, L, wall_=False):
    pts = [np.array(p, float)]; n = int(L / .16); w = yaw
    for i in range(n): w += rnd.normal(0, .26); q = pts[-1] + np.array([math.cos(w), math.sin(w), 0]) * .16; q[0] = np.clip(q[0], X0 + .15, X1 - .15); q[1] = np.clip(q[1], Y0 + .2, Y1 - .12); st = max([.17 * (k + 1) for k, (a, b) in enumerate(((8.2, 4.0), (6.8, 3.2), (5.4, 2.4))) if abs(q[0]) < a / 2 and abs(q[1] - 7.0) < b / 2] or [0]); alt = 1.5 if abs(q[0]) < 1.36 and abs(q[1] - 7.2) < .58 else 0; q[2] = max(st + sink(q[0], q[1]) * (st == 0), alt) + r * .25; pts.append(q)
    pts = np.array(pts); 
    for _ in range(3): pts[1:-1] = (pts[:-2] + pts[1:-1] * 2 + pts[2:]) / 4
    t = np.linspace(0, 1, len(pts)); tube(pts, r * (1 - t) ** .7 + .006, 'flesh', 8, U(.8, 1.15), .9, .5); return pts
for i in range(26):
    a = i / 26 * TAU + U(-.1, .1); q = creep((math.cos(a) * .5, 7.2 + math.sin(a) * .25, 1.52), a, U(.05, .13), U(2.2, 7.5))
    for k in range(int(U(1, 4))): j = int(U(.25, .8) * len(q)); creep(q[j], a + U(-1.2, 1.2), U(.025, .05), U(.6, 2.2))
for i in range(16): a = U(0, TAU); d = U(0, .55); dome((math.cos(a) * d * 1.5, 7.2 + math.sin(a) * d * .7, 1.50 + .12 * (1 - d)), U(.10, .27), 'flesh', 9, (1, 1, U(.7, 1.2)), .30, U(0, 6), U(.8, 1.2), dens=1.6)
for i in range(7): x = U(-3, 3); q = [np.array([x, Y1 - .1, z]) + np.array([.25 * float(vn(z * 1.1, i * 9., 0)), 0, 0]) * 2 for z in np.linspace(.1, U(1.6, 4.4), 18)]; tube(q, np.linspace(U(.05, .10), .01, 18), 'flesh', 7, U(.8, 1.1), .9, .5) if abs(x) > 1.7 else None
# ---------------------------------------------------------------- candles and braziers
def candle(x, y, z, h, r=.045): lathe((x, y, z), [(r * 1.5, 0), (r * 1.15, .015), (r * 1.02, h * .4), (r, h * .85), (r * 1.08, h * .97), (r * .85, h), (r * .3, h - .015), (0, h - .015)], 'wax', 8, rough=.008, tint=U(.85, 1.1), dens=2.); return np.array([x, y, z + h])
spots = [(1.0, 7.1, 1.5), (-1.0, 7.35, 1.5), (-3.0, 5.9, .34), (3.0, 5.9, .34), (-6.5, -4.4, .06), (6.5, -5.4, .06), (-6.4, .8, .06), (4.5, 4.2, .06), (-8.2, -7.9, .03), (8.0, -7.8, .03), (-10.4, 8.6, .03), (-4.4, 5.8, .06), (2.2, -8.2, .03), (-8.9, .9, .03)]
flames = []
for x, y, z in spots:
    m = []; 
    for i in range(int(U(5, 10))): a, d = U(0, TAU), U(.05, .42) * (.55 if z > 1 else 1); q = candle(x + math.cos(a) * d, y + math.sin(a) * d * .7, z + (0 if z > .3 else sink(x, y)), U(.10, .36), U(.03, .055)); m.append(q); flames.append((*q, U(.8, 1.2)))
    c = np.mean(m, 0); lights.append(('g', c, len(m)))
for i, l in enumerate(lights):
    if l[0] == 'c': q = candle(*l[1], U(.12, .24)); flames.append((*q, 1.)); lights[i] = ('g', q, 2)
braz = [(-4.9, 7.6), (4.9, 7.6), (-2.6, -7.3), (2.8, -6.3)]
for x, y in braz:
    for k in range(3): a = k * TAU / 3 + .4; tube([(x + math.cos(a) * r, y + math.sin(a) * r, z) for r, z in ((.42, .0), (.30, .35), (.20, .75), (.34, 1.05))], [.028] * 4, 'metal', 6, 1.)
    lathe((x, y, .86), [(.10, 0), (.30, .08), (.42, .22), (.46, .30), (.42, .30), (.32, .20), (0, .17)], 'metal', 14, rough=.01, dens=1.6)
    for i in range(9): a, d = U(0, TAU), U(0, .28); dome((x + math.cos(a) * d, y + math.sin(a) * d, 1.07), U(.06, .11), 'metal', 5, (1, 1, .8), .4, U(0, 6), .5)
    lights.append(('b', np.array([x, y, 1.45]))); circle(x, y, .5)
# ================================================================ pack every piece into one light map
D0 = 62. * LM / 2048
def pack(D):
    R = sorted(range(len(pieces)), key=lambda i: -min(pieces[i]['size'][1] * pieces[i]['dens'], 6)); x = y = row = 0; out = {}
    for i in R:
        p = pieces[i]; w, h = [max(4, int(math.ceil(s * D * p['dens']))) + 4 for s in p['size']]; rot = h > w and h > 160; w, h = (h, w) if rot else (w, h)
        if w > LM: return None
        if x + w > LM: x = 0; y += row; row = 0
        if y + h > LM: return None
        out[i] = (x, y, w, h, rot); x += w; row = max(row, h)
    return out
D = D0
while (packed := pack(D)) is None: D *= .97
print('pieces', len(pieces), 'texels per metre', round(D, 1), flush=True)
nv = sum(len(p['V']) for p in pieces); V = np.zeros((nv, 3), np.float32); T = np.zeros((nv, 2), np.float32); L = np.zeros((nv, 2), np.float32); C = np.ones((nv, 4), np.float32); F = []; FM = []; o = 0; floorT = []
for i, p in enumerate(pieces):
    n = len(p['V']); x, y, w, h, rot = packed[i]; l = p['luv'][:, ::-1] if rot else p['luv']; V[o:o + n] = p['V']; T[o:o + n] = p['uv']; L[o:o + n] = (np.array([x, y]) + 2 + l * np.array([w - 4, h - 4])) / LM; C[o:o + n, 0] = p['tint']; F.append(p['F'] + o); FM.append(np.full(len(p['F']), MATS.index(p['mat'])))
    if p['floor']: c = p['V'].mean(0); q = packed[i]; floorT.append((c[0], c[1], q[0] + q[2] / 2, q[1] + q[3] / 2, min(q[2], q[3]) / 3))
    o += n
F = np.concatenate(F); FM = np.concatenate(FM)
# which way the firelight mostly comes from, for glints on wet stone
fire = [(l[1], (l[2] * .55 if l[0] == 'g' else 9.)) for l in lights]; dr = np.zeros((nv, 3))
for q, w in fire: d = np.asarray(q) - V; r2 = (d ** 2).sum(1) + .05; dr += d / r2[:, None] ** 1.9 * w
dr /= np.linalg.norm(dr, axis=1)[:, None] + 1e-9; C[:, 0] = np.clip(C[:, 0] / 1.3, 0, 1); C[:, 1] = dr[:, 0] * .5 + .5; C[:, 2] = dr[:, 2] * .5 + .5; C[:, 3] = -dr[:, 1] * .5 + .5  # stored the way Godot points its axes
print('vertices', nv, 'triangles', len(F) * 2, 'lights', len(lights), 'flames', len(flames), flush=True)
json.dump(dict(bounds=[X0, -Y1, X1, -Y0], solid=solid, flames=[[round(float(a), 3) for a in (f[0], f[2], -f[1], f[3])] for f in flames], braziers=[[x, 1.12, -y] for x, y in braz], lights=[[round(float(a), 3) for a in (l[1][0], l[1][2], -l[1][1])] + [float(l[2]) if l[0] == 'g' else 16.] for l in lights], lm=LM), open(OUT + '/crypt.json', 'w'))
# ================================================================ Blender: bake and write
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; me = bpy.data.meshes.new('Crypt'); me.from_pydata(V.tolist(), [], F.tolist()); me.polygons.foreach_set('material_index', FM.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
for nme, A in (('UVMap', T), ('Light', L)): uv = me.uv_layers.new(name=nme); uv.data.foreach_set('uv', A[li].ravel())
ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); ca.data.foreach_set('color', np.where(True, C[li], 0).ravel()); ob = bpy.data.objects.new('Crypt', me); S.collection.objects.link(ob); BASE = dict(floor=(.20, .19, .18), wall=(.24, .22, .20), flesh=(.30, .05, .045), cloth=(.22, .025, .02), metal=(.06, .05, .045), wax=(.6, .5, .36), bone=(.42, .36, .27))
img = {k: bpy.data.images.new(k, LM, LM, alpha=False, float_buffer=True) for k in ('moon', 'fire')}; nodes = []
for m in MATS:
    M = bpy.data.materials.new(m); M.use_nodes = True; b = M.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*BASE[m], 1); b.inputs['Roughness'].default_value = 1.; M.use_backface_culling = False; me.materials.append(M); t = M.node_tree.nodes.new('ShaderNodeTexImage'); uvn = M.node_tree.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'Light'; M.node_tree.links.new(uvn.outputs[0], t.inputs[0]); M.node_tree.nodes.active = t; nodes.append(t)
if '--mesh' not in sys.argv:
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); ob.active_material_index = MATS.index('cloth'); bpy.ops.object.material_slot_select(); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT'); rag = [o for o in S.objects if o.type == 'MESH' and o != ob][0]; rag.visible_diffuse = rag.visible_shadow = False
    S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = SPP; S.cycles.max_bounces = 5; S.cycles.diffuse_bounces = 4; S.cycles.use_adaptive_sampling = False; S.cycles.sample_clamp_indirect = 6; S.render.bake.margin = 3; S.render.bake.use_clear = True; S.render.bake.margin_type = 'EXTEND'
    # a roof that is only there to cast shadow: one great hole, a few small ones
    N = 193; gx, gy = np.linspace(X0 - 1, X1 + 1, N), np.linspace(Y0 - 3, Y1 + 1, N); GX, GY = np.meshgrid(gx, gy, indexing='ij'); q = np.stack([GX.ravel(), GY.ravel(), np.zeros(N * N)], 1); f = gridF(N, N); c = q[f].mean(1); hole = np.hypot(c[:, 0] - 5.2, (c[:, 1] - 4.2) * 1.15) + fbm(c, .9, 3) * 2.6 < 3.3
    for hx, hy, hr in ((-5.5, -1.8, 1.0), (.4, -4.5, .8), (-8, 5, .7)): hole |= np.hypot(c[:, 0] - hx, c[:, 1] - hy) + fbm(c, 1.6, 2) * 1.2 < hr
    # rafters still cross the gap
    beam = (np.abs((c[:, 0] + c[:, 1] * .04) % 1.35 - .67) < .13) & (fbm(c + 50, .5, 2) > -.16) | (np.abs((c[:, 1] + 3.1) % 3.2 - 1.6) < .17); hole &= ~beam
    rm = bpy.data.meshes.new('Roof'); rm.from_pydata((q + [0, 0, 6.2]).tolist(), [], f[~hole].tolist()); S.collection.objects.link(bpy.data.objects.new('Roof', rm))
    def light(kind, loc, col, e, size=.1, **k): d = bpy.data.lights.new('l', kind); d.color = col; d.energy = e; o = bpy.data.objects.new('l', d); o.location = loc; S.collection.objects.link(o); [setattr(d, a, b) for a, b in k.items()]; return o
    W = bpy.data.worlds.new('W'); S.world = W; W.use_nodes = True; bg = W.node_tree.nodes['Background']; from mathutils import Vector
    def bake(key):
        for t in nodes: t.image = img[key]
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); rag.select_set(True); bpy.context.view_layer.objects.active = ob; ob.data.uv_layers.active = ob.data.uv_layers['Light']; rag.data.uv_layers.active = rag.data.uv_layers['Light']; import time; t0 = time.time(); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}); print(key, 'baked in', round(time.time() - t0), 's', flush=True)
        a = np.zeros(LM * LM * 4, np.float32); img[key].pixels.foreach_get(a); a = a.reshape(LM, LM, 4)[::-1, :, :3]; np.save(f'{OUT}/{key}.npy', a); return a
    moon = light('SUN', (0, 0, 9), (.50, .68, 1.), 3.4, angle=.045); moon.rotation_euler = Vector((-.50, -.42, -1.)).to_track_quat('-Z', 'Y').to_euler(); bg.inputs[0].default_value = (.35, .5, .8, 1); bg.inputs[1].default_value = .55; fill = light('AREA', (0, 0, 6.0), (.42, .52, .74), 150, size=22); fill.visible_camera = False
    bake('moon'); moon.data.energy = 0; fill.data.energy = 0; bg.inputs[1].default_value = 0
    for l in lights: light('POINT', l[1] + np.array([0, 0, .10]), (1., .43, .13), (l[2] * 6.5 if l[0] == 'g' else 190.), shadow_soft_size=.07 if l[0] == 'g' else .16)
    bake('fire')
if '--mesh' not in sys.argv: bpy.ops.object.select_all(action='DESELECT'); rag.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.join()
me = ob.data; ca = me.color_attributes[0]; me.uv_layers.active = me.uv_layers['UVMap']; bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; me.color_attributes.active_color = ca; me.color_attributes.render_color_index = 0
bpy.ops.export_scene.gltf(filepath=OUT + '/crypt.glb', use_selection=True, export_yup=True, export_animations=False, export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
np.save(OUT + '/floor.npy', np.array(floorT)); print('written', os.path.getsize(OUT + '/crypt.glb') // 1024, 'KB')
