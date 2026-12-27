# R2 staged variant from 87c1f60695d481f991489735aad3b6439beb3d6a; never run as production import.
import os, sys
from pathlib import Path
if not os.environ.get("AOE_HOLLOW_R2_EXPORT") or not os.environ.get("HOLLOW"):
    raise RuntimeError("Use the isolated R2 runner; candidate paths required.")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(1, str(Path(__file__).resolve().parent.parent.parent / "Art"))
"""Stage 3: his cloth. Cut as sheets, dropped on him, and left where it falls. Then torn.   python3 hollow_cloth.py [hood|skirt]"""
from hollow_pose import *
from scipy.ndimage import gaussian_filter1d
h = man(); J = h.J; Zb = np.load(OUTD+'body.npz'); Zw = np.load(OUTD+'wrap.npz'); Zo = np.load(OUTD+'bone.npz'); S = bpy.context.scene; tree = cKDTree(h.V); NB = normals(h.V, h.T); ix = {b: i for i, b in enumerate(h.names)}
def mesh_(n, V, F): me = bpy.data.meshes.new(n); me.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); me.update(); o = bpy.data.objects.new(n, me); S.collection.objects.link(o); return o
def solid(n, V, T, ratio, off=.004): # something for it to fall on
    o = mesh_(n, V, T); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    if ratio < 1: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
    bpy.ops.object.modifier_apply(modifier='d') if ratio < 1 else None; print(n, len(o.data.polygons)); c = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = off; o.collision.thickness_inner = .02; o.collision.cloth_friction = 26; o.collision.damping = .6; return o
def rings(axis, prof, nu, ext, slab=.022, pts=None): # how far out he reaches, all round, at each height
    pts = h.V if pts is None else pts; out = []; th = np.linspace(0, TAU, nu, endpoint=False)
    for c, u, v, k in axis:
        n = np.cross(u, v); q = pts-c; on_ = np.abs(q@n) < slab; q = q[on_]; a, b = q@u, q@v; r = np.full(nu, .03)
        if len(q): dirs = np.stack([np.sin(th), -np.cos(th)], 1); r = np.maximum((np.stack([a, b], 1)@dirs.T).max(0), .03)
        out.append(r)
    return np.array(out), th
def grid(nu, nv, closed): # quads of a sheet nu round, nv down
    i, j = np.meshgrid(np.arange(nu if closed else nu-1), np.arange(nv-1), indexing='ij'); i, j = i.ravel(), j.ravel(); f = lambda a, b: (a % nu)*nv+b; return np.stack([f(i, j), f(i, j+1), f(i+1, j+1), f(i+1, j)], 1)
def drop(name, V, F, pin, frames=70, mass=.35, bend=.6, tens=14, goal=None, wind=None, self_=True, shrink=0.):
    o = mesh_(name, V, F); g = o.vertex_groups.new(name='pin'); [g.add([int(i)], float(p), 'REPLACE') for i, p in enumerate(pin) if p > 0]; m = o.modifiers.new('cl', 'CLOTH'); s = m.settings; s.quality = 5; s.mass = mass; s.tension_stiffness = s.compression_stiffness = tens; s.shear_stiffness = 4; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = 8; s.air_damping = 1.6; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.; s.shrink_min = shrink
    c = m.collision_settings; c.collision_quality = 2; c.distance_min = .004; c.use_self_collision = self_; c.self_distance_min = .005; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames; S.frame_start, S.frame_end = 1, frames; t = time.time()
    for f in range(1, frames+1): S.frame_set(f); f == 8 and print('8 steps in', round(time.time()-t), 's', flush=True)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get('co', P); print(name, len(V), 'points fell in', round(time.time()-t), 's'); return P.reshape(-1, 3)
