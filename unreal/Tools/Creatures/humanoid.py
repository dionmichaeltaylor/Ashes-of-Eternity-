"""A. Corrupted humanoid: a field hand of Eryndor. What has him is coming out through his left side.
   python3 humanoid.py OUT [voxel in mm] [samples]"""
from sculpt import *
OUT, RES, SPP = sys.argv[1], float(sys.argv[2])/1000 if len(sys.argv) > 2 else .003, int(sys.argv[3]) if len(sys.argv) > 3 else 40
bpy.ops.wm.read_factory_settings(use_empty=True); M = 'macrodetails/'; X, Y, Z = A(1, 0, 0), A(0, 1, 0), A(0, 0, 1)
h = Human({M+'caucasian-male-old': 1, M+'universal-male-old-minmuscle-minweight': 1.12, 'torso/torso-scale-horiz-incr': .25, 'neck/neck-scale-vert-incr': .5, 'head/head-fat-decr': .8, 'cheek/l-cheek-volume-decr': 1., 'cheek/r-cheek-volume-decr': 1., 'stomach/stomach-tone-decr': .4, 'torso/measure-shoulder-dist-incr': .5}).subdivide(2)
# he stands on his right leg, folded over the side that hurts
arm = lambda s, out, fwd: [(Y, s*out), (X, fwd)]
fing = {}
for f, a, b, c in (('index', 10, 22, 14), ('middle', 14, 28, 18), ('ring', 20, 34, 22), ('pinky', 24, 38, 24)): fing |= {f'{f}_01_r': [(Y, a+4)], f'{f}_02_r': [(Y, b)], f'{f}_03_r': [(Y, c)], f'{f}_01_l': [(Y, -a*.3), (X, 6)], f'{f}_02_l': [(Y, -b*1.3)], f'{f}_03_l': [(Y, -c*1.5)]}
h.pose({'pelvis': [(Y, 3), (Z, 4)], 'spine_01': [(X, 7), (Y, -4)], 'spine_02': [(X, 9), (Y, -5), (Z, 3)], 'spine_03': [(X, 13), (Y, -4)], 'neck_01': [(X, 11), (Y, 9)], 'head': [(X, -12), (Y, 13), (Z, 12)], 'clavicle_l': [(Y, -15), (X, 4)], 'clavicle_r': [(Y, -7)], 'upperarm_l': [(Y, 28), (X, 10)], 'lowerarm_l': [(X, -16), (Y, 5)], 'hand_l': [(X, 14)], 'upperarm_r': [(Y, -33), (X, 5)], 'lowerarm_r': [(X, -10), (Y, -10)], 'hand_r': [(X, 14), (Y, -5)], 'thigh_l': [(X, -7), (Y, 2), (Z, 12)], 'calf_l': [(X, 13)], 'foot_l': [(X, -6)], 'thigh_r': [(X, 1), (Y, -2)], 'calf_r': [(X, 4)], 'foot_r': [(X, -5)], **fing},
    stretch={'upperarm_l': 1.10, 'lowerarm_l': 1.20, **{f'{f}_0{i}_l': 1.35 for f in ('index', 'middle', 'ring', 'pinky', 'thumb') for i in (1, 2, 3)}}, thick={'lowerarm_l': 1.12})
