"""The Ashen Hollow, third sculpt, stage 1: a starved human body whose muscles, tendons and bones can be read, and a real face.
   HOLLOW=/home/claude/hollow3 python3 hollow3_body.py [body|head ...]
Drawn by hand over the same CC0 body: every strand below is a named muscle, tendon or bone, laid between two places on his own skin."""
from hollow_pose import *
SURF = os.environ.get('SURF', '/home/claude/surf')+'/'; TX = {k: np.load(SURF+k+'.npy').mean(2) for k in ('skin', 'cloth')}; WHAT = sys.argv[1:] or ['body', 'head']
def lay(n, P, N, s): # a surface laid on from three sides, sampled between its pixels
    im = TX[n]; hh = im.shape[0]; k = np.abs(N)**5; k /= k.sum(1, keepdims=True)+1e-6; r = np.zeros(len(P), np.float32); m = -(-len(P)//4096)*4096; g = lambda q: np.pad((q*s*hh % hh).astype(np.float32), (0, m-len(P))).reshape(-1, 4096)
    for a, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))): r += cv2.remap(im, g(P[:, i]), g(-P[:, j]), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).ravel()[:len(P)]*k[:, a]
    return r
import cv2
C3 = lambda *c: np.float32([c]); mix = lambda a, b_, t: a*(1-t[:, None])+b_*t[:, None]
h = man(); hr, hp, hd = h.hr, h.hp, h.hd; rest = (h.rest/K).astype(np.float32); W = h.W; ix = {b: i for i, b in enumerate(h.names)}; J, Tl = h.J, h.Tl; NV = normals(h.V, h.T); tree = cKDTree(h.V); HV = h.hl(h.V)
def fuse(a, b, k): q = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-q*q*k*.25
def cavity(V, T, N, it, k=.6): return ((V-relax(V, T, it, k))*N).sum(1) # above zero on what stands up, below in what lies deep
from scipy.interpolate import CubicSpline
def pull(pts, r, n=16, sink=.55, k=.006, flat=1., CP=None): # one strand through these places, its belly fatter than its ends
    pts = np.asarray(pts, float); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; u /= u[-1]; t = np.linspace(0, 1, n); c = CubicSpline(u, pts)(t) if len(pts) > 2 else pts[0]+(pts[1]-pts[0])*t[:, None]; r0, rm, r1 = r; rr = np.where(t < .5, r0+(rm-r0)*np.sin(t*PI)**.8, r1+(rm-r1)*np.sin(t*PI)**.8); CP.extend(cone(c[i], c[i+1], rr[i], rr[i+1], k, flat, (0, 0, 1)) for i in range(n-1))
