"""The Ashen Hollow, from the owner's concept sheet. Sculpted in the pose he is rigged in.
   python3 hollow.py OUT [voxel in mm] [samples] [--back] [--save FILE.npz]"""
from sculpt import *
OUT, RES, SPP = sys.argv[1], float(sys.argv[2])/1000 if len(sys.argv) > 2 else .004, int(sys.argv[3]) if len(sys.argv) > 3 else 24
SURF = os.environ.get('SURF', '/home/claude/surf')+'/'; TX = {k: np.load(SURF+k+'.npy') for k in ('skin', 'cloth')}
bpy.ops.wm.read_factory_settings(use_empty=True); M = 'macrodetails/'; X, Y, Z = A(1, 0, 0), A(0, 1, 0), A(0, 0, 1)
def lay(n, P, N, s): # a surface laid on from three sides, sampled between its pixels
    im = TX[n]; hh = im.shape[0]; k = np.abs(N)**5; k /= k.sum(1, keepdims=True)+1e-6; r = np.zeros((len(P), 3), np.float32)
    for a, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))):
        u, v = P[:, i]*s*hh, -P[:, j]*s*hh; u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = (u-u0)[:, None], (v-v0)[:, None]; g = lambda y, x: im[y % hh, x % hh]
        r += ((g(v0, u0)*(1-fu)+g(v0, u0+1)*fu)*(1-fv)+(g(v0+1, u0)*(1-fu)+g(v0+1, u0+1)*fu)*fv)*k[:, a:a+1]
    return r
h = Human({M+'caucasian-male-old': 1, M+'universal-male-old-minmuscle-minweight': .55, M+'universal-male-old-averagemuscle-minweight': .55, 'torso/torso-vshape-incr': .7, 'torso/measure-shoulder-dist-incr': 1., 'torso/torso-scale-vert-incr': .5, 'neck/neck-scale-vert-incr': .8, 'head/head-fat-decr': 1., 'head/head-scale-vert-decr': .5, 'head/head-scale-horiz-decr': .9, 'head/head-scale-depth-decr': .5, 'stomach/stomach-tone-incr': .6}).subdivide(2)
K = 1.25; h.V *= K; h.rest = h.V.copy(); [d.__setitem__(k, v*K) for d in (h.joint, h.tail, h.eye) for k, v in list(d.items())]
fg = {}
for f, a in (('index', 8), ('middle', 11), ('ring', 14), ('pinky', 18)): fg |= {f'{f}_0{i}_{s}': [(Y, g_*a*(.5, 1.4, 1.0)[i-1]), (X, -6 if i == 1 else 0)] for s, g_ in (('r', 1), ('l', -1)) for i in (1, 2, 3)}
long_ = {f'{f}_0{i}_{s}': 1.28 for f in ('index', 'middle', 'ring', 'pinky', 'thumb') for i in (1, 2, 3) for s in 'lr'}
h.pose({'spine_01': [(X, 7)], 'spine_02': [(X, 9)], 'spine_03': [(X, 13)], 'neck_01': [(X, 15)], 'head': [(X, -24)], 'clavicle_l': [(Y, -4), (X, 5)], 'clavicle_r': [(Y, 3), (X, 5)], 'upperarm_l': [(Y, 24), (X, -6)], 'upperarm_r': [(Y, -24), (X, -6)], 'lowerarm_l': [(Y, 6), (X, -10)], 'lowerarm_r': [(Y, -6), (X, -10)], 'thigh_l': [(Y, -7), (X, -14), (Z, 14)], 'thigh_r': [(Y, 7), (X, -14), (Z, -14)], 'calf_l': [(X, 24), (Y, 4)], 'calf_r': [(X, 24), (Y, -4)], 'foot_l': [(X, -11)], 'foot_r': [(X, -11)], **fg},
    stretch={'upperarm_l': 1.08, 'upperarm_r': 1.08, 'lowerarm_l': 1.13, 'lowerarm_r': 1.13, **long_}, thick={'hand_l': 1.14, 'hand_r': 1.14, 'foot_l': 1.06, 'foot_r': 1.06, 'lowerarm_l': 1.08, 'lowerarm_r': 1.08})