h.V[:, 2] -= h.V[:, 2].min(); off = 0
rest, W = h.rest.astype(np.float32), h.W; ix = {b: i for i, b in enumerate(h.names)}; hi = h.V.max(0)+.24
vol = Volume(h.V, h.T, RES, box=(h.V.min(0)-.14, hi)); P, D, d = vol.P, vol.D, vol.d.copy(); Q = vol.carry(rest); w = {b: vol.carry(W[:, i]) for b, i in ix.items()}
torso = sum(w[b] for b in ('spine_01', 'spine_02', 'spine_03')); head = w['head']; armL = w['upperarm_l']+w['lowerarm_l']; clav = w['clavicle_l']+w['clavicle_r']
x, y, z = Q.T; dep = -d
# ---- the skeleton under him, found from his own surface
fr = sm(-y, -.02, .05); mid = np.maximum(0, .085-np.abs(x)); c = z-.46*y-.95*mid*fr; sp = .0315; r_ = (c-1.035)/sp; band = np.abs(r_-np.round(r_))*sp # distance from the middle of the nearest rib
cage = torso*sm(c, 1.035, 1.075)*sm(1.40-c, 0, .05)*sm(np.abs(x), .018, .040); rb = np.exp(-(band/.0075)**2); lean = noise(Q, 9, 3, 1)
d -= cage*(.0042*rb-.0040*(1-rb))*sm(noise(Q, 5, 2, 7), -.5, .2) # skin drawn tight over ribs
belly = torso*sm(1.10-z, 0, .05)*sm(z, .96, 1.02)*sm(-y, .0, .06); d += belly*.012
d -= (noise(Q, 15, 3, 3)*.0022+noise(Q, 46, 3, 5)*.0010)*(1-.6*head); d -= .0016*np.sin((z*1.+noise(Q, 8, 2, 11)*.03)*TAU/.011)*sm(noise(Q, 10, 2, 12), .05, .35)*(torso*.6+w['neck_01']) # loose folds
# ---- where he has come open: from the left flank up over the collar bone, and down the arm
q3 = np.stack([(x-.105)/.085, (y+.045)/.11, (z-1.215-.35*(x-.10))/.135], 1); R0 = np.linalg.norm(q3, axis=1); tear = (noise(Q, 13, 4, 21)*.34+noise(Q, 44, 3, 22)*.13)
chest = sm(1.06-R0+tear, -.10, .16)*np.clip(torso+clav, 0, 1)
L0 = h.joint['lowerarm_l']; L1 = h.joint['hand_l']; ld = norm(L1-L0); al = ((Q-L0)@ld)/np.linalg.norm(L1-L0); armo = sm(np.minimum(sm(al, -.28, .02), sm(1.04-al, 0, .20))+tear*1.1-.30, .0, .30)*np.clip(w['lowerarm_l']+w['upperarm_l'], 0, 1)*sm(noise(Q, 7, 2, 30)+.34, -.05, .2)
cheek = head*sm(1.-np.linalg.norm((Q-A(.047, -.092, 1.533))/A(.030, .034, .024), axis=1)+tear*.9, -.06, .18); open_ = np.maximum(np.maximum(chest, armo), cheek)
edge = np.exp(-((open_-.16)/.13)**2); d -= edge*.0030 # torn skin curls and swells
bed = np.where(cheek > .02, .010, np.where(armo > chest, .0062, .0105)); d = d+open_*bed
hole = chest*sm(.0165-0*band, 0, 1)*sm(band, .0070, .0098)*sm(cage, .3, .7)*sm(R0*-1+.72+tear*.6, 0, .18); d = d+hole*.030 # between the bared ribs there is only dark
# strands of what held it together, still crossing the gaps
strand = np.exp(-(np.abs(noise(Q, 34, 2, 44))/.030)**2)*hole; d = np.minimum(d, (vol.d+.0125)+.004*(1-strand)+np.where(hole > .05, 0, 1)*9)
lk = np.exp(-((np.abs(np.sin((Q@norm(A(.3, -.2, 1)))*40+noise(Q, 12, 2, 50)*5))))**2/.02); d -= open_*(1-hole)*(noise(Q, 70, 3, 51)*.0016+.0010*lk)
# ---- veins, raised, running out from the opened side
near = np.exp(-np.maximum(0, np.linalg.norm(Q-A(.12, -.04, 1.24), axis=1)-.10)/.16); v1 = np.abs(noise(Q, 11, 2, 60)); v2 = np.abs(noise(Q, 23, 2, 61)); vein = np.maximum(np.exp(-(v1/.018)**2), .6*np.exp(-(v2/.022)**2))*sm(near+.25*noise(Q, 6, 2, 62)+.25*(w['calf_l']+w['calf_r']+w['lowerarm_r']+w['hand_r']), .16, .45)*(1-open_); d -= vein*.0013
# ---- bone. Every piece starts at a real one: rib ends, spine, shoulder blade, forearm.
BP, roots = [], []; S = lambda p: vol.tree.query(p)[1]
def surf(rp, bone=None): i = np.argmin(((rest-np.asarray(rp))**2).sum(1)); return h.V[i].astype(float), vol.N[i].astype(float), i
def grow(rp, L, r, d_, curl, seed, **q): p, n, _ = surf(rp); dv = norm(np.asarray(d_)*(1.)+n*q.pop('out', .8)); c_, pts, rr = horn(p-n*.014, dv, L, r, curl, seed=seed, **q); BP.extend(c_); roots.append((p, n, dv, r)); return pts
up = h.R['spine_03']@Z; back = h.R['spine_03']@Y; side = h.R['spine_03']@X
for i, (zz, L_, r_o) in enumerate(((1.375, .150, .0088), (1.335, .215, .0104), (1.293, .255, .0112), (1.250, .205, .0100), (1.208, .135, .0084))): grow((.105+.006*i, .060-.006*i, zz), L_, r_o, side*.55+back*.95+up*(.55-.16*i), up*(.13-.05*i)*1.0-back*.16*(L_/.2)+side*.05, 10+i, out=.55, flat=.62) # five of his left ribs did not stop at the breastbone
for i, zz in enumerate(np.linspace(1.045, 1.475, 13)): grow((.0, .12, zz), .014+.034*math.exp(-((zz-1.36)/.12)**2)+.004*(i % 3), .0062, back+up*.05-0*side, -up*.02, 30+i, out=.9, flat=.55, n=7, root=2.1) # spine
b = lambda n: h.J[n]; e0, w0 = b('lowerarm_l'), b('hand_l'); fd = norm(w0-e0); od = norm(np.cross(fd, A(0, -1, 0))); od = od if od[0] > 0 else -od
c_, pr, rr = horn(e0+od*.006-fd*.015, fd+od*.03, np.linalg.norm(w0-e0)*1.62, .0094, od*.055+A(0, -.02, 0), n=22, seed=71, flat=.7, root=1.7, rough=.05); BP += c_; ul = [cone(e0-od*.012+fd*.0, w0-od*.010, .0082, .0070, .004)]; BP += ul; roots.append((w0+od*.015, fd, fd, .008)) # the long bone of the forearm kept growing, out past the wrist
grow((.182, .035, 1.425), .115, .0125, up*.9+side*.55+back*.3, -side*.05+back*.05, 81, out=.35, flat=.45, n=12, root=1.9) # the corner of the shoulder blade
for f in ('index', 'middle', 'ring', 'pinky', 'thumb'): # finger bones, out through the ends of the fingers
    t0, t1 = h.J[f'{f}_03_l'], h.Tl[f'{f}_03_l']; dv = norm(t1-t0); c_, _, _ = horn(t1-dv*.012, dv, .052 if f != 'thumb' else .036, .0046, A(-.012, -.004, -.004), n=8, seed=hash(f) % 97, root=1.15, rough=.04, tip=.0006); BP += c_
