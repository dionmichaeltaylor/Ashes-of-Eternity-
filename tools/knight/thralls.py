"""Ruins the thralls: gaunt bodies, clothes torn open to raw muscle and rib, and things growing out of them that can be read from above.
   python3 thralls.py IN_DIR OUT_DIR [kinds]"""
import sys, os, math, json, struct, numpy as np
IN, DEST = sys.argv[1:3]; KIND = sys.argv[3].split(',') if len(sys.argv) > 3 else ['HuskMan', 'HuskWoman', 'HuskOld', 'Burst', 'Crusher']; HERE = os.path.dirname(os.path.abspath(__file__))
lib = open(HERE + '/model.py').read(); import cv2, bpy
G_ = np.random.default_rng(1).uniform(-1, 1, 4096)
def vn(x, y, z):
    i, j, k = [np.floor(a).astype(int) for a in (x, y, z)]; f = [a - b for a, b in ((x, i), (y, j), (z, k))]; f = [t*t*(3-2*t) for t in f]; h = lambda a, b, c: G_[((i+a)*73856093 ^ (j+b)*19349663 ^ (k+c)*83492791) & 4095]; m = lambda a, b, t: a+(b-a)*t
    return m(m(m(h(0,0,0),h(1,0,0),f[0]),m(h(0,1,0),h(1,1,0),f[0]),f[1]),m(m(h(0,0,1),h(1,0,1),f[0]),m(h(0,1,1),h(1,1,1),f[0]),f[1]),f[2])
def fbm(P, s, o=4, seed=0.): return sum(.5**(i+1)*vn(P[:, 0]*s*2.03**i+seed+i*9.1, P[:, 1]*s*2.03**i+seed, P[:, 2]*s*2.03**i) for i in range(o))
sm = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def raster(uv, P, N, n):
    """Which point of the body each pixel of its skin belongs to."""
    idx = np.full((n, n), -1, np.int32); bc = np.zeros((n, n, 2), np.float32); T = uv*[n, n]
    for t in range(len(T)):
        a, b, c = T[t]; x0, y0 = np.floor(T[t].min(0)-1).astype(int); x1, y1 = np.ceil(T[t].max(0)+1).astype(int); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, n), min(y1, n)
        if x1 <= x0 or y1 <= y0: continue
        d = (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])
        if abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1)+.5, np.arange(y0, y1)+.5); u = ((X-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(Y-a[1]))/d; v = ((b[0]-a[0])*(Y-a[1]) - (X-a[0])*(b[1]-a[1]))/d; e = .9/max(1., math.sqrt(abs(d))); k = (u > -e) & (v > -e) & (u+v < 1+e); s = idx[y0:y1, x0:x1]; s[k] = t; q = bc[y0:y1, x0:x1]; q[k] = np.stack([u[k], v[k]], 1)
    ys, xs = np.where(idx >= 0); t = idx[ys, xs]; u, v = bc[ys, xs].T; w = np.stack([1-u-v, u, v], 1)[..., None]; dens = np.sqrt(np.abs(np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0])).max(1) / np.maximum(np.abs((T[:, 1, 0]-T[:, 0, 0])*(T[:, 2, 1]-T[:, 0, 1]) - (T[:, 2, 0]-T[:, 0, 0])*(T[:, 1, 1]-T[:, 0, 1])), 1e-6)); return ys, xs, (P[t]*w).sum(1), (N[t]*w).sum(1), dens[t]