Vm = np.concatenate([h.V, Zw['V'][::9]]); solid('him', h.V, h.T, 16000/len(h.T), .006); hold = solid('sash', Zw['V'], Zw['T'], 9000/len(Zw['T']), .004)
TX = np.load(os.environ.get('SURF', '/home/claude/surf')+'/cloth.npy').mean(2)
def finish(name, P, F, uv, size, alpha, tone, nv, nu): np.savez(OUTD+name+'.npz', V=P.astype(np.float32), T=np.r_[F[:, [0, 1, 2]], F[:, [0, 2, 3]]], F=F, uv=uv.astype(np.float32), size=np.array(size), col=np.tile(np.float32([tone]), (len(P), 1)), rough=np.full(len(P), .95, np.float32), ao=np.ones(len(P), np.float32), alpha=alpha.astype(np.float32))
what = sys.argv[1:] or ['hood', 'skirt']
if 'hood' in what:
    # one sheet, from the edge round his face, back over the skull, down over both shoulders
    solid('mask', Zo['V'], Zo['T'], 12000/len(Zo['T']), .004); S3 = h.R['spine_03']; nu, nv = 150, 92; th = np.linspace(-PI, PI, nu, endpoint=False) # 0 behind him, +-pi in front
    # an axis from the top of the skull, bending down through the neck into the chest
    top = h.hp((0, .050, 1.836)); nk = J['neck_01']+S3@A(0, .01, .03); ch = J['spine_03']+S3@A(0, -.02, .10); bt = J['spine_01']+A(0, .02, .0); from scipy.interpolate import CubicSpline
    knots = np.array([top, h.hp((0, -.022, 1.690)), nk, ch, bt]); ut = np.r_[0, np.cumsum(np.linalg.norm(np.diff(knots, axis=0), axis=1))]; ut /= ut[-1]; cs = CubicSpline(ut, knots); vs = np.linspace(0, 1, nv)**.95; C = cs(vs); dC = norm(cs(vs, 1)); ptsH = np.concatenate([h.V[::2], Zo['V'][h.hl(Zo['V'])[:, 2] < 1.80][::9]]); hd_ = h.W[:, [ix[b] for b in ('lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r')]].sum(1) < .3; ptsH = np.concatenate([h.V[hd_][::2], Zo['V'][(h.hl(Zo['V'])[:, 2] < 1.79)][::9]])
    P = np.zeros((nu, nv, 3)); Xh = A(1, 0, 0); R0 = np.zeros((nu, nv))
    for j in range(nv):
        n = dC[j]; u = norm(Xh-n*(Xh@n)); v = np.cross(n, u); v = v if v[1] > 0 else -v; q = ptsH-C[j]; m = np.abs(q@n) < .03; q = q[m]; D_ = np.sin(th)[:, None]*u+np.cos(th)[:, None]*v; r = (q@D_.T).max(0) if len(q) else np.full(nu, .02); R0[:, j] = np.maximum(r, .02)
        P[:, j] = C[j]+D_
    from scipy.ndimage import gaussian_filter; R0 = gaussian_filter(R0, (2, 3), mode='nearest'); R0[:, 0] = .012; R0[:, 1:7] = np.minimum(np.maximum(R0[:, 1:7], np.linspace(.03, .10, 6)), np.linspace(.03, .15, 6)); full = 1.05+.20*sm(vs, .30, .55); R = (R0+.016)*full+.020*np.sin(th*13+2*np.sin(th*3))[:, None]*sm(vs, .30, .6)*sm(vs, .1, .3)
    for j in range(nv): P[:, j] = C[j]+(P[:, j]-C[j])*R[:, j:j+1]
    V = P.reshape(-1, 3); F = grid(nu, nv, True); H = h.hl(V); face = (H[:, 1] < -.050+.42*np.maximum(0, H[:, 2]-1.70)) & (H[:, 2] > 1.545) & (np.abs(H[:, 0]) < .096+.2*np.maximum(0, H[:, 2]-1.72)); jj = np.tile(np.arange(nv), nu); keep = ~face[F].any(1); F = F[keep]; used = np.unique(F); re = np.full(len(V), -1); re[used] = np.arange(len(used)); V, F = V[used], re[F]; uv = np.stack([np.repeat(np.linspace(0, 1, nu), nv), np.tile(vs, nu)], 1)[used]
    # it is held by the crown and at the edge of the mask; everything else hangs
    ed = np.zeros(len(V)); e_ = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1); ue, cn = np.unique(e_, axis=0, return_counts=True); rim = np.unique(ue[cn == 1]); H = h.hl(V); ed[rim] = np.where((H[rim, 2] > 1.60) & (H[rim, 1] < .06), .9, 0); pin = np.maximum(ed, .95*(uv[:, 1] < .10))
    P2 = drop('hood', V, F, pin, 85, mass=.30, bend=.35); 
    # gathered where it is oldest, and torn: a long tail left behind, little left in front
    a = np.abs(uv[:, 0]*2-1)*PI; u1 = noise(np.stack([uv[:, 0]*9, 0*a, 0*a+3], 1).astype(np.float32), 1., 3, 41); u2 = noise(np.stack([uv[:, 0]*46, uv[:, 1]*3, 0*a+5], 1).astype(np.float32), 1., 2, 42); back = sm(1.25-a, 0, .9); front_ = sm(a, 2.2, 2.9); hem = .600+.30*back-.060*front_+.13*u1+.060*u2+.045*np.sin(uv[:, 0]*TAU+.6); alpha = hem-uv[:, 1]; sel = alpha[F].max(1) > -.05; F = F[sel]
    finish('hood', P2, F, uv, (1.5, 1.1), alpha, (.075, .060, .055), nv, nu)