hd = lambda p: h.at('head', p); tc = hd((0, -.088, 1.533)) # teeth: a real arc, worn, two gone
for up_, z_, L_, off_ in ((1, 1.5385, -.0108, 0), (0, 1.5205, .0100, .003)):
    for i in range(14):
        a = (i-6.5)/6.5*1.32; rx, ry = .0245-.0015*(1-up_), .034; px, py = math.sin(a)*rx, -.1045+(1-math.cos(a))*ry+off_
        if (up_, i) in ((1, 4), (0, 9), (0, 10)): continue
        big = .0043 if abs(i-6.5) < 1 else .0036 if abs(i-6.5) < 3 else .0046; j = np.random.default_rng(i+20*up_); BP.append(cone(hd((px, py+.004, z_+(.007 if up_ else -.007))), hd((px*1.01, py+j.uniform(-.001, .001), z_+L_*j.uniform(.75, 1.1))), big*.72, big*.60, .0006, .66, hd((px*2, py, z_))-hd((px, py, z_))+[1e-4, 0, 0]))
B = vol.empty(); vol.cones(B, BP)
# skin is pushed up into a collar where bone comes through it, and split there
Bd = B.ravel()[vol.idx]; bare = np.exp(-(np.maximum(Bd, 0)/.0052)**2)
RT = np.array([r[0] for r in roots]); kd = cKDTree(RT); rd, ri = kd.query(P, workers=-1); coll = np.exp(-(rd/.021)**2)
k_ = .013; d2 = Bd-.0022; hh = np.maximum(k_-np.abs(d-d2), 0)/k_; d = np.where(coll > .15, d*(1-coll)+(np.minimum(d, d2+.004*(1-coll)*9)-hh*hh*k_*.25)*coll, d)
mouth = head*np.exp(-(np.linalg.norm((Q-A(0, -.108, 1.5265))/A(.027, .030, .0085), axis=1))**4); d = np.maximum(d, np.where(mouth > .37, .004, -9)) # the mouth hangs
for k, s_ in (('l', 1), ('r', -1)): e = np.linalg.norm(P-h.eyeP[k], axis=1)-.0122; d = np.maximum(d, -(e-.0006))
skull = head*np.exp(-(np.linalg.norm((Q-A(.032, -.110, 1.6055))/A(.021, .026, .017), axis=1))**2.5); d += skull*.012 # the left eye has sunk with everything round it
vol.d = d; vol.write(); V, T = clean(*vol.mesh(D)); V = relax(V, T, 1, .35); N = normals(V, T); print(len(V), 'points of flesh')
# ---- colour, from the same places
tr = cKDTree(P[::1]) if len(P) < 6e6 else cKDTree(P[::2]); st = 1 if len(P) < 6e6 else 2; _, I = tr.query(V, workers=-1); I = I*st; g = lambda a: a[I]; q = Q[I]; o_, ho, ed, ve, cl, ne = g(open_), g(hole), g(edge), g(vein), g(np.maximum(coll*.9, 0)), g(near); hdw = g(head); n1, n2, n3, n4 = noise(q, 7, 4, 70), noise(q, 24, 4, 71), noise(q, 90, 3, 72), noise(q, 300, 2, 73)
C3 = lambda *c: np.float32([c]); mix = lambda a, b_, t: a*(1-t[:, None])+b_*t[:, None]
col = C3(.44, .325, .250)*(1+.20*n1+.16*n2+.10*n4)[:, None]; col = mix(col, C3(.30, .245, .185), sm(n2+n1*.6, -.05, .55)*.7); low = np.clip(g(w['calf_l']+w['calf_r']+w['foot_l']+w['foot_r']+w['ball_l']+w['ball_r']+w['hand_r']*.7+w['hand_l']), 0, 1)
col = mix(col, C3(.175, .105, .125), np.clip(sm(low+.45*n1+.25*n2, .30, 1.05)*.80, 0, 1)); col = mix(col, C3(.20, .115, .145), sm(ne+.35*n1+.18*n2, .42, .95)*.72); col = mix(col, C3(.255, .225, .095), sm(ne+.4*noise(q, 10, 3, 80), .22, .42)*sm(.62-ne, 0, .2)*.42) # drained, pooled, bruised yellow round the edge of it
red = np.clip(g(w['hand_r'])*.5+hdw*sm(noise(q, 20, 3, 81), 0, .4), 0, 1); col = mix(col, C3(.36, .155, .125), red*.35); spots = sm(noise(q, 120, 2, 82), .30, .42)*sm(n1, -.1, .3); col = mix(col, C3(.16, .095, .065), spots*.55); col = mix(col, C3(.085, .055, .085), ve*.62)
raw = np.clip(sm(o_, .10, .34), 0, 1); mus = C3(.235, .030, .024)*(1+.45*n2+.35*n3)[:, None]; mus = mix(mus, C3(.42, .285, .150), sm(noise(q, 38, 3, 90), .12, .34)*.55); mus = mix(mus, C3(.060, .010, .012), sm(noise(q, 15, 3, 91), 0, .4)*.75); mus = mix(mus, C3(.40, .33, .27), sm(noise(q*[1, 1, .35], 60, 2, 92), .22, .36)*.45); col = mix(col, mus, raw); col = mix(col, C3(.20, .035, .030), np.clip(ed*1.1-raw*.3, 0, 1)*.75); col = mix(col, C3(.012, .003, .004), sm(ho, .25, .8))
rib_ = raw*np.exp(-(g(band)/.0066)**2)*g(sm(cage, .3, .7))*sm(-g(R0)+.92+g(tear)*.6, 0, .15); col = mix(col, C3(.47, .385, .265)*(1-.35*sm(n2, 0, .4))[:, None], rib_*.86); col = mix(col, C3(.115, .016, .015), np.clip(cl, 0, 1)*(1-raw)*.85)
drip = sm(noise(q*[1, 1, .10], 55, 2, 95), .16, .30)*sm(q[:, 2], .55, 1.0)*sm(1.16-q[:, 2], 0, .1)*sm(q[:, 0], -.01, .05); col = mix(col, C3(.075, .012, .011), drip*.80); dirt = sm(noise(q, 13, 4, 96)+.9*(1-sm(q[:, 2], 0, .35)), .25, .9); col = mix(col, C3(.075, .058, .042), dirt*.55)
wet = np.clip(raw*.9+cl*.8+drip*.7+.10, 0, 1); rough = np.clip(.60+.10*n2-.30*wet+.18*dirt*(1-raw)-.10*hdw*sm(n1, 0, .3), .16, .9)
fib = np.where(g(armo) > g(chest), (q-L0)@norm(np.cross(ld, A(.2, 1, .1)))+.10*((q-L0)@ld)+n2*.002, g(c)*.75+q[:, 0]*.55+n2*.003)
put('flesh', V, T, np.clip(col, .002, 1), np.stack([rough, raw, wet], 1), 'flesh', fib)
VB, TB = clean(*vol.mesh(B), 150); VB = relax(VB, TB, 1, .3); rdv, _ = kd.query(VB); b1, b2 = noise(VB, 28, 4, 1), noise(VB, 120, 3, 2); cb = C3(.50, .405, .275)*(1+.22*b1+.18*b2)[:, None]; cb = mix(cb, C3(.17, .095, .050), sm(b1+.5*b2, .05, .45)*.75); near_ = np.exp(-(rdv/.045)**2); cb = mix(cb, C3(.105, .018, .014), np.clip(near_*1.2+.35*b1, 0, 1)*.88); teeth = np.exp(-(np.linalg.norm(VB-tc, axis=1)/.045)**6); cb = mix(cb, C3(.40, .30, .165)*(1+.3*b2)[:, None], teeth); put('bone', VB, TB, np.clip(cb, .003, 1), np.stack([np.clip(.62-.35*near_+.12*b2-.2*teeth, .2, .9), 0*b1, np.clip(near_+teeth*.7, 0, 1)], 1), 'bone')
for k in 'rl': # one eye clouded over; the other barely there
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48, radius=.0121, location=tuple(h.eyeP[k])); e = bpy.context.object; vv = np.array([v.co for v in e.data.vertices]); f = h.R['head']@norm(A(.10 if k == 'r' else 0, -1, -.10)); a = np.degrees(np.arccos(np.clip(norm(vv)@f, -1, 1))); ec = mix(np.tile(C3(.40, .34, .27), (len(vv), 1)), C3(.20, .21, .20), sm(28-a, 0, 4)); ec = mix(ec, C3(.33, .34, .32), sm(11-a, 0, 6)*.8); ec = mix(ec, C3(.28, .05, .04), sm(np.abs(noise(vv*1., 260, 2, 5)), .02, 0)*sm(a, 28, 50)*.7); ec *= 1 if k == 'r' else .35
    [e.data.attributes.new(n, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([v_, np.ones((len(vv), 1))], 1).astype(np.float32).ravel()) for n, v_ in (('col', ec), ('dat', np.tile([[.12, 0, 1]], (len(vv), 1))))]; e.data.materials.append(material('eye', 'eye')); [setattr(p, 'use_smooth', True) for p in e.data.polygons]