dz = h.V[:, 2].min(); h.V[:, 2] -= dz; [d.__setitem__(k, v-[0, 0, dz]) for d in (h.J, h.Tl, h.eyeP) for k, v in list(d.items())]; _m = h.M; h.M = {k: (v[0], (lambda x, f=v[1]: f(x)-[0, 0, dz]), v[2]) for k, v in _m.items()}
print('tall', h.V[:, 2].max()); rest, W = (h.rest/K).astype(np.float32), h.W; ix = {b: i for i, b in enumerate(h.names)}; J, Tl = h.J, h.Tl
vol = Volume(h.V, h.T, RES, pad=.10, deep=.035, box=(h.V.min(0)-A(.10, .08, .0), h.V.max(0)+A(.10, .34, .30))); P, D, d = vol.P, vol.D, vol.d.copy(); Q = vol.carry(rest); NR = vol.carry(vol.N); w = {b: vol.carry(W[:, i]) for b, i in ix.items()}; x, y, z = Q.T
torso = w['spine_01']+w['spine_02']+w['spine_03']; head, neck = w['head'], w['neck_01']; sdf0 = vol.d
hr = h.R['head']; hp = lambda p: h.at('head', np.asarray(p, float)*K); HL = ((P-J['head'])@hr)/K+h.joint['head']/K # head space, in the size of the living man
# ================= the body: starved, and gone to something like bark
def along(a, b): t = norm(b-a); return ((P-a)@t)/np.linalg.norm(b-a), t
fibre = np.zeros(len(P), np.float32); fw = np.zeros(len(P), np.float32)
for b in ('upperarm', 'lowerarm', 'thigh', 'calf'):
    for s in '_l', '_r':
        a_, t_ = along(J[b+s], Tl[b+s]); r_ = P-J[b+s]-np.outer((P-J[b+s])@t_, t_); u = norm(np.cross(t_, Y)); v = np.cross(t_, u); an = np.arctan2(r_@u, r_@v); ww = w[b+s]; fibre += ww*(an*.050+.010*noise(np.stack([a_*2.2, an*.8, a_*0+len(b)], 1), 2.2, 3, 3)*4+.004*np.sin(a_*9)); fw += ww
fibre += torso*(x*.75+.35*np.abs(z-1.2)*np.sign(x))+(head+neck)*x
c = z-.46*y-.95*np.maximum(0, .085-np.abs(x))*sm(-y, -.02, .05); band = np.abs((c-1.035)/.0315-np.round((c-1.035)/.0315))*.0315; cage = torso*sm(c, 1.035, 1.075)*sm(1.36-c, 0, .06)*sm(np.abs(x), .020, .045)
d -= cage*(.0040*np.exp(-(band/.0078)**2)-.0032); lump = noise(Q, 11, 3, 2); d -= .0042*lump+.0016*noise(Q, 32, 3, 3)
ridge_ = 1-np.abs(np.sin(fibre*135+noise(Q, 14, 3, 4)*2.4)); ridge2 = 1-np.abs(np.sin(fibre*330+noise(Q, 26, 3, 5)*3)); body = np.clip(fw+torso*.7, 0, 1)*(1-.8*(w['hand_l']+w['hand_r'])); d -= body*(.0062*ridge_**2.2+.0030*ridge2**2.2-.0034) # cords and cracks that run with the limb
skn = lay('skin', Q, NR, 4.2).mean(1); d -= (skn-1)*.0011*(1-.6*head); knee = sum(np.exp(-(np.linalg.norm(P-J['calf'+s]-A(0, -.035, .01), axis=1)/.05)**2) for s in ('_l', '_r')); d -= knee*.009
# ================= bone: crown, cowl, shoulders, spine
BP = []; R1 = np.random.default_rng(8)
def branch(p, dv, L, r, curl, seed, twigs=2, **q):
    c_, pts, rr = horn(p, dv, L, r, curl, n=q.pop('n', 16), k=.012, seed=seed, rough=.24, root=q.pop('root', 1.9), flat=q.pop('flat', .62), tip=.0045, **q); BP.extend(c_); g = np.random.default_rng(seed+100)
    for t in range(twigs): i = int(len(pts)*g.uniform(.30, .75)); tv = norm(norm(dv)+g.normal(0, .75, 3)+A(0, .1, .35)); c2, _, _ = horn(pts[i], tv, L*g.uniform(.20, .36), rr[i]*.62, g.normal(0, .02, 3), n=7, k=.010, seed=seed+200+t, rough=.12, root=1.6, flat=.7, tip=.0018); BP.extend(c2)
    return pts
hd = lambda v: hr@np.asarray(v, float)
for i, (p, v, L, r, cu, tw) in enumerate((((.000, -.030, 1.735), (.02, .50, 1.), .150, .021, (0, .06, .03), 1), ((.042, -.052, 1.722), (.30, .20, 1.), .120, .016, (.03, .02, .03), 1), ((-.045, -.045, 1.722), (-.34, .25, 1.), .155, .018, (-.04, .03, .05), 2), ((.066, .010, 1.700), (.62, .75, .75), .165, .019, (.02, .02, .06), 2), ((-.066, .012, 1.700), (-.62, .75, .80), .215, .022, (-.02, .03, .07), 2), ((.030, .055, 1.728), (.18, 1., .55), .220, .023, (.02, -.01, .06), 2), ((-.030, .060, 1.722), (-.15, 1., .50), .240, .024, (-.03, 0, .05), 2), ((.070, .045, 1.650), (.70, 1., .10), .150, .017, (.03, 0, .04), 1), ((-.070, .045, 1.650), (-.65, 1., .15), .175, .019, (-.02, 0, .06), 1), ((.018, -.078, 1.708), (.10, -.10, 1.), .070, .011, (0, .01, .02), 0), ((-.022, -.076, 1.708), (-.12, -.05, 1.), .085, .012, (0, .02, .02), 0))): branch(hp(p), hd(v), L, r, hd(cu), 300+i, tw)
sh = {}
for s, g_ in (('_l', 1), ('_r', -1)):
    c0 = J['upperarm'+s]+A(g_*.012, .012, .058); sh[s] = c0; big = 1.25 if s == '_l' else .92; Rs = h.R['spine_03']
    for i, (o, v, L, r, cu) in enumerate((((-.030, .010, .030), (.15, .25, 1.), .165, .022, (.05, .02, 0)), ((.020, -.020, .020), (.75, -.15, .85), .150, .020, (.02, 0, .07)), ((.045, .035, -.010), (1., .45, .10), .140, .020, (0, .02, .05)), ((-.010, .065, .010), (.35, 1., .55), .185, .023, (.02, .03, .04)), ((.030, -.045, -.030), (.85, -.55, -.35), .105, .016, (.01, 0, -.04)), ((-.055, .055, .035), (-.15, .9, .75), .150, .020, (0, .03, .03)))): branch(c0+A(g_*o[0], o[1], o[2])*big, A(g_*v[0], v[1], v[2]), L*big, r*big, A(g_*cu[0], cu[1], cu[2]), 400+i+(50 if g_ > 0 else 0), 2 if big > 1 else 1)
    for i, (t, v, L) in enumerate(((.93, (.55, .8, .35), .070), (.97, (.9, .5, -.1), .055))): branch(J['upperarm'+s]+(J['lowerarm'+s]-J['upperarm'+s])*t+A(g_*.018, .022, 0), A(g_*v[0], v[1], v[2]), L, .012, A(0, 0, .03), 520+i+(9 if g_ > 0 else 0), 1, n=9)