if 'skirt' in what:
    pv = J['pelvis']; legs = [ix[b] for b in ('thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'pelvis', 'spine_01', 'spine_02')]; pts = np.concatenate([h.V[h.W[:, legs].sum(1) > .6], np.zeros((0, 3))]); pts = pts[(pts[:, 2] > .3)]; [bpy.data.objects.remove(bpy.data.objects[n]) for n in ('sash', 'mask') if n in bpy.data.objects]
    for lay, (z0, L_, nu, nv, out, seed) in enumerate(((.045, .80, 170, 74, .012, 3), (.035, .62, 150, 60, .026, 9))):
        zs = pv[2]+z0-np.linspace(0, 1, nv)*L_; th = np.linspace(-PI, PI, nu); P = np.zeros((nu, nv, 3)); D_ = np.stack([np.sin(th), np.cos(th), 0*th], 1); R = np.zeros((nu, nv))
        for j, z_ in enumerate(zs): c = np.array([0, .0+.0*j, z_]); q = pts-c; m = np.abs(q[:, 2]) < .02; R[:, j] = (q[m]@D_.T).max(0) if m.any() else .2
        R[:, 0:8] = R[:, 4:5]; R = np.maximum.accumulate(R, 1); flare = np.linspace(0, 1, nv); R = (R+out)*(1+.10*flare)+(.012+.030*flare)*np.sin(th*(11+4*lay)+1.7*np.sin(th*3+lay))[:, None]*sm(flare, .02, .4); P = np.stack([D_[:, 0:1]*R, D_[:, 1:2]*R, np.tile(zs, (nu, 1))], -1)+[0, pv[1]*0, 0]
        V = P.reshape(-1, 3); F = grid(nu, nv, True); F = F[F.max(1)-F.min(1) < nv*3]; seam = grid(nu, nv, False); F = seam; uv = np.stack([np.repeat(np.linspace(0, 1, nu), nv), np.tile(flare, nu)], 1); g = np.random.default_rng(seed)
        cuts = np.sort(g.choice(np.arange(6, nu-6), 15+5*lay, replace=False)); gone = np.zeros(len(F), bool); ci = F[:, 0]//nv; cj = F[:, 0] % nv
        for c in cuts: gone |= (ci == c) & (cj > nv*g.uniform(.18, .62)) # slit from the hem upward
        front = np.abs(np.abs(uv[F[:, 0], 0]*2-1)*PI-2.62) < .20; gone |= front & (uv[F[:, 0], 0] < .5) & (lay == 0) & (cj > nv*.16) # his right leg has come through
        F = F[~gone]; pin = 1.0*(uv[:, 1] < .085); P2 = drop('skirt%d' % lay, V, F, pin, 70, mass=.34, bend=.35, self_=True)
        ob = bpy.data.objects['skirt%d' % lay]; m = ob.modifiers; [m.remove(x) for x in list(m)]; [setattr(vv, 'co', tuple(p)) for vv, p in zip(ob.data.vertices, P2)]; bpy.context.view_layer.objects.active = ob; ob.modifiers.new('c', 'COLLISION'); ob.collision.thickness_outer = .004; ob.collision.cloth_friction = 20 # the next one lies on this one
        a = uv[:, 0]*TAU; u1 = noise(np.stack([uv[:, 0]*13, 0*a, 0*a+seed], 1).astype(np.float32), 1., 3, 43+seed); u2 = noise(np.stack([uv[:, 0]*70, uv[:, 1]*3, 0*a+5], 1).astype(np.float32), 1., 2, 44+seed); alpha = (.80 if lay == 0 else .74)+.36*u1+.10*u2-uv[:, 1]
        sel = alpha[F].max(1) > -.05; F = F[sel]; finish('skirt%d' % lay, P2, F, uv, (1.35 if lay == 0 else 1.45, L_), alpha, ((.080, .061, .050), (.095, .073, .054))[lay], nv, nu)
