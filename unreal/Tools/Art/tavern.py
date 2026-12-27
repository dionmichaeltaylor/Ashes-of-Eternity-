"""The tavern of Greyhaven: field stone below, timber and daub above, a steep slated gable over the door between two lower wings, a porch with a red awning.
The owner's aerial picture (26 December 2026) is the reference for its character. It is not a copy of it. Only the sides the fixed camera can ever see are worked out in full.
   python3 tavern.py see OUT.jpg [samples]     python3 tavern.py export
Metres. Its own ground is z 0, its door looks to -y, x runs along its front. AT says where it is proposed to stand (Packet 017); it is not placed until the owner has agreed."""
import sys, os; ARG = sys.argv[1:] or ['none']; sys.argv = ['lane_more.py', 'none']; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lane_more as M_; from lane_more import *; import cv2
lane.R = M_.R = R = np.random.default_rng(1207); M_.P = P = Pile('Tavern'); LAMPS, SMOKES = [], []
AT, YAW = (9.1, 9.0), -.045; M = rot(YAW); O_ = np.array([*AT, G(*AT)+.03]); T = lambda p: np.asarray(p, float)@M.T+O_
WP = 4.72 # top of the wings' timber wall, just under the slates
L, D, BW, BF = 6.2, 3.1, 2.55, 4.15       # half the length, half the depth, half the gable's width, how far forward it stands
Z1, WE, WR, BE, BR = 2.75, 4.95, 8.05, 5.75, 10.6 # top of the stone, wings: eave and ridge, gable: eave and ridge
AWNINGS = True
TILE = ['Slate', .20, .40] # what the roofs are laid with, and how wide one is
LOOK['Slate'] = (.9, .82); LOOK['Red'] = (1., .95)
B = lambda a, b, s=.2, **k: beam(P, T(a), T(b), s, **k)
def stones(a, b, z0, z1, n, gaps=(), big=1., moss=1.): # courses of field stone; gaps: (from, to, bottom, top) along the wall
    a, b, n = [np.array([*q, 0.]) for q in (a, b, n)]; ln = np.linalg.norm(b-a); t = (b-a)/ln; z = z0; Rw = M@np.stack([t, -n, [0, 0, 1.]], 1)
    while z < z1-.04:
        hh = min(R.uniform(.20, .33)*big, z1-z); u = -.05
        while u < ln+.02:
            w = R.uniform(.30, .72)*big; w = min(w, ln+.05-u+.02)
            for g0, g1, h0, h1 in gaps:
                if h0 < z+hh*.6 and h1 > z+hh*.4 and u < g1 and u+w > g0: w = g0-u if u < g0-.12 else 0; u = g1 if w == 0 else u; break
            if w <= .06: u += .02 if w > 0 else 0; continue
            rock(P, T(a+t*(u+w/2)+n*(.02+R.normal()*.022)+[0, 0, z+hh/2]), (w*1.04, .40, hh*1.07), .60, Rw@rot(0, 0, R.normal()*.03), 1 if w < .5 else 2, moss=(.55*(R.random() < .30)+.35*(z < z0+.3))*moss, shade=.62 if z < z0+.25 else R.uniform(.82, 1.)); u += w
        z += hh
def daub(a, b, z0, z1, n, holes=.02, top=None): # as on the cottage: uneven, stained, here and there gone from the wattle
    a, b, n = [np.asarray(q, float) for q in (a, b, n)]; nx, nz = max(2, int(np.linalg.norm(b-a)/.11)), max(2, int((z1-z0)/.11)); u, v = np.meshgrid(np.linspace(0, 1, nx+1), np.linspace(0, 1, nz+1)); p = a+(b-a)*u[..., None]; z = z0+(z1-z0)*v; k = p[..., 0]+p[..., 1]*1.7; bump = (fbm(k*1.1+3, z*1.1, 2)-.5)*.10+(fbm(k*5, z*5, 5)-.5)*.03; hole = fbm(k*.8+31, z*1.+9, 6); thr = .30+holes; q = p+n[None, None]*(bump-.05)[..., None]; V = T(np.c_[q.reshape(-1, 2), z.ravel()]); rim = np.clip((hole-thr)/.05, 0, 1); F, U = [], []
    for j in range(nz):
        for i in range(nx):
            f = [j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i]
            if hole.ravel()[f].min() < thr or (top is not None and z.ravel()[f].max() > top(p.reshape(-1, 2)[f]).min()): continue
            F.append(tuple(f)); U += [(k.ravel()[g_], z.ravel()[g_]) for g_ in f]
    if not F: return
    g_, I = fix(V, F, V.mean(0)-np.array([*n, 0])@M.T*5); st = np.clip(.50+.65*smooth(z0-.05, z0+.8, z)*(.7+.6*fbm(k*1.6, z*.6, 1)), .32, 1.)*(.55+.45*rim)*(1-.35*smooth(z1-.5, z1, z)); P.add('Plaster', V, g_, [U[i] for i in I], np.clip(.35*(fbm(k*.9, z*.9, 8)-.45)*4, 0, .5).ravel(), .5, st.ravel())
    for j in range(int((z1-z0)/.13)):
        zz = z0+.05+j*.13; s = np.linspace(0, 1, 7); pp = a+(b-a)*s[:, None]-n*(.10+.02*np.sin(s*28+j*PI))[:, None]
        if top is None or zz < top(pp).min(): tube(P, 'Bark', T(np.c_[pp, np.full(7, zz)]), np.full(7, .018), 4, scale=2)