bk = [h.at('spine_03', A(.055, .135, 1.40)*K), h.at('spine_03', A(.010, .150, 1.33)*K), h.at('spine_03', A(-.022, .140, 1.25)*K), h.at('spine_02', A(-.040, .120, 1.17)*K), h.at('spine_01', A(-.028, .110, 1.08)*K), h.at('spine_01', A(.004, .105, 1.02)*K)]; sg = cKDTree(h.V)
for i in range(len(bk)): _, k = sg.query(bk[i]); bk[i] = h.V[k]+vol.N[k]*.014
for i in range(len(bk)-1): BP.append(cone(bk[i], bk[i+1], .019*(1-.06*i), .016*(1-.06*i), .016, .62, norm(vol.N[sg.query(bk[i])[1]]))); [branch(bk[i]*(1-t)+bk[i+1]*t, norm(vol.N[sg.query(bk[i])[1]]+A(g__*.9, 0, .35)), .075-.007*i, .0105, A(0, 0, .03), 600+i*3+int(g__), 0, n=8) for t, g__ in ((.15, 1), (.6, -1))]
B = vol.empty(.09); vol.cones(B, BP, pad=.035); Bd = B.ravel()[vol.idx].copy()
def shell_(base, off, th): return np.abs(base-off)-th*.5
hx, hy, hz = HL.T; sk = noise(HL, 13, 4, 21); sk2 = noise(HL, 42, 3, 22)
flap = np.maximum(sm(1.500+.55*np.abs(np.abs(hx)-.072)+.030*sk-hz, -.004, .004)*0, 0); face_open = np.sqrt((hx/.056)**2+((hz-1.565)/.098)**2)+(hy+.055)*6.5*(hy > -.055)
low = np.where(hy < .030, 1.455+2.1*np.maximum(0, np.abs(np.abs(hx)-.070)-.004)+.045*(hx > 0)+.030*sk, 1.605+.03*sk) # the cowl reaches past the jaw on both sides, longer on his right
lin = np.minimum(sm(face_open+.22*sk+.10*np.sin(hx*85+2), .92, 1.0), sm(hz-low, -.003, .003)); hz_ = np.clip(head+neck, 0, 1); sl = np.arctan2(hx, hz-1.60)*2.6+hy*7.+.9*sk; sf = sl-np.floor(sl); slab = .017*sf*sm(1-sf, 0, .10); cow = shell_(sdf0+0*sk, .016+slab+.010*sk+.0050*sk2+.0032*np.abs(np.sin(hx*170+hy*60+sk*5)), .012); cow = np.maximum(cow, (.5-lin)*.02); cow = np.where(hz_ > .25, cow, .05)
jags = np.abs(np.sin(hx*70+sk*3)); cow = np.maximum(cow, np.where((hy < -.02) & (np.abs(hx) < .055) & (hz > 1.66), (1.672+.018*jags-hz)*1., -9))
def fuse(a, b, k): q = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-q*q*k*.25
Bd = fuse(Bd, cow, .016)
for s, g_ in (('_l', 1), ('_r', -1)): # a plate over each shoulder, eaten through with round holes
    big = 1.22 if s == '_l' else .90; q = (P-sh[s]-A(g_*.012, 0, -.028))/(A(.088, .092, .075)*big); r_ = np.linalg.norm(q, axis=1)+.20*noise(P, 17, 4, 23+g_); pl = shell_(sdf0, .017+.007*noise(P, 14, 3, 25), .012); hole = np.full(len(P), 9.)
    for o, rr in (((.052, -.052, .004), .0165), ((.074, -.004, -.018), .0145), ((.045, -.066, -.036), .0115), ((.060, .042, .0), .013), ((.066, -.040, -.046), .008)): hc = sh[s]+A(g_*o[0], o[1], o[2])*big; hole = np.minimum(hole, np.linalg.norm(P-hc, axis=1)-rr*big)
    pl = np.maximum(np.maximum(pl, (r_-1)*.05), -hole); Bd = fuse(Bd, pl, .018)
