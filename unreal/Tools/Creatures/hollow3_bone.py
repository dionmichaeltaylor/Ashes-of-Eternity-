"""The Ashen Hollow, third sculpt, stage 2: bone. It rises out of his own skull and shoulder in roots, runs together, and leaves him in long tapering points.
   HOLLOW=/home/claude/hollow3 python3 hollow3_bone.py [voxel mm]
The plate over the brow ends above the eyes and beside the cheeks, so that the face under it can be seen."""
from hollow_pose import *
R_ = float(sys.argv[1])/1000 if len(sys.argv) > 1 else .0026; h = man(); J, hd, hp = h.J, h.hd, h.hp; tors = h.W[:, h.names.index('head')]+h.W[:, h.names.index('neck_01')] < .2; tree = cKDTree(np.where(tors[:, None], h.V, 99.)); NB = normals(h.V, h.T); t00 = time.time()
CN, CP, CR, CT, CID = [], [], [], [], [] # cones, and every centre line: where, how thick, how far along, which
def limb(pts, r0, r1, seed, flat=.72, k=.010, rough=.09, face=None, sharp=1.35, swell=.35, n=26):
    """One ridge of bone along a bent line. It ends broken, not sharpened."""
    g = np.random.default_rng(seed); pts = np.asarray(pts, float); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; L_ = u[-1]; u /= L_; t = np.linspace(0, 1, n)
    from scipy.interpolate import CubicSpline; c = CubicSpline(u, pts)(t); wob = np.cumsum(g.normal(0, .0060*L_**.5, (n, 3)), 0); wob -= wob[0]; c = c+wob*np.minimum(t*3, 1)[:, None]*.55
    from scipy.ndimage import gaussian_filter1d; kn = gaussian_filter1d(g.normal(0, 1, n), 1.2)*rough*1.9; r = (r1*.42+(r0-r1*.42)*(1-t)**sharp)*(1+kn*(1-.6*t))*(1+swell*np.exp(-t*9)); f = norm(np.cross(c[-1]-c[0], g.normal(0, 1, 3))) if face is None else face
    for i in range(n-1): CN.append(cone(c[i], c[i+1], r[i], r[i+1], k, flat, f))
    m = 5; s = np.linspace(0, 1, n*m); CP.append(np.stack([np.interp(s, t, c[:, a]) for a in range(3)], 1)); CR.append(np.interp(s, t, r)); CT.append(np.stack([s, s*L_], 1)); CID.append(np.full(len(s), len(CID))); return c, r
H = lambda *a: [hp(p) for p in a]
# ---- the crown, as the approved sheet has it: short thick crags that rise straight out of the plate, and longer ones swept back. No twigs.
HOLES = [] # round openings, like those in an old pelvis: where, how wide
def crag(p, m, t, r0, r1, seed, flat=.62): return limb(H(p, m, t), r0*K*.98, r1*K*.60, seed, flat=flat, k=.014, rough=.16, swell=1.10, n=24, sharp=1.42)
CR_ = [crag(*q) for q in (
    ((-.060, -.062, 1.782), (-.096, -.044, 1.822), (-.112, -.034, 1.898), .0215, .0036, 11), ((-.046, -.090, 1.798), (-.059, -.090, 1.824), (-.060, -.080, 1.856), .0150, .0032, 12),
    ((-.022, -.086, 1.810), (-.036, -.080, 1.862), (-.030, -.040, 1.922), .0245, .0038, 13), ((.012, -.096, 1.810), (.010, -.092, 1.852), (.020, -.066, 1.896), .0195, .0034, 14),
    ((.040, -.082, 1.800), (.056, -.076, 1.842), (.052, -.046, 1.888), .0200, .0034, 15), ((.063, -.056, 1.776), (.090, -.046, 1.804), (.103, -.036, 1.846), .0175, .0032, 16),
    ((-.030, .000, 1.816), (-.050, .050, 1.856), (-.056, .122, 1.872), .0240, .0040, 17), ((.028, .010, 1.814), (.044, .058, 1.846), (.044, .124, 1.852), .0220, .0038, 18),
    ((-.068, .012, 1.770), (-.104, .062, 1.794), (-.126, .134, 1.792), .0230, .0040, 19), ((.070, .012, 1.764), (.098, .056, 1.782), (.108, .116, 1.772), .0200, .0038, 20), ((.0, .044, 1.808), (.008, .086, 1.830), (-.004, .138, 1.816), .0190, .0036, 21))]