for ki, kind in enumerate(KIND):
    sys.argv = ['x', 'y']; exec(lib[:lib.index('B = {')]); SKIN, BONE, RUST, SACK, GROWTH, DARK = (.105,.012,.012), (.36,.29,.20), (.085,.048,.030), (.060,.048,.036), (.115,.020,.024), (.020,.010,.016)
    exec(lib[lib.index('VV, FF, WW'):lib.index('spine = lambda p:')]); IRON = TRIM = 0; rnd = np.random.default_rng(100+ki*7); U = rnd.uniform
    bpy.ops.import_scene.gltf(filepath=f'{IN}/{kind}.glb'); arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; ob = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Ico')][0]; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith('Ico')]
    arm.data.pose_position = 'REST'; me = ob.data; H = {b.name: np.array(b.head_local) for b in arm.data.bones}; V = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); grp = {g.index: g.name for g in ob.vertex_groups}; own = np.array([grp[max(v.groups, key=lambda g: g.weight).group] if v.groups else 'pelvis' for v in me.vertices])
    big = kind == 'Crusher'; low = lambda n: n.startswith(('calf', 'foot'))
    # ---- starve them: limbs drawn in towards the bone, waist sunk, shoulder blades and knees left standing
    def thin(b, e, k, jt=.10):
        i = np.where(own == b)[0]
        if not len(i) or (big and b.endswith('_l') and 'arm' in b): return
        a, c = H[b], H[e]; d = c-a; L = np.linalg.norm(d); d /= L; q = V[i]-a; t = np.clip(q@d/L, 0, 1); ax = a+(t[:, None]*L)*d; kk = k + (1-k)*(1-np.sin(np.clip((t-jt)/(1-2*jt), 0, 1)*PI)); V[i] = ax + (V[i]-ax)*(kk*(1+.07*fbm(V[i], 14, 3)))[:, None]
    for s in ('_l', '_r'): thin('upperarm'+s, 'lowerarm'+s, .66); thin('lowerarm'+s, 'hand'+s, .74); thin('thigh'+s, 'calf'+s, .74); thin('calf'+s, 'foot'+s, .80)
    i = np.where(np.char.startswith(own.astype(str), 'spine') | (own == 'pelvis'))[0]; z = V[i, 2]; w = np.exp(-((z-(H['spine_02'][2]-.02))/.10)**2); V[i, :2] *= (1-(.10 if big else .20)*w)[:, None]; V[i, 1] += .012*fbm(V[i], 11, 3)
    if big: # the smooth ball on his shoulder is beaten flat and torn; bone grows through it
        c_ = A(H['upperarm_l'][0]+.02, 0, H['upperarm_l'][2]); i = np.where((V[:, 2] > c_[2]+.02) & (V[:, 0] > .10) & (np.abs(V[:, 0]-c_[0]) < .24))[0]; b_ = V[i]-c_; b_[:, 2] *= .45; V[i] = c_+b_*(1+.30*fbm(V[i], 9, 3, 5.))[:, None]
    me.vertices.foreach_set('co', V.ravel()); me.update()
    # ---- paint
    me.calc_loop_triangles(); lt = np.empty(len(me.loop_triangles)*3, int); me.loop_triangles.foreach_get('loops', lt); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); uv = np.empty(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)[lt].reshape(-1, 3, 2); uv[..., 1] = 1-uv[..., 1]; tv = vi[lt].reshape(-1, 3); VN = np.empty(len(V)*3); me.vertices.foreach_get('normal', VN); VN = VN.reshape(-1, 3)
    ims = {}; bs = [n for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE']
    for q in bs: ims[q.image.name.split('_')[-1].split('.')[0]] = q.image
    def rd(im): a = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
    C, R, NM = rd(ims['BaseColor']), rd(ims['Roughness']), rd(ims['Normal']); n = C.shape[0]; ys, xs, P, Nn, mpp = raster(uv, V[tv], VN[tv], n); ow = None; Nn = Nn/np.linalg.norm(Nn, axis=1, keepdims=True); c = C[ys, xs, :3]; ro = R[ys, xs, 1]
    lum = c@np.float32([.3, .6, .1]); red = c[:, 0]-c[:, 1]; hz = H['head'][2]; head = sm(P[:, 2], hz-.03, hz+.02); skin = np.clip(sm(lum, .30, .42) + sm(red, .16, .26)*.0, 0, 1); n1, n2, n3 = fbm(P, 5, 5, 3.), fbm(P, 17, 4, 8.), fbm(P, 60, 3, 5.); back = sm(Nn[:, 1], .05, .45); front = sm(-Nn[:, 1], .05, .45); h = np.zeros(len(P)); torso = (P[:, 2] > H['pelvis'][2]-.02) & (P[:, 2] < H['neck_01'][2]+.02) & (np.abs(P[:, 0]-H['spine_03'][0]) < (.25 if big else .20))
    # cloth: rotten sacking, stained, darker in the folds
    tone = {'HuskMan': (.140,.118,.098), 'HuskWoman': (.168,.140,.118), 'HuskOld': (.118,.120,.108), 'Burst': (.128,.108,.108), 'Crusher': (.130,.100,.080)}[kind]; weave = np.sin((P[:, 0]+P[:, 1])*900)*np.sin(P[:, 2]*900); cl = np.array(tone)*1.35*(1+.85*n1+.5*n2+.22*n3)[:, None]*(1+.10*weave)[:, None]; cl = cl*(1-sm(n1, .12, .34)*.55)[:, None]; clo = (1-skin)*(1-sm(red, .20, .32)); c = c*(1-clo*.86)[:, None] + cl*(clo*.86)[:, None]; h += clo*(.0007*weave + .004*n2)
    # skin: dead, grey-green, mottled, with dark veins
    vein = np.clip(1-np.abs(fbm(P, 9, 4, 21.))*15, 0, 1)**2; bru = sm(fbm(P, 7, 3, 31.), .05, .30); g = lum[:, None]*np.array([.80, .80, .70]); sk = g*(1-bru[:, None]*[.35, .60, .42]); sk = sk*(1-vein[:, None]*[.55, .62, .30]); sk *= (1+.30*n2)[:, None]; k = skin*(1-sm(red, .30, .42))*(.55 if big else .82); c = c*(1-k)[:, None] + sk*k[:, None]; h += k*(vein*.0022 + n2*.003)
    ro = ro*(1-clo*.6) + .90*clo*.6
    # faces: eyes sunk into black, dark round the mouth
    eyes = (lum > .60) & (np.ptp(C[ys, xs, :3], axis=1) < .17) & (head > .5) & (Nn[:, 1] < .1)
    if eyes.sum() > 30:
        for s in (-1, 1):
            m = eyes & ((P[:, 0]-H['head'][0])*s > .008)
            if m.sum() < 10: continue
            e = np.median(P[m], 0); d = np.linalg.norm((P-e)*[1, .8, 1.15], axis=1); c *= (1-.90*np.exp(-(d/.030)**2)*(~m))[:, None]; c[m] = c[m]*[.42, .40, .38]; ro[m] = .12
    # torn open: cloth and skin gone, muscle in strands, ribs standing in it
    def tear(ctr, rad, seed, ribs=0., side=None, amt=1.):
        global c, ro, h
        d = (P-np.array(ctr))/np.array(rad); r = np.linalg.norm(d, axis=1) + .55*fbm(P, 13, 4, seed) + .20*fbm(P, 45, 3, seed+3); m = 1-sm(r, .80, .93)
        if side is not None: m = m*(sm(Nn@np.array(side, float), .0, .25))
        if m.max() < .05: return
        lip = np.clip(1-np.abs(r-.93)/.13, 0, 1)*(m.max())*(sm(Nn@np.array(side, float), .0, .25) if side is not None else 1); soak = np.exp(-np.clip(r-.9, 0, 9)*2.6)*(1-m)*(sm(Nn@np.array(side, float), -.2, .3) if side is not None else 1); ang = np.arctan2(P[:, 0]-ctr[0], P[:, 1]-ctr[1]); strand = .5+.5*np.sin(P[:, 2]*330+7*fbm(P, 9, 3, seed+9)+np.abs(P[:, 0]-ctr[0])*160); fl = np.stack([.30+.26*strand+.20*n2, .030+.035*strand+.03*n2, .032+.03*strand+.02*n2], 1)*(1-.45*sm(1-r, .3, .9))[:, None]; hh = -.010*m + .0035*strand*m
        if ribs:
            q = P[:, 2] + np.abs(P[:, 0]-ctr[0])*.42 + .006*fbm(P, 8, 2, seed); rb = np.clip(1-np.abs(((q/ribs) % 1)-.5)/.21, 0, 1); rb = np.sqrt(rb)*sm(np.abs(P[:, 0]-ctr[0]), .010, .022); sp = np.clip(1-np.abs(P[:, 0]-ctr[0])/.013, 0, 1)*(.6+.4*(np.sin(P[:, 2]*TAU/.036) > -.2)); b = np.clip(np.maximum(rb, np.sqrt(sp))*1.3, 0, 1); bone = np.array([.62, .50, .36])*(1+.35*n2+.2*n3)[:, None]*(1-.5*(rb < .35))[:, None]; fl = fl*(1-b)[:, None] + bone*b[:, None]; hh += .012*b*m
        c = c*(1-m*amt)[:, None] + np.clip(fl, .005, 1)*(m*amt)[:, None]; c = c*(1-lip*.75)[:, None]; c = c*(1-soak*.80)[:, None] + np.array([.13, .008, .010])*(soak*.80*(.6+.6*sm(n2, -.2, .2)))[:, None]; ro = ro*(1-m) + (.22+.18*n2)*m; ro = ro*(1-soak*.6) + .34*soak*.6; h += hh + lip*.004
    s3, s2, s1, pv = [H[q] for q in ('spine_03', 'spine_02', 'spine_01', 'pelvis')]; X = s3[0]
    T = {'HuskMan': [((X+.02,.12,s3[2]+.02),(.115,.2,.16),.036,(0,1,.1)), ((X-.07,-.11,s2[2]),(.065,.2,.075),.0,(0,-1,0)), ((.10,-.06,.72),(.05,.12,.08),0,(0,-1,0))],
         'HuskWoman': [((X-.03,.11,s3[2]-.03),(.10,.2,.18),.032,(0,1,.1)), ((X+.05,-.09,s2[2]-.03),(.07,.2,.08),.030,(0,-1,0)), ((-.09,.05,.70),(.05,.12,.09),0,None)],
         'HuskOld': [((X,.13,s2[2]+.05),(.135,.2,.20),.037,(0,1,.1)), ((X+.02,-.14,s2[2]-.05),(.10,.2,.085),0,(0,-1,0))],
         'Burst': [((X-.05,.11,s3[2]-.05),(.12,.2,.15),.036,(0,1,.1)), ((X+.10,-.08,s3[2]+.04),(.11,.2,.12),.036,(0,-1,.1)), ((X-.02,.1,pv[2]+.03),(.06,.2,.05),0,(0,1,0))],
         'Crusher': [((X-.03,.15,s3[2]-.04),(.16,.25,.20),.044,(0,1,.1)), ((X+.17,.0,s3[2]+.12),(.11,.18,.12),0,None), ((X-.05,-.17,s1[2]+.02),(.10,.2,.07),0,(0,-1,0))]}[kind]
    for a_, (ctr, rad, rb, side) in enumerate(T): tear(ctr, rad, 40.+a_*11+ki*5, rb, side)
    for a_ in range(7): q = V[rnd.integers(len(V))]; tear(q, (U(.02,.05),)*3, 200.+a_*7+ki, 0, None)
    run = sm(fbm(P*[1, 1, .10], 38, 3, 60.), .10, .30)*sm(fbm(P, 4, 3, 70.), -.05, .25); c = c*(1-run*.62)[:, None] + np.array([.10, .007, .009])*(run*.62)[:, None]; ro = ro*(1-run*.5)+.32*run*.5
    mud = sm(.52-P[:, 2]+.22*n1, .0, .42); c = c*(1-mud*.80)[:, None] + np.array([.070, .054, .040])*(1+.5*n2)[:, None]*(mud*.80)[:, None]; ro = ro*(1-mud*.6)+.93*mud*.6
    # put it back, with the new relief in the normals
    def spread(a, m, it=10):
        a = a.copy(); m = m.astype(np.uint8); ker = np.ones((3, 3), np.uint8)
        for _ in range(it):
            g = cv2.dilate(m, ker); w = cv2.blur(m.astype(np.float32), (3, 3)); b = cv2.blur(a*(m[..., None] if a.ndim == 3 else m), (3, 3)); f = (g > 0) & (m == 0); a[f] = b[f]/np.maximum(w[f], 1e-4)[..., None] if a.ndim == 3 else b[f]/np.maximum(w[f], 1e-4); m = g
        return a
    M = np.zeros((n, n), bool); M[ys, xs] = True; C2 = np.zeros((n, n, 3), np.float32); C2[ys, xs] = np.clip(c, .004, 1); C2 = spread(C2, M); R2 = np.zeros((n, n), np.float32); R2[ys, xs] = np.clip(ro, .08, 1); R2 = spread(R2, M); HH = np.zeros((n, n), np.float32); HH[ys, xs] = h; HH = spread(HH, M); DD = np.zeros((n, n), np.float32); DD[ys, xs] = mpp; DD = spread(DD, M); HH = cv2.GaussianBlur(HH, (0, 0), .8); gx = cv2.Sobel(HH, cv2.CV_32F, 1, 0)/8/np.maximum(DD, 1e-6); gy = cv2.Sobel(HH, cv2.CV_32F, 0, 1)/8/np.maximum(DD, 1e-6); nn = NM[..., :3]*2-1; nn[..., 0] -= np.clip(gx, -2, 2); nn[..., 1] += np.clip(gy, -2, 2); nn[~(cv2.dilate(M.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)] = (0, 0, 1); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    def wr(im, a): q = np.ones((n, n, 4), np.float32); q[..., :3] = a if a.ndim == 3 else a[..., None]; im.pixels.foreach_set(q[::-1].ravel()); im.update(); im.pack()
    if big or kind == 'Burst': pass
    R[..., 1] = R2; wr(ims['BaseColor'], C2); wr(ims['Roughness'], R[..., :3]); wr(ims['Normal'], nn*.5+.5); print(kind, 'painted', len(ys))
    # ---- what grows out of them. colour in the vertices; alpha is how rough
    PAINT = []
    def mk(col, rough, start): PAINT.append((start, nv, col, rough))
    def T_(P_, R_, w, col, ro_=.4, n_=7, k_=0, flat=1., jit=0.):
        s = nv; P_ = np.asarray(P_, float); tube(P_, R_, w, 0, n_, flat, k=k_, up=(.13, .21, 1.)); mk(col, ro_, s)
    def S_(p, d, L, r, w, col, ro_=.35, bend=(0,0,0), n_=6, flat=.8): s = nv; spike(p, d, L, r, w, bend, 0, n_, flat); mk(col, ro_, s)
    def blob(p, r, w, col, ro_=.22):
        s = nv; k_, n_ = 7, 10; a = [(math.sin(b)*math.cos(t), math.sin(b)*math.sin(t), math.cos(b)) for b in np.linspace(.02, PI-.02, k_) for t in np.arange(n_)/n_*TAU]; a = np.array(a); a *= (1+.42*fbm(a+np.array(p)*31, 1.6, 3))[:, None]; add(a*r+np.asarray(p), grid(k_, n_, True), w, 0); mk(col, ro_, s)
    surf = lambda z_, x_, s_: (lambda m: V[m][np.argmax(V[m][:, 1]*s_)] if m.any() else np.array([x_, .1*s_, z_]))((np.abs(V[:, 2]-z_) < .03) & (np.abs(V[:, 0]-x_) < .03) & np.array([o.startswith(('spine', 'pelvis', 'neck', 'clav')) for o in own]))
    sb = lambda z_: 'spine_03' if z_ > s3[2]-.02 else 'spine_02' if z_ > s2[2]-.02 else 'spine_01' if z_ > s1[2] else 'pelvis'
    # the spine breaks the skin
    kz = np.linspace(pv[2]+.06, H['neck_01'][2]+.01, 11)
    for a_, z_ in enumerate(kz): p = surf(z_, X, 1); f = math.sin((a_+1)/12*PI); S_(p+A(0,-.012,0), (U(-.12,.12), 1., .30), (.045+.075*f)*(1.35 if big else 1), .017+.008*f, sb(z_), BONE, .5, (0, 0, .25)); blob(p+A(0,-.006,0), (.024, .016, .017), sb(z_), GROWTH)
    if kind in ('HuskOld', 'Crusher', 'Burst'): # ribs opened outwards like fingers
        for a_ in range(4):
            for s in (-1, 1):
                if kind == 'Burst' and s > 0 and a_ > 1: continue
                z_ = s3[2]+.07-.052*a_; p = surf(z_, X+s*.05, 1); L = (.17-.018*a_)*(1.3 if big else 1.); t = np.linspace(0, 1, 9); T_(np.stack([p[0]+s*(L*1.0*np.sin(t*PI*.72)), p[1]-.012+L*.85*np.sin(t*PI*.55), p[2]+.02+L*.42*t-.10*t*t], 1), .0115*(1-t)**.5+.0022, sb(z_), BONE, .45, 6, flat=.7)
    def growth(c0, w, m, r):
        for a_ in range(m): o = rnd.normal(0, 1, 3)*r*.75; q = r*U(.38, .85); blob(np.array(c0)+o, (q, q*U(.8, 1.1), q*U(.8, 1.1)), w, GROWTH if a_ % 3 else (.23, .085, .070)); (a_ % 2 == 0) and S_(np.array(c0)+o*1.2, o+A(0, .3, .8)*r, r*U(.7, 1.3), r*.17, w, BONE)
        for a_ in range(3): t = np.linspace(0, 1, 12); d = norm(rnd.normal(0, 1, 3)+A(0, .5, .9)); e = rnd.normal(0, 1, 3)*.05; L = r*U(2.4, 4.2); T_(np.array(c0)+np.outer(t, d)*L+np.outer(np.sin(t*7+a_), e), (r*.26)*(1-t)**.8+.0018, w, GROWTH, .2)
    def cloth_(f, nu, nv_, w, col, torn, seed):
        s = nv; u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv_), indexing='ij'); r2 = np.random.default_rng(seed); tri = lambda x: np.abs((x % 1)-.5)*2; ph = r2.uniform(0, 6, 4); L = 1-.32*tri(u[:, 0]*1.6+ph[0])-.20*tri(u[:, 0]*4.1+ph[1])**1.4-.08*r2.random(nu); v = v*L[:, None]; P_ = f(u, v).reshape(-1, 3); hole = np.zeros_like(u)
        for _ in range(torn): a0, b0, a1, b1 = r2.uniform(-.8, .8), r2.uniform(.2, .8), r2.uniform(.04, .13), r2.uniform(.04, .12); hole = np.maximum(hole, 1-np.abs((u-a0)/a1)-np.abs((v-b0)/b1))
        hh = hole.ravel(); F = [t for a, b, c_, d in grid(nu, nv_) for t in ((a, b, c_), (a, c_, d)) if min(hh[list(t)]) <= .12]; add(P_, F, w, 0); add(P_-[0, .003, 0], [q[::-1] for q in F], w, 0); mk(col, .92, s)
    bw = lambda p: (lambda t: {'spine_03': 1-t, 'spine_01': t})(float(np.clip((s3[2]+.02-p[2])/.34, 0, 1)))
    def chain(P_, w, r=.013):
        P_ = np.asarray(P_, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]); m = max(2, int(L[-1]/(r*2.5)))
        for a_ in range(m): t = (a_+.5)/m*L[-1]; q = np.array([np.interp(t, L, P_[:, k]) for k in range(3)]); d = norm(np.array([np.interp(min(t+.01, L[-1]), L, P_[:, k]) for k in range(3)])-q+1e-5); e = norm(np.cross(d, (0, 1, .1) if a_ % 2 else (1, .1, 0))); b = np.linspace(0, TAU, 9); T_(q+np.outer(np.cos(b), d)*r*1.45+np.outer(np.sin(b), e)*r*.85, [r*.30]*9, w, RUST, .55, 4)
    def cuff(b, d, r): p = H[b]; d = norm(d); T_([p-d*.022, p-d*.018, p+d*.018, p+d*.022], [r*.86, r, r, r*.86], b, RUST, .55, 10); chain(p+np.outer(np.linspace(0, 1, 7), A(U(-.05,.05), .03, -.20))+np.outer(np.sin(np.linspace(0, 6, 7)), A(.012, .012, 0)), b)
    def stuck(p, d, L, w, blade):
        d = norm(d); T_([np.array(p)-d*.10, np.array(p)+d*L], [.0105, .0095], w, (.075, .048, .030), .8, 6, 5); blob(p, (.028, .024, .026), w, GROWTH)
        if blade: q = np.array(p)+d*L; e = norm(np.cross(d, (0, 0, 1))); T_([q-e*.085, q, q+e*.085], [.010, .014, .010], w, RUST, .5, 6); T_([q, q+d*.10], [.010, .012], w, (.035, .02, .015), .8, 6); blob(q+d*.115, (.019,)*3, w, RUST, .5)
        else:
            for a_ in range(3): e = norm(np.cross(d, rnd.normal(0, 1, 3))); T_([np.array(p)+d*(L-.13), np.array(p)+d*(L-.06)+e*.030, np.array(p)+d*L+e*.022], [.002, .009, .004], w, (.10, .09, .08), .9, 4, flat=.3)
    if kind == 'HuskMan':
        cloth_(lambda u, v: np.stack([X+u*(.20+.03*v), .095+.055*(1-u*u)+.05*v+.020*np.sin(u*9+v*3), s3[2]+.17-.62*v-.05*u*u], -1), 34, 22, bw, SACK, 9, 5); stuck(surf(s3[2]-.02, X-.07, 1), (-.45, .8, .62), .42, 'spine_03', True); stuck(surf(s2[2]+.03, X+.08, 1), (.40, .9, .25), .46, 'spine_02', False); stuck(surf(s3[2]+.05, X+.10, 1), (.25, .7, .75), .44, 'spine_03', False); cuff('hand_r', H['hand_r']-H['lowerarm_r'], .047); growth(H['clavicle_l']+A(.11, .035, .02), 'clavicle_l', 7, .052)
    if kind == 'HuskWoman':
        cloth_(lambda u, v: np.stack([X+np.sin(u*2.1)*(.17+.05*v), .02+np.cos(u*2.1)*(.12+.04*v)+.014*np.sin(u*13), s3[2]+.16-.40*v-.03*np.abs(u)], -1), 40, 16, bw, (.082, .066, .054), 8, 7); hd = H['head']+A(0, .02, .11)
        for a_ in range(9): t = (a_-4)/4*1.5; S_(hd+A(math.sin(t)*.075, .035+.02*math.cos(t), .055*math.cos(t)), (math.sin(t)*1.1, .75, .9*math.cos(t)+.25), U(.10, .23), .0125, 'head', BONE, .5, (U(-.3,.3), .1, .3))
        cuff('hand_l', H['hand_l']-H['lowerarm_l'], .043); cuff('foot_r', H['foot_r']-H['calf_r'], .062); growth(H['clavicle_r']+A(-.10, .06, -.03), 'clavicle_r', 6, .046)
    if kind == 'HuskOld':
        nk = H['neck_01']+A(0, 0, .02); T_([nk-A(0, 0, .024), nk-A(0, 0, .020), nk+A(0, 0, .020), nk+A(0, 0, .024)], [.080, .092, .092, .080], 'neck_01', RUST, .55, 14); chain([nk+A(.0, .09, 0), nk+A(.03, .17, -.16), nk+A(-.03, .20, -.40), nk+A(.02, .19, -.62)], bw, .017); chain([nk+A(.08, .02, 0), nk+A(.16, .10, -.14), nk+A(.20, .13, -.38)], bw, .015)
        for s in ('_l', '_r'): cuff('hand'+s, H['hand'+s]-H['lowerarm'+s], .046)
        growth(H['head']+A(.045, .05, .115), 'head', 6, .038); growth(H['clavicle_r']+A(-.13, .02, .02), 'clavicle_r', 8, .056)
    if kind == 'Burst':
        cloth_(lambda u, v: np.stack([X-.05+u*.17, .10+.04*(1-u*u)+.05*v+.016*np.sin(u*8+v*4), s3[2]+.12-.50*v], -1), 28, 20, bw, SACK, 9, 11); growth(H['clavicle_l']+A(.10, .05, .03), 'clavicle_l', 9, .062); cuff('hand_r', H['hand_r']-H['lowerarm_r'], .047); stuck(surf(s2[2], X-.09, 1), (-.5, .9, .3), .38, 'spine_02', True)
    if big:
        c0 = H['upperarm_l']+A(.02, 0, .13)
        for a_, (o, d, L) in enumerate((((-.05,.05,.02),(-.1,.5,1.),.24),((.03,.07,.02),(.35,.6,.8),.30),((.08,.0,.0),(.9,.1,.65),.26),((-.02,-.07,.02),(.1,-.6,.9),.20),((.06,-.06,-.02),(.6,-.5,.5),.18))): S_(c0+A(*o)-A(0, 0, .04), d, L, .040, 'upperarm_l', BONE, .45, (0, .1, .3), 7)
        growth(c0+A(-.05, .06, -.02), 'upperarm_l', 12, .085); growth(H['clavicle_r']+A(-.15, .05, .0), 'clavicle_r', 8, .062); nk = H['neck_01']+A(0, 0, .02); chain([nk+A(-.08, -.10, -.02), nk+A(-.02, -.19, -.22), nk+A(.08, -.17, -.40)], 'spine_03', .021); chain([nk+A(.02, .13, 0), nk+A(-.05, .24, -.25), nk+A(-.03, .26, -.55)], bw, .021); cuff('hand_r', H['hand_r']-H['lowerarm_r'], .062); stuck(surf(s3[2]+.02, X-.12, 1), (-.5, .8, .7), .52, 'spine_03', True); stuck(surf(s2[2]-.02, X+.10, 1), (.35, .95, .15), .50, 'spine_02', False)
    # ---- join on
    Vn = np.concatenate(VV); print(kind, 'added', len(Vn), 'verts', len(FF), 'faces'); m2 = bpy.data.meshes.new('scrap'); m2.from_pydata(Vn.tolist(), [], FF); m2.update(); o2 = bpy.data.objects.new('scrap', m2); bpy.context.scene.collection.objects.link(o2); m2.polygons.foreach_set('use_smooth', [True]*len(m2.polygons))
    li = np.empty(len(m2.loops), int); m2.loops.foreach_get('vertex_index', li); fn = np.empty(len(m2.polygons)*3); m2.polygons.foreach_get('normal', fn); fn = np.abs(fn.reshape(-1, 3)); lt = np.empty(len(m2.polygons), int); m2.polygons.foreach_get('loop_total', lt); pi_ = np.repeat(np.arange(len(lt)), lt); ax = fn.argmax(1)[pi_]; Pq = Vn[li]*4.5; q = np.where((ax == 0)[:, None], Pq[:, [1, 2]], np.where((ax == 1)[:, None], Pq[:, [0, 2]], Pq[:, [0, 1]])); l1 = m2.uv_layers.new(name=me.uv_layers[0].name); l1.data.foreach_set('uv', q.ravel())
    col = np.ones((len(Vn), 4), np.float32)
    for a, b, cc, rr in PAINT: col[a:b, :3] = np.array(cc)*(1+.45*fbm(Vn[a:b], 22, 3, a*.1))[:, None]*(.72+.5*np.clip((Vn[a:b, 2]-Vn[a:b, 2].min())/(np.ptp(Vn[a:b, 2])+1e-6), 0, 1))[:, None]; col[a:b, 3] = rr
    for m_ in (me, m2):
        while m_.color_attributes: m_.color_attributes.remove(m_.color_attributes[0])
    a1 = me.color_attributes.new('Paint', 'FLOAT_COLOR', 'POINT'); a1.data.foreach_set('color', np.ones(len(me.vertices)*4, np.float32)); a2 = m2.color_attributes.new('Paint', 'FLOAT_COLOR', 'POINT'); a2.data.foreach_set('color', np.clip(col, 0, 1).ravel())
    for i_, w in enumerate(WW):
        for nme, x in ({w: 1.} if isinstance(w, str) else w).items():
            if x > .01: g = o2.vertex_groups.get(nme) or o2.vertex_groups.new(name=nme); g.add([i_], float(x), 'REPLACE')
    m2.materials.append(bpy.data.materials.new('scrap')); es = o2.modifiers.new('e', 'EDGE_SPLIT'); es.split_angle = 1.0; bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o2; o2.select_set(True); bpy.ops.object.modifier_apply(modifier='e'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; o2.matrix_world = ob.matrix_world; bpy.ops.object.join()
    arm.data.pose_position = 'POSE'; me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0; bpy.ops.object.select_all(action='SELECT'); out = f'{DEST}/{kind}.glb'; bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='WEBP', export_image_quality=86, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_tangents=False)
    d = open(out, 'rb').read(); l = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20+l]); print(kind, [(p['attributes'].keys(), j['materials'][p['material']]['name']) for p in j['meshes'][0]['primitives']], len(j.get('animations', [])), len(d))