bn = noise(P, 24, 4, 26); Bd -= .0060*bn+.0042*np.abs(noise(P, 58, 3, 27))+.0022*noise(P, 130, 2, 28)-.0016
# ================= the face: dark, dried to the skull and drawn down to a point
F_ = [cone(hp((0, -.100, 1.600)), hp((0, -.122, 1.548)), .017*K, .0125*K, .018, .8, hd(X)), cone(hp((0, -.122, 1.548)), hp((0, -.118, 1.492)), .0125*K, .004*K, .012, .8, hd(X)), cone(hp((0, -.095, 1.560)), hp((0, -.100, 1.500)), .024*K, .008*K, .02), *[cone(hp((g*.045, -.082, 1.590)), hp((g*.016, -.105, 1.520)), .0085*K, .0050*K, .012) for g in (-1, 1)], *[cone(hp((g*.012, -.106, 1.622)), hp((g*.055, -.078, 1.634)), .0088*K, .0075*K, .010) for g in (-1, 1)]]
Fv = vol.empty(.09); vol.cones(Fv, F_, pad=.03); Fd = Fv.ravel()[vol.idx]; fz = head*sm(-HL[:, 1], .02, .06); q = np.maximum(.016-np.abs(d-Fd), 0)/.016; d = np.where(fz > .05, np.minimum(d, Fd+(1-np.clip(fz*3, 0, 1))*.05)-q*q*.004*fz, d)
for k, g_ in (('l', 1), ('r', -1)): e = np.linalg.norm((P-h.eyeP[k]-hd((0, -.006, -.002)))@hr/A(1.25, 1.1, .72), axis=1)-.0155*K; q = np.maximum(.012-np.abs(d+e), 0)/.012; d = np.where(head > .3, np.maximum(d, -e)+q*q*.003, d)
stri = np.abs(np.sin(HL[:, 0]*430+noise(HL, 30, 3, 31)*4)); d -= fz*(.0016*stri-.0008); gap = np.exp(-(np.linalg.norm((HL-A(0, -.112, 1.530))/A(.021, .02, .0045), axis=1))**4); d += fz*gap*.010
# ================= cloth wound round him: cowl and shawl, sash, bindings
Cd = np.full(len(P), .09, np.float32); cf = np.zeros(len(P), np.float32) # cf: where along the weave, for relief and colour
def wind(mask, off, th, coord, pitch, seed, lift=.004): # strips lying over one another, each edge standing up a little
    global Cd, cf
    u = coord/pitch+noise(Q, 9, 3, seed)*.55; f = u-np.floor(u); k_ = np.floor(u); torn = noise(np.stack([k_*3.1, coord*0, (P*A(1, 1, 0)).sum(1)*9+k_], 1), 1.0, 3, seed+1)*1.5; s_ = shell_(sdf0, off+lift*f+.0025*noise(Q, 40, 3, seed+2)-.0016*np.abs(np.sin(u*TAU*2.5)), th); s_ = np.maximum(s_, np.where(f < .05, .0025, -9)); s_ = np.maximum(s_, (.5-mask-.16*torn)*.03); nw = s_ < Cd; Cd = np.where(nw, s_, Cd); cf = np.where(nw, coord, cf)
for s, g_ in (('_l', 1), ('_r', -1)):
    a_, t_ = along(J['lowerarm'+s], J['hand'+s]); L_ = np.linalg.norm(J['hand'+s]-J['lowerarm'+s]); r_ = P-J['lowerarm'+s]; an = np.arctan2(r_@norm(np.cross(t_, Y)), r_@np.cross(t_, norm(np.cross(t_, Y)))); m = sm(a_, .30 if g_ > 0 else .42, .40 if g_ > 0 else .52)*sm(1.12-a_, 0, .08)*np.clip(w['lowerarm'+s]+w['hand'+s], 0, 1); wind(m, .0060, .0050, a_*L_+an*.017+.010*np.sin(an*2), .022, 41+g_, .006); wind(m*sm(noise(P, 9, 2, 43+g_), -.05, .1), .0120, .0055, a_*L_-an*.040+.012*np.sin(an*2+1), .034, 45+g_, .009)
    a_, t_ = along(J['calf'+s], J['foot'+s]); L_ = np.linalg.norm(J['foot'+s]-J['calf'+s]); r_ = P-J['calf'+s]; an = np.arctan2(r_[:, 0], r_[:, 1]); m = sm(a_, .16, .24)*sm(1.02-a_, 0, .07)*np.clip(w['calf'+s]+w['foot'+s], 0, 1); wind(m, .0070, .0055, a_*L_+an*.022+.014*np.sin(an*2), .027, 51+g_, .007); wind(m*sm(noise(P, 8, 2, 53+g_), -.12, .05), .0140, .0065, a_*L_-an*.055+.016*np.sin(an*2+2), .046, 55+g_, .012)