def rib(ps, r, seed): limb(H(*ps), r*K, r*K*.9, seed, flat=.45, k=.024, rough=.16, swell=.2, n=18, sharp=1.) # low ridges in the plate, running up into the crags
for i, (ps, r) in enumerate((([(0, -.152, 1.738), (.004, -.132, 1.778), (.012, -.098, 1.812)], .0120), ([(-.026, -.148, 1.736), (-.028, -.122, 1.782), (-.022, -.086, 1.816)], .0125), ([(.030, -.146, 1.734), (.036, -.118, 1.778), (.040, -.082, 1.806)], .0120), ([(-.056, -.122, 1.728), (-.062, -.092, 1.764), (-.060, -.062, 1.790)], .0125), ([(.060, -.116, 1.724), (.066, -.086, 1.756), (.064, -.056, 1.780)], .0115), ([(-.072, -.060, 1.690), (-.076, -.030, 1.736), (-.068, .012, 1.774)], .0120), ([(.074, -.056, 1.688), (.077, -.026, 1.732), (.070, .012, 1.768)], .0115), ([(-.022, -.086, 1.818), (-.026, -.040, 1.824), (-.030, .0, 1.820)], .0130), ([(.040, -.082, 1.806), (.036, -.036, 1.820), (.028, .010, 1.818)], .0125))): rib(ps, r, 50+i)
HOLES += [(hp(p), r*K) for p, r in (((-.078, -.052, 1.812), .0085), ((-.040, -.086, 1.826), .0070), ((-.006, -.092, 1.830), .0065), ((.030, -.086, 1.822), .0070), ((-.054, .030, 1.822), .0090), ((.052, .036, 1.812), .0085), ((-.010, .030, 1.826), .0070), ((.076, -.052, 1.792), .0065))]
# ---- his left shoulder: one plate of it over the joint, pierced like a hip bone, with crags standing from its rim. The right one has only begun.
S3 = h.R['spine_03']; L0 = J['upperarm_l']; R0 = J['upperarm_r']; up = S3@Z; bk = S3@Y; sd = S3@X
def on(p, off): _, i = tree.query(p); return h.V[i]+NB[i]*off
def lay_(ps, r0, r1, seed, off=.014, lift=None, **q): c = [on(np.asarray(p), off) for p in ps]; c = c if lift is None else c+[c[-1]+np.asarray(l) for l in lift]; return limb(c, r0, r1, seed, **q)
def shoulder(q, g_, big, seed): # rim: a ring of thick bone round the joint, webbed; crags: root on the rim, out and up
    ring = [on(q+A(g_*x, y, z)*big, .015) for x, y, z in ((-.095, .000, .062), (-.040, -.055, .066), (.030, -.048, .030), (.052, .005, -.030), (.040, .070, -.020), (-.020, .110, .020), (-.080, .080, .052))]; n = len(ring); web = [limb([ring[i], on((ring[i]+ring[(i+1) % n])/2, .022), ring[(i+1) % n]], .0150*big, .0150*big, seed+i, flat=.42, k=.016, rough=.15, swell=.15, n=12, sharp=1.) for i in range(n)]; mid = on(q+A(g_*-.018, .022, .070)*big, .024)
    for i in (0, 1, 3, 5): limb([ring[i], (ring[i]+mid)/2+up*.008, mid], .0135*big, .0150*big, seed+20+i, flat=.36, k=.018, rough=.15, swell=.2, n=12, sharp=1.)
    SPK.extend(range(len(CP), len(CP)+(4 if big > .9 else 3)))
    for i, (o_, u_, b_, L_, r_) in enumerate(((.42, .90, .10, .165, .0230), (.85, .50, .10, .120, .0200), (.30, .85, .55, .130, .0200), (.80, -.10, .35, .085, .0165)) if big > .9 else ((.40, .88, .10, .100, .0200), (.80, .45, .20, .075, .0170), (.35, .70, .60, .080, .0165))): rt = (ring[(1, 2, 6, 4)[i]]*.55+mid*.45); d_ = norm(sd*g_*o_+up*u_+bk*b_); limb([rt-d_*.010, rt+d_*L_*.5+bk*.016*(i-1)-sd*g_*.012, rt+d_*L_+up*.030], r_*big**.5*1.12, .0028, seed+40+i, flat=.55, k=.015, rough=.16, swell=1.10, n=22, sharp=1.42)
    for i in range(n if big > .9 else 3): c_ = (ring[i]+ring[(i+1) % n]+mid)/3; HOLES.append((on(c_, .020)+0*up, (.0165, .0125, .0190, .0110, .0150, .0170, .0120)[i]*big))
