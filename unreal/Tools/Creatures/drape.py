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
        leg = sm(wa-.12-z, 0, .15); s = np.sign(P[:, 0]); c = np.stack([s*.11, 0*s+.01, 0*s], 1); Q[:, :2] += ((P-c)[:, :2])*(.10+.05*wob)[:, None]*leg[:, None]; Q[:, 2] -= .13*np.clip(1.0-z, 0, 1)*leg # too long: it stacks above the bindings
    else: c = A(0, KJ['head'][1]+.02, 0); Q[:, :2] += ((P-c)[:, :2])*(.09+.05*wob)[:, None]; Q[:, 2] += (z-z.max())*.10
    return EV(Q)
def hang(name, P, F, Q, pin, frames, cols, bend, mass=.28):
    S = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; S.gravity = (0, 0, -9.8)
    for n, (cv, ct, k, th) in cols.items():
        me = bpy.data.meshes.new(n); me.from_pydata(np.asarray(cv).tolist(), [], np.asarray(ct).tolist()); o = bpy.data.objects.new(n, me); S.collection.objects.link(o); o.select_set(True); bpy.context.view_layer.objects.active = o; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, k/len(ct)); bpy.ops.object.modifier_apply(modifier='d'); o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = th; o.collision.thickness_inner = .02; o.collision.cloth_friction = 10; o.collision.damping = .4; o.select_set(False)
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], [tuple(int(i) for i in f) for f in F]); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); o.shape_key_add(name='Basis'); k = o.shape_key_add(name='cut'); k.data.foreach_set('co', Q.ravel()); k.value = 0
    vg = o.vertex_groups.new(name='pin'); [vg.add([int(i)], float(pin[i]), 'REPLACE') for i in np.flatnonzero(pin > .01)]; m = o.modifiers.new('cl', 'CLOTH'); s = m.settings; s.rest_shape_key = k; s.quality = 7; s.mass = mass; s.tension_stiffness = 22; s.compression_stiffness = 16; s.shear_stiffness = 4; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = 5; s.shear_damping = 3; s.bending_damping = .4; s.air_damping = 2.2; s.vertex_group_mass = 'pin'
    c = m.collision_settings; c.collision_quality = 3; c.distance_min = .003; c.use_self_collision = True; c.self_distance_min = .0032; c.self_friction = 5; m.point_cache.frame_end = frames; S.frame_end = frames; t = time.time()
    for f in range(1, frames+1): S.frame_set(f); f % 10 == 1 and print(name, f, round(time.time()-t), 's', flush=True)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); R_ = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get('co', R_); print(name, len(P), 'points settled in', round(time.time()-t), 's', flush=True); return R_.reshape(-1, 3)
def edges(F): e = np.concatenate([F[:, [i, (i+1) % F.shape[1]]] for i in range(F.shape[1])]); return np.unique(np.sort(e, 1), axis=0, return_counts=True)
def calm(P, F, rounds, limit): # only what stuck out like a thorn
    e, c = edges(F); dg = np.maximum(np.bincount(e.ravel(), minlength=len(P)), 1)[:, None]; bd = np.zeros(len(P), bool); bd[e[c == 1]] = True
    for _ in range(rounds): a = np.zeros_like(P); np.add.at(a, e[:, 0], P[e[:, 1]]); np.add.at(a, e[:, 1], P[e[:, 0]]); a /= dg; m = (np.linalg.norm(P-a, axis=1) > limit) & ~bd; P[m] = P[m]*.4+a[m]*.6
    return P
def clear(P, F, over, gap, where, rounds=14): # nothing underneath may show through
    tn = normals(over['V'], over['T']); tn *= np.sign((tn*(over['V']-h.V[tree.query(over['V'])[1]])).sum(1))[:, None]; tk = cKDTree(over['V'])
    for _ in range(rounds): dd, ii = tk.query(P, k=5); o = np.min([((P-over['V'][ii[:, q]])*tn[ii[:, q]]).sum(1) for q in range(5)], 0); P = P+(np.where(where(P) & (dd[:, 0] < .06), np.clip(gap-o, 0, .010), 0)[:, None]*tn[ii[:, 0]]).astype(np.float32)
    return P
if __name__ == '__main__':
    fr = [int(a[7:]) for a in sys.argv[1:] if a.startswith('frames=')]; fr = fr[0] if fr else 60; lean = lambda z, k=16000: (z['V'], z['T'], k, .003)
    for name in [a for a in sys.argv[1:] if '=' not in a]:
        z = dict(np.load(OUTD+name+'_first.npz')); P, F, rest = finer(z['V'], z['T'], z['rest']); Q = bigger(P, name); zz = P[:, 2]; print(WHO, name, len(z['V']), '->', len(P), 'points', flush=True)
        if name == 'trousers': pin = np.maximum(1.*(zz > wa-.075), .8*(zz < .160)); R_ = hang(name, P, F, Q, pin, fr, dict(him=(h.V, h.T, 16000, .003)), 1.0)
        elif name == 'tunic':
            nk = KJ['neck_01']; lg = np.clip(w('thigh_l', 'thigh_r', 'pelvis', 'calf_l', 'calf_r')*sm(wa-.035-h.V[:, 2], 0, .11), 0, 1); pin = np.where(np.abs(zz-wa) < .011, 1., 0.)*(np.abs(P[:, 0]) < .27); pin = np.maximum(pin, .30*((zz > nk[2]-.050) & (np.abs(P[:, 0]) < .15)))
            R_ = hang(name, P, F, Q, pin, fr, dict(him=(EV(h.V+N*(.019*lg)[:, None]), h.T, 16000, .003)), .28); t = dict(np.load(OUTD+'trousers.npz')); R_ = clear(R_, F, t, .007, lambda p: p[:, 2] < wa-.02)
        else:
            H_ = KJ['head']; pin = .9*((zz > H_[2]+.135) | ((np.hypot(P[:, 0]/.074, (zz-H_[2]-.070)/.112) < 1.18) & (P[:, 1] < H_[1]-.03) & (zz > H_[2]+.05))); t = dict(np.load(OUTD+'tunic.npz')); R_ = hang(name, P, F, Q, pin, fr, dict(him=(h.V, h.T, 14000, .004), tunic=lean(t)), .35); R_ = clear(R_, F, t, .009, lambda p: p[:, 2] < H_[2]-.01)
        R_ = calm(R_, F, 6, .0042); T = np.r_[F[:, [0, 1, 2]], F[:, [0, 2, 3]]] if F.shape[1] == 4 else F; keep(name, V=EV(R_), T=T.astype(np.int32), rest=rest, **({'belt': z['belt']} if 'belt' in z else {}))
