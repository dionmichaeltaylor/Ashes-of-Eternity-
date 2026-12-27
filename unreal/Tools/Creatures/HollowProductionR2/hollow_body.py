# R2 staged variant from 87c1f60695d481f991489735aad3b6439beb3d6a; never run as production import.
import os, sys
from pathlib import Path
if not os.environ.get("AOE_HOLLOW_R2_EXPORT") or not os.environ.get("HOLLOW"):
    raise RuntimeError("Use the isolated R2 runner; candidate paths required.")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(1, str(Path(__file__).resolve().parent.parent.parent / "Art"))
"""Stage 1: his starved body, the bindings on his arms and legs, the sash, the claws.
   python3 hollow_body.py [voxel mm]"""
from hollow_pose import *
RES = float(sys.argv[1])/1000 if len(sys.argv) > 1 else .004; SURF = os.environ.get('SURF', '/home/claude/surf')+'/'; TX = {k: np.load(SURF+k+'.npy') for k in ('skin', 'cloth')}
def lay(n, P, N, s): # a surface laid on from three sides, sampled between its pixels
    im = TX[n]; hh = im.shape[0]; k = np.abs(N)**5; k /= k.sum(1, keepdims=True)+1e-6; r = np.zeros((len(P), 3), np.float32)
    for a, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))):
        u, v = P[:, i]*s*hh, -P[:, j]*s*hh; u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = (u-u0)[:, None], (v-v0)[:, None]; g = lambda y, x: im[y % hh, x % hh]
        r += ((g(v0, u0)*(1-fu)+g(v0, u0+1)*fu)*(1-fv)+(g(v0+1, u0)*(1-fu)+g(v0+1, u0+1)*fu)*fv)*k[:, a:a+1]
    return r
h = Human({M+'caucasian-male-old': 1, M+'universal-male-old-minmuscle-minweight': .55, M+'universal-male-old-averagemuscle-minweight': .55, 'torso/torso-vshape-incr': .7, 'torso/measure-shoulder-dist-incr': 1., 'torso/torso-scale-vert-incr': .5, 'neck/neck-scale-vert-incr': .8, 'head/head-fat-decr': 1., 'head/head-scale-vert-decr': .5, 'head/head-scale-horiz-decr': .9, 'head/head-scale-depth-decr': .5, 'stomach/stomach-tone-incr': .6}).subdivide(2)
h = man(); hr, hp = h.hr, h.hp; rest, W = (h.rest/K).astype(np.float32), h.W; ix = {b: i for i, b in enumerate(h.names)}; J, Tl = h.J, h.Tl
vol = Volume(h.V, h.T, RES, pad=.06, deep=.03); P, D, d = vol.P, vol.D, vol.d.copy(); Q = vol.carry(rest); NR = vol.carry(vol.N); w = {b: vol.carry(W[:, i]) for b, i in ix.items()}; x, y, z = Q.T
torso = w['spine_01']+w['spine_02']+w['spine_03']; head, neck = w['head'], w['neck_01']; sdf0 = vol.d; HL = h.hl(P); hd = h.hd; sg = cKDTree(h.V)
# ================= the body: starved, and gone to something like bark
def along(a, b): t = norm(b-a); return ((P-a)@t)/np.linalg.norm(b-a), t
fibre = np.zeros(len(P), np.float32); fw = np.zeros(len(P), np.float32)
for b in ('upperarm', 'lowerarm', 'thigh', 'calf'):
    for s in '_l', '_r':
        a_, t_ = along(J[b+s], Tl[b+s]); r_ = P-J[b+s]-np.outer((P-J[b+s])@t_, t_); u = norm(np.cross(t_, Y)); v = np.cross(t_, u); an = np.arctan2(r_@u, r_@v); ww = w[b+s]; fibre += ww*(an*.050+.010*noise(np.stack([a_*2.2, an*.8, a_*0+len(b)], 1), 2.2, 3, 3)*4+.004*np.sin(a_*9)); fw += ww
fibre += torso*(x*.75+.35*np.abs(z-1.2)*np.sign(x))+(head+neck)*x
c = z-.46*y-.95*np.maximum(0, .085-np.abs(x))*sm(-y, -.02, .05); band = np.abs((c-1.035)/.0315-np.round((c-1.035)/.0315))*.0315; cage = torso*sm(c, 1.035, 1.075)*sm(1.36-c, 0, .06)*sm(np.abs(x), .020, .045)
d -= cage*(.0040*np.exp(-(band/.0078)**2)-.0032); lump = noise(Q, 11, 3, 2); d -= .0042*lump+.0016*noise(Q, 32, 3, 3)
ridge_ = 1-np.abs(np.sin(fibre*135+noise(Q, 14, 3, 4)*2.4)); ridge2 = 1-np.abs(np.sin(fibre*330+noise(Q, 26, 3, 5)*3)); body = np.clip(fw+torso*.7, 0, 1)*(1-.8*(w['hand_l']+w['hand_r'])); d -= body*(.0036*ridge_**2.2+.0014*ridge2**2.2-.0018) # cords and cracks that run with the limb