SPK = []; shoulder(L0, 1, 1., 70); nL = len(CP); shoulder(R0, -1, .78, 170); nR = len(CP)
# ---- his spine has thickened through the skin, wandering off its line
sp = [h.at('spine_03', A(.030, .10, 1.62)*1), h.at('spine_03', A(.022, .15, 1.72)*1)]; line = []
for b, z, x in (('spine_03', 1.02, .012), ('spine_03', .80, .02), ('spine_03', .45, .012), ('spine_03', .05, -.012), ('spine_02', .1, -.022), ('spine_01', .2, -.010), ('pelvis', .7, .004)): c0, c1 = J[b], h.Tl[b]; line.append(on(c0*(1-z)+c1*z+S3@A(x, .20, 0), .010))
SP = limb(line, .0165, .0100, 90, flat=.75, k=.016, n=44, rough=.30); g9 = np.random.default_rng(9)
for i in range(3, 42, 4):
    c = SP[0][i]; _, ii = tree.query(c); n_ = NB[ii]; e = c+n_*g9.uniform(.020, .040)*(1.25 if i < 22 else .8)+up*g9.uniform(-.012, .008); limb([c-n_*.006, (c+e)/2, e], .0125, .0062, 100+i, flat=.7, n=8, k=.012)
    for g_ in (1, -1):
        if g9.random() < .75: e = on(c+S3@A(g_*g9.uniform(.035, .075), 0, -.012), .006); limb([c, on((c+e)/2, .009), e], .0095, .0045, 200+i+g_, flat=.6, n=8, k=.014)