# ---- what is left of his clothes: rough linen, torn off on the side that opened
def rag(f, nu, nv, seed, name, tone, thick=.0022, hem=.34, holes=26):
    r = np.random.default_rng(seed); u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); p = f(u, v).reshape(-1, 3); uv_ = np.stack([u.ravel(), v.ravel(), 0*u.ravel()], 1); L_ = 1-hem*(.5+.5*noise(np.c_[u.ravel()*1., np.zeros((u.size, 2))], 7, 3, seed)*2.2)-.10*np.abs(noise(np.c_[u.ravel(), np.zeros((u.size, 2))], 46, 2, seed+1))*3; gone = (v.ravel() > L_) | (noise(uv_, 9, 3, seed+2) > .34-.10*v.ravel()); T_ = np.array([(i*nv+j, (i+1)*nv+j, (i+1)*nv+j+1, i*nv+j+1) for i in range(nu-1) for j in range(nv-1)]); T_ = T_[~gone[T_].any(1)]; T3 = np.r_[T_[:, :3], T_[:, [0, 2, 3]]]; d_, i_ = vol.tree.query(p, k=4); n_ = norm(vol.N[i_].mean(1)); dp = ((p-h.V[i_].mean(1))*n_).sum(1); p = p+n_*np.maximum(0, .0055-dp)[:, None]; us = np.unique(T3); re = np.full(len(p), -1); re[us] = np.arange(len(us)); p, T3 = p[us], re[T3]; p = relax(p, T3, 2, .4); n0 = normals(p, T3); m1 = noise(p, 14, 4, seed); m2 = noise(p, 70, 3, seed)
    c_ = C3(*tone)*(1+.35*m1+.25*m2)[:, None]; c_ = mix(c_, C3(.055, .012, .010), sm(m1+1.2*np.exp(-np.linalg.norm(p-h.at('spine_01', (.10, -.08, 1.05)), axis=1)/.12), .25, .8)*.85); c_ = mix(c_, C3(.045, .036, .028), sm(noise(p, 8, 3, seed+5), 0, .4)*.5); VV = np.r_[p+n0*thick*.5, p-n0*thick*.5]; put(name, VV, np.r_[T3, T3[:, ::-1]+len(p)], np.r_[c_, c_*.7], np.tile([[.93, 0, 0]], (len(VV), 1)), 'cloth')
