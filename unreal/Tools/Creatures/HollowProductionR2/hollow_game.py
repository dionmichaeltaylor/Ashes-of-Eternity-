# R2 staged variant from 87c1f60695d481f991489735aad3b6439beb3d6a; never run as production import.
import os, sys
from pathlib import Path
if not os.environ.get("AOE_HOLLOW_R2_EXPORT") or not os.environ.get("HOLLOW"):
    raise RuntimeError("Use the isolated R2 runner; candidate paths required.")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(1, str(Path(__file__).resolve().parent.parent.parent / "Art"))
"""Stage 4: the creature the game uses. Fewer triangles, everything lost put back as painted relief, and bones to move him.
   python3 hollow_game.py [size]     Writes SourceArt/Characters/AshenHollow and a skeleton for motion.py."""
import sys, os; SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.dirname(os.path.abspath(__file__))+'/../Art')
from hollow_pose import *; import cv2, mathutils; from mathutils.bvhtree import BVHTree
import convert as cv_; from convert import Sheet, unwrap, save, rebuild, groups, centimetres, tidy
h = man(); J, Tl, S3 = h.J, h.Tl, h.R['spine_03']; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; O = os.environ['AOE_HOLLOW_R2_EXPORT'].rstrip('/\\')+'/'; os.makedirs(O, exist_ok=False); t00 = time.time(); say = lambda *a: print(*a, round(time.time()-t00), 's', flush=True)
Z = {k: dict(np.load(OUTD+k+'.npz')) for k in ('body', 'wrap', 'claw', 'bone', 'hood', 'skirt0', 'skirt1')}
def fewer(V, T, n, uv=None):
    me = bpy.data.meshes.new('x'); me.from_pydata(V.tolist(), [], T.tolist()); o = bpy.data.objects.new('x', me); bpy.context.scene.collection.objects.link(o)
    if uv is not None: l = me.uv_layers.new(name='u'); l.data.foreach_set('uv', uv[T.ravel()].astype(np.float32).ravel())
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1., n/len(T)); m.use_collapse_triangulate = True; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); v = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get('co', v); t = np.empty(len(e.loop_triangles)*3, np.int32); e.loop_triangles.foreach_get('vertices', t); v, t = v.reshape(-1, 3), t.reshape(-1, 3); u = None
    if uv is not None: a = np.empty(len(e.loops)*2, np.float32); e.uv_layers[0].data.foreach_get('uv', a); vi = np.empty(len(e.loops), np.int32); e.loops.foreach_get('vertex_index', vi); u = np.zeros((len(v), 2), np.float32); u[vi] = a.reshape(-1, 2)
    bpy.data.objects.remove(o); return v, t, u
def only(V, T, keep): T = T[keep]; us = np.unique(T); re = np.full(len(V), -1); re[us] = np.arange(len(us)); return us, re[T]
# ---- fewer triangles. What nothing can ever see goes first.
B = Z['body']; H = h.hl(B['V']); lost = ((H[:, 2] > 1.60) & (H[:, 1] > -.045)) | (H[:, 2] > 1.765); W_ = cKDTree(Z['wrap']['V'][::5]); dw, _ = W_.query(B['V']); shin = np.zeros(len(B['V']), bool)
for s in 'lr':
    for a, b, lo, hi in (('calf_', 'foot_', .30, .90), ('lowerarm_', 'hand_', .55, .95)): p, q = J[a+s], J[b+s]; t = ((B['V']-p)@(q-p))/((q-p)@(q-p)); r = np.linalg.norm(B['V']-p-np.outer(t, q-p), axis=1); shin |= (t > lo) & (t < hi) & (r < .11)
