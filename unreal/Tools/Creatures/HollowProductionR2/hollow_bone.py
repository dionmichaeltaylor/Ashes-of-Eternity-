# R2 staged variant from 87c1f60695d481f991489735aad3b6439beb3d6a; never run as production import.
import os, sys
from pathlib import Path
if not os.environ.get("AOE_HOLLOW_R2_EXPORT") or not os.environ.get("HOLLOW"):
    raise RuntimeError("Use the isolated R2 runner; candidate paths required.")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(1, str(Path(__file__).resolve().parent.parent.parent / "Art"))
"""Stage 2: the crown that grew together over his brow, the mask under it, the shoulder, the spine.
   python3 hollow_bone.py [voxel mm]"""
from hollow_pose import *
R_ = float(sys.argv[1])/1000 if len(sys.argv) > 1 else .003; h = man(); J, hd, hp = h.J, h.hd, h.hp; tors = h.W[:, h.names.index('head')]+h.W[:, h.names.index('neck_01')] < .2; tree = cKDTree(np.where(tors[:, None], h.V, 99.)); NB = normals(h.V, h.T); t00 = time.time()
CN, CP, CR, CT, CID = [], [], [], [], [] # cones, and every centre line: where, how thick, how far along, which
def limb(pts, r0, r1, seed, flat=.72, k=.010, rough=.16, face=None, swell=.35, n=26):
    """One ridge of bone along a bent line. It ends broken, not sharpened."""
    g = np.random.default_rng(seed); pts = np.asarray(pts, float); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; L_ = u[-1]; u /= L_; t = np.linspace(0, 1, n)
    from scipy.interpolate import CubicSpline; c = CubicSpline(u, pts)(t); wob = np.cumsum(g.normal(0, .0060*L_**.5, (n, 3)), 0); wob -= wob[0]; c = c+wob*np.minimum(t*3, 1)[:, None]*.55
    from scipy.ndimage import gaussian_filter1d; kn = gaussian_filter1d(g.normal(0, 1, n), 1.2)*rough*1.9; r = (r0*(1-t)+r1*t)*(1+kn)*(1+swell*np.exp(-t*9)); f = norm(np.cross(c[-1]-c[0], g.normal(0, 1, 3))) if face is None else face
    for i in range(n-1): CN.append(cone(c[i], c[i+1], r[i], r[i+1], k, flat, f))
    m = 5; s = np.linspace(0, 1, n*m); CP.append(np.stack([np.interp(s, t, c[:, a]) for a in range(3)], 1)); CR.append(np.interp(s, t, r)); CT.append(np.stack([s, s*L_], 1)); CID.append(np.full(len(s), len(CID))); return c, r
H = lambda *a: [hp(p) for p in a]
# ---- the crown: five ridges starting in the brow, lying back along the skull and leaving it unevenly
ridge = [ # points in head space (metres of a living man), root and tip thickness
    ([(0.004, -.162, 1.742), (.004, -.128, 1.806), (.002, -.060, 1.838), (-.004, .020, 1.858), (-.004, .085, 1.892), (-.002, .115, 1.928)], .0290, .0135),
    ([(-.030, -.152, 1.738), (-.044, -.108, 1.796), (-.052, -.035, 1.830), (-.070, .045, 1.862), (-.098, .110, 1.918), (-.112, .135, 1.968)], .0280, .0115),
    ([(.034, -.150, 1.736), (.047, -.102, 1.790), (.056, -.030, 1.820), (.068, .045, 1.836), (.080, .100, 1.862)], .0270, .0145),
    ([(-.060, -.120, 1.722), (-.078, -.062, 1.764), (-.090, .020, 1.782), (-.122, .090, 1.800), (-.150, .150, 1.838)], .0250, .0105),
    ([(.062, -.114, 1.720), (.080, -.052, 1.754), (.090, .022, 1.764), (.112, .080, 1.768), (.130, .118, 1.782)], .0240, .0130)]