def window(c, n, w, h, bars=2, arch=False, shut=True, lamp=None, lit=True): # light behind leaded panes, a frame, shutters that no longer match
    c, n = np.asarray(c, float), np.array([*n, 0.]); t = np.array([-n[1], n[0], 0.]); Rw = M@np.stack([t, -n, [0, 0, 1.]], 1); q = lambda u, z, o=0.: c+t*u+n*o+[0, 0, z]
    if arch: # round-headed: a stack of narrowing strips of light
        for i in range(9): z = h/2+(i+.5)*w*.055; k = math.sqrt(max(0, 1-((i+.5)/9.2)**2)); box(P, 'Pane' if lit else 'Soot', T(q(0, z, -.06)), (w*k, .03, w*.056), Rw)
        an = np.linspace(0, PI, 13); pts = [q(math.cos(a)*w*.53, h/2+math.sin(a)*w*.53, .03) for a in an]; [B(x, y, .13, seg=1) for x, y in zip(pts[:-1], pts[1:])]
    box(P, 'Pane' if lit else 'Soot', T(q(0, 0, -.06)), (w, .03, h), Rw)
    for u in (-w/2-.05, w/2+.05): B(q(u, -h/2-.08, .04), q(u, h/2+.08, .04), .13, seg=2)
    B(q(-w/2-.16, -h/2-.06, .07), q(w/2+.16, -h/2-.06, .07), .15, seg=2)
    if not arch: B(q(-w/2-.14, h/2+.06, .05), q(w/2+.14, h/2+.06, .05), .14, seg=2)
    for i in range(1, bars): u = -w/2+w*i/bars; B(q(u, -h/2, .0), q(u, h/2+(w*.45 if arch else 0), .0), .055, seg=1)
    for z in ((0.,) if h < 1.1 else (-h/6, h/6)): B(q(-w/2, z, .0), q(w/2, z, .0), .045, seg=1)
    if shut:
        for s in (-1, 1):
            if R.random() < .12: continue
            a = R.normal()*.10+.10; [box(P, 'Timber', T(q(s*(w/2+.20+i*.155), R.normal()*.01-(.05 if R.random() < .1 else 0), .09+i*.02)), (.145, .035, h*R.uniform(.97, 1.04)), Rw@rot(s*-a), 1, .003, along=2, rnd=.2+.5*R.random()) for i in range(2 if w < .9 else 3)]
    if lamp: LAMPS.append((*T(q(0, 0, .55)), lamp))
def slates(ridge, along, half, run, z_r, z_e, side, skip=None, gaps=.205): # one slope. ridge: middle of the ridge; along: 'x' or 'y'; half: half its length; run: from the ridge outwards, flat
    ridge = np.asarray(ridge, float); e1 = np.array([1., 0, 0]) if along == 'x' else np.array([0, 1., 0]); e2 = (np.array([0, 1., 0]) if along == 'x' else np.array([1., 0, 0]))*side; sl = math.atan2(z_r-z_e, run); ln = math.hypot(run, z_r-z_e); sag = lambda u: -.13*np.cos(u/half*1.35)**2-.035*np.sin(u*2.3+z_r); C = .30; dn = e2*math.cos(sl)+np.array([0, 0, -math.sin(sl)]); up = e2*math.sin(sl)+np.array([0, 0, math.cos(sl)]); Rs = np.stack([e1, dn, np.cross(e1, dn)], 1); Rs = Rs if Rs[2, 2] > 0 else np.stack([-e1, dn, np.cross(-e1, dn)], 1)
    n_ = 14; V, F = [], [] # what is under them
    for u in np.linspace(-half, half, n_):
        for d in np.linspace(0, ln, 5): V.append(ridge+e1*u+dn*d+[0, 0, sag(u)-.07])
    F = [(i*5+j, i*5+j+1, i*5+j+6, i*5+j+5) for i in range(n_-1) for j in range(4)]; F = [f for f in F if not (skip and all(skip(V[k]) for k in f))]; W_ = T(np.array(V)); g_, I = fix(W_, F, T(ridge-[0, 0, 4])); uu = [(V[k][0]+V[k][2], V[k][1]) for f in F for k in f]; P.add('Timber', W_, g_, [uu[i] for i in I], 0, .35, .46)
    for c in range(int(ln/C)+1):
        d = ln-c*C-.04; u = -half-.03+R.uniform(-.1, .1)
        while u < half:
            w = R.uniform(*TILE[1:]); lg = .52*R.uniform(.9, 1.06); q = ridge+e1*(u+w/2)+dn*(d-lg*.30)+up*.045+[0, 0, sag(u)]; m = fbm(u*.7+side*7+z_r, c*.3, 4); lost = fbm(u*.6+20*side+z_r, c*.35+3, 7) < gaps or R.random() < .008
            if d > .05 and not lost and not (skip and skip(q)): slip = R.random() < .03; box(P, TILE[0], T(q+(dn*.07 if slip else 0)), (w*.965, lg, R.uniform(.018, .034)), M@Rs@rot(R.normal()*(.16 if slip else .022), 0, -.055-max(0, R.normal())*.03), 1, 0, .2, moss=float(np.clip((m-.52)*3.2+(c < 2)*.22, 0, .9))*R.uniform(.4, 1), rnd=R.random()**1.4, along=1, shade=R.uniform(.62, 1.05))
            u += w
    return sag