wa = P-J['pelvis']; an = np.arctan2(wa[:, 0], -wa[:, 1]); hipm = np.clip(torso+w['pelvis'], 0, 1); m = hipm*sm(wa[:, 2], -.030, .0)*sm(.165-wa[:, 2], 0, .03); wind(m, .010, .010, wa[:, 2]+.020*np.sin(an+.6)+.012*np.sin(an*2), .036, 61, .012); wind(hipm*sm(wa[:, 2], .0, .03)*sm(.12-wa[:, 2], 0, .03)*sm(noise(P, 7, 2, 62), -.1, .1), .025, .012, wa[:, 2]-.045*np.sin(an+2.), .055, 63, .012)
nk = P-J['neck_01']; co = nk@h.R['spine_03']; rad = np.hypot(co[:, 0], co[:, 1]+.02); shm = np.clip(w['spine_03']+w['clavicle_l']+w['clavicle_r']+neck+.6*head*(HL[:, 2] < 1.60)+.35*(w['upperarm_l']+w['upperarm_r']), 0, 1); front = sm(-co[:, 1], .02, .12); cape = shm*sm(co[:, 2], np.where(co[:, 1] > .02, -.42, -.105)+.03*noise(P, 12, 3, 70), np.where(co[:, 1] > .02, -.38, -.070)+.03*noise(P, 12, 3, 70))
fold = np.sin((co[:, 0]*.9+.9*np.abs(co[:, 1])*np.sign(co[:, 0])+.22*co[:, 2])*95+noise(P, 9, 3, 71)*3.2)*.6+np.sin((co[:, 0]+.35*co[:, 2])*210+noise(P, 16, 3, 72)*3)*.4; cp = shell_(sdf0, .021+.0110*fold+.009*noise(P, 9, 3, 73), .012); cp = np.maximum(cp, (.5-cape)*.05); nw = cp < Cd; Cd = np.where(nw, cp, Cd); cf = np.where(nw, co[:, 0]*.6+co[:, 2]*.2, cf)
hood = shell_(sdf0, .036+.010*noise(HL, 11, 3, 75)+.006*np.sin((np.arctan2(hx, hy)*7+hz*30+sk*4)), .012); hood = np.maximum(hood, (.5-np.minimum(sm(np.where(hy < .0, face_open*.86, 2), .95, 1.02), sm(1.665+.02*sk-hz, 0, .01))*(hz_ > .25))*.05); nw = hood < Cd; Cd = np.where(nw, hood, Cd); cf = np.where(nw, hx, cf)
for i in range(4): # and rolls of it, slung round the neck
    zc = .050-.032*i; rr = .088+.024*i; an_ = np.arctan2(co[:, 0], -co[:, 1]); rl = np.hypot(np.hypot(co[:, 0]*.92, co[:, 1]+.012)-rr-.010*np.sin(an_*3+i), co[:, 2]-zc+.075*sm(np.cos(an_), -.2, 1.)*(.6+.25*i)+.008*np.sin(an_*5+i*2))-(.024-.0030*i)*(1+.45*noise(P, 14, 3, 80+i)); rl = np.where((shm > .02) & (sdf0 < .055), rl, .05); th2 = np.arctan2(co[:, 2]-zc, np.hypot(co[:, 0], co[:, 1])-rr); rl -= .0034*np.abs(np.sin(th2*3.5+an_*2.2+noise(P, 12, 2, 86+i)*3)); nw = rl < Cd; Cd = np.where(nw, rl, Cd); cf = np.where(nw, an_*.09, cf)
Cd = np.maximum(Cd, -(d+.0005)*0-9); CP = [] # cords, buckle, ring, and threads that hang
def cord(pts, r, k=.002, tw=0): CP.extend([cone(pts[i], pts[i+1], r, r, k) for i in range(len(pts)-1)])
pv = J['pelvis']; 
for i in range(5): t = np.linspace(0, TAU, 70); q0 = pv+np.stack([np.sin(t)*.30, -np.cos(t)*.26, .055-.016*i+.030*np.sin(t+i*1.3)+.010*np.sin(t*3+i)], -1); dd, ii = sg.query(q0); cord(h.V[ii]+vol.N[ii]*(.036+.004*(i % 3)), .0042+.0016*(i % 2))
gm = R1
for i in range(420): # loose threads
    k = gm.choice(['calf_l', 'calf_r', 'lowerarm_l', 'lowerarm_r', 'pelvis', 'spine_03']); a_, b_ = J[k], (Tl[k] if k != 'pelvis' else J['spine_01']); p0 = a_+(b_-a_)*gm.uniform(.25, 1.)+gm.normal(0, 1, 3)*.12; _, ii = sg.query(p0); p0 = h.V[ii]+vol.N[ii]*.012; L_ = gm.uniform(.04, .20); sd = norm(vol.N[ii]*[1, 1, 0]+gm.normal(0, .4, 3)); t = np.linspace(0, 1, 7)[:, None]; cord(p0+sd*(.028*np.sin(t*2.2))+A(0, 0, -1)*(L_*t**1.4)+gm.normal(0, .002, (7, 3)), gm.uniform(.0012, .0030), .0015)
