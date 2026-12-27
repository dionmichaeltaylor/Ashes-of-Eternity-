"""Second pass over the clothes: the shapes vessel_shape.py cut are made four times finer, given more cloth than the body needs, and left to hang.
   WHO=smith python3 drape.py tunic trousers hood [frames=70]      reads tunic_first.npz, writes tunic.npz"""
from vessel_shape import *
from scipy.spatial import cKDTree
import bmesh
h = man(); KJ = h.KJ; ix = {b: i for i, b in enumerate(h.names)}; w = lambda *b: sum(h.W[:, ix[k]] for k in b); N = normals(h.V, h.T); tree = cKDTree(h.V); wa = 1.045; EV = lambda v: np.asarray(v, np.float32)
def finer(V, T, rest):
    """Every triangle becomes four, on a smooth surface."""
    def go(P): me = bpy.data.meshes.new('f'); me.from_pydata(P.tolist(), [], T.tolist()); o = bpy.data.objects.new('f', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('s', 'SUBSURF'); m.levels = 1; m.subdivision_type = 'CATMULL_CLARK'; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); q = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get('co', q); f = [tuple(p.vertices) for p in e.polygons]; bpy.data.objects.remove(o); return q.reshape(-1, 3), f
    P, F = go(V); R_, _ = go(rest); return P, np.array(F), R_
def along(P): # how far down which arm, and how far from its middle
    out = []
    for s, sg in (('l', 1), ('r', -1)): a, b, c = KJ['upperarm_'+s], KJ['lowerarm_'+s], KJ['hand_'+s]; d = norm(c-a); t = (P-a)@d; out.append((np.where(np.sign(P[:, 0]) == sg, t, -1), a, d))
    return out
def bigger(P, kind): # the cloth as it was cut: longer and wider than he is, and most of it where work and weather bag it
    Q = P.astype(float).copy(); z = P[:, 2]; r = np.random.default_rng(5); wob = noise(P, 5, 3, 21)
    if kind == 'tunic':
        arm = np.max([sm(t, .02, .12) for t, _, _ in along(P)], 0); up = sm(z, wa-.01, wa+.10)*(1-arm); dn = sm(wa+.01-z, 0, .06)*(1-arm)
        Q[:, 2] += (z-wa)*.12*up; Q[:, :2] *= (1+(.10+.04*wob)*up+(.20+.05*wob)*dn)[:, None]
        for t, a, d in along(P): k = sm(t, .0, .12); m = a+np.outer(t, d); ax = P-m; Q += (np.outer(t*(.10+.12*sm(t, .22, .50)), d)+ax*(.12+.05*wob)[:, None])*k[:, None]
    elif kind == 'trousers':
        leg = sm(wa-.12-z, 0, .15); s = np.sign(P[:, 0]); c = np.stack([s*.11, 0*s+.01, 0*s], 1); Q[:, :2] += ((P-c)[:, :2])*(.10+.05*wob)[:, None]*leg[:, None]; Q[:, 2] -= .10*np.clip(1.0-z, 0, 1)*leg # too long: it stacks above the boots
    else: c = A(0, KJ['head'][1]+.02, 0); Q[:, :2] += ((P-c)[:, :2])*(.09+.05*wob)[:, None]; Q[:, 2] += (z-z.max())*.10
    return EV(Q)
def solver():
    so = '/tmp/cloth.so'; c = os.path.dirname(os.path.abspath(__file__))+'/cloth.c'
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(c): os.system(f'gcc -O3 -march=native -ffast-math -shared -fPIC -o {so} {c} -lm')
    import ctypes; return ctypes.CDLL(so)