# ================================================================ the body
if 'body' in WHAT:
    RES = .0036; vol = Volume(h.V, h.T, RES, pad=.06, deep=.03); P, D, d = vol.P, vol.D, vol.d.copy(); Q = vol.carry(rest); NR = vol.carry(vol.N); w = {b: vol.carry(W[:, i]) for b, i in ix.items()}; x, y, z = Q.T
    torso = w['spine_01']+w['spine_02']+w['spine_03']; head, neck = w['head'], w['neck_01']; sdf0 = vol.d
    CP = []; F_ = -Y
    def spot(b, e, t, ang, s, sink=0., near=()): # a place on a limb: how far down it, and which way round (0 is the front, 90 the outside)
        a, q = J[b], J[e]; ax = norm(q-a); f = norm(F_-ax*(F_@ax)); o = np.cross(ax, f); o = o if o[0]*(1 if s == 'l' else -1) > 0 else -o; dv = f*math.cos(math.radians(ang))+o*math.sin(math.radians(ang)); c = a+(q-a)*t; m = W[:, [ix[b], ix[e], *[ix[n] for n in near]]].sum(1) > .45; v = h.V[m]-c; al = v@ax; keep = np.abs(al) < .022; v = v[keep]; al = al[keep]; g_ = v@dv; off = np.linalg.norm(v-np.outer(g_, dv)-np.outer(al, ax), axis=1); i = np.argmax(g_-1.6*off); return h.V[m][keep][i]-NV[m][keep][i]*sink
    def limb_(b, e, way, r, s, sink=.45, near=(), **q): pull([spot(b, e, t, a, s, r[1]*sink*.45, near) for t, a in way], r, CP=CP, **q)
    for s in 'lr':
        ua, la, ha, th, ca, fo = [k+'_'+s for k in ('upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot')]
        # upper arm: two heads of the biceps, three of the triceps, the shoulder muscle coming down over it in cords
        limb_(ua, la, ((.16, 18), (.5, 14), (.97, 2)), (.007, .0190, .0050), s); limb_(ua, la, ((.14, -28), (.5, -20), (.95, -8)), (.007, .0170, .0050), s)
        for a in (150, 185, 222): limb_(ua, la, ((.10, a-12), (.45, a), (.95, 180+(a-185)*.2)), (.007, .0165, .0055), s)
        for a, l in ((35, .50), (68, .58), (98, .60), (130, .54)): limb_(ua, la, ((-.03, a), (.22, a*.8+18), (l, 88)), (.0110, .0165, .0045), s, sink=.35)
        # forearm: long flexors within, extensors without, the edge of the ulna under the skin
        for a0, a1, r in ((-70, -30, .0120), (-35, -8, .0125), (0, 14, .0105), (62, 30, .0130), (100, 95, .0110), (135, 140, .0105)): limb_(la, ha, ((.03, a0), (.38, a0*.8+a1*.2), (.97, a1)), (.0055, r, .0038), s, sink=.30, k=.004)
        limb_(la, ha, ((.0, 178), (.5, 176), (.97, 172)), (.0100, .0065, .0060), s, sink=.2)
        # the back of the hand: a cord to every finger, and the knuckle it ends in
        ax = norm(J['middle_01_'+s]-J[ha]); td = Tl['middle_03_'+s]-J['middle_01_'+s]; bk = -norm(td-ax*(td@ax))
        for f in ('index', 'middle', 'ring', 'pinky'):
            k0, k1 = J[ha], J[f'{f}_01_{s}']; go = []
            for t in (.12, .5, .92): p = k0+(k1-k0)*t+bk*.030; _, i = tree.query(p); go.append(h.V[i]-NV[i]*.0012)
            pull(go, (.0036, .0044, .0050), CP=CP, k=.003); CP.append(cone(go[2]-bk*.004, go[2]-bk*.003+ax*.006, .0100, .0085, .005))
            for j in (2, 3): q = J[f'{f}_0{j}_{s}']; _, i = tree.query(q+bk*.02); CP.append(cone(h.V[i]-NV[i]*.006, h.V[i]-NV[i]*.006+ax*.004, .0076, .0070, .004))
        # thigh, knee, shin, calf
        for a, r in ((-32, .0230), (4, .0260), (44, .0250)): limb_(th, ca, ((.08, a), (.5, a*.9), (.94, a*.35)), (.0100, r, .0070), s, sink=.55)
        limb_(th, ca, ((.02, -85), (.45, -70), (.96, -60)), (.0080, .0170, .0060), s, sink=.5)
        for a in (152, 208): limb_(th, ca, ((.06, 180+(a-180)*.4), (.5, a), (1.02, 180+(a-180)*1.7)), (.0090, .0200, .0065), s, sink=.5, near=(ca,))
        kn = spot(ca, fo, .0, 0, s, near=(th,)); CP.append(cone(kn+A(0, .012, .022), kn+A(0, .012, -.012), .0240, .0205, .010)); limb_(ca, fo, ((.02, 0), (.12, -4)), (.0085, .0090, .0110), s, sink=.2)
        limb_(ca, fo, ((.10, -8), (.5, -12), (.95, -20)), (.0100, .0080, .0070), s, sink=.25)
        for a in (142, 214): limb_(ca, fo, ((.0, 180+(a-180)*1.1), (.22, a), (.50, 180+(a-180)*.35)), (.0080, .0250, .0070), s, sink=.5, near=(th,))
        limb_(ca, fo, ((.44, 180), (.7, 180), (.99, 180)), (.0090, .0085, .0105), s, sink=.1); 
        for a in (78, 104): limb_(ca, fo, ((.06, a), (.4, a), (.96, 110)), (.0050, .0125, .0045), s, sink=.4)
        for a, zz in ((90, .010), (-90, .018)): p = spot(fo, 'ball_'+s, .02, a, s, .010, near=(ca,)); CP.append(cone(p+A(0, 0, zz), p+A(0, 0, zz-.012), .0165, .0140, .008))
        fd = norm((Tl['ball_'+s]-J['ball_'+s])*[1, 1, 0]); sd = np.cross(Z, fd)
        for i in range(4): e = J['ball_'+s]+fd*.030+sd*(-.030+.020*i)+Z*.045; _, i1 = tree.query(e); _, i0 = tree.query(J[fo]+fd*.055+sd*(-.012+.008*i)+Z*.050); _, i2 = tree.query((e+J[fo]+fd*.05)/2+Z*.04); pull([h.V[i0]-NV[i0]*.001, h.V[i2]-NV[i2]*.001, h.V[i1]-NV[i1]*.001], (.0040, .0042, .0036), CP=CP, k=.003)
    # collar bones, the cords of the neck, what is left of the chest, the rim of the hips
    S3 = h.R['spine_03']; notch = tree.query(h.at('spine_03', A(0, -.12, 1.475)*K))[1]; on = lambda p, off=0.: (lambda i: h.V[i]+NV[i]*off)(tree.query(np.asarray(p, float))[1]); mid = h.V[notch]
    for s, g_ in (('l', 1), ('r', -1)):
        sh = J['upperarm_'+s]; a = mid+S3@A(g_*.018, 0, .010); b = sh+A(-g_*.02, -.02, .035); pull([on(a, .002), on(a*.62+b*.38+S3@A(0, -.030, .012), .003), on(a*.25+b*.75+S3@A(0, -.004, .012), .004), on(b, .003)], (.0120, .0095, .0125), CP=CP, k=.010, n=20)
        ear = hp((g_*.058, -.020, 1.668)); pull([on(mid+S3@A(g_*.012, 0, .012), -.001), on((mid+ear)/2+S3@A(g_*.010, -.03, 0), -.002), on(ear, -.004)], (.0060, .0105, .0090), CP=CP, k=.006)
        a_, e_ = b+A(0, .03, .01), ear+hd((0, .03, -.03)); [pull([on(a_*(1-t)+e_*t+S3@A(g_*.015*math.sin(t*PI), (.055+.030*k_)*math.sin(t*PI), -.035*math.sin(t*PI)), -.005) for t in np.linspace(.0, 1, 7)], (.0080, .0125, .0070), CP=CP, k=.009) for k_ in (0, 1)]
        for i in range(5): c = h.at('spine_03', A(g_*.022, -.13, 1.440-.034*i)*K); e = sh+A(-g_*(.018+.006*i), -.035, -.060-.030*i); pull([on(c, -.004), on((c+e)/2+S3@A(0, -.05, .01), -.004), on(e, -.004)], (.0045, .0110-.001*i, .0050), CP=CP, k=.007)
        q = J['pelvis']; pull([on(q+A(g_*.075, -.16, -.01), -.002), on(q+A(g_*.15, -.11, .055), .001), on(q+A(g_*.17, .0, .085), .001), on(q+A(g_*.10, .13, .070), -.002)], (.0080, .0130, .0090), CP=CP, k=.012)
        for i in range(4): c = h.at('spine_02', A(g_*(.020+.004*i), .16, 1.02+.10*i)*K); pull([on(c, -.003), on(c+S3@A(g_*.02, 0, .055), -.002)], (.007, .0115, .007), CP=CP, k=.012)
    ST = vol.empty(.05); vol.cones(ST, CP, pad=.02); st = ST.ravel()[vol.idx].copy(); del ST; print('strands', len(CP))
    # ribs under tight skin, the belly gone in under them
    c = z-.46*y-.95*np.maximum(0, .085-np.abs(x))*sm(-y, -.02, .05); band = np.abs((c-1.035)/.0315-np.round((c-1.035)/.0315))*.0315; cage = torso*sm(c, 1.035, 1.075)*sm(1.40-c, 0, .06)*sm(np.abs(x), .016, .036); front = sm(-y, 0, .06)
    d -= cage*((.0046+.0030*noise(np.stack([np.round((c-1.035)/.0315)*2.7, np.sign(x)*3+x*4, 0*x], 1).astype(np.float32), 1., 2, 14))*np.exp(-(band/.0070)**2)-.0040); belly = torso*sm(1.105-c, 0, .05)*sm(z, .93, .99)*front; d += belly*.013
    ster = torso*np.exp(-(x/.013)**2)*sm(c, 1.10, 1.14)*front; d -= ster*.004
    d = fuse(d, st, .0042); d -= .0016*noise(Q, 11, 3, 2)
    dw = d.copy() # what his bindings are wound round
    # dried skin: folds across the joints, long cracks, places where it has split and curled
    fibre = np.zeros(len(P), np.float32); fw = np.zeros(len(P), np.float32)
    for b in ('upperarm', 'lowerarm', 'thigh', 'calf'):
        for s in '_l', '_r': t_ = norm(Tl[b+s]-J[b+s]); r_ = P-J[b+s]; a_ = r_@t_; r_ = r_-np.outer(a_, t_); u = norm(np.cross(t_, Y)); an = np.arctan2(r_@u, r_@np.cross(t_, u)); fibre += w[b+s]*(an*.050+.012*noise(np.stack([a_*5, an*.8, a_*0+len(b)], 1).astype(np.float32), 1., 3, 3)); fw += w[b+s]
    fibre += torso*(x*.75+.35*np.abs(z-1.2)*np.sign(x)); body = np.clip(fw+torso*.6, 0, 1); r1 = 1-np.abs(np.sin(fibre*150+noise(Q, 14, 3, 4)*2.2)); r2 = 1-np.abs(np.sin(fibre*380+noise(Q, 26, 3, 5)*3)); d -= body*(.0036*r1**2.2+.0015*r2**2-.0018)
    split = 1-np.abs(noise(np.stack([fibre*70, z*6, x*6], 1).astype(np.float32), 1., 3, 9))*3.4; split = np.clip(split, 0, 1)**2.5*sm(noise(Q, 7, 2, 10), .02, .30)*body; d += split*.0042; d -= np.exp(-((split-.28)/.16)**2)*(split > .02)*.0016
    vol.d = d = np.minimum(d, .09); vol.write(); V, T = clean(*vol.mesh(D)); V = relax(V, T, 1, .25); N = normals(V, T); _, I = cKDTree(P[::2]).query(V, workers=-1); I = I*2; q = Q[I]; print('flesh', len(V))
    # ---- colour from what the shape itself says: high places rubbed pale, deep ones dark with old blood and soot
    c1, c2 = cavity(V, T, N, 4), cavity(V, T, N, 40); n1, n2, n3 = noise(q, 6, 4, 90), noise(q, 24, 4, 91), noise(q, 90, 3, 92); t1 = lay('skin', q, NR[I], 4.2); t1 = t1/t1.mean(); hi = sm(c1, .0002, .0016)*.5+sm(c2, .0008, .0062)*.7; lo = np.clip(sm(-c1, .0002, .0018)*.6+sm(-c2, .0008, .0070)*.8, 0, 1)
    col = C3(.225, .148, .102)*np.clip(t1, .5, 1.6)[:, None]**.6*(1+.20*n3)[:, None]; col = mix(col, C3(.240, .185, .138), sm(n1+.25*n2, -.45, .65)*.55); col = mix(col, C3(.205, .092, .070), sm(noise(q, 9, 3, 94)+.2*n2, .10, .60)*.55); col = mix(col, C3(.420, .325, .235)*np.clip(t1, .6, 1.5)[:, None]**.5, np.clip(hi*1.1, 0, 1)*.80); col = mix(col, C3(.042, .018, .014), np.clip(lo*1.35, 0, 1)*.92); col = mix(col, C3(.215, .105, .085), np.clip(split[I]*1.5, 0, 1)*.8)
    far_ = np.clip(sum(w[b] for b in w if b[:4] in ('hand', 'foot', 'ball') or b[:3] in ('ind', 'mid', 'rin', 'pin', 'thu'))[I]+.45*(w['lowerarm_l']+w['lowerarm_r'])[I]*sm(n1, -.2, .3), 0, 1); col = mix(col, C3(.120, .088, .078)*(1+.7*hi)[:, None], far_*.62)
    chest = np.exp(-(np.linalg.norm((q-A(.01, -.13, 1.36))/A(.075, .12, .14), axis=1))**2)*np.clip(torso[I], 0, 1); col = mix(col, C3(.150, .095, .150)*(1+.6*hi)[:, None], chest*.70)
    vein = np.maximum(np.exp(-(np.abs(noise(q, 10, 2, 97))/.018)**2), .7*np.exp(-(np.abs(noise(q, 21, 2, 98))/.020)**2))*sm(chest*1.4+.6*far_+.30*(n1+.3), .15, .55); V = V+N*(vein*.0011)[:, None].astype(np.float32); col = mix(col, C3(.085, .045, .095), vein*.62)
    ash = sm(N[:, 2]+.45*n2, .35, .95)*.55; col = mix(col, C3(.33, .300, .270), ash*.26); soot = sm(n1*.7+1.1*(1-sm(V[:, 2], 0, .28)), .35, .95); col = mix(col, C3(.060, .050, .043), soot*.62)
    rough = np.clip(.60+.12*n2-.12*hi+.12*ash-.10*chest+.10*lo, .34, .92); ao = np.clip(1-.75*lo, .2, 1); keep_ = dict(col=np.clip(col, .004, 1).astype(np.float32), rough=rough.astype(np.float32), ao=ao.astype(np.float32), fib=fibre[I].astype(np.float32)); np.savez(OUTD+'body.npz', V=V.astype(np.float32), T=T, **keep_)
    # ---- cloth strips and cord wound round his forearms, shins and waist, over what is there now
    def along(a, b): t = norm(b-a); return ((P-a)@t)/np.linalg.norm(b-a), t
    Cd = np.full(len(P), .09, np.float32)
    def wind(mask, off, th, coord, pitch, seed, lift=.004):
        global Cd
        u_ = coord/pitch+noise(Q, 9, 3, seed)*.55; f = u_-np.floor(u_); k_ = np.floor(u_); torn = noise(np.stack([k_*3.1, coord*0, (P*A(1, 1, 0)).sum(1)*9+k_], 1).astype(np.float32), 1., 3, seed+1)*1.5; s_ = np.abs(dw-(off+lift*f+.0020*noise(Q, 40, 3, seed+2)-.0014*np.abs(np.sin(u_*TAU*2.5))))-th*.5; s_ = np.maximum(s_, np.where(f < .05, .0025, -9)); s_ = np.maximum(s_, (.5-mask-.16*torn)*.03); Cd = np.minimum(Cd, s_)
    for s, g_ in (('_l', 1), ('_r', -1)):
        a_, t_ = along(J['lowerarm'+s], J['hand'+s]); L_ = np.linalg.norm(J['hand'+s]-J['lowerarm'+s]); r_ = P-J['lowerarm'+s]; q0 = norm(np.cross(t_, Y)); an = np.arctan2(r_@q0, r_@np.cross(t_, q0)); m = sm(a_, .34 if g_ > 0 else .50, .44 if g_ > 0 else .60)*sm(1.10-a_, 0, .08)*np.clip(w['lowerarm'+s]+w['hand'+s], 0, 1); wind(m, .0045, .0040, a_*L_+an*.017+.010*np.sin(an*2), .020, 41+g_, .005)
        a_, t_ = along(J['calf'+s], J['foot'+s]); L_ = np.linalg.norm(J['foot'+s]-J['calf'+s]); r_ = P-J['calf'+s]; an = np.arctan2(r_[:, 0], r_[:, 1]); m = sm(a_, .20, .30)*sm(1.00-a_, 0, .07)*np.clip(w['calf'+s]+w['foot'+s], 0, 1); wind(m, .0050, .0045, a_*L_+an*.022+.014*np.sin(an*2), .025, 51+g_, .006); wind(m*sm(noise(P, 8, 2, 53+g_), -.05, .10), .0110, .0050, a_*L_-an*.055+.016*np.sin(an*2+2), .042, 55+g_, .010)
    wa = P-J['pelvis']; an = np.arctan2(wa[:, 0], -wa[:, 1]); hipm = np.clip(torso+w['pelvis'], 0, 1); wind(hipm*sm(wa[:, 2], -.020, .010)*sm(.125-wa[:, 2], 0, .03), .006, .0055, wa[:, 2]+.022*np.sin(an+.6)+.012*np.sin(an*2), .026, 61, .007); wind(hipm*sm(wa[:, 2], .0, .03)*sm(.12-wa[:, 2], 0, .03)*sm(noise(P, 7, 2, 62), -.1, .1), .014, .006, wa[:, 2]-.045*np.sin(an+2.), .045, 63, .008)
    CP = []; g9 = np.random.default_rng(8); pv = J['pelvis']; cord = lambda pts, r, k=.0015: CP.extend([cone(pts[i], pts[i+1], r, r, k) for i in range(len(pts)-1)]); skin_ = lambda p, off: (lambda i: h.V[i]+NV[i]*off[:, None])(tree.query(p)[1])
    for i in range(5): t = np.linspace(0, TAU, 80); cord(skin_(pv+np.stack([np.sin(t)*.30, -np.cos(t)*.26, .055-.016*i+.030*np.sin(t+i*1.3)+.010*np.sin(t*3+i)], -1), np.full(80, .024+.004*(i % 3))), .0040+.0016*(i % 2))
    for s in 'lr': # cord wound over the strips, crossing itself
        for a, b, lo, hi, turns, r in (('lowerarm_', 'hand_', .30, 1.02, 5.5, .0026), ('lowerarm_', 'hand_', .42, .98, -4.0, .0022), ('calf_', 'foot_', .16, .98, 5.0, .0032), ('calf_', 'foot_', .22, .95, -4.5, .0028)): p, q_ = J[a+s], J[b+s]; ax = norm(q_-p); u_ = norm(np.cross(ax, Y)); v_ = np.cross(ax, u_); t = np.linspace(0, 1, 150); aa = t*TAU*turns+g9.uniform(0, 6)+.5*np.sin(t*17); m_ = p+np.outer(lo+(hi-lo)*(t+.012*np.sin(t*31)), q_-p); cord(skin_(m_+(np.cos(aa)[:, None]*u_+np.sin(aa)[:, None]*v_)*.14, .0145+.002*np.sin(t*40)), r)
    for i in range(300): # loose ends
        k = g9.choice(['calf_l', 'calf_r', 'lowerarm_l', 'lowerarm_r', 'pelvis']); a_, b_ = J[k], (Tl[k] if k != 'pelvis' else J['spine_01']); p0 = a_+(b_-a_)*g9.uniform(.30, 1.)+g9.normal(0, 1, 3)*.12; _, ii = tree.query(p0); p0 = h.V[ii]+NV[ii]*.013; L_ = g9.uniform(.03, .15); sd = norm(NV[ii]*[1, 1, 0]+g9.normal(0, .4, 3)); t = np.linspace(0, 1, 7)[:, None]; cord(p0+sd*(.024*np.sin(t*2.2))+A(0, 0, -1)*(L_*t**1.4)+g9.normal(0, .002, (7, 3)), g9.uniform(.0010, .0024))
    CV = vol.empty(.09); vol.cones(CV, CP, pad=.02); Cd = fuse(Cd, CV.ravel()[vol.idx], .002); KP = []
    for s in 'lr':
        for f in ('index', 'middle', 'ring', 'pinky', 'thumb'): t0, t1 = J[f'{f}_03_{s}'], Tl[f'{f}_03_{s}']; dv = norm(t1-t0); KP += horn(t1-dv*.016, dv, .064 if f != 'thumb' else .050, .0066, norm(A(0, 0, -1)-dv)*.014, n=10, k=.002, seed=ord(f[0]), root=1.25, rough=.04, tip=.0005, flat=.70)[0]
        for i in range(5): tp = J['ball_'+s]; g_ = 1 if s == 'l' else -1; fd_ = norm((Tl['ball_'+s]-J['ball_'+s])*[1, 1, 0]); sd = A(-fd_[1], fd_[0], 0)*-g_; tip = tp+fd_*(.075-.006*i-(.004*i*i*.5))*K+sd*(-.026+.0155*i)*K; _, ii = tree.query(tip); KP += horn(h.V[ii]-fd_*.004, fd_+A(0, 0, -.15), .022-.002*i, .0054-.0005*i, A(0, 0, -.006), n=5, k=.001, seed=i, root=1.1, tip=.0006)[0]
    def out_of(dist, base=.09): V_ = np.full(vol.n, base, np.float32); V_.ravel()[vol.idx] = dist; return V_
    Vc, Tc = clean(*vol.mesh(out_of(Cd)), 120); Vc = relax(Vc, Tc, 1, .3); kv = vol.empty(.05); vol.cones(kv, KP, pad=.012); Vk, Tk = vol.mesh(kv); Nc = normals(Vc, Tc); c1 = cavity(Vc, Tc, Nc, 6); tc_ = lay('cloth', Vc, Nc, 2.3); tc_ /= tc_.mean(); n1, n2 = noise(Vc, 7, 4, 5), noise(Vc, 30, 4, 6); waist = sm(.42-np.abs(Vc[:, 2]-1.17)*5, 0, .1)
    cc = mix(np.tile(C3(.140, .100, .070), (len(Vc), 1)), C3(.066, .052, .050), np.clip(.8*waist+.35*n1, 0, 1)); cc = cc*np.clip(tc_, .3, 2.2)[:, None]**.7*(1+.30*n2+.55*sm(c1, .0002, .0016)-.55*sm(-c1, .0002, .0016))[:, None]; np.savez(OUTD+'wrap.npz', V=Vc, T=Tc, col=np.clip(cc, .003, 1).astype(np.float32), rough=np.full(len(Vc), .93, np.float32), ao=np.ones(len(Vc), np.float32))
    nk = noise(Vk, 90, 3, 1); np.savez(OUTD+'claw.npz', V=Vk, T=Tk, col=np.clip(C3(.105, .080, .060)*(1+.5*nk)[:, None], .003, 1).astype(np.float32), rough=np.clip(.42+.2*nk, .2, .8).astype(np.float32), ao=np.ones(len(Vk), np.float32)); print('bindings', len(Vc), 'claws', len(Vk))
