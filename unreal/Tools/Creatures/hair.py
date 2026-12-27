"""His hair: long, unwashed, hacked off with a knife. Clumps first, then the locks inside each, so it breaks up into strands with gaps and never reads as a cap.
   python3 hair.py        writes hair.npz, which vessel_game.py hair turns into the model"""
from vessel_shape import *
h = man(); KJ = h.KJ; V, N = h.V.astype(float), normals(h.V, h.T).astype(float); tree = cKDTree(V); hd = h.W[:, h.names.index('head')]; ey = (h.eyeP['l']+h.eyeP['r'])/2; top = V[hd > .5][:, 2].max(); g = np.random.default_rng(11)
scalp = hd*sm(V[:, 2]-(ey[2]+.052-.62*np.maximum(0, V[:, 1]-ey[1]-.055)), 0, .012)*sm(V[:, 1]-ey[1]+.02, -.02, .02); root = np.flatnonzero(scalp > .5); print('scalp', len(root), 'points, crown', round(top-ey[2], 3), 'above the eyes')
cen = A(0, V[root][:, 1].mean(), ey[2]+.03) # the middle of the skull
# clump roots: spread evenly by always taking the point farthest from the ones already taken
P = V[root]; NC = 330; pick = [int(np.argmax(P[:, 2]))]; dist = np.linalg.norm(P-P[pick[0]], axis=1)
while len(pick) < NC: i = int(np.argmax(dist*g.uniform(.75, 1., len(P)))); pick.append(i); dist = np.minimum(dist, np.linalg.norm(P-P[i], axis=1))
M_ = 6; HV, HT, HC, HR = [], [], [], []; base = 0; PART = .022 # a crooked parting, off the middle
def grow(p, n, way, L, lift, wild):
    pts = [p-n*.004]; v = norm(way*.80+n*lift); turn = g.normal(0, 1, 3)
    for j in range(M_-1):
        v = norm(v*.60+A(0, .03, -1.)*(.26+.20*j)+turn*wild*.10*(1+j*.35)+g.normal(0, .03+.05*wild, 3)); q = pts[-1]+v*L/(M_-1)
        for _ in range(2): _, ii = tree.query(q); o = (q-V[ii])@N[ii]; q = q+N[ii]*max(0, .0045+lift*.018*(j+1)/M_-o) # over the skull, the ears, the neck and the shoulders, never through them
        pts.append(q)
    return np.array(pts)
for c, k in enumerate(pick):
    p, n = P[k], N[root][k]; side = np.sign(p[0]-PART) or 1.; q = p-cen; back = float(np.clip((q[1]+.02)/.10, 0, 1)); high = float(np.clip((p[2]-ey[2]-.05)/.07, 0, 1)); front = float(np.clip((-q[1]-.03)/.05, 0, 1))
    way = norm(A(side*(.95*(1-back)+.35), .55+.75*back-.55*front*(g.random() < .55), -.15)+g.normal(0, .26, 3)); way = norm(way-n*(way@n)); L = (.104+.052*back+.030*high-.026*front)*g.choice([.62, .85, 1., 1.12, 1.35], p=[.14, .24, .30, .22, .10]); lift = .08+.24*high*g.random()+.06*back; wild = g.uniform(.2, 1.)
    G0 = grow(p, n, way, L, lift, wild); near = np.flatnonzero(np.linalg.norm(P-p, axis=1) < .0125); tone = g.uniform(.55, 1.45)
    for s in range(9):
        stray = g.random() < .08; r0 = near[g.integers(len(near))]; pr, nr = P[r0], N[root][r0]; j = np.linspace(0, 1, M_)[:, None]
        if stray: pts = grow(pr, nr, norm(way+g.normal(0, .5, 3)), L*g.uniform(.6, 1.15), lift+.16*g.random(), wild+.5)
        else: # it leaves the scalp where it grows and is drawn in towards its clump, stuck together at the ends
            cut = g.uniform(.72, 1.06); t_ = np.linspace(0, cut, M_)*(M_-1); lo = np.minimum(t_.astype(int), M_-2); f_ = (t_-lo)[:, None]; mid = G0[lo]*(1-f_)+G0[lo+1]*f_; pts = mid+(pr-p)*(1-.80*j**.8)+np.cumsum(g.normal(0, .0011, (M_, 3)), 0)*j
            for a in range(1, M_): _, ii = tree.query(pts[a]); o = (pts[a]-V[ii])@N[ii]; pts[a] += N[ii]*max(0, .0035-o)
        wide = g.uniform(.0021, .0043)*(.62 if stray else 1.)*np.array([.75, 1., 1., .82, .52, .05]); t = np.gradient(pts, axis=0); t = norm(t); _, ii = tree.query(pts); up0 = norm(N[ii]+.35*norm(pts-cen)); sd = norm(np.cross(t, up0)); tw = g.normal(0, .55); up = np.cross(sd, t); sd, up = sd*np.cos(tw)+up*np.sin(tw), up*np.cos(tw)-sd*np.sin(tw)
        vv = np.stack([pts+sd*wide[:, None], pts+up*wide[:, None]*.62, pts-sd*wide[:, None]], 1).reshape(-1, 3); ff = [f for a in range(M_-1) for x, y in ((0, 1), (1, 2)) for f in ([a*3+x, a*3+y, (a+1)*3+y], [a*3+x, (a+1)*3+y, (a+1)*3+x])]
        HV.append(vv); HT.append(np.array(ff)+base); base += len(vv); HC.append(np.repeat(C3(*SPEC['hair'])*tone*g.uniform(.75, 1.3), 18, 0)*np.repeat(np.linspace(.35, 1.35, M_), 3)[:, None]); HR.append(np.stack([np.tile([0., .5, 1.], M_), np.repeat(np.linspace(0, 1, M_), 3)], 1))
keep('hair', V=np.concatenate(HV).astype(np.float32), T=np.concatenate(HT), col=np.concatenate(HC).astype(np.float32), uv=np.concatenate(HR).astype(np.float32), lock=np.repeat(np.arange(len(HV)), 18), clump=np.repeat(np.arange(NC), 9*18), whole=np.array(1)); print(len(HV), 'locks,', len(np.concatenate(HT)), 'triangles')