C_ = [limb(H(*p), a*K, b*K, 11+i, flat=.62, k=.016) for i, (p, a, b) in enumerate(ridge)]
def fork(i, at, tip, r, seed): c, rr = C_[i]; j = int(at*(len(c)-1)); q = c[j]; e = hp(tip); limb([q, q*.45+e*.55+hd((0, .006, .010)), e], r*K, r*K*.5, seed, flat=.68, k=.013, n=14)
fork(0, .30, (.006, -.075, 1.888), .0150, 31); fork(1, .38, (-.064, -.030, 1.898), .0165, 32); fork(1, .70, (-.060, .105, 1.920), .0130, 33); fork(3, .45, (-.120, .020, 1.835), .0140, 34); fork(2, .48, (.062, .000, 1.872), .0150, 35); fork(4, .45, (.112, .022, 1.800), .0125, 37); fork(0, .62, (.022, .050, 1.915), .0130, 38)
def bridge(i, a, j, b, r, seed): c, d = C_[i][0], C_[j][0]; p, q = c[int(a*(len(c)-1))], d[int(b*(len(d)-1))]; limb([p, (p+q)/2+hd((0, .004, .004)), q], r*K, r*K, seed, flat=.5, k=.018, n=10, swell=.6)
for i, a, j, b, r in ((0, .30, 1, .30, .0115), (0, .34, 2, .32, .0115), (1, .28, 3, .30, .0110), (2, .26, 4, .30, .0110), (0, .52, 1, .50, .0150), (0, .50, 2, .54, .0150), (1, .52, 3, .50, .0140), (2, .56, 4, .54, .0135), (0, .40, 1, .40, .0170), (0, .40, 2, .42, .0170), (1, .40, 3, .40, .0160), (2, .42, 4, .42, .0155), (0, .12, 1, .12, .0140), (0, .12, 2, .12, .0140), (1, .1, 3, .12, .0130), (2, .1, 4, .12, .0130)): bridge(i, a, j, b, r, 50+i*7+j)
# ---- the high shoulder: one mass of it, laid over the joint. The other has only begun.
S3 = h.R['spine_03']; L0 = J['upperarm_l']; R0 = J['upperarm_r']; up = S3@Z; bk = S3@Y; sd = S3@X
def on(p, off): _, i = tree.query(p); return h.V[i]+NB[i]*off
def lay_(ps, r0, r1, seed, off=.014, lift=None, **q): c = [on(np.asarray(p), off) for p in ps]; c = c if lift is None else c+[c[-1]+np.asarray(l) for l in lift]; return limb(c, r0, r1, seed, **q)
q = L0
A1 = lay_([q+A(-.10, .02, .06), q+A(-.03, .01, .08), q+A(.03, .0, .05)], .024, .013, 71, lift=[(.055, .015, .045), (.080, .045, .115)], flat=.6, k=.018)
A2 = lay_([q+A(-.10, .09, .04), q+A(-.02, .08, .06), q+A(.04, .06, .03)], .024, .012, 72, lift=[(.050, .060, .035), (.085, .115, .070)], flat=.6, k=.018)
A3 = lay_([q+A(-.05, -.07, .05), q+A(.02, -.06, .03), q+A(.05, -.04, -.03)], .019, .010, 73, lift=[(.042, -.018, -.012)], flat=.6, k=.018)
A4 = lay_([q+A(-.02, .11, .0), q+A(.04, .08, -.03), q+A(.06, .03, -.08)], .018, .009, 74, lift=[(.030, .030, -.035)], flat=.6, k=.018)
for a, b, s in ((A1, A2, 1), (A1, A3, 2), (A2, A4, 3), (A1, A2, 4), (A3, A4, 5)): p, r = a[0][int(25*(.15+.11*s))], b[0][int(25*(.12+.12*s))]; limb([p, on((p+r)/2, .018), r], .0130, .0130, 80+s, flat=.45, k=.020, n=9, swell=.5)
q = R0; B1 = lay_([q+A(.09, .03, .05), q+A(.03, .02, .06), q+A(-.03, .02, .03)], .017, .010, 75, lift=[(-.038, .020, .030)], flat=.6, k=.018); B2 = lay_([q+A(.07, .10, .02), q+A(.01, .09, .03), q+A(-.03, .07, -.01)], .015, .008, 76, lift=[(-.025, .042, .012)], flat=.6, k=.018); p, r = B1[0][10], B2[0][9]; limb([p, on((p+r)/2, .014), r], .010, .010, 77, flat=.45, k=.018, n=9)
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
near = D.ravel() < .034; hc = hp((0, -.045, 1.68)); gx = np.stack(np.meshgrid(*[np.arange(v) for v in vol.n], indexing='ij'), -1).reshape(-1, 3).astype(np.int32); inh = (np.abs(gx*R_+lo-hc) < .24).all(1); idx = np.flatnonzero(near | inh); P = (gx[idx]*R_+lo).astype(np.float32); del gx; d = D.ravel()[idx].copy()
cp, cr, ct, ci = np.concatenate(CP), np.concatenate(CR), np.concatenate(CT), np.concatenate(CID); ck = cKDTree(cp); dd, ii = ck.query(P, distance_upper_bound=.09, workers=-1); ok = np.isfinite(dd); ii = np.where(ok, ii, 0); off = P-cp[ii]; T_ = ct[ii]; rr = cr[ii]
# grain: long cracks and cords that run with the growth, like old driftwood
iiP = ii; nxt = np.minimum(ii+1, len(cp)-1); ax = norm(cp[nxt]-cp[np.maximum(ii-1, 0)]); rad = off-(off*ax).sum(1, keepdims=True)*ax; rl = np.linalg.norm(rad, axis=1); un = rad/(rl[:, None]+1e-6)
gr = noise(np.concatenate([un*rr[:, None]*115+ax*T_[:, 1:2]*9+ci[ii][:, None]*3.7], 1).astype(np.float32), 1., 3, 5); crack = 1-np.abs(gr)*2.6; crack = np.clip(crack, 0, 1)**4; big = noise(P, 26, 3, 6); sm_ = np.clip(rr/.02, .35, 1.2)
d = d+ok*sm_*(-.0052*gr-.0048*big+.0062*crack-.0010*noise(P, 210, 2, 7)-.0026*(1-np.abs(noise(np.concatenate([un*rr[:, None]*300+ax*T_[:, 1:2]*16+ci[ii][:, None]*2.1], 1).astype(np.float32), 1., 2, 15))*2.4)+.0014); endz = np.clip((T_[:, 0]-.86)/.14, 0, 1); d += endz*(.0045+.0085*np.abs(noise(P, 95, 2, 8)))*sm_ # broken ends
lim = np.concatenate([np.r_[np.zeros(len(c)-1), 1] for c in CP]); LAST = np.concatenate([np.full(len(c), len(c)-1) for c in CP]); st0 = np.concatenate([np.arange(len(c)) for c in CP]); e_ = np.minimum(ii+(LAST-st0)[ii], len(cp)-1); al_ = ((P-cp[e_])*ax[:]).sum(1); snap = al_+.004-.55*rr*noise(P, 60, 3, 12)*1.6-.5*(off*np.stack([ax[:, 1], -ax[:, 0], 0*ax[:, 2]], 1)).sum(1); d = np.where(ok & (T_[:, 0] > .80), np.maximum(d, snap), d) # snapped off, not grown to a point
pit = noise(P, 62, 2, 9); d += sm(pit, .34, .50)*.0050*sm_
# ---- the mask: what was his brow, gone to dark slabs that hang past the jaw
HL = h.hl(P); hx, hy, hz = HL.T; zc = 1.705; down = np.maximum(0, zc-hz); q3 = np.stack([hx/(.079+.05*0), (hy+.045)/(.124-.10*down), np.where(hz > zc, (hz-zc)/.112, -down/.235)], 1); rn = np.linalg.norm(q3, axis=1); md = (rn-1)*.085*K
w1 = noise(np.stack([hx*46, hy*46, hz*9], 1), 1., 3, 21); w2 = noise(np.stack([hx*120, hy*120, hz*24], 1), 1., 3, 22); slab = np.floor((w1*1.6+hz*9+np.abs(hx)*14)*1.7); fr = (w1*1.6+hz*9+np.abs(hx)*14)*1.7-slab; md_ = md- .0048*fr*sm(1-fr, 0, .12)-.0022*w2+.0045*np.clip(1-np.abs(w1)*3.2, 0, 1)**3; sh = np.abs(md_-.004)-.0068
axx = np.abs(hx); e1 = noise(np.stack([hx*60, hx*0+2, hz*14], 1), 1., 3, 23)*.012; e2 = noise(np.stack([hx*20, hz*0+5, hz*70], 1), 1., 2, 24)*.010
brow = 1.716+.32*np.maximum(axx-.012, 0)*(axx < .06)-.0*hx+e1; spur = np.where(axx < .0135*np.clip((hz-1.640)/.070, 0, 1)+.0*hx, -1., 1.) # over the eyes, and down between them
low = np.where(hx > 0, 1.600, 1.575)+.9*np.maximum(0, .060-axx)+.55*np.maximum(0, hy+.05)+e1*2.2; inner = .058+.10*np.maximum(0, 1.62-hz)*0+e2*1.3+.012*sm(hz, 1.66, 1.70)*0
front = hy < -.045; hole = front & (hz < brow) & (axx < inner) & (spur > 0); edge = np.full(len(P), -.02, np.float32); cut = np.minimum.reduce([np.where(hz < brow, 1., -1.)]) # signed enough for a clean edge
eo = np.minimum(np.minimum(brow-hz, inner-axx), np.maximum(axx-.0135*np.clip((hz-1.640)/.070, 0, 1), (1.640-hz)))*K; eo = np.where(front, eo, -.05); el = np.maximum((low-hz)*K*.7, (hy-(.012+1.1*np.maximum(0, hz-1.70)+e1*2))*K*.8); sh = np.maximum(np.maximum(sh, eo), el); sh = np.where(inh[idx], sh, .05)
strands = np.where((hz < low+.06) & (hy < -.02), .0045*np.abs(np.sin(hx*330+w1*5)), 0); sh = sh+strands*sm(low+.06-hz, 0, .06)
kk = .020; qq = np.maximum(kk-np.abs(d-sh), 0)/kk; f = np.minimum(d, sh)-qq*qq*kk*.25; D[:] = np.maximum(D, .003); D.ravel()[idx] = f; V, T = clean(*vol.mesh(D), 500); V = relax(V, T, 1, .35); print('bone', len(V), 'points', round(time.time()-t00), 's')
# ================= colour
tr = cKDTree(P[::1]); _, I = tr.query(V, workers=-1); C3 = lambda *c: np.float32([c]); mix = lambda a, b, t: a*(1-t[:, None])+b*t[:, None]
isM = sm(d[I]-sh[I], -.004, .010); n1, n2, n3 = noise(V, 9, 4, 1), noise(V, 40, 4, 2), noise(V, 190, 3, 3); cav = np.clip(crack[I]*.9+sm(pit[I], .30, .5)*.7+.6*sm(-gr[I], .05, .45), 0, 1)
bone = C3(.300, .262, .210)*(1+.22*n1+.20*n2+.14*n3)[:, None]; bone = mix(bone, C3(.185, .155, .130), sm(n1+.5*n2, -.05, .5)*.75); bone = mix(bone, C3(.052, .042, .038), cav*.55); rt = 1-sm(T_[I][:, 0], .10, .55); crownp = ci[iiP[I]] < len(ridge); bone = mix(bone, C3(.080, .068, .066)*(1+.5*n2)[:, None], np.clip(rt*np.where(crownp, 1.05, .55)+.25*n1, 0, 1)*.9); bone = mix(bone, C3(.37, .33, .27), sm(T_[I][:, 0], .7, 1.)*.30*(1-cav)) # ash and soot sit in the roots
ec = np.exp(-np.maximum(0, -np.maximum(eo, el)[I])/.004); msk = C3(.145, .117, .102)*(1+.22*n2+.16*w2[I])[:, None]; msk = mix(msk, C3(.120, .106, .106), np.clip(sm(fr[I], .55, .95)*.7+.35*sm(n2, .1, .5), 0, 1)*.6); msk = mix(msk, C3(.060, .046, .042), np.clip(np.clip(1-np.abs(w1[I])*3.2, 0, 1)**2, 0, 1)*.55); msk = mix(msk, C3(.170, .150, .135), ec*.35)
col = np.clip(mix(bone, msk, isM), .004, 1); hz_ = h.hl(V)[:, 2]; onhead = (ci[iiP[I]] < 5+7+12) | (isM > .4); dark = np.where(onhead,  .74+.26*sm(hz_+.02*n2, 1.745, 1.850),  .75+.25*sm(T_[I][:, 0], .2, .8)); col = np.clip(col*dark[:, None], .004, 1); rough = np.clip(.72+.12*n2-.10*isM+.1*cav, .35, .97); ao = np.clip(1-.65*cav*(1-isM)-.4*isM*np.clip(1-np.abs(w1[I])*3, 0, 1), .15, 1)
np.savez(OUTD+'bone.npz', V=V, T=T, col=col.astype(np.float32), rough=rough.astype(np.float32), ao=ao.astype(np.float32), part=np.where(onhead, 0, np.where(ci[iiP[I]] < 24+9, 1, np.where(ci[iiP[I]] < 24+12, 2, 3))).astype(np.int8), eye=np.array([h.eyeP['l'], h.eyeP['r']])); print('done', round(time.time()-t00), 's')