lost |= shin & (dw < .012); us, Tb = only(B['V'], B['T'], ~lost[B['T']].all(1)); parts = {}
parts['body'] = fewer(B['V'][us], Tb, 17000)[:2]; parts['bone'] = fewer(Z['bone']['V'], Z['bone']['T'], 13000)[:2]; parts['claw'] = fewer(Z['claw']['V'], Z['claw']['T'], 700)[:2]; parts['wrap'] = fewer(Z['wrap']['V'], Z['wrap']['T'], 12000)[:2]
for k, n in (('hood', 8500), ('skirt0', 6000), ('skirt1', 4500)): parts[k] = fewer(Z[k]['V'], Z[k]['T'], n, Z[k]['uv'])
e = []
for k in 'lr': c = h.eyeP[k]+h.hd((0, -.006, 0)); a, b = np.meshgrid(np.linspace(0, TAU, 9)[:-1], np.linspace(0, PI, 6), indexing='ij'); p = c+.0066*K*np.stack([np.cos(a)*np.sin(b), np.sin(a)*np.sin(b), np.cos(b)], -1).reshape(-1, 3); q = np.array([[i*6+j, ((i+1) % 8)*6+j, ((i+1) % 8)*6+j+1, i*6+j+1] for i in range(8) for j in range(5)]); e.append((p.astype(np.float32), np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
parts['eyes'] = (np.r_[e[0][0], e[1][0]], np.r_[e[0][1], e[1][1]+len(e[0][0])]); say('triangles', {k: len(v[1]) for k, v in parts.items()})
# ---- shade: how much sky each point can see past the rest of him
allV = np.concatenate([p[0] for k, p in parts.items() if k != 'eyes']); off = np.cumsum([0]+[len(p[0]) for k, p in parts.items() if k != 'eyes']); allT = np.concatenate([p[1]+o for (k, p), o in zip([q for q in parts.items() if q[0] != 'eyes'], off)]); bvh = BVHTree.FromPolygons(allV.tolist(), allT.tolist()); g = np.random.default_rng(1); D32 = norm(g.normal(0, 1, (400, 3)))
def sky(V, N, rays=28, two=False):
    o = np.zeros(len(V), np.float32)
    for i in range(len(V)):
        d = norm(D32[(i*7+np.arange(rays)) % 400]+N[i]*1.02); p = V[i]+N[i]*.004; k = 0.
        for q in d: r = bvh.ray_cast(p, q, .45); k += 1 if r[0] is None else min(1, r[3]/.45)**.7
        o[i] = k/rays
    return o
# ---- unwrap, set by set
def grads(P, T, uv):
    a, b, c = [P[T[:, i]] for i in range(3)]; ua, ub, uc = [uv[T[:, i]] for i in range(3)]; d1, d2 = ub-ua, uc-ua; det = d1[:, 0]*d2[:, 1]-d2[:, 0]*d1[:, 1]; r = 1/np.where(np.abs(det) < 1e-12, 1e-12, det); fa = np.linalg.norm(np.cross(b-a, c-a), axis=1, keepdims=True); tu = ((b-a)*d2[:, 1:2]-(c-a)*d1[:, 1:2])*r[:, None]; tv = ((c-a)*d1[:, 0:1]-(b-a)*d2[:, 0:1])*r[:, None]; U, V_ = np.zeros_like(P, float), np.zeros_like(P, float)
    for i in range(3): np.add.at(U, T[:, i], norm(tu)*fa); np.add.at(V_, T[:, i], norm(tv)*fa)
    return norm(U).astype(np.float32), norm(V_).astype(np.float32)
C3 = lambda *c: np.float32([c]); mix = lambda a, b_, t: a*(1-t[:, None])+b_*t[:, None]; SURF = os.environ.get('SURF', '/home/claude/surf')+'/'; TX = {k: np.load(SURF+k+'.npy') for k in ('skin', 'cloth')}
def lay(n, P, N, s):
    im = TX[n]; hh = im.shape[0]; k = np.abs(N)**5; k /= k.sum(1, keepdims=True)+1e-6; r = np.zeros(len(P), np.float32)
    for a, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))): r += im[(-P[:, j]*s*hh).astype(int) % hh, (P[:, i]*s*hh).astype(int) % hh].mean(1)*k[:, a]
    return r
def from_high(z, p, n): # colour and shape of the sculpt at each texel
    kd = cKDTree(z['V']); N = z.get('N'); N = normals(z['V'], z['T']) if N is None else N; q = p.astype(np.float32); d, i = kd.query(q, k=5, workers=-1); w = 1/(d+3e-4)**2; w = w*np.maximum((N[i]*n[:, None]).sum(2), .02); w /= w.sum(1, keepdims=True); f = lambda a: (a[i]*(w[..., None] if a.ndim == 2 else w)).sum(1).astype(np.float32); return norm(f(N)).astype(np.float32), f(z['col']), f(z['rough']), f(z['ao']), i[:, 0]
