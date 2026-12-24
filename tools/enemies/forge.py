"""Sculpting: bodies and armour as distance fields, meshed fine, then baked down onto a light mesh the game can draw."""
import numpy as np, ctypes, os, math, sys, json, struct, cv2, time
from skimage.measure import marching_cubes
from scipy.spatial import cKDTree
import fast_simplification
HERE = os.path.dirname(os.path.abspath(__file__)); ART = HERE+'/../../crypt/art/'; TMP = os.environ.get('FORGE_TMP', '/tmp/en'); so = TMP+'/field.so'
if not os.path.exists(so): os.makedirs(TMP, exist_ok=True); os.system(f'gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC {HERE}/field.c -o {so} -lm')
L = ctypes.CDLL(so); fp = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); f32 = lambda a: np.ascontiguousarray(a, np.float32); F = ctypes.c_float; TAU = math.tau; PI = math.pi
A = lambda *v: np.array(v, float); norm = lambda v: np.asarray(v, float)/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-12)
def sm(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def noise(P, s, o=4, seed=0): P = f32(P); r = np.empty(len(P), np.float32); s = (s,)*3 if np.isscalar(s) else s; L.noise(fp(P), ctypes.c_long(len(P)), F(s[0]), F(s[1]), F(s[2]), o, seed, fp(r)); return r
def cells(P, s, seed=0): P = f32(P); r = np.empty(len(P), np.float32); L.cells(fp(P), ctypes.c_long(len(P)), F(s), seed, fp(r)); return r
ridge = lambda P, s, o=4, seed=0: 1-np.abs(noise(P, s, o, seed))*2.6
def frame(z, x=None): # columns: a basis whose third axis is z
    z = norm(z); x = np.asarray(x if x is not None else ((1, 0, 0) if abs(z[0]) < .8 else (0, 1, 0)), float); x = norm(x-z*(x@z)); return np.stack([x, np.cross(z, x), z], 1)
def rot(rx=0, ry=0, rz=0):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz); return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1.]])@np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])@np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
BONES = 'root pelvis spine_01 spine_02 spine_03 clavicle_l upperarm_l lowerarm_l hand_l clavicle_r upperarm_r lowerarm_r hand_r neck_01 head jaw thigh_l calf_l foot_l thigh_r calf_r foot_r'.split()
PAR = dict(pelvis='root', spine_01='pelvis', spine_02='spine_01', spine_03='spine_02', clavicle_l='spine_03', upperarm_l='clavicle_l', lowerarm_l='upperarm_l', hand_l='lowerarm_l', clavicle_r='spine_03', upperarm_r='clavicle_r', lowerarm_r='upperarm_r', hand_r='lowerarm_r', neck_01='spine_03', head='neck_01', jaw='head', thigh_l='pelvis', calf_l='thigh_l', foot_l='calf_l', thigh_r='pelvis', calf_r='thigh_r', foot_r='calf_r')
BI = {b: i for i, b in enumerate(BONES)}
def skeleton(tall=1., arm=1., shoulder=1., leg=1., hip=1., hunch=0., neck=1.):
    J = dict(root=A(0, 0, 0), pelvis=A(0, .0, .95), spine_01=A(0, .0, 1.04), spine_02=A(0, 0, 1.17), spine_03=A(0, 0, 1.31), clavicle=A(.02, 0, 1.46), upperarm=A(.18*shoulder, .01, 1.435), neck_01=A(0, 0, 1.48), head=A(0, -.012, 1.48+.095*neck), jaw=A(0, -.036, 1.48+.095*neck+.041), thigh=A(.09*hip, .005, .92), calf=A(.112*hip, -.015, .5), foot=A(.122*hip, .025, .1))
    J['lowerarm'] = J['upperarm']+A(.135, .025, -.26)*arm; J['hand'] = J['lowerarm']+A(.09, -.08, -.23)*arm; J['fingers'] = J['hand']+A(.036, -.03, -.095)
    if hunch: # bent from the waist, head carried forward
        def h(p): t = np.clip((p[2]-1.0)/.5, 0, 1.3); return p+A(0, -hunch*t*t, -hunch*.32*t*t)
        for k in ('spine_01', 'spine_02', 'spine_03', 'clavicle', 'upperarm', 'lowerarm', 'hand', 'fingers', 'neck_01', 'head', 'jaw'): J[k] = h(J[k]) if k in ('spine_01', 'spine_02', 'spine_03', 'clavicle', 'neck_01') else J[k]+h(J['neck_01']*0+A(0, 0, 1.46))-A(0, 0, 1.46)
        J['head'] = J['head']+A(0, -hunch*.35, -hunch*.10); J['jaw'] = J['jaw']+A(0, -hunch*.35, -hunch*.10)
    H = {}
    for k, p in J.items():
        p = p*[1, 1, 1]
        if k in ('clavicle', 'upperarm', 'lowerarm', 'hand', 'fingers', 'thigh', 'calf', 'foot'): H[k+'_l'] = p*tall; H[k+'_r'] = p*[-1, 1, 1]*tall
        else: H[k] = p*tall
    return H