def cap(ridge, along, half, z, sag): # the ridge itself
    e1 = np.array([1., 0, 0]) if along == 'x' else np.array([0, 1., 0]); e2 = np.array([e1[1], e1[0], 0]); n = int(2*half/.42)
    for i in range(n+1):
        u = -half+i*2*half/n
        for s in (-1, 1): Rr = np.stack([e1, e2, np.cross(e1, e2)], 1); Rr = Rr if np.linalg.det(Rr) > 0 else np.stack([e1, -e2, -np.cross(e1, e2)], 1); box(P, TILE[0], T(np.asarray(ridge)+e1*u+e2*s*.10+[0, 0, sag(u)+.05]), (.46, .26, .035), M@Rr@rot(R.normal()*.03, R.normal()*.03, -s*.75*np.sign(Rr[:, 1]@e2)), 1, 0, .2, moss=.4*R.random(), along=0, shade=R.uniform(.55, .9))
def stack(x, y, z0, z1, k=.46): # a chimney with a stone hat
    z = z0
    while z < z1:
        hh = R.uniform(.19, .29); kk = k*(1.18 if z > z1-.42 else 1.)
        for a in range(4): n = rot(a*PI/2); [rock(P, T(np.array([x, y, z+hh/2])+n@np.array([kk*.85, q*kk*.95, 0])), (.34, kk, hh*1.06), .6, M@n, 1, moss=.3*(R.random() < .3), shade=R.uniform(.7, .95) if z < z1-.5 else .4) for q in (-.5, .5)]
        z += hh
    for a in (.4, 2., 3.5, 5.1): rock(P, T((x+math.cos(a)*k*.8, y+math.sin(a)*k*.8, z+.16)), (.16, .16, .34), .5, sub=1, shade=.35)
    [rock(P, T((x+a*k*.62, y+b*k*.62, z+.37+R.normal()*.02)), (k*1.30, k*1.26, .13), .72, M@rot(R.normal()*.12, R.normal()*.04, R.normal()*.04), 3, moss=.35*R.random(), shade=R.uniform(.45, .7), rough=1.4) for a in (-1, 1) for b in (-1, 1) if R.random() < .93]; SMOKES.append([round(float(v), 2) for v in T((x, y, z+.55))])
def rag(a, b, drop, z, n, seed, mat='Red', out=.0, belly=.10, torn=.28, dark=1.): # cloth hung from a to b, falling by drop and standing out by `out` at its foot: awnings and banners
    a, b, n = np.asarray(a, float), np.asarray(b, float), np.array([*n, 0.]); q_ = np.random.default_rng(seed); ln = np.linalg.norm(b-a); nu, nv = max(6, int(ln/.07)), max(7, int(drop/.07)); u, v = np.meshgrid(np.linspace(0, 1, nu+1), np.linspace(0, 1, nv+1), indexing='ij'); foot = 1-torn*np.clip(np.abs(np.sin(np.linspace(0, 1, nu+1)*PI*q_.uniform(2, 5)+q_.uniform(0, 3)))*q_.uniform(.2, 1.3, nu+1)-.35, 0, 1); vv = v*foot[:, None]
    p = a+(b-a)*u[..., None]; p = np.concatenate([p, np.full((*u.shape, 1), z)], -1); p = p+n*(out*vv+(.040*np.sin(u*ln*9+q_.uniform(0, 6))+.022*np.sin(u*ln*21+v*2+q_.uniform(0, 6))+.05*(fbm(u*ln*2.2+seed*3, v*drop*2.2, 8)-.5))*vv+.03)[..., None]; p[..., 2] -= drop*vv*math.sqrt(max(0, 1-(out/max(drop, .01))**2) if out < drop else .35)+belly*np.sin(u*PI)*vv*.6; V = T(p.reshape(-1, 3)); F, U = [], []
    for i in range(nu):
        for j in range(nv): f = (i*(nv+1)+j, (i+1)*(nv+1)+j, (i+1)*(nv+1)+j+1, i*(nv+1)+j+1); F.append(f); U += [(u.ravel()[k]*ln*.8, v.ravel()[k]*drop*.8) for k in f]
    for s in (1, -1): P.add(mat, V-np.array([*n[:2], 0])@M.T*.006*(s < 0), F if s > 0 else [f[::-1] for f in F], U if s > 0 else [x for i in range(0, len(U), 4) for x in U[i:i+4][::-1]], np.clip(vv.ravel()*.8, 0, 1), q_.random(), np.clip((.34+.62*fbm(u*ln*1.6+seed, v*drop*1.3, 5))*(.62+.62*fbm(u*ln*7+seed, v*drop*.9, 6))*(1.12-.45*vv**3), .16, 1.05).ravel()*(1. if s > 0 else .6)*dark)