CV = vol.empty(.09); vol.cones(CV, CP, pad=.02); Cd = fuse(Cd, CV.ravel()[vol.idx], .003); Cd = np.maximum(Cd, np.where((head > .3) & (HL[:, 1] < -.02) & (HL[:, 2] > 1.47), .02, -9))
# ================= claws
KP = []
for s in 'lr':
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'): t0, t1 = J[f'{f}_03_{s}'], Tl[f'{f}_03_{s}']; dv = norm(t1-t0); c_, _, _ = horn(t1-dv*.016, dv, .062 if f != 'thumb' else .048, .0062, norm(A(0, 0, -1)-dv)*.012, n=9, k=.002, seed=ord(f[0]), root=1.25, rough=.05, tip=.0007, flat=.75); KP += c_
    for i in range(5): tp = J['ball_'+s]; g_ = 1 if s == 'l' else -1; fd_ = norm((Tl['ball_'+s]-J['ball_'+s])*[1, 1, 0]); sd = A(-fd_[1], fd_[0], 0)*-g_; tip = tp+fd_*(.075-.006*i-(.004*i*i*.5))*K+sd*(-.026+.0155*i)*K*g_*g_; _, ii = sg.query(tip); KP += horn(h.V[ii]-fd_*.004, fd_+A(0, 0, -.15), .020-.002*i, .0052-.0005*i, A(0, 0, -.006), n=5, k=.001, seed=i, root=1.1, tip=.0008)[0]