class Layer:
    """One thing: a body, a breastplate, a boot. Shapes joined softly, made of one material, meshed and kept apart from the rest."""
    def __init__(s, name, mat, res=.004, tris=2000, rigid=None, dens=1., sway=0.): s.name, s.mat, s.res, s.tris, s.rigid, s.dens, s.sway = name, mat, res, tris, rigid, dens, sway; s.P = []; s.shells = []; s.disp = None; s.V = None; s.att = {}; s.opt = None; s.weight = None; s.keep = 1.
    def _(s, t, op, k, bone, v): r = np.zeros(24, np.float32); r[:4] = t, op, k, BI.get(bone, -1) if isinstance(bone, str) else -1; r[4:4+len(v)] = v; s.P.append(r); return s
    def ell(s, c, r, k=.02, bone=None, R=None, op=0): R = np.eye(3) if R is None else np.asarray(R); return s._(0, op, k, bone, [*c, *r, *R.T.ravel()])
    def cone(s, a, b, ra, rb=None, k=.02, bone=None, flat=1., ax=(0, 1, 0), op=0): return s._(1, op, k, bone, [*a, *b, ra, ra if rb is None else rb, flat, *norm(ax)])
    def box(s, c, h, R=None, r=.004, k=.003, bone=None, op=0): R = np.eye(3) if R is None else np.asarray(R); return s._(2, op, k, bone, [*c, *h, *R.T.ravel(), r])
    def cut(s, n, d, k=.002): n = norm(n); return s._(3, 2, k, None, [*n, d]) # keeps n.p < d
    def line(s, pts, r, k=.01, bone=None, op=0, **q): # a cord through several points
        pts = np.asarray(pts, float); r = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r)); [s.cone(pts[i], pts[i+1], r[i], r[i+1], k, bone, op=op, **q) for i in range(len(pts)-1)]; return s
    def arr(s): return f32(np.stack(s.P))
    def bounds(s, pad=.03):
        lo, hi = [], []
        for p in s.P:
            if p[1] != 0: continue
            if p[0] == 1: r = max(p[10], p[11])*max(1, p[12]); lo.append(np.minimum(p[4:7], p[7:10])-r); hi.append(np.maximum(p[4:7], p[7:10])+r)
            elif p[0] in (0, 2): r = max(p[7:10]) if p[0] == 0 else np.linalg.norm(p[7:10]); lo.append(p[4:7]-r); hi.append(p[4:7]+r)
        return np.min(lo, 0)-pad, np.max(hi, 0)+pad
    def grid(s, org, h, n, start=.12): D = np.full(n, start, np.float32); a = s.arr(); L.grid(fp(a), len(a), fp(f32(org)), F(h), *[int(v) for v in n], fp(D)); return D
    def field(s, V): return sample(s.D, s.org, s.res, V)
    def mesh(s, src=None, off=.012, th=.005, roll=0., k=.004, bite=None, disp=None):
        """src: another layer this one is a skin over, at a distance, kept only inside this layer's own shapes. roll thickens its edges; bite eats into them."""
        if s.V is not None: return s
        lo, hi = s.bounds()
        if src is not None: a, b = src.bounds(.06); lo = np.maximum(lo, a); hi = np.minimum(hi, b)
        n = np.ceil((hi-lo)/s.res).astype(int)+1; D = s.grid(lo, s.res, n); s.org = lo
        if bite is not None: near = np.abs(D) < .09; q = np.argwhere(near); D[near] = np.maximum(D[near], bite(f32(q*s.res+lo)))
        if src is not None:
            B = src.grid(lo, s.res, n); w = th*.5+(roll*np.exp(-(D/.0055)**2) if roll else 0)
            if disp is not None: near = np.abs(B-off) < .03; q = np.argwhere(near); B[near] += disp(f32(q*s.res+lo))
            d = np.abs(B-off)-w; h = np.maximum(k-np.abs(d-D), 0)/k; D = np.maximum(d, D)+h*h*k*.25
        s.D = D; V, T, N, _ = marching_cubes(D, 0., spacing=(s.res,)*3); s.V = (V+lo).astype(np.float32); s.T = T[:, ::-1].astype(np.int32); s.fix(); return s
    def fix(s): # normals from the faces
        a, b, c = [s.V[s.T[:, i]] for i in range(3)]; n = np.cross(b-a, c-a); N = np.zeros_like(s.V); [np.add.at(N, s.T[:, i], n) for i in range(3)]; s.N = norm(N).astype(np.float32); return s
    def move(s, h): s.V = (s.V+s.N*np.asarray(h)[:, None]).astype(np.float32); return s.fix()
    def smooth(s, it=1, k=.5):
        for _ in range(it): q = np.zeros_like(s.V); w = np.zeros(len(s.V), np.float32); [(np.add.at(q, s.T[:, i], s.V[s.T[:, j]]), np.add.at(w, s.T[:, i], 1)) for i, j in ((0, 1), (1, 2), (2, 0))]; s.V = s.V*(1-k)+q/np.maximum(w, 1)[:, None]*k
        return s.fix()
    def curv(s): # above zero on edges, below in creases
        q = np.zeros_like(s.V); w = np.zeros(len(s.V), np.float32); [(np.add.at(q, s.T[:, i], s.V[s.T[:, j]]), np.add.at(w, s.T[:, i], 1)) for i, j in ((0, 1), (1, 2), (2, 0))]; e = q/np.maximum(w, 1)[:, None]-s.V; c = -(e*s.N).sum(1)/s.res
        for _ in range(3): q = np.zeros(len(c), np.float32); [np.add.at(q, s.T[:, i], c[s.T[:, j]]) for i, j in ((0, 1), (1, 2), (2, 0))]; c = c*.4+.6*q/np.maximum(w, 1)
        return c