def relief(s, Nh, hgt, U, V_, strength=1.):
    n = s.N; u = s.at(U); v = s.at(V_); u = norm(u-n*(u*n).sum(1, keepdims=True)); v = norm(v-n*(v*n).sum(1, keepdims=True)); H_ = s.im(hgt.astype(np.float32)); e = cv2.erode(s.mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; gx = cv2.Sobel(H_, cv2.CV_32F, 1, 0)/8*e; gy = cv2.Sobel(H_, cv2.CV_32F, 0, 1)/8*e; z = np.maximum((Nh*n).sum(1), .25); a = (Nh*u).sum(1)/z-np.clip(gx[s.ys, s.xs]/s.mpp, -1.2, 1.2)*strength; b = (Nh*v).sum(1)/z-np.clip(gy[s.ys, s.xs]/s.mpp, -1.2, 1.2)*strength; return s.grow(s.im(norm(np.stack([a, b, np.ones(len(a))], 1)).astype(np.float32)*.5+.5))
def write(name, s, col, ao, rough, blue, nrm): save(O+f'T_AshenHollow_{name}_BaseColor.png', s.grow(s.im(np.clip(col, 0, 1).astype(np.float32)**(1/2.2)))); save(O+f'T_AshenHollow_{name}_ORM.png', s.grow(s.im(np.stack([ao, rough, blue], 1).astype(np.float32)))); save(O+f'T_AshenHollow_{name}_Normal.png', nrm); say(name, 'painted')
final = [] # points, normals, triangles, coordinates, which part, slot
def join(ps): V = np.concatenate([p[0] for p in ps]); o = np.cumsum([0]+[len(p[0]) for p in ps]); return V, np.concatenate([p[1]+k for p, k in zip(ps, o)]), np.concatenate([np.full(len(p[0]), i) for i, p in enumerate(ps)])
# skin
P, T = parts['body']; N = normals(P, T); sc = np.where(h.hl(P)[:, 2] > 1.6, .8, 1.); m, T, uv = unwrap(P, T, sc, SIZE); P, N = P[m], N[m]; A_ = sky(P, N); s = Sheet(P, N, T, uv, SIZE); Nh, col, ro, ca, near = from_high(B, s.P, s.N); p = s.P; t = lay('skin', p, s.N, 3.1); t2 = lay('skin', p, s.N, 7.); f = noise(p, 160, 3, 5); f2 = noise(p, 55, 3, 6); fib = B['fib'][near]; cr = np.clip(1-np.abs(noise(np.stack([fib*160, p[:, 2]*9, p[:, 0]*9], 1).astype(np.float32), 1., 3, 9))*3.2, 0, 1)**3; ao = np.clip(s.at(A_)*1.12, 0, 1)*(.55+.45*ca)
col = col*np.clip(.80+.20*t, .60, 1.35)[:, None]*(1+.075*f+.055*f2)[:, None]*(1-.23*cr)[:, None]; write('Skin', s, col, ao, np.clip(ro+.08*f-.06*(t-1), .35, .98), 0*ao, relief(s, Nh, .00045*(t-1)+.00020*(t2-1)+.00012*f-.00045*cr, *grads(P, T, uv))); final.append((P, N, T, uv, np.full(len(P), 0), 0)); vert_ao = [A_]
# bone, claws, eyes
P, T, w = join([parts['bone'], parts['claw']]); N = normals(P, T); hd_ = h.hl(P); sc = np.where((hd_[:, 2] > 1.5) & (hd_[:, 1] < .06), 1.35, 1.)*np.where(w == 1, .8, 1); m, T, uv = unwrap(P, T, sc, SIZE); P, N, w = P[m], N[m], w[m]; uv = uv*.985; A_ = sky(P, N); s = Sheet(P, N, T, uv, SIZE); both = dict(V=np.r_[Z['bone']['V'], Z['claw']['V']], N=np.r_[normals(Z['bone']['V'], Z['bone']['T']), normals(Z['claw']['V'], Z['claw']['T'])], **{k: np.concatenate([Z['bone'][k], Z['claw'][k]]) for k in ('col', 'rough', 'ao')}); Nh, col, ro, ca, _ = from_high(both, s.P, s.N); p = s.P; t = lay('skin', p, s.N, 4.6); f = noise(p, 230, 3, 5); f2 = noise(p, 80, 3, 6); por = sm(noise(p, 170, 2, 8), .28, .48); ao = np.clip(s.at(A_)*1.15, 0, 1)*(.5+.5*ca); col = col*np.clip(.83+.17*t, .65, 1.35)[:, None]*(1+.10*f+.08*f2)[:, None]*(1-.25*por)[:, None]
im = [s.grow(s.im(np.clip(col, 0, 1).astype(np.float32)**(1/2.2))), s.grow(s.im(np.stack([ao, np.clip(ro+.10*f+.1*por, .3, .98), 0*ao], 1).astype(np.float32))), relief(s, Nh, .00045*(t-1)+.00025*f2+.00010*f-.00035*por, *grads(P, T, uv))]; k = int(SIZE*.990); im[0][k:, k:] = 0; im[1][k:, k:] = (1, .4, 1); im[2][k:, k:] = (.5, .5, 1); [save(O+f'T_AshenHollow_Bone_{q}.png', a) for q, a in zip(('BaseColor', 'ORM', 'Normal'), im)]; say('bone painted')
final.append((P, N, T, uv, np.where(w == 1, 2, 1), 1)); vert_ao.append(A_); Pe, Te = parts['eyes']; final.append((Pe, normals(Pe, Te), Te, np.full((len(Pe), 2), .9965, np.float32), np.full(len(Pe), 3), 1)); vert_ao.append(np.ones(len(Pe)))
# cloth: the three sheets one under another, the bindings beside them
LW = .64; lay_out = dict(hood=(0, .0, LW, .385), skirt0=(0, .390, LW, .335), skirt1=(0, .730, LW, .268)); Ps, Ns, Ts, Us, Ids, As, Al = [], [], [], [], [], [], []; base = 0
for i, k in enumerate(('hood', 'skirt0', 'skirt1')):
    V, T, u = parts[k]; z = Z[k]; z['N'] = normals(z['V'], z['T']); kd = cKDTree(z['V']); _, near = kd.query(V); N = z['N'][near]; vmin, vmax = z['uv'][z['T'].ravel()][:, 1].min(), z['uv'][z['T'].ravel()][:, 1].max(); x0, y0, w_, h_ = lay_out[k]; seam = np.zeros(len(V), bool); T0 = T
    if k == 'hood': # the sheet closes on itself: the join needs points on both sides
        span = u[T][:, :, 0].max(1)-u[T][:, :, 0].min(1); bad = np.where(span > .5)[0]; T = T.copy(); add = {}
        for q in bad:
            for c in range(3):
                v = T[q, c]
                if u[v, 0] < .5: add.setdefault(v, len(V)+len(add)); T[q, c] = add[v]
        ks = np.array(list(add), int); V = np.r_[V, V[ks]]; N = np.r_[N, N[ks]]; u = np.r_[u, u[ks]+[1, 0]] if len(ks) else u; z['wrapu'] = True; u[:, 0] /= max(1., u[:, 0].max())
        z['umax'] = u[:, 0].max()
    A_ = np.maximum(sky(V, N, 16), sky(V, -N, 16)); uu = np.stack([x0+.004+u[:, 0]*(w_-.008), y0+.004+(u[:, 1]-vmin)/(vmax-vmin)*(h_-.008)], 1).astype(np.float32); z['v'] = (vmin, vmax); Ps.append(V); Ns.append(N); Ts.append(T+base); Us.append(uu); Ids.append(np.full(len(V), 4+i)); As.append(A_); base += len(V)
Vw, Tw = parts['wrap']; Nw = normals(Vw, Tw); cen = Vw[Tw].mean(1); piece = np.where(cen[:, 2] > .72, np.where(np.abs(cen[:, 0]) > .30, 1, 2), 0); piece = np.where((cen[:, 2] > .72) & (np.abs(cen[:, 0]) <= .30), 2, piece)
for q, (x0, y0, w_) in enumerate(((.645, .0, .352), (.645, .355, .352), (.645, .710, .286))): us, t = only(Vw, Tw, piece == q); m, t, u = unwrap(Vw[us], t, np.ones(len(us)), 768, 4); Ps.append(Vw[us][m]); Ns.append(Nw[us][m]); Ts.append(t+base); Us.append((u*[w_, w_]+[x0, y0]).astype(np.float32)); Ids.append(np.full(len(m), 7)); As.append(sky(Vw[us][m], Nw[us][m])); base += len(m)
P, N, T, uv, idn, A_ = np.concatenate(Ps), np.concatenate(Ns), np.concatenate(Ts), np.concatenate(Us), np.concatenate(Ids), np.concatenate(As); s = Sheet(P, N, T, uv, SIZE); ids = idn[T[:, 0]][s.t]; p = s.P; n_ = len(p); col, ro, blue, hg, Nh = np.zeros((n_, 3), np.float32), np.full(n_, .95, np.float32), np.ones(n_, np.float32), np.zeros(n_, np.float32), s.N.copy(); ao = np.clip(s.at(A_)*1.1, 0, 1)
for i, k in enumerate(('hood', 'skirt0', 'skirt1')):
    m = np.where(ids == 4+i)[0]; z = Z[k]; x0, y0, w_, h_ = lay_out[k]; vmin, vmax = z['v']; u = np.clip(((s.xs[m]+.5)/SIZE-x0-.004)/(w_-.008), 0, 1); v = ((s.ys[m]+.5)/SIZE-y0-.004)/(h_-.008)*(vmax-vmin)+vmin; mu, mv = u*z['size'][0], v*z['size'][1]; q = p[m]; kd = cKDTree(z['V']); d, j = kd.query(q, k=4, workers=-1); ww = 1/(d+.001)**2; ww /= ww.sum(1, keepdims=True); nh = norm((z['N'][j]*ww[..., None]).sum(1)); nh = nh*np.sign((nh*s.N[m]).sum(1))[:, None]; Nh[m] = nh; al = (z['alpha'][j]*ww).sum(1) # how far the torn edge is, in lengths of the sheet
    st = np.stack([mu, mv, 0*mu+i*7], 1).astype(np.float32); warp = noise(st, 9, 3, 60+i)*.004; tx = lay('cloth', np.stack([mu, 0*mu, mv], 1), np.tile([[0, 1., 0]], (len(m), 1)), 2.2); th1, th2 = np.sin((mu+warp)*TAU/.0052), np.sin((mv+warp)*TAU/.0052); chk = np.sign(np.sin((mu+warp)*TAU/.0104)*np.sin((mv+warp)*TAU/.0104)); weave = .5*np.where(chk > 0, np.abs(th1), np.abs(th2)); n1, n2, n3 = noise(st, 5, 4, 61), noise(st, 22, 4, 62), noise(st, 80, 3, 63)
    thread = noise(np.stack([mu*330, 0*mu, 0*mu+i], 1).astype(np.float32), 1., 2, 70+i); thread2 = noise(np.stack([mu*820, mv*3, 0*mu+i], 1).astype(np.float32), 1., 2, 72+i); e = al+.030*n1+.040*n2+.030*thread; frayed = e+.055*np.maximum(thread2, 0)*2.; hole = noise(st*np.float32([1, .55, 1]), 13, 3, 75+i)+.45*n3*.5; hole_ = sm(hole, .46-.22*sm(.30-al, 0, .3), .50-.22*sm(.30-al, 0, .3)); a = np.where(e > .022, 1., np.where(frayed > .022, 1., 0.))*(1-(hole_ > .5)*(np.abs(thread2) > .10)); warpthin = (hole > .40) & (hole_ <= .5) & (np.abs(th1) < .35) & (al < .25); a = np.where(warpthin, 0, a); blue[m] = a
    tone = C3(*z['col'][0]); c = np.repeat(tone, len(m), 0)*np.clip(tx, .2, 2.6)[:, None]**.8*(1+.50*n1+.35*n2)[:, None]*(.62+.55*weave)[:, None]; c = mix(c, C3(.105, .092, .080), sm(n2*.9+n3*.6, .22, .60)*.45); c = mix(c, C3(.062, .050, .040)*np.clip(tx, .5, 1.6)[:, None], sm(.26-al+.10*n1, 0, .26)*.65); c = mix(c, C3(.012, .009, .010), sm(noise(st, 7, 4, 66)+.3*n2, .22, .48)*.70); c = mix(c, C3(.150, .130, .108), sm(.035-e, 0, .03)*.5); col[m] = c; hg[m] = .00030*weave+.00045*n2+.00018*n3+.00025*(tx-1); say(k, 'torn, %.0f%% left' % (a.mean()*100))
m = np.where(ids == 7)[0]; Nh[m], c, r, _, _ = from_high(Z['wrap'], p[m], s.N[m]); tx = lay('cloth', p[m], s.N[m], 3.4); n2, n3 = noise(p[m], 40, 4, 62), noise(p[m], 130, 3, 63); wv = np.sin((p[m][:, 0]+p[m][:, 1])*TAU/.0045)*np.sin(p[m][:, 2]*TAU/.0045); col[m] = c*np.clip(tx, .3, 2.3)[:, None]**.7*(1+.3*n2+.15*wv)[:, None]; hg[m] = .0005*wv+.0009*n2+.0007*(tx-1)
nrm = relief(s, Nh, hg, *grads(P, T, uv)); bc = s.grow(s.im(np.clip(col, 0, 1).astype(np.float32)**(1/2.2))); orm = s.grow(s.im(np.stack([ao, ro, 0*ao], 1).astype(np.float32))); al = s.im(blue); al = np.where(s.mask, al, 0.); al = np.where(cv2.dilate(s.im((ids == 7).astype(np.float32)), np.ones((9, 9))) > 0, 1., al); orm[..., 2] = al; save(O+'T_AshenHollow_Cloth_BaseColor.png', bc); save(O+'T_AshenHollow_Cloth_ORM.png', orm); save(O+'T_AshenHollow_Cloth_Normal.png', nrm); say('cloth painted'); final.append((P, N, T, uv, idn, 2)); vert_ao.append(A_)
# ================= bones: the same names and order as every other body in the game, all standing upright
BONES = [('root', None, (0, 0, 0)), ('pelvis', 'root', J['pelvis']), ('spine_01', 'pelvis', J['spine_01']), ('spine_02', 'spine_01', J['spine_02']), ('spine_03', 'spine_02', J['spine_03'])]
for s_ in 'lr': BONES += [('clavicle_'+s_, 'spine_03', J['clavicle_'+s_]), ('upperarm_'+s_, 'clavicle_'+s_, J['upperarm_'+s_]), ('lowerarm_'+s_, 'upperarm_'+s_, J['lowerarm_'+s_]), ('hand_'+s_, 'lowerarm_'+s_, J['hand_'+s_])]
BONES += [('neck_01', 'spine_03', J['neck_01']), ('head', 'neck_01', J['head']), ('jaw', 'head', h.hp((0, -.09, 1.64)))]
for s_ in 'lr': BONES += [('thigh_'+s_, 'pelvis', J['thigh_'+s_]), ('calf_'+s_, 'thigh_'+s_, J['calf_'+s_]), ('foot_'+s_, 'calf_'+s_, J['foot_'+s_])]
pv = J['pelvis']; BONES += [('robe_f', 'pelvis', pv+A(0, -.15, .0)), ('robe_b', 'pelvis', pv+A(0, .15, .0)), ('robe_l', 'pelvis', pv+A(.17, 0, .01)), ('robe_r', 'pelvis', pv+A(-.17, 0, .01))]
sb = J['spine_03']; hv = Z['hood']['V']; back = lambda z: hv[(np.abs(hv[:, 2]-z) < .03) & (np.abs(hv[:, 0]) < .08)][:, 1].max(); ztop = J['clavicle_l'][2]-.14; z2 = ztop-.20; BONES += [('cape_1', 'spine_03', (0, back(ztop), ztop)), ('cape_2', 'cape_1', (0, back(z2), z2))]; names = [b[0] for b in BONES]; bi = {n: i for i, n in enumerate(names)}
bpy.ops.object.select_all(action='DESELECT'); ad = bpy.data.armatures.new('Armature'); arm = bpy.data.objects.new('Armature', ad); bpy.context.scene.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
for n, par, p in BONES: b = ad.edit_bones.new(n); b.head = tuple(p); b.tail = (p[0], p[1], p[2]+.10); b.roll = 0; b.parent = ad.edit_bones[par] if par else None
bpy.ops.object.mode_set(mode='OBJECT')
# who carries what
src = np.zeros((len(h.V), len(names)), np.float32)
for i, n in enumerate(h.names): t = n if n in bi else ('hand_'+n[-1] if n[:3] in ('ind', 'mid', 'rin', 'pin', 'thu') else 'foot_'+n[-1] if n.startswith('ball') else None); src[:, bi[t]] += h.W[:, i] if t else 0
kd = cKDTree(h.V); Pf = np.concatenate([f[0] for f in final]); Idf = np.concatenate([f[4] for f in final]); d, i = kd.query(Pf, k=8, workers=-1); w = 1/(d+.004)**2; w /= w.sum(1, keepdims=True); WW = (src[i]*w[..., None]).sum(1); E = np.eye(len(names), dtype=np.float32); r = np.where(Idf == 3)[0]; WW[r] = E[bi['head']]; r = np.where(Idf == 1)[0]; _, q = cKDTree(Z['bone']['V']).query(Pf[r]); pt = Z['bone']['part'][q]; WW[r[pt == 0]] = E[bi['head']]; WW[r[pt == 1]] = .68*E[bi['clavicle_l']]+.32*E[bi['upperarm_l']]; WW[r[pt == 2]] = .68*E[bi['clavicle_r']]+.32*E[bi['upperarm_r']]
r = np.where(Idf == 3+0)[0]; off = 0
# cloth follows what it lies on, evened out along itself so no fold is torn between two bones
T_all = np.concatenate([f[2]+o for f, o in zip(final, np.cumsum([0]+[len(f[0]) for f in final]))]); key = np.unique(np.round(Pf*2e4).astype(int), axis=0, return_inverse=True)[1].ravel(); Kn = key.max()+1; cloth = np.isin(Idf, (4, 5, 6)); Te_ = key[T_all[cloth[T_all].all(1)]]; ed = np.unique(np.sort(np.concatenate([Te_[:, [0, 1]], Te_[:, [1, 2]], Te_[:, [2, 0]]]), 1), axis=0); X_ = np.zeros((Kn, len(names)), np.float32); np.maximum.at(X_, key, WW); deg = np.bincount(ed.ravel(), minlength=Kn).astype(np.float32)
pin_ = np.zeros(Kn, bool); hz = h.hl(Pf); pin_[key[(Idf == 4) & (hz[:, 2] > 1.66)]] = True; X_[pin_] = E[bi['head']]
for _ in range(60): y = np.zeros_like(X_); np.add.at(y, ed[:, 0], X_[ed[:, 1]]); np.add.at(y, ed[:, 1], X_[ed[:, 0]]); X2 = np.where(deg[:, None] > 0, (X_+y)/(1+deg[:, None]), X_); X2[pin_] = X_[pin_]; X_ = X2
WW[cloth] = X_[key[cloth]]; WW /= np.maximum(WW.sum(1, keepdims=True), 1e-6)
r = np.where(Idf == 4)[0]; q = Pf[r]; lowz = sm(ztop+.06-q[:, 2], 0, .16)*sm(q[:, 1]-(J['spine_03'][1]), .06, .15)*sm(.26-np.abs(q[:, 0]), 0, .12); c2 = sm(z2+.05-q[:, 2], 0, .12); WW[r] = WW[r]*(1-lowz)[:, None]+lowz[:, None]*(E[bi['cape_1']]*(1-c2)[:, None]+E[bi['cape_2']]*c2[:, None])
r = np.where(np.isin(Idf, (5, 6)))[0]; q = Pf[r]-pv; an = np.arctan2(q[:, 0], -q[:, 1]); f_, b_, l_, r_ = [np.maximum(np.cos(an-c), 0)**2 for c in (0, PI, PI/2, -PI/2)]; dn = sm(-q[:, 2], .0, .14); WW[r] = E[bi['pelvis']]*(1-dn)[:, None]+dn[:, None]*(f_[:, None]*E[bi['robe_f']]+b_[:, None]*E[bi['robe_b']]+l_[:, None]*E[bi['robe_l']]+r_[:, None]*E[bi['robe_r']])/(f_+b_+l_+r_)[:, None]
top = np.argsort(-WW, 1)[:, :4]; tw = np.take_along_axis(WW, top, 1); tw /= tw.sum(1, keepdims=True); Nf = np.concatenate([f[1] for f in final]); Uf = np.concatenate([f[3] for f in final]); mat = np.concatenate([np.full(len(f[2]), f[5]) for f in final]); aof = np.concatenate(vert_ao); vc = np.ones((len(Pf), 4), np.float32); vc[:, 0] = np.clip(aof, 0, 1)
ob = rebuild(arm, 'SK_AshenHollow', Pf, T_all, Uf, Nf, None, ['M_AshenHollow_Skin', 'M_AshenHollow_Bone', 'M_AshenHollow_Cloth'], mat, vc); groups(ob, names, top, tw); bpy.ops.wm.save_as_mainfile(filepath=OUTD+'game.blend'); tidy(ob); centimetres(arm, ob); cv_.fbx([arm, ob], O+'SK_AshenHollow.fbx'); say(len(T_all), 'triangles', len(Pf), 'points, tall', Pf[:, 2].max())