DOOR = bool(os.environ.get('DOOR')) # a proposal for the doorway, waiting for the owner
def build():
    W_, S_, N_ = (-1, 0), (0, 1), (0, -1)
    # ---- stone storey. The sides that can be seen have their openings; the others are one rough skin
    stones((-L, -D), (-BW, -D), -.25, Z1, N_, [(.62, 1.52, .95, 1.95), (2.28, 3.18, .95, 1.95)]); stones((BW, -D), (L, -D), -.25, Z1, N_, [(.47, 1.37, .95, 1.95), (2.13, 3.03, .95, 1.95)]); stones((-L, D), (-L, -D), -.25, Z1, W_, [(1.15, 1.95, 1.0, 1.9), (4.1, 4.9, 1.0, 1.9)]); stones((-BW, -D), (-BW, -BF), -.25, Z1, W_); stones((-BW, -BF), (BW, -BF), -.25, Z1, N_, [(1.62, 3.48, -.3, 2.60), (.45, 1.15, 1.0, 1.95), (3.95, 4.65, 1.0, 1.95)]); stones((L, -D), (L, D), -.25, Z1, (1, 0), big=1.5); stones((L, D), (-L, D), -.25, Z1, S_, big=1.7); stones((BW, -BF), (BW, -D), -.25, Z1, (1, 0), big=1.3)
    for x in (-L+1.07, -L+2.73): window((x, -D-.10, 1.45), N_, .84, .92, lamp='window' if x < -4.5 else None)
    for x in (BW+.92, BW+2.58): window((x, -D-.10, 1.45), N_, .84, .92, lit=x < 4.5)
    for y in (D-1.55, D-4.5): window((-L-.10, y, 1.45), W_, .76, .84, lamp='window' if y < 0 else None)
    for x in (-1.75, 1.75): window((x, -BF-.10, 1.48), N_, .62, .86, bars=2, shut=False)
    # ---- the door: two leaves standing open on light, an arch of stone, two broad steps
    for i in range(9): a = PI*(i+.5)/9; rock(P, T((math.cos(a)*1.10, -BF-.06, 1.55+math.sin(a)*1.02)), (.44, .46, .36), .62, M@rot(0, 0, 0)@np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]), 2, shade=.95)
    for s in (-1, 1): [rock(P, T((s*1.08, -BF-.06, z)), (.42, .48, .40), .62, M, 2, moss=.2) for z in (.05, .45, .85, 1.25)]
    # a room lit by its fire, seen past a post, a table and a bench: never a flat white hole
    box(P, 'Pane', T((0, -BF+1.62, 1.25)), (2.3, .04, 2.3), M); box(P, 'Timber', T((-.46, -BF+1.30, 1.2)), (.15, .15, 2.4), M, 2, .006, along=2); box(P, 'Timber', T((.42, -BF+1.36, .74)), (.92, .34, .07), M, 2, .004, along=0); [box(P, 'Timber', T((x, -BF+1.36, .37)), (.08, .24, .72), M, 1, .003, along=2) for x in (.08, .78)]; box(P, 'Timber', T((.40, -BF+1.06, .43)), (.80, .20, .06), M, 2, .004, along=0); [box(P, 'Timber', T((x, -BF+1.06, .21)), (.06, .15, .40), M, 1, .003, along=2) for x in (.10, .70)]; tube(P, 'Iron', [T((.62, -BF+1.34, .78)), T((.62, -BF+1.34, .90)), T((.62, -BF+1.34, .905))], [.052, .056, .02], 9);
    [box(P, 'Timber', T((x, -BF+.65, -.02)), (.22, 1.6, .08), M, 1, 0, along=1) for x in np.arange(-.88, .9, .225)]
    for s in (-1, 1):
        a = s*1.18; [box(P, 'Timber', T((s*.88-s*math.sin(abs(a)-PI/2+PI/2)*0-s*math.cos(a)*(i+.5)*.17, -BF+.20+abs(math.sin(a))*(i+.5)*.17, 1.12)), (.165, .055, 2.12+.05*math.sin(i)), M@rot(-s*(PI-1.18)), 2, .003, along=2, rnd=.2+.4*R.random()) for i in range(5)]
    for i, (z, y, w) in enumerate(((-.04, -BF-1.05, 3.0), (.02, -BF-.62, 2.6))): [rock(P, T((-w/2+w*(j+.5)/4+R.normal()*.03, y, z-.02)), (w/4*1.03, .56, .20), .6, M@rot(R.normal()*.04), 2, moss=.2, rough=.7) for j in range(4)]
    LAMPS.append((*T((0, -BF-.25, 1.5)), 'door'))
    # ---- the timber storey, standing out a little over the stone, as they built them
    j = .16; yw, yb, xw = -D-j, -BF-j, -L-j
    for (x0, x1, y) in ((-L-j, -BW, yw), (BW, L+j, yw), (-BW-j, BW+j, yb)): B((x0-.12, y, Z1+.02), (x1+.12, y, Z1+.03), .27, seg=5); [B((x, y+.5, Z1-.10), (x, y-.22, Z1-.09), .17, seg=1) for x in np.arange(x0+.35, x1, .62)]
    B((xw, -D-j-.12, Z1+.02), (xw, D+.1, Z1+.03), .27, seg=5); [B((xw+.5, y, Z1-.10), (xw-.22, y, Z1-.09), .17, seg=1) for y in np.arange(-D+.3, D, .62)]
    def frame(x0, x1, y, z0, z1, posts, braces): # upright posts, rails, braces
        [B((x, y, z0), (x, y, z1), .20, seg=3) for x in posts]; B((x0, y, z1), (x1, y, z1), .23, seg=5); B((x0, y, z0+.75), (x1, y, z0+.74), .13, seg=4); [B((a, y, z0+.1), (b, y, z1-.1), .15, seg=2) for a, b in braces]
    frame(xw, -BW, yw, Z1+.15, WP, (xw, -4.95, -3.35, -BW-.1), ((xw+.1, -5.1), (-BW-.15, -3.25))); frame(BW, L+j, yw, Z1+.15, WP, (BW+.1, 3.35, 4.95, L+j), ((L+j-.1, 5.1), (BW+.15, 3.25)))
    daub((xw, yw), (-BW, yw), Z1+.12, WP, N_); daub((BW, yw), (L+j, yw), Z1+.12, WP, N_, .05)
    window((-4.15, yw-.03, 3.78), N_, .98, .94, bars=3); window((4.15, yw-.03, 3.78), N_, .98, .94, bars=3, lamp='window')
    # the west end: gable and all
    top = lambda p: WR-.18-np.abs(p[:, 1])*(WR-WE)/(D+.42)
    [B((xw, y, Z1+.15), (xw, y, WE+max(0, (WR-WE)*(1-abs(y)/(D+.42)))-.35), .20, seg=3) for y in (-D-j, -1.45, 0, 1.45, D)]; [B((xw, -D-j, z), (xw, D, z), s, seg=5) for z, s in ((WE, .23), (Z1+.90, .13), (WE+1.35, .14))][:0]; B((xw, -D-j, WP), (xw, D, WP), .23, seg=5); B((xw, -1.75, WE+1.25), (xw, 1.75, WE+1.25), .16, seg=3); [B((xw, s*(D-.2), Z1+.25), (xw, s*1.6, WE-.1), .15, seg=2) for s in (-1, 1)]; daub((xw, D), (xw, -D-j), Z1+.12, WR, W_, .03, top); [B((xw-.42, s*(D+.50), WE-.10), (xw-.42, 0, WR+.03), .20, seg=5) for s in (-1, 1)]
    window((xw-.03, -.72, 3.85), W_, .78, .95); window((xw-.03, .0, WE+.62), W_, .56, .66, shut=False)
    daub((-BW-j, -D), (-BW-j, yb), Z1+.12, BE, W_, -.05); B((-BW-j, -D, BE), (-BW-j, yb, BE), .22, seg=2)
    # ---- the great gable over the door
    tb = lambda p: BR-.22-np.abs(p[:, 0])*(BR-BE)/(BW+.52); [B((x, yb, Z1+.15), (x, yb, BE+(BR-BE)*(1-abs(x)/(BW+.52))-.40), .21, seg=4) for x in (-BW-j, -1.42, 1.42, BW+j)]; B((0, yb, 6.55), (0, yb, BR-.45), .20, seg=3); [B((-w, yb, z), (w, yb, z), s, seg=5) for z, s, w in ((BE, .25, BW+j), (6.45, .20, 2.15), (8.35, .17, 1.18))]; [B((s*(BW+.05), yb, Z1+.25), (s*1.5, yb, BE-.12), .16, seg=2) for s in (-1, 1)]; [B((s*1.95, yb, 6.55), (s*.15, yb, 8.25), .15, seg=2) for s in (-1, 1)]; daub((-BW-j, yb), (BW+j, yb), Z1+.12, BR, N_, .01, tb)
    window((0, yb-.05, 4.35), N_, 2.15, 1.25, bars=5, arch=True, shut=False, lamp='great'); window((0, yb-.03, 7.1), N_, .60, .72, shut=True)
    for s in (-1, 1): # barge boards, notched, with a finial where they cross
        a, b = np.array([s*(BW+.60), yb-.42, BE-.22]), np.array([0, yb-.42, BR+.10]); n = 9; [B(a+(b-a)*i/n, a+(b-a)*(i+1.03)/n, .24, seg=1) for i in range(n)]; [B((s*(BW+.2)*k, yb-.42, BE+.1+(BR-BE)*(1-k)-.25), (s*(BW+.2)*k, yb+.2, BE+.1+(BR-BE)*(1-k)-.25), .15, seg=1) for k in (.25, .55, .85)]
    B((0, yb-.42, BR-.5), (0, yb-.42, BR+1.15), .16, seg=3); rock(P, T((0, yb-.42, BR+1.2)), (.20, .20, .34), .2, sub=1, mat='Iron')
    # ---- roofs. A slate that would lie inside another roof is not laid
    def in_block(q): x, y, z = q; return abs(x) < BW+.42 and z < BR-abs(x)*(BR-BE)/(BW+.52)-.05 and y > yb-.4
    def in_wing(q): x, y, z = q; return abs(x) < L and abs(y) < D+.4 and z < WR-abs(y)*(WR-WE)/(D+.42)-.05
    in_dorm = lambda q: any(abs(q[0]-x) < .56 and -2.60 < q[1] < -1.2 and q[2] < 6.95-abs(q[0]-x)*1.2 for x in (-4.45, 4.45))
    for x0, x1 in ((-L-.55, -.0), (.0, L+.5)):
        for s in (-1, 1): sg = slates(((x0+x1)/2, 0, WR), 'x', (x1-x0)/2, D+.50, WR, WE-.28, s, lambda q: in_block(q) or (s < 0 and in_dorm(q)))
        half = (x1-x0)/2-(.7); mid = (x0+x1)/2+(-.7 if x1 <= 0 else .7); cap((mid, 0, WR), 'x', half, WR, lambda u: -.03)
    yl, yr = yb-.45, D+.2
    for s in (-1, 1): sg = slates((0, (yl+yr)/2, BR), 'y', (yr-yl)/2, BW+.62, BR, BE-.30, s, in_wing)
    cap((0, (yl+yr)/2, BR), 'y', (yr-yl)/2, BR, sg)
    for x in (-4.45, 4.45): # a dormer in each wing
        f = -2.62; [B((x+s*.50, f, 5.35), (x+s*.50, f, 6.30), .13, seg=1) for s in (-1, 1)]; [B((x+s*.72, f-.18, 6.12), (x, f-.18, 7.02), .13, seg=1) for s in (-1, 1)]; window((x, f+.03, 5.85), N_, .66, .66, shut=False, lit=x < 0); daub((x-.5, f+.02), (x+.5, f+.02), 5.35, 6.95, N_, -.1, lambda p, x=x: 6.95-np.abs(p[:, 0]-x)*1.2); [daub((x+s*.5, -1.7), (x+s*.5, f), 5.5, 6.25, (s, 0), -.2) for s in (-1,)]
        for s in (-1, 1): sg = slates((x, -1.95, 7.05), 'y', .92, .80, 7.05, 6.08, s, lambda q: q[2] < WR-abs(q[1])*(WR-WE)/(D+.42)-.1, .0)
        cap((x, -1.95, 7.05), 'y', .84, 7.05, lambda u, sg=sg: sg(u)-.02)
    stack(-3.35, .75, 6.6, 9.55); stack(3.55, .6, 6.6, 9.05, .42)
    # ---- the porch: four posts, a lean-to of slates, the red awning along its edge
    py = -BF-1.95; [B((x, py, -.12), (x, py, 2.34), .19, seg=3) for x in (-2.5, -1.18, 1.18, 2.5)]; [rock(P, T((x, py, -.02)), (.36, .36, .30), .5, sub=1) for x in (-2.5, -1.18, 1.18, 2.5)]; [B((s*2.85, py, 2.33), (s*1.0, py, 2.34), .17, seg=3) for s in (-1, 1)]; [B((x, py, 1.85), (x+s*.40, py, 2.28), .10, seg=1) for x, s in ((-2.5, 1), (-1.18, -1), (1.18, 1), (2.5, -1))]
    # open in the middle, or the camera would never see the door: a roof on either side, and only a narrow hood over the way in
    for s in (-1, 1): slates((s*2.13, -BF-.1, 3.40), 'x', .84, 2.05, 3.40, 2.58, -1, gaps=.12); rag((s*2.13-.78, py-.10), (s*2.13+.78, py-.10), .46, 2.40, N_, 3+s, out=.08, torn=.45)
    if not DOOR: slates((0, -BF-.1, 3.38), 'x', 1.30, .62, 3.38, 3.08, -1, gaps=.0); rag((-1.28, -BF-.62), (1.28, -BF-.62), .40, 3.02, N_, 5, out=.06, torn=.4)
    else: # PROPOSED, not agreed: no hood, so the arch and the lit doorway are seen from the game's camera; a carved tankard on an iron arm, without words; two more lanterns
        x, y = 1.18, py-.02; B((x, y, 2.34), (x, y, 3.30), .15, seg=2); B((x, y, 3.18), (x-.02, y-1.05, 3.18), .06, seg=1); B((x, y, 2.80), (x, y-.55, 3.16), .05, seg=1); c = (x, y-.62)
        for dx in (-.20, .20): box(P, 'Iron', T((c[0]+dx, c[1], 3.02)), (.025, .025, .30), M)
        box(P, 'Timber', T((c[0], c[1], 2.56)), (.74, .07, .66), M, 2, .01, rnd=.35); [box(P, 'Iron', T((c[0], c[1], z)), (.78, .09, .045), M) for z in (2.24, 2.88)]; [box(P, 'Iron', T((c[0]+s*.375, c[1], 2.56)), (.045, .09, .68), M) for s in (-1, 1)]
        for f in (-.05, .05): box(P, 'Plaster', T((c[0]-.05, c[1]+f, 2.52)), (.26, .012, .32), M); box(P, 'Timber', T((c[0]-.05, c[1]+f, 2.72)), (.32, .03, .07), M, 1, 0, rnd=.9); [box(P, 'Plaster', T((c[0]+.14, c[1]+f, z)), (.12, .012, .035), M) for z in (2.44, 2.60)]; box(P, 'Plaster', T((c[0]+.19, c[1]+f, 2.52)), (.035, .012, .19), M)
        for s in (-1, 1): B((s*1.18, -BF-.16, 2.30), (s*1.18, -BF-.62, 2.33), .06); lantern(P, T((s*1.18, -BF-.55, 2.00))); LAMPS.append((*T((s*1.05, -BF-.75, 1.9)), 'lantern'))
    for s in (-1, 1): B((s*1.18, py-.02, 2.15), (s*1.18, py-.46, 2.18), .07); lantern(P, T((s*1.18, py-.38, 1.86))); LAMPS.append((*T((s*1.0, py-.45, 1.75)), 'lantern'))
    for x in (-4.3, 4.3): # and one over the windows of each wing. village.py hangs its own: torn while Greyhaven is taken, whole afterwards
        AWNINGS and rag((x-1.45, -D-.30), (x+1.45, -D-.30), 1.05, 2.42, N_, 7+int(x), out=.86, torn=.25); [B((x+u, -D-.1, 1.95), (x+u, -D-1.05, 1.98), .06, seg=1) for u in (-1.42, 1.42)]; B((x-1.5, -D-1.05, 1.98), (x+1.5, -D-1.05, 1.98), .06, seg=2)
    for x in (-3.02, 3.02): B((x-.42, yw-.25, 4.75), (x+.42, yw-.25, 4.75), .07, seg=1); rag((x-.33, yw-.25), (x+.33, yw-.25), 1.95, 4.73, N_, 11+int(x*3), belly=0., torn=.22) # plain red cloth, no sign on it
    # ---- what stands outside
    def bench(x, y, a, table=True):
        Q = rot(a); q = lambda u, v, z: (x+(Q@[u, v, 0])[0], y+(Q@[u, v, 0])[1], z)
        if table: [box(P, 'Timber', T(q(0, v, .74)), (1.75, .21, .055), M@Q, 2, .006, rnd=.3+.3*R.random()) for v in (-.23, 0, .23)]; [B(q(u, v*.28, 0), q(u, v*.12, .72), .09, seg=1) for u in (-.68, .68) for v in (-1, 1)]; SOL.append((*T((x, y, .4)), 1.8, .8, .8, YAW+a))
        for v in ((-.62, .62) if table else (0,)): box(P, 'Timber', T(q(R.normal()*.05, v, .43)), (1.7, .25, .055), M@Q@rot(R.normal()*.05), 2, .006, rnd=.3); [B(q(u, v, 0), q(u, v, .42), .09, seg=1) for u in (-.65, .65)]
        if table: [pot(T(q(u, v, .77)), .05, .11, .9) for u, v in ((-.5, .1), (.3, -.12), (.62, .15))]
    # (none in front of the west wing: the wayside cross and the chopping block are there)
    # no table in front of the east wing either: that is the way into the side lane. The tables stand out in the square, in village.py
    for x, y, s in ((-5.75, -3.85, 1.), (-5.35, -4.25, .86), (3.55, -3.85, 1.05), (2.95, -4.7, .9)): q = T((x, y, 0)); barrel_(q[0], q[1], s, z0=q[2]-g(q[0], q[1]))
    q = T((4.25, -3.80, 0)); crate_(q[0], q[1], .52, .4, z0=q[2]-g(q[0], q[1]))
    SOL.append((*T((0, .0, 2.5)), 2*L+.5, 2*D+.4, 5., YAW)); SOL.append((*T((0, -D-.5, 2.5)), 2*BW+.4, 1.6, 5., YAW)); [SOL.append((*T((x, py, 1.2)), .3, .3, 2.6, YAW)) for x in (-2.5, -1.18, 1.18, 2.5)]