def sample(D, org, h, V): V = f32(V); r = np.empty(len(V), np.float32); L.sample(fp(D), fp(f32(org)), F(h), *D.shape, fp(V), ctypes.c_long(len(V)), fp(r)); return r
def weigh(src, V, soft=.016): a = src.arr(); V = f32(V); W = np.zeros((len(V), len(BONES)), np.float32); L.weigh(fp(a), len(a), fp(V), len(V), F(soft), len(BONES), fp(W)); return W
def sheet(name, mat, V, T, W=None, thick=.004, tris=1500, sway=0., dens=1.):
    """Something thin that came out of the cloth simulation, given a back and an edge."""
    s = Layer(name, mat, .006, tris, dens=dens, sway=sway); V = np.asarray(V, float); T = np.asarray(T, int); s.V = f32(V); s.T = T.astype(np.int32); s.fix(); N = s.N.copy(); n = len(V); e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); d = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); _, i, c = np.unique(e, axis=0, return_index=True, return_counts=True); rim = d[i[c == 1]]
    s.V = f32(np.concatenate([V+N*thick*.5, V-N*thick*.5])); s.T = np.concatenate([T, T[:, ::-1]+n, np.stack([rim[:, 1], rim[:, 0], rim[:, 0]+n], 1), np.stack([rim[:, 1], rim[:, 0]+n, rim[:, 1]+n], 1)]).astype(np.int32); s.weight = None if W is None else np.concatenate([W, W]); s.D = None; return s.fix()