# ================= the face: dried to the skull and nearly lost in the dark of the mask
fz = head*sm(-HL[:, 1], .02, .06); stri = np.abs(np.sin(HL[:, 0]*430+noise(HL, 30, 3, 31)*4)); d += fz*(.0022-.0008*stri)
for k, g_ in (('l', 1), ('r', -1)): e = np.linalg.norm((P-h.eyeP[k]-hd((0, -.004, -.001)))@hr/A(1.25, 1.1, .80), axis=1)-.0150*K; q = np.maximum(.012-np.abs(d+e), 0)/.012; d = np.where(head > .3, np.maximum(d, -e)+q*q*.003, d); ck_ = np.exp(-(np.linalg.norm((HL-A(g_*.038, -.128, 1.655))/A(.016, .03, .020), axis=1))**2); d += fz*ck_*.008 # sunken cheeks
gap = np.exp(-(np.linalg.norm((HL-A(0, -.150, 1.636))/A(.022, .03, .0085), axis=1))**4); d = np.maximum(d, np.where(gap*head > .37, .004, -9)); teeth = np.zeros(0)
def shell_(base, off, th): return np.abs(base-off)-th*.5
def fuse(a, b, k): q = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-q*q*k*.25
# ================= cloth wound round him: cowl and shawl, sash, bindings
Cd = np.full(len(P), .09, np.float32); cf = np.zeros(len(P), np.float32) # cf: where along the weave, for relief and colour
def wind(mask, off, th, coord, pitch, seed, lift=.004): # strips lying over one another, each edge standing up a little
    global Cd, cf
    u = coord/pitch+noise(Q, 9, 3, seed)*.55; f = u-np.floor(u); k_ = np.floor(u); torn = noise(np.stack([k_*3.1, coord*0, (P*A(1, 1, 0)).sum(1)*9+k_], 1), 1.0, 3, seed+1)*1.5; s_ = shell_(sdf0, off+lift*f+.0025*noise(Q, 40, 3, seed+2)-.0016*np.abs(np.sin(u*TAU*2.5)), th); s_ = np.maximum(s_, np.where(f < .05, .0025, -9)); s_ = np.maximum(s_, (.5-mask-.16*torn)*.03); nw = s_ < Cd; Cd = np.where(nw, s_, Cd); cf = np.where(nw, coord, cf)
for s, g_ in (('_l', 1), ('_r', -1)):
    a_, t_ = along(J['lowerarm'+s], J['hand'+s]); L_ = np.linalg.norm(J['hand'+s]-J['lowerarm'+s]); r_ = P-J['lowerarm'+s]; an = np.arctan2(r_@norm(np.cross(t_, Y)), r_@np.cross(t_, norm(np.cross(t_, Y)))); m = sm(a_, .30 if g_ > 0 else .42, .40 if g_ > 0 else .52)*sm(1.12-a_, 0, .08)*np.clip(w['lowerarm'+s]+w['hand'+s], 0, 1); wind(m, .0060, .0050, a_*L_+an*.017+.010*np.sin(an*2), .022, 41+g_, .006); wind(m*sm(noise(P, 9, 2, 43+g_), -.05, .1), .0120, .0055, a_*L_-an*.040+.012*np.sin(an*2+1), .034, 45+g_, .009)
    a_, t_ = along(J['calf'+s], J['foot'+s]); L_ = np.linalg.norm(J['foot'+s]-J['calf'+s]); r_ = P-J['calf'+s]; an = np.arctan2(r_[:, 0], r_[:, 1]); m = sm(a_, .16, .24)*sm(1.02-a_, 0, .07)*np.clip(w['calf'+s]+w['foot'+s], 0, 1); wind(m, .0070, .0055, a_*L_+an*.022+.014*np.sin(an*2), .027, 51+g_, .007); wind(m*sm(noise(P, 8, 2, 53+g_), -.12, .05), .0140, .0065, a_*L_-an*.055+.016*np.sin(an*2+2), .046, 55+g_, .012)