# ================= surfaces out of volumes
def out_of(dist, base=.09): V_ = np.full(vol.n, base, np.float32); V_.ravel()[vol.idx] = dist; return V_
d = np.minimum(d, .09); G = vol.D; G.ravel()[vol.idx] = d; Vf, Tf = clean(*vol.mesh(G)); Vf = relax(Vf, Tf, 1, .3); del G
bg = B; m = bg.ravel(); m[vol.idx] = np.minimum(np.where(np.isfinite(Bd), Bd, .09), m[vol.idx]*0+Bd); Vb, Tb = clean(*vol.mesh(bg), 260); Vb = relax(Vb, Tb, 1, .3); del bg
Vc, Tc = clean(*vol.mesh(out_of(Cd)), 120); Vc = relax(Vc, Tc, 1, .3); kv = vol.empty(.05); vol.cones(kv, KP, pad=.012); Vk, Tk = vol.mesh(kv); del kv; print('points: flesh', len(Vf), 'bone', len(Vb), 'cloth', len(Vc))
st = 1 if len(P) < 5e6 else 2; tr = cKDTree(P[::st])
def info(V): _, i = tr.query(V, workers=-1); return i*st
C3 = lambda *c: np.float32([c]); mix = lambda a, b_, t: a*(1-t[:, None])+b_*t[:, None]
N = normals(Vf, Tf); I = info(Vf); q = Q[I]; t1 = lay('skin', q, NR[I], 4.2); t2 = lay('skin', q[:, [1, 0, 2]], NR[I][:, [1, 0, 2]], 1.7); n1, n2, n3 = noise(q, 6, 4, 90), noise(q, 21, 4, 91), noise(q, 80, 3, 92); r1 = ridge_[I]*body[I]
g1 = t1.mean(1, keepdims=True); t1 = g1+(t1-g1)*.45; t2 = t2.mean(1, keepdims=True)+(t2-t2.mean(1, keepdims=True))*.3; col = C3(.300, .248, .205)*np.clip(t1, .16, 2.4)**.75*(.45+.55*np.clip(t2.mean(1, keepdims=True), .3, 2.)); col = mix(col, col*C3(1.55, 1.50, 1.36), sm(r1, .50, 1.)*.75); col = mix(col, col*C3(.20, .165, .17), sm(.50-r1, 0, .42)*body[I]*.85)
chest = np.exp(-(np.linalg.norm((q-A(.01, -.11, 1.26))/A(.075, .10, .15), axis=1))**2)*np.clip(torso[I], 0, 1); col = mix(col, C3(.085, .050, .125)*t1, np.clip(chest*1.15+.25*n2*chest, 0, 1)); col = mix(col, C3(.215, .120, .115)*t1, np.clip(knee[I]*.8+(w['hand_l']+w['hand_r']+w['foot_l']+w['foot_r']+w['ball_l']+w['ball_r'])[I]*.35+.3*sm(n1, .1, .5), 0, .75)); col = mix(col, C3(.045, .026, .055)*np.clip(t1, .3, 2)*(1+.6*stri[I])[:, None], np.clip(fz[I]*1.4, 0, 1)); col = mix(col, C3(.055, .042, .034), sm(noise(q, 10, 4, 93)+1.1*(1-sm(Vf[:, 2], 0, .28)), .30, .95)*.7)
rough = np.clip(.70+.10*n2-.12*(t1.mean(1)-1)-.16*fz[I]-.10*chest, .30, .95); put('flesh', Vf, Tf, np.clip(col, .003, 1), np.stack([rough, 0*rough, .10+.25*fz[I]+.2*chest], 1), 'flesh', fibre[I])
qb = Vb; b1, b2, b3 = noise(qb, 11, 4, 1), noise(qb, 46, 4, 2), noise(qb, 170, 3, 3); Nb = normals(Vb, Tb); tb = lay('skin', qb, Nb, 3.4); hl = info(Vb); cw = np.clip(1-np.maximum(cow[hl], 0)/.012, 0, 1)*np.clip(hz_[hl]*2, 0, 1); tb = tb.mean(1, keepdims=True)+(tb-tb.mean(1, keepdims=True))*.3; cb = C3(.440, .355, .245)*(1+.30*b1+.30*b2+.15*b3)[:, None]*np.clip(tb.mean(1, keepdims=True), .25, 1.7)**.8; cb = mix(cb, C3(.115, .092, .100)*np.clip(tb, .25, 2.2), np.clip(cw*1.1-.15+.3*b1, 0, 1)*.92); cb = mix(cb, C3(.060, .042, .034), sm(b1+.7*b2, .02, .45)*.85)
put('bone', Vb, Tb, np.clip(cb, .003, 1), np.stack([np.clip(.66+.12*b2, .35, .95), 0*b1, .04+0*b1], 1), 'bone')
Nc = normals(Vc, Tc); ic = info(Vc); tc_ = lay('cloth', Vc*A(1, 1, 1), Nc, 2.3); c1, c2 = noise(Vc, 7, 4, 5), noise(Vc, 30, 4, 6); leg = np.clip((w['calf_l']+w['calf_r']+w['foot_l']+w['foot_r']+w['lowerarm_l']+w['lowerarm_r']+w['hand_l']+w['hand_r'])[ic], 0, 1); cc = mix(np.tile(C3(.034, .031, .040), (len(Vc), 1)), C3(.072, .054, .040), np.clip(leg+.3*c1, 0, 1)); waist = np.exp(-((Vc[:, 2]-pv[2]-.04)/.08)**2)*(1-leg); cc = mix(cc, C3(.075, .050, .034), waist*.65)*np.clip(tc_, .12, 3.2)**1.0*(1+.35*c2)[:, None]; cc = mix(cc, C3(.13, .108, .085), sm(noise(Vc, 60, 3, 7), .18, .4)*.35)
put('cloth', Vc, Tc, np.clip(cc, .002, 1), np.tile([[.93, 0, 0]], (len(Vc), 1)), 'cloth'); nkk = noise(Vk, 90, 3, 1); put('claw', Vk, Tk, np.clip(C3(.030, .022, .022)*(1+.8*nkk)[:, None], .002, 1), np.stack([np.clip(.34+.2*nkk, .15, .8), 0*nkk, .3+0*nkk], 1), 'bone')
# ================= the skirt: long strips of it, frayed to threads
def strip(ang, wd, L_, top, out_, seed, layer, tone):
    r = np.random.default_rng(seed); nu, nv = int(wd/.0021), int(L_/.0042); u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij'); f1 = noise(np.stack([u.ravel()*wd*9, v.ravel()*L_*.8, 0*u.ravel()+seed], 1), 2.2, 3, seed).reshape(u.shape); f2 = noise(np.stack([u.ravel()*wd*30, v.ravel()*L_*1.3, 0*u.ravel()+seed], 1), 2., 3, seed+1).reshape(u.shape)
    a = ang+u*wd/.36*(1+.10*v)+.10*f1*v; base = pv+np.stack([np.sin(a)*.5, -np.cos(a)*.5, np.zeros_like(a)+top], -1); leg = .050*np.exp(-((v-.55)/.35)**2)*np.abs(np.sin(a))
    rx, ry = .178+out_*v+leg, .150+out_*1.05*v+.035*np.sin(v*PI)*(np.cos(a) > 0)*np.abs(np.sin(a)); rr = layer*.009+.026*f1*(.25+v)+.012*f2*(.4+.6*v)+.0035*np.sin(u*wd*330+f1*5); p = pv+np.stack([np.sin(a)*(rx+rr), -np.cos(a)*(ry+rr)+.012, top-L_*v+.012*f1], -1); p[..., 0] += .030*np.sin(v*3+seed)*v
    col_ = np.arange(nu); e = noise(np.stack([col_*.045, 0*col_, 0*col_+seed*3.], 1), 1., 3, seed+2)*.42+r.normal(0, .055, nu)*(r.random(nu) < .7)-.10*np.abs(np.linspace(-1, 1, nu))**3; end = np.clip(.80+e, .30, 1.)[:, None]; side = 1-.10*np.abs(noise(np.stack([v[0]*L_*22, 0*v[0], 0*v[0]+seed], 1), 1., 3, seed+3))-.05*r.random(nv); sd2 = 1-.10*np.abs(noise(np.stack([v[0]*L_*22, 0*v[0], 0*v[0]+seed+9], 1), 1., 3, seed+4))-.05*r.random(nv)
    gone = (v > end) | (u > side[None]) | (u < -sd2[None]) | ((noise(np.stack([u.ravel()*wd*16, v.ravel()*L_*6, 0*u.ravel()+seed], 1), 2., 3, seed+6).reshape(u.shape) > .40) & (v > .15)); th_ = (r.random(nu) < .30)[:, None] & (v > end) & (v < end+r.uniform(.01, .09, nu)[:, None]); gone &= ~th_
    ii = lambda i, j: i*nv+j; I_, J_ = np.meshgrid(np.arange(nu-1), np.arange(nv-1), indexing='ij'); I_, J_ = I_.ravel(), J_.ravel(); qd = np.stack([ii(I_, J_), ii(I_+1, J_), ii(I_+1, J_+1), ii(I_, J_+1)], 1); qd = qd[~gone.ravel()[qd].any(1)]; T3 = np.r_[qd[:, [0, 1, 2]], qd[:, [0, 2, 3]]]; p = p.reshape(-1, 3); dd, i2 = sg.query(p, k=3); nn = norm(vol.N[i2].mean(1)); dp = ((p-h.V[i2].mean(1))*nn).sum(1); p = p+nn*np.maximum(0, .012+.006*layer-dp)[:, None]*(dd[:, :1] < .12)
    us = np.unique(T3); re = np.full(len(p), -1); re[us] = np.arange(len(us)); uu, vv_ = u.ravel()[us], v.ravel()[us]; p, T3 = p[us], re[T3]; n0 = normals(p, T3); tx = TX['cloth']; hh = tx.shape[0]; ct = tx[((vv_*L_*2.6+seed*.37)*hh).astype(int) % hh, ((uu*wd*1.35+seed*.61)*hh).astype(int) % hh]; m1 = noise(p, 9, 4, seed)
    cc = C3(*tone)*np.clip(ct, .10, 3.5)*(1+.35*m1)[:, None]*(1-.25*sm(vv_, .6, 1))[:, None]; cc = mix(cc, C3(.085, .066, .050)*np.clip(ct, .3, 2), sm(vv_+.4*m1, .62, 1.1)*.6); VV = np.r_[p+n0*.0011, p-n0*.0011]; put(f'strip{seed}', VV, np.r_[T3, T3[:, ::-1]+len(p)], np.clip(np.r_[cc, cc*.6], .002, 1), np.tile([[.95, 0, 0]], (len(VV), 1)), 'cloth'); return VV