# ---------------------------------------------------------------- from the sculpt to the game
_ph = {}
def photo(n): # a photograph as shading only: its own average is taken out
    if n not in _ph: im = cv2.cvtColor(cv2.imread(ART+n+'.webp')[..., :3], cv2.COLOR_BGR2RGB).astype(np.float32)/255; im = im**2.2; _ph[n] = im/im.mean((0, 1))
    return _ph[n]
def tri(n, P, N, s): # laid on from three sides, and mixed
    im = photo(n); h, w = im.shape[:2]; k = np.abs(N)**4; k /= k.sum(1, keepdims=True)+1e-6; r = np.zeros((len(P), 3), np.float32)
    for a, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))): u = (P[:, i]*s % 1)*w; v = (P[:, j]*s % 1)*h; r += im[v.astype(int) % h, u.astype(int) % w]*k[:, a:a+1]
    return r
def bake(layers, H, paint, name, out, size=2048, body=None, tex=1024, extras=None):
    """Light mesh, one picture of colour, one of relief, one of shade, roughness and metal; and the skeleton."""
    import xatlas; t0 = time.time()
    lo = np.min([l.V.min(0) for l in layers], 0)-.08; hi = np.max([l.V.max(0) for l in layers], 0)+.08; h = .009; n = np.ceil((hi-lo)/h).astype(int)+1 # one coarse field of everything, for shade
    G = np.full(n, 1., np.float32); idx = np.stack(np.meshgrid(*[np.arange(v) for v in n], indexing='ij'), -1).reshape(-1, 3); pts = f32(idx*h+lo)
    for l in layers:
        if l.D is not None: a = l.V.min(0)-.05; b = l.V.max(0)+.05; m = ((pts > a) & (pts < b)).all(1); G.reshape(-1)[m] = np.minimum(G.reshape(-1)[m], sample(l.D, l.org, l.res, pts[m]))
        else: k = cKDTree(l.V[::3]); a = l.V.min(0)-.04; b = l.V.max(0)+.04; m = ((pts > a) & (pts < b)).all(1); G.reshape(-1)[m] = np.minimum(G.reshape(-1)[m], k.query(pts[m], workers=-1)[0]-.004)
    G = np.minimum(G, .12); Vs, Ts, Us, Ls, Ws, So = [], [], [], [], [], []; o = 0
    for li, l in enumerate(layers):
        T = l.T
        if l.keep < 2: # what is buried under something else is not worth drawing
            hid = np.zeros(len(l.V), bool)
            for q in layers:
                if q is not l and q.D is not None and q.opt is None: a = q.V.min(0); b = q.V.max(0); m = ((l.V > a) & (l.V < b)).all(1); hid[m] |= sample(q.D, q.org, q.res, l.V[m]) < -.0055
            T = T[~hid[T].all(1)]
        used = np.unique(T); re = np.full(len(l.V), -1); re[used] = np.arange(len(used)); v, t = l.V[used], re[T]; tgt = min(.96, max(0.0, 1-l.tris/max(1, len(t))))
        if len(t) > l.tris: v, t = fast_simplification.simplify(f32(v), t.astype(np.int32), target_reduction=1-l.tris/len(t), agg=4)
        ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); t = t[ok]; Vs.append(v); Ts.append(t+o); Ls += [li]*len(t); o += len(v)
    V = np.concatenate(Vs); T = np.concatenate(Ts); Ls = np.array(Ls); vl = np.empty(len(V), int); vl[T.ravel()] = np.repeat(Ls, 3)
    at = xatlas.Atlas(); dn = np.array([l.dens for l in layers]); at.add_mesh(f32(V*dn[vl][:, None]), T.astype(np.uint32)); co = xatlas.ChartOptions(); co.max_iterations = 2; co.max_cost = 3.0; po = xatlas.PackOptions(); po.resolution = size; po.padding = 5; po.bilinear = True; at.generate(co, po); vm, tt, uv = at[0]; assert at.atlas_count >= 1; V = V[vm]; T = tt.astype(int); vl = vl[vm]; TL = vl[T[:, 0]]
    if at.atlas_count > 1: raise SystemExit(f'{name}: more than one sheet ({at.atlas_count})')
    a, b, c = [V[T[:, i]] for i in range(3)]; fn = np.cross(b-a, c-a); key = np.unique(np.round(np.column_stack([V*2e4, vl*1e3])).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); N = np.zeros((key.max()+1, 3)); [np.add.at(N, key[T[:, i]], fn) for i in range(3)]; N = norm(N)[key]
    ua, ub, uc = [uv[T[:, i]] for i in range(3)]; d1, d2 = ub-ua, uc-ua; r = 1/(d1[:, 0]*d2[:, 1]-d2[:, 0]*d1[:, 1]+1e-12); tg = ((b-a)*d2[:, 1:2]-(c-a)*d1[:, 1:2])*r[:, None]; bt = ((c-a)*d1[:, :1]-(b-a)*d2[:, :1])*r[:, None]; TG = np.zeros_like(V, float); BT = np.zeros_like(V, float); ar = np.linalg.norm(fn, axis=1, keepdims=True); [(np.add.at(TG, T[:, i], norm(tg)*ar), np.add.at(BT, T[:, i], norm(bt)*ar)) for i in range(3)]; TG = norm(TG-N*(TG*N).sum(1, keepdims=True)); hand = np.where((np.cross(N, TG)*BT).sum(1) < 0, -1., 1.)
    ID = np.full((size, size), -1, np.int32); BC = np.zeros((size, size, 2), np.float32); L.raster(fp(f32(uv[T].reshape(-1, 6))), len(T), size, ID.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), fp(BC)); ys, xs = np.where(ID >= 0); t = ID[ys, xs]; u, v = BC[ys, xs].T; w = np.stack([1-u-v, u, v], 1).astype(np.float32); P = sum(V[T[t, i]]*w[:, i:i+1] for i in range(3)).astype(np.float32); n0 = norm(sum(N[T[t, i]]*w[:, i:i+1] for i in range(3))); t0_ = sum(TG[T[t, i]]*w[:, i:i+1] for i in range(3)); hd = hand[T[t, 0]]; t0_ = norm(t0_-n0*(t0_*n0).sum(1, keepdims=True)); b0 = np.cross(n0, t0_)*hd[:, None]
    C = np.zeros((len(P), 3), np.float32); R = np.full(len(P), .8, np.float32); M = np.zeros(len(P), np.float32); GL = np.zeros(len(P), np.float32); HH = np.zeros(len(P), np.float32); NH = np.zeros((len(P), 3), np.float32); AO = np.ones(len(P), np.float32); tl = TL[t]
    for li, l in enumerate(layers):
        m = tl == li
        if not m.any(): continue
        k = cKDTree(l.V); d, i = k.query(P[m], k=4, workers=-1); q = 1/(d+3e-4)**2; same = (l.N[i]*n0[m][:, None]).sum(2) > -.2; q = q*same+1e-9; q /= q.sum(1, keepdims=True); nh = norm((l.N[i]*q[..., None]).sum(1)); ph = (l.V[i]*q[..., None]).sum(1).astype(np.float32); cv = (l.curv()[i]*q).sum(1); at_ = {k_: (v_[i]*(q[..., None] if v_.ndim > 1 else q)).sum(1) for k_, v_ in l.att.items()}
        ao = np.ones(len(ph), np.float32); [ao.__isub__(np.clip(e-sample(G, lo, h, ph+nh*e), 0, 1)*k_) for e, k_ in ((.012, 14.), (.026, 7.), (.055, 3.6), (.11, 1.9))]; ao = np.clip(ao, .06, 1); AO[m] = ao; NH[m] = nh; C[m], R[m], M[m], GL[m], HH[m] = paint(l, ph, nh.astype(np.float32), ao, cv, at_)
    im = lambda a, c_=1: (lambda z: (z.__setitem__((ys, xs), a), z)[1])(np.zeros((size, size) if c_ == 1 else (size, size, c_), np.float32)); mask = ID >= 0
    dens = np.sqrt(np.linalg.norm(fn, axis=1)/np.maximum(np.abs(d1[:, 0]*d2[:, 1]-d2[:, 0]*d1[:, 1])*size*size, 1e-9)); hm = im(HH); gx = cv2.Sobel(hm, cv2.CV_32F, 1, 0)/8; gy = cv2.Sobel(hm, cv2.CV_32F, 0, 1)/8; er = cv2.erode(mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; gx = (gx*er)[ys, xs]/dens[t]; gy = (gy*er)[ys, xs]/dens[t]
    nt = np.stack([(NH*t0_).sum(1), (NH*b0).sum(1), (NH*n0).sum(1)], 1); nt[:, 2] = np.maximum(nt[:, 2], .15); nt[:, :2] = nt[:, :2]/nt[:, 2:]-np.clip(np.stack([gx, gy], 1), -1.6, 1.6); nt[:, 2] = 1; nt = norm(nt)
    def grow(a, it=8): # colour carried past the edges, so nothing pale leaks in when it is seen small
        m = mask.astype(np.uint8); ker = np.ones((3, 3), np.uint8); a = a.copy()
        for _ in range(it): g = cv2.dilate(m, ker); w_ = cv2.blur(m.astype(np.float32), (3, 3)); b_ = cv2.blur(a*(m[..., None] if a.ndim == 3 else m), (3, 3)); f_ = (g > 0) & (m == 0); a[f_] = (b_[f_].T/np.maximum(w_[f_], 1e-4)).T; m = g
        av = a[m > 0].mean(0); a[m == 0] = av; return a
    srgb = np.clip(C, 0, 1)**(1/2.2); ca = np.dstack([grow(im(srgb, 3)), grow(im(np.clip(GL, 0, 1)))]); no = grow(im((nt*[1, 1, 1]*.5+.5).astype(np.float32), 3)); orm = grow(im(np.stack([AO, np.clip(R, .04, 1), M], 1), 3)); pre = f'{TMP}/{name}'
    fl = lambda a: (np.clip(a, 0, 1)*255+.5).astype(np.uint8); cv2.imwrite(pre+'_c.png', fl(ca[..., [2, 1, 0, 3]])); cv2.imwrite(pre+'_n.png', fl(no[..., ::-1])); cv2.imwrite(pre+'_o.png', cv2.resize(fl(orm[..., ::-1]), (size//2, size//2), interpolation=cv2.INTER_AREA))
    W = np.zeros((len(V), len(BONES)), np.float32); SW = np.zeros(len(V), np.float32)
    for li, l in enumerate(layers):
        m = vl == li
        if l.rigid: W[m, BI[l.rigid]] = 1
        elif l.weight is not None: d, i = cKDTree(l.V).query(V[m], k=3, workers=-1); q = 1/(d+1e-4); W[m] = (l.weight[i]*(q/q.sum(1, keepdims=True))[..., None]).sum(1)
        else: W[m] = weigh(body if body is not None and not any(p[3] >= 0 for p in l.P) else l, V[m])
        if l.sway: SW[m] = l.att_sway(V[m]) if hasattr(l, 'att_sway') else l.sway
    np.savez(pre+'.npz', V=V, T=T, N=N, uv=uv, W=W, SW=SW, TG=np.column_stack([TG, hand]), part=np.array([l.opt or '' for l in layers])[TL], **{'J_'+k: v for k, v in H.items()}); print(f'{name}: {len(T)} triangles, {len(V)} points, {time.time()-t0:.0f} s, {mask.mean()*100:.0f}% of the sheet used'); return pre