wa = P-J['pelvis']; an = np.arctan2(wa[:, 0], -wa[:, 1]); hipm = np.clip(torso+w['pelvis'], 0, 1); m = hipm*sm(wa[:, 2], -.030, .0)*sm(.165-wa[:, 2], 0, .03); wind(m, .010, .010, wa[:, 2]+.020*np.sin(an+.6)+.012*np.sin(an*2), .036, 61, .012); wind(hipm*sm(wa[:, 2], .0, .03)*sm(.12-wa[:, 2], 0, .03)*sm(noise(P, 7, 2, 62), -.1, .1), .025, .012, wa[:, 2]-.045*np.sin(an+2.), .055, 63, .012)

CP = []; R1 = np.random.default_rng(8)
def cord(pts, r, k=.002, tw=0): CP.extend([cone(pts[i], pts[i+1], r, r, k) for i in range(len(pts)-1)])
pv = J['pelvis']; 
for i in range(5): t = np.linspace(0, TAU, 70); q0 = pv+np.stack([np.sin(t)*.30, -np.cos(t)*.26, .055-.016*i+.030*np.sin(t+i*1.3)+.010*np.sin(t*3+i)], -1); dd, ii = sg.query(q0); cord(h.V[ii]+vol.N[ii]*(.036+.004*(i % 3)), .0042+.0016*(i % 2))
gm = R1
for i in range(420): # loose threads
    k = gm.choice(['calf_l', 'calf_r', 'lowerarm_l', 'lowerarm_r', 'pelvis', 'spine_03']); a_, b_ = J[k], (Tl[k] if k != 'pelvis' else J['spine_01']); p0 = a_+(b_-a_)*gm.uniform(.25, 1.)+gm.normal(0, 1, 3)*.12; _, ii = sg.query(p0); p0 = h.V[ii]+vol.N[ii]*.012; L_ = gm.uniform(.04, .20); sd = norm(vol.N[ii]*[1, 1, 0]+gm.normal(0, .4, 3)); t = np.linspace(0, 1, 7)[:, None]; cord(p0+sd*(.028*np.sin(t*2.2))+A(0, 0, -1)*(L_*t**1.4)+gm.normal(0, .002, (7, 3)), gm.uniform(.0012, .0030), .0015)
CV = vol.empty(.09); vol.cones(CV, CP, pad=.02); Cd = fuse(Cd, CV.ravel()[vol.idx], .003); 
# ================= claws
KP = []
for s in 'lr':
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'): t0, t1 = J[f'{f}_03_{s}'], Tl[f'{f}_03_{s}']; dv = norm(t1-t0); c_, _, _ = horn(t1-dv*.016, dv, .062 if f != 'thumb' else .048, .0062, norm(A(0, 0, -1)-dv)*.012, n=9, k=.002, seed=ord(f[0]), root=1.25, rough=.05, tip=.0007, flat=.75); KP += c_
    for i in range(5): tp = J['ball_'+s]; g_ = 1 if s == 'l' else -1; fd_ = norm((Tl['ball_'+s]-J['ball_'+s])*[1, 1, 0]); sd = A(-fd_[1], fd_[0], 0)*-g_; tip = tp+fd_*(.075-.006*i-(.004*i*i*.5))*K+sd*(-.026+.0155*i)*K*g_*g_; _, ii = sg.query(tip); KP += horn(h.V[ii]-fd_*.004, fd_+A(0, 0, -.15), .020-.002*i, .0052-.0005*i, A(0, 0, -.006), n=5, k=.001, seed=i, root=1.1, tip=.0008)[0]