# ================= the volume
CNa = np.array(CN); lo = np.minimum(CNa[:, :3].min(0), CNa[:, 3:6].min(0))-.05; hi = np.maximum(CNa[:, :3].max(0), CNa[:, 3:6].max(0))+.05; lo = np.minimum(lo, hp((0, -.12, 1.50))-.12)
vol = Volume.__new__(Volume); vol.res = R_; vol.lo = lo.astype(np.float32); vol.n = np.ceil((hi-lo)/R_).astype(int)+1; D = vol.empty(.05); vol.cones(D, CNa, pad=.035); print('lines', len(CP)); print('box', vol.n, len(CN), 'pieces', round(time.time()-t00), 's')
near = D.ravel() < .034; hc = hp((0, -.045, 1.68)); gx = np.stack(np.meshgrid(*[np.arange(v) for v in vol.n], indexing='ij'), -1).reshape(-1, 3).astype(np.int32); inh = (np.abs(gx*R_+lo-hc) < .27).all(1); idx = np.flatnonzero(near | inh); P = (gx[idx]*R_+lo).astype(np.float32); del gx; d = D.ravel()[idx].copy()
cp, cr, ct, ci = np.concatenate(CP), np.concatenate(CR), np.concatenate(CT), np.concatenate(CID); ck = cKDTree(cp); dd, ii = ck.query(P, distance_upper_bound=.09, workers=-1); ok = np.isfinite(dd); ii = np.where(ok, ii, 0); off = P-cp[ii]; T_ = ct[ii]; rr = cr[ii]
# grain: long cracks and cords that run with the growth, like old driftwood
iiP = ii; nxt = np.minimum(ii+1, len(cp)-1); ax = norm(cp[nxt]-cp[np.maximum(ii-1, 0)]); rad = off-(off*ax).sum(1, keepdims=True)*ax; rl = np.linalg.norm(rad, axis=1); un = rad/(rl[:, None]+1e-6)
gr = noise(np.concatenate([un*rr[:, None]*115+ax*T_[:, 1:2]*9+ci[ii][:, None]*3.7], 1).astype(np.float32), 1., 3, 5); crack = 1-np.abs(gr)*2.6; crack = np.clip(crack, 0, 1)**4; big = noise(P, 26, 3, 6); sm_ = np.clip(rr/.02, .35, 1.2)
d = d+ok*sm_*(-.0058*gr-.0050*big+.0085*crack-.0010*noise(P, 210, 2, 7)-.0016*(1-np.abs(noise(np.concatenate([un*rr[:, None]*300+ax*T_[:, 1:2]*16+ci[ii][:, None]*2.1], 1).astype(np.float32), 1., 2, 15))*2.4)+.0014); ref_ = norm(np.cross(ax, A(.31, .72, .62))); an_ = np.arctan2((un*ref_).sum(1), (un*np.cross(ax, ref_)).sum(1)); cid = ci[ii]; spike = (cid < 11) | ((cid >= 20) & (np.isin(cid, SPK))); fl = np.abs(np.sin(an_*2.5+cid*1.7+T_[:, 1]*9+.9*noise(P, 30, 2, 16))); d += ok*spike*rr*(.30*(1-fl)**1.5-.10*fl); endz = np.clip((T_[:, 0]-.86)/.14, 0, 1); d += endz*.0030*np.abs(noise(P, 95, 2, 8))*sm_; blunt = np.isin(cid, SPK[1::3]) # one in five is broken off
lim = np.concatenate([np.r_[np.zeros(len(c)-1), 1] for c in CP]); LAST = np.concatenate([np.full(len(c), len(c)-1) for c in CP]); st0 = np.concatenate([np.arange(len(c)) for c in CP]); e_ = np.minimum(ii+(LAST-st0)[ii], len(cp)-1); al_ = ((P-cp[e_])*ax[:]).sum(1); snap = al_+.004-.55*rr*noise(P, 60, 3, 12)*1.6-.5*(off*np.stack([ax[:, 1], -ax[:, 0], 0*ax[:, 2]], 1)).sum(1); d = np.where(ok & blunt & (T_[:, 0] > .80), np.maximum(d, snap), d)
pit = noise(P, 62, 2, 9); d += sm(pit, .34, .50)*.0050*sm_
hol = np.full(len(P), .05, np.float32); wv_ = .0022*noise(P, 90, 3, 13)
for c_, r_ in HOLES: hol = np.minimum(hol, np.linalg.norm(P-c_, axis=1)-r_-wv_)
# ---- the mask: what was his brow, gone to dark slabs that hang past the jaw
HL = h.hl(P); hx, hy, hz = HL.T; zc = 1.705; down = np.maximum(0, zc-hz); q3 = np.stack([hx/(.0800+.26*down), (hy+.045)/(.124+.02*down), np.where(hz > zc, (hz-zc)/.110, -down/.60)], 1); rn = np.linalg.norm(q3, axis=1); md = (rn-1)*.085*K
w1 = noise(np.stack([hx*25, hy*25, hz*7], 1), 1., 3, 21); w2 = noise(np.stack([hx*120, hy*120, hz*24], 1), 1., 3, 22); slab = np.floor((w1*1.2+hz*5+np.abs(hx)*10+hy*6)*1.5); fr = (w1*1.2+hz*5+np.abs(hx)*10+hy*6)*1.5-slab; md_ = md-.0085*fr*sm(1-fr, 0, .12)-.0044*w2-.0010*(1-np.abs(np.sin(np.arctan2(hx, -hy)*30+w1*5)))**2-.0030*noise(P, 34, 4, 17)+.0085*np.clip(1-np.abs(w1)*5.0, 0, 1)**2; sh = np.abs(md_-.0020)-.0062
axx = np.abs(hx); e1 = noise(np.stack([hx*60, hx*0+2, hz*14], 1), 1., 3, 23)*.012; e2 = noise(np.stack([hx*20, hz*0+5, hz*70], 1), 1., 2, 24)*.010
brow = 1.7270+.80*np.minimum(np.maximum(axx-.008, 0), .020)-.55*np.maximum(axx-.034, 0)+e1; spur = np.where(axx < .0125*np.clip((hz-1.6880)/.045, 0, 1), -1., 1.) # over the eyes, and down between them
low = np.where(hx > 0, 1.566, 1.512)+1.25*np.maximum(0, hy+.080)+1.1*np.maximum(0, -.120-hy)+e1*1.1+.007*np.sin(hy*95+1.); inner = .0520+.20*np.maximum(0, 1.690-hz)+e2*.8
front = hy < -.045; hole = front & (hz < brow) & (axx < inner) & (spur > 0); edge = np.full(len(P), -.02, np.float32); cut = np.minimum.reduce([np.where(hz < brow, 1., -1.)]) # signed enough for a clean edge
eo = np.minimum(np.minimum(brow-hz, inner-axx), np.maximum(axx-.0125*np.clip((hz-1.6880)/.045, 0, 1), (1.6880-hz)))*K; eo = np.where(front, eo, -.05); el = np.maximum((low-hz)*K*.7, (hy-(.012+1.1*np.maximum(0, hz-1.70)+e1*2))*K*.8); sh = np.maximum(np.maximum(sh, eo), el); sh = np.where(inh[idx], sh, .05)
strands = np.where((hz < low+.06) & (hy < -.02), .0012*np.abs(np.sin(hx*210+w1*5)), 0); sh = sh+strands*sm(low+.06-hz, 0, .06)
kk = .020; qq = np.maximum(kk-np.abs(d-sh), 0)/kk; f = np.maximum(np.minimum(d, sh)-qq*qq*kk*.25, -hol); d = np.maximum(d, -hol); D[:] = np.maximum(D, .003); D.ravel()[idx] = f; V, T = clean(*vol.mesh(D), 500); V = relax(V, T, 1, .35); print('bone', len(V), 'points', round(time.time()-t00), 's')
# ================= colour
tr = cKDTree(P[::1]); _, I = tr.query(V, workers=-1); C3 = lambda *c: np.float32([c]); mix = lambda a, b, t: a*(1-t[:, None])+b*t[:, None]
isM = sm(d[I]-sh[I], -.004, .010); n1, n2, n3 = noise(V, 9, 4, 1), noise(V, 40, 4, 2), noise(V, 190, 3, 3); cav = np.clip(crack[I]*.9+sm(pit[I], .30, .5)*.7+.6*sm(-gr[I], .05, .45), 0, 1)
NN = normals(V, T); c1, c2 = [((V-relax(V, T, k_, .6))*NN).sum(1) for k_ in (4, 36)]; hi_ = sm(c1, .0002, .0014)*.5+sm(c2, .0008, .0060)*.6; lo_ = np.clip(sm(-c1, .0002, .0016)*.6+sm(-c2, .0008, .0060)*.7, 0, 1); cav = np.clip(cav*.6+lo_*.6, 0, 1); bone = C3(.420, .330, .215)*(1+.16*n1+.20*n2+.14*n3)[:, None]; bone = bone*(1+.42*hi_)[:, None]; bone = mix(bone, C3(.255, .185, .120), sm(n1+.5*n2, -.25, .6)*.60); bone = mix(bone, C3(.060, .036, .024), np.clip(cav*1.15, 0, 1)*.88); bone = mix(bone, C3(.030, .020, .018), sm(.0035-hol[I], 0, .005)*.9); rt = 1-sm(T_[I][:, 0], .10, .55); crownp = ci[iiP[I]] < 11; ribp = (ci[iiP[I]] >= 11) & (ci[iiP[I]] < 20); bone = mix(bone, C3(.125, .100, .100)*(1+.4*n2)[:, None]*(1+.6*hi_)[:, None], np.where(ribp, .92, np.clip(rt*np.where(crownp, 1.10, .25)+.25*n1, 0, 1)*.90)); bone = mix(bone, C3(.560, .465, .325), sm(T_[I][:, 0], .45, 1.)*.45*(1-cav)*(~ribp)) # ash and soot sit in the roots
ec = np.exp(-np.maximum(0, -np.maximum(eo, el)[I])/.004); msk = C3(.112, .090, .092)*(1+.22*n2+.14*w2[I])[:, None]*(1+.95*hi_)[:, None]; msk = mix(msk, C3(.030, .022, .024), np.clip(np.clip(1-np.abs(w1[I])*3.2, 0, 1)**2*.7+lo_*.6, 0, 1)*.80); msk = mix(msk, C3(.300, .255, .225), ec*.45)
col = np.clip(mix(bone, msk, isM), .004, 1); hz_ = h.hl(V)[:, 2]; onhead = (ci[iiP[I]] < 20) | (isM > .4); dark = np.where(onhead, .80+.20*sm(hz_+.02*n2, 1.745, 1.850), .80+.20*sm(T_[I][:, 0], .2, .8)); col = np.clip(col*dark[:, None], .004, 1); rough = np.clip(.60+.12*n2+.08*isM+.16*cav-.08*hi_, .35, .97); ao = np.clip(1-.65*cav*(1-isM)-.4*isM*np.clip(1-np.abs(w1[I])*3, 0, 1), .15, 1)
np.savez(OUTD+'bone.npz', V=V, T=T, col=col.astype(np.float32), rough=rough.astype(np.float32), ao=ao.astype(np.float32), part=np.where(onhead, 0, np.where(ci[iiP[I]] < nL, 1, np.where(ci[iiP[I]] < nR, 2, 3))).astype(np.int8), eye=np.array([h.eyeP['l'], h.eyeP['r']])); print('done', round(time.time()-t00), 's')