hipc = h.J['pelvis']; Rp = h.R['pelvis']
def skirt(u, v): a = u*TAU*1.03; rx, ry = .152+.030*v+.010*np.sin(a*7+1)*v+.006*np.sin(a*17)*v, .118+.045*v+.012*np.sin(a*9)*v+.005*np.sin(a*21+2)*v; return hipc+np.stack([np.sin(a)*rx, -np.cos(a)*ry-.004, .070-.47*v-.012*np.sin(a*3)], -1)@Rp.T*[1, 1, 1]
rag(skirt, 420, 200, 5, 'rag', (.115, .092, .068)); 
def belt(u, v): a = u*TAU*1.01; return hipc+np.stack([np.sin(a)*(.150+.004*np.sin(v*PI)), -np.cos(a)*(.117+.004*np.sin(v*PI))-.004, .078-.022*v-.010*np.sin(a*2+.5)], -1)@Rp.T
rag(belt, 300, 10, 9, 'cord', (.075, .050, .032), .005, 0., 0)
fc = hd((0, -.10, 1.58)); H_ = h.V[:, 2].max(); studio(OUT, [('full', (-.55, -5.0, 1.12), (.02, 0, .90), 74, (1200, 1600)), ('close', (-.36, -1.45, 1.52), (.045, -.03, 1.34), 62, (1200, 1200))]+([('back', (1.9, 4.4, 1.5), (0, 0, .92), 74, (1200, 1600))] if '--back' in sys.argv else []), spp=SPP)