SK = [(-2.95, .150, .74, .020, .10, 1, 0, 1), (2.55, .160, .80, .025, .11, 2, 0, 0), (-2.25, .150, .70, .020, .10, 3, 0, 0), (1.95, .140, .72, .020, .10, 4, 0, 1), (-1.65, .130, .60, .020, .09, 5, 0, 1), (1.40, .120, .66, .020, .09, 6, 1, 0), (.95, .100, .58, .020, .08, 7, 1, 1), (-1.15, .095, .50, .020, .08, 8, 1, 0), (.10, .078, .78, .030, .05, 9, 1, 1), (.34, .060, .66, .035, .06, 10, 2, 0), (-.16, .050, .60, .030, .05, 11, 2, 0), (.62, .058, .52, .030, .07, 12, 2, 1), (-.95, .050, .44, .030, .08, 13, 2, 1), (2.95, .090, .62, .035, .09, 14, 1, 1), (-2.6, .080, .52, .035, .09, 15, 1, 0), (1.7, .070, .46, .035, .09, 16, 2, 0), (-1.95, .060, .42, .035, .09, 17, 2, 1)]
for a_, wd, L_, tp, o_, sd, ly, tn in SK: strip(a_, wd, L_*1.06, tp, o_, sd, ly, ((.040, .036, .046), (.064, .052, .046))[tn])
# ================= what looks out of him
for k in 'rl':
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=24, radius=.0072*K, location=tuple(h.eyeP[k]+hd((0, -.004, -.002)))); e = bpy.context.object; mt = bpy.data.materials.new('void'); mt.use_nodes = True; b = mt.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = (.34, .10, 1, 1); b.inputs['Emission Strength'].default_value = 60; e.data.materials.append(mt); [setattr(p, 'use_smooth', True) for p in e.data.polygons]; l = bpy.data.lights.new('e', 'POINT'); l.energy = .22; l.color = (.40, .16, 1); l.shadow_soft_size = .004; lo = bpy.data.objects.new('e', l); bpy.context.scene.collection.objects.link(lo); lo.location = h.eyeP[k]+hd((0, -.028, -.002))
s_ = .6 if RES > .0035 else 1.; vw = [('front', (-.9, -6.1, 1.0), (0, .02, 1.10), 84, (int(1200*s_), int(1600*s_))), ('head', tuple(J['head']+A(-.55, -1.25, .10)), tuple(J['head']+A(.0, .02, .02)), 66, (int(1200*s_),)*2)]
if '--back' in sys.argv: vw += [('side', (-6.2, .05, 1.15), (0, .05, 1.05), 76, (int(1200*s_), int(1600*s_))), ('back', (0, 6.2, 1.25), (0, .02, 1.05), 76, (int(1200*s_), int(1600*s_)))]
studio(OUT, vw, spp=SPP)