def shades(): # slate and red cloth for the preview; setup_project.py has their like
    'Clay' in MATS or looks(); real = lane.material
    def m_(n):
        if n in MATS: return MATS[n]
        if n == 'Pane': # old glass: amber, uneven, darker towards the lead
            m = bpy.data.materials.new('M_L_Pane'); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; ge = N.new('ShaderNodeNewGeometry'); nz_ = N.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 2.4; nz_.inputs['Detail'].default_value = 4; K.new(ge.outputs['Position'], nz_.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .36; r.color_ramp.elements[0].color = (.30, .075, .012, 1); r.color_ramp.elements[1].position = .66; r.color_ramp.elements[1].color = (1., .47, .12, 1); K.new(nz_.outputs['Fac'], r.inputs[0]); K.new(r.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.15; b.inputs['Base Color'].default_value = (.02, .015, .01, 1); b.inputs['Roughness'].default_value = .3; MATS[n] = m; return m
        if n not in ('Slate', 'Red'): return real(n)
        src = 'Stone' if n == 'Slate' else 'Canvas'; m = bpy.data.materials.new('M_L_'+n); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; uv = N.new('ShaderNodeUVMap'); vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'; sp = N.new('ShaderNodeSeparateColor'); K.new(vc.outputs[0], sp.inputs[0]); t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX+f'T_L_{src}_BaseColor.png', check_existing=True); K.new(uv.outputs[0], t.inputs[0])
        def mul(a, c, f=1., kind='MULTIPLY'): x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = kind; [K.new(v, s) if hasattr(v, 'links') else setattr(s, 'default_value', v) for s, v in ((x.inputs[0], f), (x.inputs[6], a), (x.inputs[7], c))]; return x.outputs[2]
        lo, hi = ((.165, .175, .195, 1), (.47, .49, .53, 1)) if n == 'Slate' else ((.20, .050, .040, 1), (.62, .105, .075, 1)); c = mul(t.outputs[0], mul(lo, hi, sp.outputs[1], 'MIX')); sh = N.new('ShaderNodeCombineColor'); [K.new(sp.outputs[0], sh.inputs[i]) for i in range(3)]; c = mul(c, sh.outputs[0]); c = mul(c, (.050, .058, .022, 1), sp.outputs[2], 'MIX') if n == 'Slate' else c; K.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .62 if n == 'Slate' else .95; nm = N.new('ShaderNodeNormalMap'); tn = N.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(TEX+f'T_L_{src}_Normal.png', check_existing=True); tn.image.colorspace_settings.name = 'Non-Color'; K.new(uv.outputs[0], tn.inputs[0]); K.new(tn.outputs[0], nm.inputs[1]); nm.inputs[0].default_value = .7; K.new(nm.outputs[0], b.inputs['Normal']); MATS[n] = m; return m
    lane.material = m_
def make(): shades(); build(); o = lane.join(P.done(), 'SM_L_Tavern'); print('tavern:', sum(len(p.vertices)-2 for p in o.data.polygons), 'triangles', sorted(m.name for m in o.data.materials), 'solids', len(SOL)); return o
if __name__ == '__main__' and ARG[0] == 'see':
    from mathutils import Vector
    o = make(); t = lane.terrain()[0]
    def lamp(kind, at, e, col, size): l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col; q = bpy.data.objects.new('l', l); q.location = (at[0], -at[1], at[2]); S.collection.objects.link(q); (setattr(l, 'angle', size) if kind == 'SUN' else setattr(l, 'shadow_soft_size', size)); return q
    k = lamp('SUN', (0, 0, 9), 2.0, (.64, .75, 1.), .05); k.rotation_euler = Vector((-.62, .62, -.60)).to_track_quat('-Z', 'Y').to_euler(); [lamp('POINT', l[:3], dict(window=34, lantern=60, door=130, great=80)[l[3]], (1, .47, .16), .12) for l in LAMPS]; S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.20, .27, .42, 1); S.world.node_tree.nodes['Background'].inputs[1].default_value = .55
    cam = bpy.data.cameras.new('c'); cam.lens_unit = 'FOV'; cam.angle = math.radians(40); c = bpy.data.objects.new('c', cam); S.collection.objects.link(c); S.camera = c; ims = []
    for at, dist in (((9.2, 5.6, 3.2), 27.), ((8.6, 2.2, .9), 18.5)):
        yaw, pitch = math.radians(42), math.radians(-50); f_ = np.array([math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)]); p = np.array(at)-f_*dist; c.location = (p[0], -p[1], p[2]); c.rotation_euler = Vector((f_[0], -f_[1], f_[2])).to_track_quat('-Z', 'Y').to_euler(); S.render.engine = 'CYCLES'; S.cycles.samples = int(ARG[2]) if len(ARG) > 2 else 24; S.cycles.use_denoising = True; S.cycles.max_bounces = 4; S.render.resolution_x, S.render.resolution_y = 1280, 720; S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = 1.0; S.render.filepath = '/tmp/h1/tav_t.png'; bpy.ops.render.render(write_still=True); ims.append(cv2.imread('/tmp/h1/tav_t.png'))
    cv2.imwrite(ARG[1], np.vstack(ims), [1, 92])