# ================================================================ the head
if 'head' in WHAT:
    RES = .0015; E = lambda c, r, p=2.: np.exp(-(np.linalg.norm((HL-A(*c))/A(*r), axis=1))**p); two = lambda c, r, p=2.: np.exp(-(np.linalg.norm((np.abs(HL)*A(1, 0, 0)+HL*A(0, 1, 1)-A(*c))/A(*r), axis=1))**p)
    # the jaw hangs open, crooked
    HVn = HV.astype(float).copy(); m = W[:, ix['head']] > .3; line = 1.6340+.36*np.clip(HV[:, 1]+.128, 0, .09); jw = m*sm(line-HV[:, 2], -.0012, .0012+.030*sm(HV[:, 1], -.135, -.070))*sm(.012-HV[:, 1], 0, .03)*sm(HV[:, 2], 1.545, 1.595); hin = A(0, -.038, 1.664); Rj = rot(X, -13)@rot(Z, 2.5); q = (HVn-hin)@Rj.T+hin; HVn += (q-HVn)*jw[:, None]; Vh = h.V.copy(); Vh[m] = (h.J['head']+(HVn[m]-h.joint['head']/K)*K@hr.T).astype(np.float32); jaw = lambda p: (np.asarray(p, float)-hin)@Rj.T+hin
    # what lines the mouth faces its own other side: it would tell the open air that it is inside him
    from mathutils.bvhtree import BVHTree; bt = BVHTree.FromPolygons(h.V.tolist(), h.T.tolist()); lips = np.where(m & (np.abs(HV[:, 0]) < .045) & (HV[:, 1] < -.03) & (np.abs(HV[:, 2]-1.637) < .024))[0]; lining = np.zeros(len(h.V), bool)
    for i in lips: lining[i] = bt.ray_cast((h.V[i]+NV[i]*.0012).tolist(), NV[i].tolist(), .035)[0] is not None
    print('lining', lining.sum(), 'of', len(lips)); us = np.where((W[:, ix['head']]+W[:, ix['neck_01']] > .5) & (HV[:, 2] > 1.50) & ~lining)[0]; re = np.full(len(h.V), -1); re[us] = np.arange(len(us)); Tn = re[h.T]; Tn = Tn[(Tn >= 0).all(1)]; vol = Volume(Vh[us], Tn, RES, pad=.02, deep=.03); D = vol.D; g_ = [np.arange(n, dtype=np.float32)*RES+l for n, l in zip(vol.n, vol.lo)]; G3 = np.stack(np.meshgrid(*g_, indexing='ij'), -1).reshape(-1, 3); H3 = h.hl(G3).astype(np.float32); air = (np.abs(H3[:, 0]) > .078) | ((np.linalg.norm((H3-np.float32([0, -.052, 1.70]))/np.float32([.078, .128, .125]), axis=1) > 1.06) & (H3[:, 2] > 1.612)) | ((np.linalg.norm((H3[:, :2]-np.float32([0, -.062]))/np.float32([.055, .098]), axis=1) > 1.09) & (H3[:, 2] <= 1.656) & (H3[:, 2] > 1.585))
    yb, zb = np.linspace(-.165, .0, 34), np.linspace(1.592, 1.706, 20); half = np.zeros((20, 34)); lv = HV[m & ~lining]
    for a_, z_ in enumerate(zb):
        q_ = lv[np.abs(lv[:, 2]-z_) < .005]; half[a_] = np.maximum.accumulate([np.abs(q_[np.abs(q_[:, 1]-y_) < .0045, 0]).max() if (np.abs(q_[:, 1]-y_) < .0045).any() else 0. for y_ in yb])
    from scipy.ndimage import map_coordinates; near_ = np.where((H3[:, 2] > 1.594) & (H3[:, 2] < 1.704) & (H3[:, 1] < -.02))[0]; w_ = map_coordinates(half, [(H3[near_, 2]-zb[0])/(zb[1]-zb[0]), (H3[near_, 1]-yb[0])/(yb[1]-yb[0])], order=1, mode='nearest'); air[near_[np.abs(H3[near_, 0]) > w_+np.where(H3[near_, 2] > 1.662, .0075, .0045)]] = True # no wider than the living face, at any height, but for the bones that stand out
    D.ravel()[air] = np.maximum(np.abs(D.ravel()[air]), .02); q = air[vol.idx]; vol.d[q] = np.maximum(np.abs(vol.d[q]), .012); vol.d[H3[vol.idx, 2] < 1.532] = .03; D.ravel()[H3[:, 2] < 1.532] = .03; del G3, H3 # beyond any head there is only air, whatever the creases of the lips say
    P, d = vol.P, vol.d.copy(); HL = h.hl(P); hx, hy, hz = HL.T; print('head', vol.n)
    # ---- what has wasted away: temples, cheeks, the flesh round the eyes, the tip of the nose, the lips
    fr = sm(-hy, .02, .07); d += K*(.0085*two((.060, -.078, 1.733), (.016, .036, .022))+.0135*two((.045, -.112, 1.658), (.016, .030, .017))+.0060*two((.030, -.075, 1.612), (.020, .040, .012))+.0070*E((0, -.168, 1.659), (.012, .013, .011))+.0050*two((.012, -.156, 1.655), (.006, .012, .007)))
    ey = np.stack([h.eye['l'], h.eye['r']])/K; so = np.minimum(*[(np.linalg.norm((HL-(e+A(np.sign(e[0])*.0015, -.0125, -.0010)))/A(.0195, .0200, .0140), axis=1)-1)*.0150*K for e in ey]); kk = .008; qk = np.maximum(kk-np.abs(d+so), 0)/kk; d = np.where(fr > .1, np.maximum(d, -so)+qk*qk*kk*.25, d)
    # ---- what is left standing: brow, cheek bones, the ridge of the nose, the edge of the jaw
    CP = []; go = lambda ps, r, k=.006, n=10: pull([hp(p) for p in ps], [q*K for q in r], CP=CP, k=k, n=n)
    for g_ in (1, -1):
        go([(g_*.006, -.1485, 1.7150), (g_*.024, -.1475, 1.7215), (g_*.046, -.1240, 1.7150)], (.0045, .0062, .0040)); go([(g_*.018, -.1420, 1.6770), (g_*.041, -.1270, 1.6800), (g_*.060, -.0880, 1.6860), (g_*.066, -.0420, 1.6850)], (.0040, .0068, .0036)); go([(g_*.046, -.1240, 1.7150), (g_*.047, -.1250, 1.6980), (g_*.043, -.1270, 1.6820)], (.0036, .0044, .0044))
        go([jaw(q) for q in ((g_*.061, -.042, 1.664), (g_*.058, -.050, 1.6340), (g_*.042, -.0880, 1.6170), (g_*.016, -.1290, 1.6080))], (.0040, .0062, .0060))
        go([(g_*.062, -.0460, 1.6830), (g_*.057, -.0640, 1.6600), jaw((g_*.053, -.0700, 1.6330))], (.0030, .0050, .0030), k=.004); go([(g_*.040, -.1220, 1.6760), (g_*.034, -.1330, 1.6540), jaw((g_*.027, -.1350, 1.6260))], (.0020, .0030, .0020), k=.004) # the muscle that shuts the jaw, and a cord down the cheek
    go([(0, -.1470, 1.7120), (0, -.1530, 1.6950), (0, -.1610, 1.6790)], (.0050, .0042, .0032)); go([jaw((-.012, -.1370, 1.6090)), jaw((.012, -.1370, 1.6090))], (.0080, .0100, .0080))
    B = vol.empty(.05); vol.cones(B, CP, pad=.015); d = fuse(d, B.ravel()[vol.idx], .0062)
    nose = np.minimum(*[(np.linalg.norm((HL-A(g_*.0052, -.1570, 1.6600))@rot(Y, g_*16)/A(.0046, .0200, .0105), axis=1)-1)*.0050*K for g_ in (1, -1)]); d = np.maximum(d, -nose) # two dark slits
    # ---- the mouth: lips gone, torn back further on his left
    rag = .0035*noise(HL, 130, 3, 3)+.0020*noise(HL, 330, 2, 4); up_ = 1.6455+rag+.0022*np.cos(hx*150); dn = jaw((0, -.150, 1.6265))[2]-.0005+rag; wide = np.where(hx > 0, .0410, .0265)+rag*1.4+.0; mo = np.minimum(np.minimum(up_-.18*np.maximum(0, np.abs(hx)-.010)*(1-.0*hx)-hz, hz-dn-.10*np.maximum(0, np.abs(hx)-.010)), wide-np.abs(hx))*K; mo = np.where(hy < -.085, mo, -.03); open_ = np.maximum(-mo, -(d+.0075)); d = np.where(mo > -.02, np.maximum(d, np.minimum(mo, d+.030)), d) # through the skin, down to the gums
    curl = np.exp(-((mo+.0022)/.0018)**2)*(hy < -.085); d -= curl*.0020
    TP = []; g9 = np.random.default_rng(4)
    for top in (1, 0):
        for i in range(14):
            a = (i-6.5)/6.5*1.36; px, py = math.sin(a)*.0262, -.1440+(1-math.cos(a))*.040
            if (top, i) in ((1, 9), (0, 3), (0, 10), (0, 11)): continue
            big = (.0046, .0038, .0044, .0040, .0050, .0052, .0052)[int(abs(i-6.5))]*(1 if top else .86); L_ = (.0118 if i not in (4, 9) else .0142)*g9.uniform(.85, 1.08); z0 = 1.6465 if top else 1.6235; e = np.array([[px, py+.003, z0+(.004 if top else -.004)], [px*1.02+g9.normal(0, .0005), py-.0005, z0+(-1 if top else 1)*L_*.55], [px*1.02+g9.normal(0, .0009), py+g9.uniform(-.0006, .0008), z0+(-1 if top else 1)*L_]]); e = e if top else np.array([jaw(q) for q in e]); f = hd(norm([px*2.2, py+.105, 0])); TP += [cone(hp(e[0]), hp(e[1]), big*.60*K, big*.66*K, .0004, .62, f), cone(hp(e[1]), hp(e[2]), big*.66*K, big*(.44 if i not in (4, 9) else .18)*K, .0004, .62, f)]
    GP = []; [GP.extend([cone(hp(q0), hp(q1), .0052*K, .0052*K, .004)]) for top in (1, 0) for q0, q1 in [[(lambda b: (math.sin(b)*.0245, -.1400+(1-math.cos(b))*.040, 1.6535) if top else jaw((math.sin(b)*.0245, -.1400+(1-math.cos(b))*.040, 1.6165)))((j+o)/9*2.7-1.35) for o in (0, 1)] for j in range(9)]]
    G_ = vol.empty(.05); vol.cones(G_, GP, pad=.01); T_ = vol.empty(.05); vol.cones(T_, TP, pad=.01); gm, te = G_.ravel()[vol.idx], T_.ravel()[vol.idx]; gm = gm+.0008*np.sin(np.arctan2(hx, -(hy+.105))*31); inner = np.maximum(E((0, -.105, 1.640), (.027, .036, .017), 6), 0); 
    # ---- skin like old paper: folds round the holes, cracks over the bone
    for e in ey: r = np.linalg.norm((HL-e-A(0, -.018, 0))*A(1, .6, 1.25), axis=1); an = np.arctan2(hz-e[2], hx-e[0]); d += K*.0007*np.exp(-((r-.029)/.009)**2)*np.sin(an*13+noise(HL, 60, 2, 5)*7+r*300)*fr
    ma = np.arctan2(hz-1.633, hx); mr = np.hypot(hx, (hz-1.633)*1.2); d += K*.0011*np.exp(-((mr-.040)/.013)**2)*np.sin(ma*23+noise(HL, 50, 2, 6)*3)*fr; d += K*(.0009*noise(HL, 85, 3, 7)+.0005*noise(HL, 240, 3, 8)+.0009*np.sin(hz*560+noise(HL, 26, 3, 9)*4)*np.exp(-((hz-1.747)/.016)**2)*fr); ck = np.clip(1-np.abs(noise(HL*A(1, 1, .55), 48, 3, 11))*3.6, 0, 1)**3*sm(noise(HL, 18, 2, 12), -.05, .25); d += K*.0022*ck
    skin = d.copy(); d = np.minimum(np.minimum(d, gm), te)
    vol.d = np.minimum(d, .05); vol.write(); V, T = clean(*vol.mesh(D), 600); V = relax(V, T, 1, .22); N = normals(V, T); _, I = cKDTree(P).query(V, workers=-1); q = HL[I]; print('face', len(V))
    c1, c2 = cavity(V, T, N, 5), cavity(V, T, N, 60); hi = sm(c1, .0001, .0009)*.45+sm(c2, .0006, .0040)*.65; lo = np.clip(sm(-c1, .0001, .0010)*.55+sm(-c2, .0008, .0060)*.85, 0, 1); n1, n2, n3 = noise(q, 16, 4, 90), noise(q, 60, 4, 91), noise(q, 210, 3, 92); t1 = lay('skin', q*1.6, N, 4.2); t1 = t1/t1.mean()
    isT = sm(skin[I]-te[I], -.0002, .0010)*(te[I] <= gm[I]+.0004); isG = sm(skin[I]-gm[I], -.0002, .0010)*(1-isT); sock = sm(.0035-so[I], 0, .006)
    col = C3(.225, .158, .115)*np.clip(t1, .5, 1.6)[:, None]**.6*(1+.16*n3)[:, None]; col = mix(col, C3(.225, .178, .148), sm(n1+.25*n2, -.45, .65)*.55); col = mix(col, C3(.400, .318, .240), np.clip(hi*1.05, 0, 1)*.75); col = mix(col, C3(.046, .019, .017), np.clip(lo*1.30, 0, 1)*.90); col = mix(col, C3(.160, .070, .062), np.clip(np.exp(-((mo[I]+.0015)/.0030)**2)*(q[:, 1] < -.085), 0, 1)*.75); col = mix(col, C3(.115, .068, .100), np.exp(-((so[I]-.0045)/.0065)**2)*.55); col = mix(col, C3(.016, .010, .016), sock*.93)
    col = mix(col, C3(.050, .030, .032), np.clip(ck[I], 0, 1)*.7); ash = sm(N[:, 2]+.4*n2, .35, .95); col = mix(col, C3(.33, .300, .270), ash*.20*(1-sock)); col = mix(col, C3(.200, .062, .055)*(1+.5*n2)[:, None], isG*.92); col = mix(col, C3(.470, .390, .255)*(1+.25*n2-.3*sm(-c1, 0, .0010))[:, None], isT*.95); dk = sm(-(skin[I]-0*gm[I]), 9, 10); deep_ = (mo[I] > .001) & (isT < .3) & (isG < .3); col[deep_] *= .22; col = mix(col, C3(.020, .012, .014), np.clip(sm(np.minimum(np.minimum(mo[I], .02), .02), .002, .006)*(1-isT)*(1-isG), 0, 1)*.8)
    rough = np.clip(.58+.10*n2-.10*hi+.10*ash-.28*isG-.32*isT, .28, .95); np.savez(OUTD+'head.npz', V=V.astype(np.float32), T=T, col=np.clip(col, .003, 1).astype(np.float32), rough=rough.astype(np.float32), ao=np.clip(1-.7*lo-.3*sock, .15, 1).astype(np.float32), fib=q[:, 0].astype(np.float32))