def distance(V_, N_, res=.0065, name='body'): # how far every place round him is from his skin, below zero inside
    f = OUTD+f'sdf_{name}.npz'
    if os.path.exists(f): z = dict(np.load(f)); return z['D'], z['lo'], float(z['res'])
    from scipy.ndimage import zoom
    lo, hi = V_.min(0)-.10, V_.max(0)+.10; q_ = 4; m = np.ceil((hi-lo)/(res*q_)).astype(int)+2; n = (m-1)*q_+1; tr = cKDTree(V_); g_ = lambda s_, k: np.arange(k)*res*s_
    def signed(p): d, j = tr.query(p, k=3); s_ = ((p[:, None]-V_[j])*N_[j]).sum(-1).mean(1); return np.where(d[:, 0] < .020, s_, np.sign(s_)*d[:, 0]).astype(np.float32)
    C_ = signed(np.stack(np.meshgrid(*[g_(q_, k) for k in m], indexing='ij'), -1).reshape(-1, 3)+lo).reshape(m); D = zoom(np.abs(C_), (n-1+1)/m, order=1, grid_mode=False, mode='nearest')*1.; sg = np.repeat(np.repeat(np.repeat(np.sign(C_), q_, 0), q_, 1), q_, 2)[q_//2:q_//2+n[0], q_//2:q_//2+n[1], q_//2:q_//2+n[2]]; sg = np.pad(sg, [(0, n[i]-sg.shape[i]) for i in range(3)], mode='edge')
    near = np.argwhere(D < .050); D = (D*sg).astype(np.float32); D[tuple(near.T)] = signed(near*res+lo) # exactly near him, roughly far from him
    np.savez(f, D=D, lo=lo.astype(np.float32), res=res); print('distances', n, len(near), flush=True); return D, lo.astype(np.float32), res
def hang(name, P, F, Q, pin, frames, over=0., bend=2e-3, thick=.0045, own=.0052, friction=.45, sub=26, squash=4e-6, air=1.6, sdf=None):
    import ctypes as ct; t = time.time(); e, _ = edges(F); q = np.concatenate([F[:, [0, 2]], F[:, [1, 3]]]) if F.shape[1] == 4 else np.zeros((0, 2), int); near = {}
    e = np.concatenate([e, q]) # the threads, and the diagonals that keep them square
    nb_ = [[] for _ in range(len(P))]; [(nb_[a].append(b), nb_[b].append(a)) for a, b in edges(F)[0].tolist()]; B = set()
    for v, w_ in enumerate(nb_): # points two apart in one line: they may come closer, but not without a push
        if len(w_) < 4: continue
        d = norm(Q[w_]-Q[v]); c = d@d.T
        for i in range(len(w_)): j = int(np.argmin(c[i])); c[i, j] < -.75 and B.add((min(w_[i], w_[j]), max(w_[i], w_[j])))
    B = np.array(sorted(B), np.int32); r = np.random.default_rng(3); e = e[r.permutation(len(e))].astype(np.int32); B = B[r.permutation(len(B))]; Ln = lambda k: np.linalg.norm(Q[k[:, 0]]-Q[k[:, 1]], axis=1).astype(np.float32)
    D, lo, res = sdf if sdf is not None else distance(h.V+N*over[:, None] if np.ndim(over) else h.V, N, name='body' if not np.ndim(over) else 'under'); X = EV(P+r.normal(0, .0006, P.shape)*(pin < .5)[:, None]).copy(order='C'); f_ = lambda a: np.ascontiguousarray(a, np.float32).ctypes.data_as(ct.c_void_p); i_ = lambda a: np.ascontiguousarray(a, np.int32).ctypes.data_as(ct.c_void_p); c = ct.c_float; keep_ = [EV(P), EV(pin), e, Ln(e), B, Ln(B), EV(Q), EV(lo), np.ascontiguousarray(D, np.float32), EV([0, 0, -1])]
    solver().hang(len(P), X.ctypes.data_as(ct.c_void_p), f_(keep_[0]), f_(keep_[1]), len(e), i_(keep_[2]), f_(keep_[3]), len(B), i_(keep_[4]), f_(keep_[5]), f_(keep_[6]), *map(int, D.shape), c(res), f_(keep_[7]), f_(keep_[8]), c(thick), c(friction), frames, sub, c(9.8), c(1e-8), c(squash), c(bend), c(own), c(air), f_(keep_[9])); print(name, len(P), 'points,', len(e), 'threads, settled in', round(time.time()-t, 1), 's; moved', np.linalg.norm(X-P, axis=1).mean().round(4), 'worst', np.linalg.norm(X-P, axis=1).max().round(3), 'bad', int((~np.isfinite(X)).sum()), 'far', int((np.linalg.norm(X-P, axis=1) > .25).sum()), flush=True); return X
def facing(t): tn = normals(t['V'], t['T']); return tn*np.sign((tn*(t['V']-h.V[tree.query(t['V'])[1]])).sum(1))[:, None]
def edges(F): e = np.concatenate([F[:, [i, (i+1) % F.shape[1]]] for i in range(F.shape[1])]); return np.unique(np.sort(e, 1), axis=0, return_counts=True)
def calm(P, F, rounds, limit): # only what stuck out like a thorn
    e, c = edges(F); dg = np.maximum(np.bincount(e.ravel(), minlength=len(P)), 1)[:, None]; bd = np.zeros(len(P), bool); bd[e[c == 1]] = True
    for _ in range(rounds): a = np.zeros_like(P); np.add.at(a, e[:, 0], P[e[:, 1]]); np.add.at(a, e[:, 1], P[e[:, 0]]); a /= dg; m = (np.linalg.norm(P-a, axis=1) > limit) & ~bd; P[m] = P[m]*.4+a[m]*.6
    return P
def clear(P, F, over, gap, where, rounds=14): # nothing underneath may show through
    tn = normals(over['V'], over['T']); tn *= np.sign((tn*(over['V']-h.V[tree.query(over['V'])[1]])).sum(1))[:, None]; tk = cKDTree(over['V'])
    for _ in range(rounds): dd, ii = tk.query(P, k=5); o = np.min([((P-over['V'][ii[:, q]])*tn[ii[:, q]]).sum(1) for q in range(5)], 0); P = P+(np.where(where(P) & (dd[:, 0] < .06), np.clip(gap-o, 0, .010), 0)[:, None]*tn[ii[:, 0]]).astype(np.float32)
    return P
def whole(T, n): # scraps that hang on nothing are swept up, not worn
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    c = connected_components(coo_matrix((np.ones(len(T)*2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (n, n)), False)[1]; k = np.bincount(c[T[:, 0]]); return T[k[c[T[:, 0]]] > .03*len(T)]
if __name__ == '__main__':
    fr = [int(a[7:]) for a in sys.argv[1:] if a.startswith('frames=')]; fr = fr[0] if fr else 60; lean = lambda z, k=16000: (z['V'], z['T'], k, .003)
    for name in [a for a in sys.argv[1:] if '=' not in a]:
        z = dict(np.load(OUTD+name+'_first.npz')); P, F, rest = finer(z['V'], z['T'], z['rest']); Q = bigger(P, name); zz = P[:, 2]; print(WHO, name, len(z['V']), '->', len(P), 'points', flush=True)
        if name == 'trousers': bt = SPEC.get('boot', .335); pin = np.maximum(1.*(zz > wa-.075), 1.*(zz < bt-.02)); R_ = hang(name, P, F, Q, pin, fr, bend=4e-4) # the ends are in the boots
        elif name == 'tunic':
            nk = KJ['neck_01']; lg = np.clip(w('thigh_l', 'thigh_r', 'pelvis', 'calf_l', 'calf_r')*sm(wa-.035-h.V[:, 2], 0, .11), 0, 1); pin = np.where(np.abs(zz-wa) < .011, 1., 0.)*(np.abs(P[:, 0]) < .27); pin = np.maximum(pin, .30*((zz > nk[2]-.050) & (np.abs(P[:, 0]) < .15)))
            R_ = hang(name, P, F, Q, pin, fr, over=.017*lg); t = dict(np.load(OUTD+'trousers.npz')); R_ = clear(R_, F, t, .007, lambda p: p[:, 2] < wa-.02)
        else:
            H_ = KJ['head']; pin = .9*((zz > H_[2]+.135) | ((np.hypot(P[:, 0]/.074, (zz-H_[2]-.070)/.112) < 1.18) & (P[:, 1] < H_[1]-.03) & (zz > H_[2]+.05))); t = dict(np.load(OUTD+'tunic.npz')); R_ = hang(name, P, F, Q, pin, fr, sdf=distance(np.r_[h.V, t['V']], np.r_[N, facing(t)], name='clothed')); R_ = clear(R_, F, t, .009, lambda p: p[:, 2] < H_[2]-.01)
        R_ = calm(R_, F, 6, .0042); T = whole(np.r_[F[:, [0, 1, 2]], F[:, [0, 2, 3]]] if F.shape[1] == 4 else F, len(R_)); keep(name, V=EV(R_), T=T.astype(np.int32), rest=rest, **({'belt': z['belt']} if 'belt' in z else {}))