# ================= surfaces out of volumes
def out_of(dist, base=.09): V_ = np.full(vol.n, base, np.float32); V_.ravel()[vol.idx] = dist; return V_
d = np.minimum(d, .09); G = vol.D; G.ravel()[vol.idx] = d; Vf, Tf = clean(*vol.mesh(G)); Vf = relax(Vf, Tf, 1, .3); del G
Vc, Tc = clean(*vol.mesh(out_of(Cd)), 120); Vc = relax(Vc, Tc, 1, .3); kv = vol.empty(.05); vol.cones(kv, KP, pad=.012); Vk, Tk = vol.mesh(kv); del kv; print('points: flesh', len(Vf), 'cloth', len(Vc))
st = 1 if len(P) < 5e6 else 2; tr = cKDTree(P[::st])
def info(V): _, i = tr.query(V, workers=-1); return i*st
C3 = lambda *c: np.float32([c]); mix = lambda a, b_, t: a*(1-t[:, None])+b_*t[:, None]
N = normals(Vf, Tf); I = info(Vf); q = Q[I]; t1 = lay('skin', q, NR[I], 4.2).mean(1, keepdims=True); t2 = lay('skin', q[:, [1, 0, 2]], NR[I][:, [1, 0, 2]], 1.7).mean(1, keepdims=True); n1, n2, n3 = noise(q, 6, 4, 90), noise(q, 21, 4, 91), noise(q, 80, 3, 92); r1 = ridge_[I]*body[I]
# ash-grey, dried like stone; pale where it is stretched, sooty where it folds, bruised dark at the ends of him
col = C3(.232, .214, .198)*np.clip(t1, .25, 1.9)**.62*(.55+.45*np.clip(t2, .4, 1.7)); col = mix(col, C3(.200, .160, .138)*np.clip(t1, .4, 1.6), sm(n1+.4*n2, -.05, .55)*.45); col = mix(col, col*C3(1.50, 1.47, 1.40), sm(r1, .50, 1.)*.70); col = mix(col, col*C3(.20, .18, .18), sm(.50-r1, 0, .42)*body[I]*.48)
chest = np.exp(-(np.linalg.norm((q-A(.01, -.13, 1.36))/A(.070, .10, .13), axis=1))**2)*np.clip(torso[I], 0, 1); col = mix(col, C3(.074, .054, .082)*t1, np.clip(chest*.80+.3*n2*chest, 0, 1)); far_ = np.clip((w['hand_l']+w['hand_r']+w['foot_l']+w['foot_r']+w['ball_l']+w['ball_r']+.7*w['lowerarm_l']+.7*w['lowerarm_r'])[I]+sum(w[b] for b in w if b[:3] in ('ind', 'mid', 'rin', 'pin', 'thu'))[I], 0, 1); col = mix(col, C3(.085, .068, .068)*np.clip(t1, .4, 1.7), np.clip(far_*.75+.30*n1, 0, 1)*.8); col = mix(col, C3(.145, .110, .102)*np.clip(t1, .65, 1.35)*(1+.15*stri[I])[:, None], np.clip(fz[I]*1.1, 0, 1)*.60); soot = sm(noise(q, 10, 4, 93)+1.0*(1-sm(Vf[:, 2], 0, .30)), .30, .95); col = mix(col, C3(.075, .059, .049), soot*.45)
vein = np.exp(-(np.abs(noise(q, 12, 2, 97))/.020)**2)*sm(chest*1.6+.5*far_+.15*n1, .12, .5)*(1-fz[I]); col = mix(col, C3(.040, .026, .046), vein*.6)
rough = np.clip(.80+.10*n2-.10*(t1[:, 0]-1)-.12*vein, .40, .97); ao = np.clip(.35+.65*sm(r1, .02, .45), 0, 1)*body[I]+(1-body[I]); np.savez(OUTD+'body.npz', V=Vf, T=Tf, col=np.clip(col, .003, 1).astype(np.float32), rough=rough.astype(np.float32), ao=np.clip(ao, .2, 1).astype(np.float32), fib=fibre[I].astype(np.float32))
Nc = normals(Vc, Tc); ic = info(Vc); tc_ = lay('cloth', Vc, Nc, 2.3).mean(1, keepdims=True); c1, c2 = noise(Vc, 7, 4, 5), noise(Vc, 30, 4, 6); leg = np.clip((w['calf_l']+w['calf_r']+w['foot_l']+w['foot_r']+w['lowerarm_l']+w['lowerarm_r']+w['hand_l']+w['hand_r'])[ic], 0, 1)
cc = mix(np.tile(C3(.040, .036, .040), (len(Vc), 1)), C3(.084, .068, .054), np.clip(.8*leg+.4*c1, 0, 1)); cc = cc*np.clip(tc_, .15, 2.8)*(1+.40*c2)[:, None]; cc = mix(cc, C3(.150, .132, .112), sm(noise(Vc, 60, 3, 7), .18, .4)*.35); np.savez(OUTD+'wrap.npz', V=Vc, T=Tc, col=np.clip(cc, .002, 1).astype(np.float32), rough=np.full(len(Vc), .94, np.float32), ao=np.ones(len(Vc), np.float32))
nkk = noise(Vk, 90, 3, 1); np.savez(OUTD+'claw.npz', V=Vk, T=Tk, col=np.clip(C3(.115, .087, .062)*(1+.28*nkk)[:, None], .002, 1).astype(np.float32), rough=np.clip(.45+.2*nkk, .2, .8).astype(np.float32), ao=np.ones(len(Vk), np.float32))
