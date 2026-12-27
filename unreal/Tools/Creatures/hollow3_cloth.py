"""The Ashen Hollow, third sculpt, stage 3: his cloth. Cut larger than he is, hung on him with our own solver (cloth.c) so that it gathers and folds, then torn.
   HOLLOW=/home/claude/hollow3 python3 hollow3_cloth.py [hood skirt]"""
from hollow_pose import *
import ctypes as ct
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, zoom
h = man(); J = h.J; Zo = np.load(OUTD+'bone.npz'); Zw = np.load(OUTD+'wrap.npz'); Zh = np.load(OUTD+'head.npz'); NB = normals(h.V, h.T); ix = {b: i for i, b in enumerate(h.names)}; EV = lambda v: np.ascontiguousarray(v, np.float32); S3 = h.R['spine_03']
def solver():
    so, c = '/tmp/cloth.so', HERE+'/cloth.c'
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(c): os.system(f'gcc -O3 -march=native -ffast-math -shared -fPIC -o {so} {c} -lm')
    return ct.CDLL(so)
def distance(V_, N_, res=.0065): # how far every place round him is from what the cloth lies on
    lo, hi = V_.min(0)-.12, V_.max(0)+.12; q_ = 4; m = np.ceil((hi-lo)/(res*q_)).astype(int)+2; n = (m-1)*q_+1; tr = cKDTree(V_); g_ = lambda s_, k: np.arange(k)*res*s_
    def signed(p): d, j = tr.query(p, k=3, workers=-1); s_ = ((p[:, None]-V_[j])*N_[j]).sum(-1).mean(1); return np.where(d[:, 0] < .020, s_, np.sign(s_)*d[:, 0]).astype(np.float32)
    C_ = signed(np.stack(np.meshgrid(*[g_(q_, k) for k in m], indexing='ij'), -1).reshape(-1, 3)+lo).reshape(m); D = zoom(np.abs(C_), n/m, order=1, grid_mode=False, mode='nearest'); sg = np.repeat(np.repeat(np.repeat(np.sign(C_), q_, 0), q_, 1), q_, 2)[q_//2:q_//2+n[0], q_//2:q_//2+n[1], q_//2:q_//2+n[2]]; sg = np.pad(sg, [(0, n[i]-sg.shape[i]) for i in range(3)], mode='edge'); near = np.argwhere(D < .045); D = (D*sg).astype(np.float32); D[tuple(near.T)] = signed(near*res+lo); print('distances', n, len(near), flush=True); return EV(D), EV(lo), res
def edges(F): e = np.concatenate([F[:, [i, (i+1) % 4]] for i in range(4)]); return np.unique(np.sort(e, 1), axis=0, return_counts=True)
def hang(name, P, F, Q, pin, frames, sdf, bend=1.2e-3, thick=.0050, own=.0062, friction=.45, sub=24, squash=5e-6, air=1.6):
    t = time.time(); e0 = edges(F)[0]; e = np.concatenate([e0, F[:, [0, 2]], F[:, [1, 3]]]); nb = [[] for _ in range(len(P))]; [(nb[a].append(b), nb[b].append(a)) for a, b in e0.tolist()]; B = set()
    for v, w_ in enumerate(nb):
        if len(w_) < 4: continue
        d = norm(Q[w_]-Q[v]); c = d@d.T
        for i in range(len(w_)): j = int(np.argmin(c[i])); c[i, j] < -.75 and B.add((min(w_[i], w_[j]), max(w_[i], w_[j])))
    B = np.array(sorted(B), np.int32); r = np.random.default_rng(3); e = np.ascontiguousarray(e[r.permutation(len(e))], np.int32); B = np.ascontiguousarray(B[r.permutation(len(B))], np.int32); Ln = lambda k: EV(np.linalg.norm(Q[k[:, 0]]-Q[k[:, 1]], axis=1)); D, lo, res = sdf; X = EV(P+r.normal(0, .0008, P.shape)*(pin < .5)[:, None]).copy(); p_ = lambda a: a.ctypes.data_as(ct.c_void_p); c = ct.c_float; k_ = [EV(P), EV(pin), Ln(e), Ln(B), EV(Q), EV([0, 0, -1])]
    solver().hang(len(P), p_(X), p_(k_[0]), p_(k_[1]), len(e), p_(e), p_(k_[2]), len(B), p_(B), p_(k_[3]), p_(k_[4]), *map(int, D.shape), c(res), p_(lo), p_(D), c(thick), c(friction), frames, sub, c(9.8), c(2e-8), c(squash), c(bend), c(own), c(air), p_(k_[5])); print(name, len(P), 'points settled in', round(time.time()-t), 's; moved', np.linalg.norm(X-P, axis=1).mean().round(3), 'bad', int((~np.isfinite(X)).sum()), flush=True); return X
def grid(nu, nv, closed): i, j = np.meshgrid(np.arange(nu if closed else nu-1), np.arange(nv-1), indexing='ij'); i, j = i.ravel(), j.ravel(); f = lambda a, b: (a % nu)*nv+b; return np.stack([f(i, j), f(i, j+1), f(i+1, j+1), f(i+1, j)], 1)
def finish(name, P, F, uv, size, alpha, tone): np.savez(OUTD+name+'.npz', V=P.astype(np.float32), T=np.r_[F[:, [0, 1, 2]], F[:, [0, 2, 3]]], F=F, uv=uv.astype(np.float32), size=np.array(size), col=np.tile(np.float32([tone]), (len(P), 1)), rough=np.full(len(P), .95, np.float32), ao=np.ones(len(P), np.float32), alpha=alpha.astype(np.float32))
what = sys.argv[1:] or ['hood', 'skirt']; oh = h.hl(Zo['V']); No = normals(Zo['V'], Zo['T'])
Zb = np.load(OUTD+'body.npz'); under = np.concatenate([Zb['V'][::3], Zw['V'][::6], Zo['V'][oh[:, 2] < 1.80][::6], Zh['V'][::9]]); underN = np.concatenate([normals(Zb['V'], Zb['T'])[::3], normals(Zw['V'], Zw['T'])[::6], No[oh[:, 2] < 1.80][::6], normals(Zh['V'], Zh['T'])[::9]])
if 'hood' in what:
    # one long sheet: from the back of the skull, wound loosely round the neck so that it lies in rolls, over both shoulders, a tail left behind
    nu, nv = 210, 138; th = np.linspace(-PI, PI, nu, endpoint=False); top = h.hp((0, .046, 1.832)); nk = J['neck_01']+S3@A(0, .01, .03); ch = J['spine_03']+S3@A(0, -.02, .10); bt = J['spine_01']+A(0, .02, 0); knots = np.array([top, h.hp((0, -.010, 1.690)), nk, ch, bt]); ut = np.r_[0, np.cumsum(np.linalg.norm(np.diff(knots, axis=0), axis=1))]; ut /= ut[-1]; cs = CubicSpline(ut, knots); vs = np.linspace(0, 1, nv)**.95; C = cs(vs); dC = norm(cs(vs, 1)); hd_ = h.W[:, [ix[b] for b in ('lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r')]].sum(1) < .3; pts = np.concatenate([h.V[hd_][::2], Zo['V'][oh[:, 2] < 1.79][::9]])
    P = np.zeros((nu, nv, 3)); R0 = np.zeros((nu, nv)); Dd = np.zeros((nu, nv, 3)); Xh = A(1, 0, 0)
    for j in range(nv): n = dC[j]; u = norm(Xh-n*(Xh@n)); v = np.cross(n, u); v = v if v[1] > 0 else -v; q = pts-C[j]; q = q[np.abs(q@n) < .03]; D_ = np.sin(th)[:, None]*u+np.cos(th)[:, None]*v; R0[:, j] = np.maximum((q@D_.T).max(0) if len(q) else .02, .02); Dd[:, j] = D_
    R0 = gaussian_filter(R0, (3, 4), mode='nearest'); R0[:, 0] = .012; R0[:, 1:9] = np.minimum(np.maximum(R0[:, 1:9], np.linspace(.03, .085, 8)), np.linspace(.03, .122, 8)); full = 1.05+.16*sm(vs, .30, .55); R = (R0+.018)*full+.018*np.sin(th*11+2*np.sin(th*3))[:, None]*sm(vs, .30, .6); P = C[None]+Dd*R[..., None]
    more = 1+.85*sm(vs, .20, .30)*sm(.62-vs, 0, .12); Cq = np.vstack([C[:1], C[0]+np.cumsum(np.diff(C, axis=0)*((more[1:]+more[:-1])/2)[:, None], 0)]); Q = (Cq[None]+Dd*(R*(1.10+.06*np.sin(th*5+1))[:, None])[..., None]).reshape(-1, 3) # far more of it round the neck than fits
    V = P.reshape(-1, 3); F = grid(nu, nv, True); H = h.hl(V); face = ((H[:, 1] < .012) & (H[:, 2] > 1.575)) | (H[:, 2] > 1.752); keep = ~face[F].any(1); F = F[keep]; used = np.unique(F); re = np.full(len(V), -1); re[used] = np.arange(len(used)); V, Q, F = V[used], Q[used], re[F]; uv = np.stack([np.repeat(np.linspace(0, 1, nu), nv), np.tile(vs, nu)], 1)[used]
    ue, cn = edges(F); rim = np.unique(ue[cn == 1]); H = h.hl(V); ed = np.zeros(len(V)); ed[rim] = np.where((H[rim, 2] > 1.742), 1., 0); pin = ed
    P2 = hang('hood', V, F, Q, pin, 95, distance(under, underN), bend=7e-4)
    a = np.abs(uv[:, 0]*2-1)*PI; u1 = noise(np.stack([uv[:, 0]*9, 0*a, 0*a+3], 1).astype(np.float32), 1., 3, 41); u2 = noise(np.stack([uv[:, 0]*46, uv[:, 1]*3, 0*a+5], 1).astype(np.float32), 1., 2, 42); back = sm(1.25-a, 0, .9); front_ = sm(a, 2.2, 2.9); hem = .505+.40*back+.050*front_+.10*u1+.055*u2+.055*np.sin(uv[:, 0]*TAU+.6); alpha = hem-uv[:, 1]; F = F[alpha[F].max(1) > -.05]; finish('hood', P2, F, uv, (1.5, 1.45), alpha, (.046, .037, .041))
if 'skirt' in what:
    pv = J['pelvis']; legs = [ix[b] for b in ('thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'pelvis', 'spine_01', 'spine_02')]; pts = h.V[h.W[:, legs].sum(1) > .6]; pts = pts[pts[:, 2] > .3]; below, belowN = under, underN
    for lay, (z0, L_, nu, nv, out, seed) in enumerate(((.045, .84, 260, 104, .012, 3), (.035, .66, 230, 84, .028, 9))):
        zs = pv[2]+z0-np.linspace(0, 1, nv)*L_; th = np.linspace(-PI, PI, nu); D_ = np.stack([np.sin(th), np.cos(th), 0*th], 1); R = np.zeros((nu, nv))
        for j, z_ in enumerate(zs): q = pts-[0, 0, z_]; m = np.abs(q[:, 2]) < .02; R[:, j] = (q[m]@D_.T).max(0) if m.any() else .2
        R[:, 0:10] = R[:, 6:7]; R = gaussian_filter(np.maximum.accumulate(R, 1), (4, 3), mode='nearest'); fl = np.linspace(0, 1, nv); g = np.random.default_rng(seed); ph = np.cumsum(g.uniform(.6, 1.5, nu)); ph = ph/ph[-1]*TAU*(21+5*lay); fold = np.sin(ph)[:, None]*sm(fl, .0, .22)
        R1 = (R+out)*(1+.05*fl)+(.011+.013*fl)*fold; P = np.stack([D_[:, 0:1]*R1, D_[:, 1:2]*R1, np.tile(zs, (nu, 1))], -1); Rq = (R+out)*(1.13+.24*sm(fl, .04, .5)); Q = np.stack([D_[:, 0:1]*Rq, D_[:, 1:2]*Rq, np.tile(pv[2]+z0-(pv[2]+z0-zs)*1.05, (nu, 1))], -1).reshape(-1, 3); V = P.reshape(-1, 3); F = grid(nu, nv, False); uv = np.stack([np.repeat(np.linspace(0, 1, nu), nv), np.tile(fl, nu)], 1); ci, cj = F[:, 0]//nv, F[:, 0] % nv; gone = np.zeros(len(F), bool)
        for c in np.sort(g.choice(np.arange(6, nu-6), 17+6*lay, replace=False)): gone |= (ci == c) & (cj > nv*g.uniform(.14, .60)) # slit from the hem upward
        front = np.abs(np.abs(uv[F[:, 0], 0]*2-1)*PI-2.62) < .22; gone |= front & (uv[F[:, 0], 0] < .5) & (lay == 0) & (cj > nv*.15); F = F[~gone]; pin = 1.*(uv[:, 1] < .075) # his right leg has come through
        P2 = hang('skirt%d' % lay, V, F, Q, pin, 80, distance(below, belowN), bend=9e-4); sh = np.cross(P2[F[:, 1]]-P2[F[:, 0]], P2[F[:, 3]]-P2[F[:, 0]]); fc = P2[F].mean(1); sh = norm(sh); sh *= np.sign((sh*(fc-A(0, pv[1], 0))*A(1, 1, 0)).sum(1))[:, None]; below, belowN = np.concatenate([below, fc[::2]]), np.concatenate([belowN, sh[::2]])
        a = uv[:, 0]*TAU; u1 = noise(np.stack([uv[:, 0]*13, 0*a, 0*a+seed], 1).astype(np.float32), 1., 3, 43+seed); u2 = noise(np.stack([uv[:, 0]*70, uv[:, 1]*3, 0*a+5], 1).astype(np.float32), 1., 2, 44+seed); an = np.abs(uv[:, 0]*2-1)*PI; an = np.where(uv[:, 0] > .5, an, an); sg_ = np.where(uv[:, 0] > .5, 1, -1); long_ = np.maximum(sm(an, 2.45, 2.80) if lay == 0 else .50*sm(an+.22*sg_, 2.30, 2.75), (.98 if lay == 0 else .80)*sm((.95 if lay == 0 else .70)-an+.10*sg_, 0, .40)) # long before him and behind; at the sides only rags, so that his legs are seen
        alpha = (.24 if lay == 0 else .20)+(.62 if lay == 0 else .55)*long_+.34*u1+.10*u2-uv[:, 1]; F = F[alpha[F].max(1) > -.05]; finish('skirt%d' % lay, P2, F, uv, (1.7 if lay == 0 else 1.8, L_*1.05), alpha, ((.052, .041, .039), (.112, .081, .057))[lay])
