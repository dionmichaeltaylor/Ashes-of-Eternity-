"""Everyone who is not a thrall: villagers, the soldiers and the choir who come for them, and what waits in the chapel.
   python3 folk.py ORIGINAL_DIR RUINED_DIR OUT_DIR [names]"""
import sys, os, re, textwrap
ORIG, RUIN, DEST_ = sys.argv[1:4]; ALL = dict(Farmer='HuskMan', Merchant='HuskOld', Villager='HuskWoman', Elira='HuskWoman', Soldier='HuskMan', Chorister='HuskOld', Rootwed='+HuskMan', Choir='+HuskOld'); NAMES = sys.argv[4].split(',') if len(sys.argv) > 4 else list(ALL); HERE = os.path.dirname(os.path.abspath(__file__)); src = open(HERE+'/thralls.py').read(); sys.argv = ['thralls.py', ORIG, DEST_]
exec(src[:src.index('for ki, kind in enumerate(KIND)')]); body = src[src.index('for ki, kind in enumerate(KIND)'):]
def part(a, b): i = body.index(a); i = body.rindex('\n', 0, i)+1; j = body.index(b, i); j = body.rindex('\n', 0, j)+1 if b != '$' else len(body); return textwrap.dedent(body[i:j])
OPEN, UNWRAP, WRITE, TOOLS, JOIN = part("sys.argv = ['x', 'y']", '# ---- starve them'), part('me.calc_loop_triangles()', 'lum = c@'), part('# put it back', '# ---- what grows'), part('PAINT = []', '# the spine breaks'), body[body.rindex('\n', 0, body.index('# ---- join on'))+1:]; JOIN = textwrap.dedent(JOIN)
GROW = part('def growth(c0', "if kind == 'HuskMan':\n        cloth_")
for ki, name in enumerate(NAMES):
    ruined = ALL[name][0] == '+'; kind = ALL[name].lstrip('+'); IN = RUIN if ruined else ORIG; ki += 20; exec(OPEN); old = None
    if ruined and me.color_attributes: at = me.color_attributes[0]; old = np.empty(len(at.data)*4, np.float32); at.data.foreach_get('color', old); old = old.reshape(-1, 4); dom = at.domain; VL = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', VL); q = np.ones((len(V), 4), np.float32); (q.__setitem__(VL, old) if dom == 'CORNER' else q.__setitem__(slice(None), old)); old = q
    if not ruined: # whole cloth and living skin, instead of what the thralls wear
        exec(UNWRAP); lum = c@np.float32([.3, .6, .1]); red = c[:, 0]-c[:, 1]; hz = H['head'][2]; n1, n2, n3 = fbm(P, 5, 5, 3.), fbm(P, 17, 4, 8.), fbm(P, 60, 3, 5.); h = np.zeros(len(P)); hd = P[:, 2] > hz-.06; hands = np.abs(P[:, 0]) > abs(H['hand_l'][0])-.20*abs(H['hand_l'][0]-H['lowerarm_l'][0])/abs(H['hand_l'][0]-H['lowerarm_l'][0]); sk = sm(lum, .26, .38)*(hd | (np.abs(P[:, 0]) > .30)); hair = hd*(1-sm(lum, .22, .34)); clo = np.clip(1-sk-hair, 0, 1)
        tone = dict(Farmer=(.165, .120, .070), Merchant=(.125, .040, .035), Villager=(.150, .130, .100), Elira=(.060, .075, .105), Soldier=(.045, .042, .044), Chorister=(.075, .070, .068))[name]; weave = np.sin((P[:, 0]+P[:, 1])*900)*np.sin(P[:, 2]*900); cl = np.array(tone)*(1+.55*n1+.35*n2+.16*n3)[:, None]*(1+.10*weave)[:, None]; legs = sm(-P[:, 2], -.62, -.50); boots = sm(-P[:, 2], -.40, -.36); cl = cl*(1-legs*.45)[:, None]; cl = cl*(1-boots)[:, None]+np.array([.040, .026, .017])*(1+.6*n2)[:, None]*boots[:, None]
        flesh = np.array([.40, .235, .155] if name not in ('Soldier', 'Chorister') else [.33, .27, .24])*(1+.24*n2+.10*n1)[:, None]; hr = np.array(dict(Merchant=(.22, .21, .20), Elira=(.030, .018, .012)).get(name, (.075, .045, .025)))*(1+.8*n3+.5*n2)[:, None]; c = cl*clo[:, None]+flesh*sk[:, None]+hr*hair[:, None]; m = np.zeros(len(P))
        for s in (-1, 1): d = np.linalg.norm((P-(H['head']+A(s*.034, -.085, .085)))*[1, .6, 1.4], axis=1); c *= (1-.70*np.exp(-(d/.020)**2))[:, None]
        mud = sm(.36-P[:, 2]+.18*n1, .0, .36); c = c*(1-mud*.7)[:, None]+np.array([.075, .052, .034])*(1+.5*n2)[:, None]*(mud*.7)[:, None]; ro = .92*clo+.62*sk+.75*hair; h = clo*(.0007*weave+.004*n2); exec(WRITE)
    if name in ('Farmer', 'Soldier', 'Rootwed', 'Merchant'): i = np.where((own == 'head') & (V[:, 2] > H['head'][2]+.10))[0]; k_ = 1-.24*sm(V[i, 2], H['head'][2]+.10, H['head'][2]+.18); V[i, :2] = H['head'][:2]+(V[i, :2]-H['head'][:2])*k_[:, None]; V[i, 2] -= .02
    if name in ('Chorister', 'Merchant', 'Choir'): i = np.where(np.isin(own, ['spine_01', 'spine_02', 'spine_03', 'pelvis']))[0]; V[i, :2] *= [.90, .80]
    me.vertices.foreach_set('co', V.ravel()); me.update()
    exec(TOOLS); exec(GROW); s3, s2, s1, pv = [H[q] for q in ('spine_03', 'spine_02', 'spine_01', 'pelvis')]; X = s3[0]; G = me.polygons
    LINEN, WOOL, STRAW, LEATHER, STEEL, BRASS, ASHC, BLOODC, BARKC, MOSSC, WAXC = (.20, .165, .12), (.10, .072, .05), (.32, .235, .10), (.060, .036, .022), (.075, .073, .078), (.17, .115, .05), (.115, .108, .104), (.13, .012, .016), (.070, .048, .032), (.055, .072, .022), (.42, .33, .20)
    hip = lambda t: (lambda p: (lambda a, k: {'pelvis': 1-k, 'thigh_l': k*a, 'thigh_r': k*(1-a)})(float(sm(p[0]-pv[0], -.13, .13)), float(np.clip((pv[2]+.02-p[2])/.45, 0, 1)*t)))
    trunk = lambda p: (lambda t: {'spine_03': 1-t, 'spine_01': t})(float(np.clip((s3[2]+.02-p[2])/.34, 0, 1)))
    def ring(prof, w, col, rough=.9, n=40, pleat=0., m=11, hem=0., cy=0., open_=None, cx=None, inner=True, wob=0.):
        """A garment as a stack of ellipses: height, half width, half depth. Open in front where open_ says so."""
        s = nv; pr = np.asarray(prof, float); K = max(6, len(pr)*4); u = np.linspace(0, 1, K); z, rx, ry = [np.interp(u, np.linspace(0, 1, len(pr)), pr[:, i]) for i in range(3)]; t = np.linspace(open_ or 0, TAU-(open_ or 0), n); q = np.zeros((K, n, 3)); sd = U(0, 9)
        for i in range(K): e = u[i]; r_ = 1+pleat*e*np.sin(t*m+sd)+pleat*.5*e*np.sin(t*(2*m+1)+sd*2)+wob*vn(np.cos(t)*2+sd, np.sin(t)*2, np.full(n, e*3.)); q[i] = np.stack([(X if cx is None else cx)+np.sin(t)*rx[i]*r_, cy-np.cos(t)*ry[i]*r_, z[i]-hem*(e > .98)*(.5+.5*np.sin(t*5+sd))*r_], 1)
        F = grid(K, n); add(q.reshape(-1, 3), F, w, 0)
        if inner: add((q*.985+np.array([X, cy, 0])*[.015, .015, 0]+q*[0, 0, .015]).reshape(-1, 3), [f[::-1] for f in F], w, 0)
        mk(col, rough, s)
    def belt(col=LEATHER, z=None): z = z or pv[2]+.085; ring([(z+.028, .176*fat, .150*fat), (z-.028, .184*fat, .156*fat)], 'pelvis', col, .7, 30)
    def hood(col, deep=.02, w=.0): # rises over the crown and hangs over the brow
        c0 = H['head']+A(0, 0, .09); s = nv; K, n = 12, 26; q = np.zeros((K, n, 3)); a0 = .60
        for i in range(K):
            e = i/(K-1); ph = e*2.35; t = np.linspace(a0*(1-.25*e), TAU-a0*(1-.25*e), n); r_ = .148+w+.05*e*e; q[i] = np.stack([c0[0]+np.sin(t)*r_*max(.12, math.sin(min(ph, 1.75))), c0[1]+.012-np.cos(t)*(r_*1.12)*max(.12, math.sin(min(ph, 1.75)))-deep*(1-e)-.03, c0[2]+.165*math.cos(ph)+.012*np.cos(t*3)], 1)
        F = grid(K, n); neck = lambda p: (lambda k: {'head': k, 'spine_03': 1-k})(float(sm(p[2], c0[2]-.20, c0[2]-.04))); add(q.reshape(-1, 3), F, neck, 0); add((q+(c0-q)*.05).reshape(-1, 3), [f[::-1] for f in F], neck, 0); top = q[0].mean(0)+A(0, 0, .010); add(np.concatenate([q[0], [top]]), [(j+1, j, n) for j in range(n-1)]+[(0, n-1, n)], 'head', 0); mk(col, .93, s)
        ring([(H['neck_01'][2]+.05, .115, .115), (H['neck_01'][2]-.02, .185, .150), (s3[2]+.05, .235, .175)], 'spine_03', np.array(col)*.92, .93, 34, .05, 7, .02, .01)
    def lathe_(c0, prof, w, col, rough=.5, n=20): s = nv; pr = np.asarray(prof, float); t = np.arange(n)/n*TAU; q = np.stack([np.stack([c0[0]+np.cos(t)*r, c0[1]+np.sin(t)*r, np.full(n, c0[2]+z)], 1) for r, z in pr]); add(q.reshape(-1, 3), grid(len(pr), n, True), w, 0); add((q+[0, 0, -.004]).reshape(-1, 3), [f[::-1] for f in grid(len(pr), n, True)], w, 0); mk(col, rough, s)
    fat = {'HuskOld': 1.16}.get(kind, 1.0 if kind == 'HuskMan' else .92)
    skirt = lambda zh, r0, col, pl=.045, t=.85, op=None, m=11: ring([(pv[2]+.10, .172*fat, .146*fat), (pv[2]-.06, .200*fat, .172*fat), ((pv[2]+zh)/2, .200*fat+r0*.6, .172*fat+r0*.6), (zh, .200*fat+r0, .172*fat+r0)], hip(t), col, .93, 46, pl, m, .02, .01, op)
    def helm(col, horned=False):
        c0 = H['head']+A(0, .0, .085); s = nv; lathe_(c0+A(0, -.004, 0), [(.004, .190), (.045, .178), (.092, .135), (.118, .060), (.124, .0), (.122, -.055), (.116, -.115), (.128, -.150)], 'head', col, .36, 22); T_([c0+A(0, -.125, .165), c0+A(0, -.140, .05), c0+A(0, -.142, -.05), c0+A(0, -.128, -.13)], [.010, .014, .013, .006], 'head', BRASS, .4, 6, 7)
        for s_ in (-1, 1): T_([c0+A(s_*.018, -.127, .012), c0+A(s_*.055, -.114, .014), c0+A(s_*.092, -.080, .018)], [.004, .011, .004], 'head', (.002, .002, .003), .9, 6, 6); T_([c0+A(s_*.016, -.137, .032), c0+A(s_*.060, -.124, .036), c0+A(s_*.108, -.076, .042)], [.009, .010, .006], 'head', BRASS, .4, 6, 6)
    def plate(col, hurt_=0.):
        ring([(s3[2]+.155, .125, .115), (s3[2]+.11, .200, .165), (s3[2]+.0, .222, .185), (s2[2]-.02, .190, .165), (s1[2]-.01, .180, .160)], trunk, col, .34, 40, .0, 1, 0, .005, None, wob=.03+hurt_)
        for z_ in (s2[2]+.01, s2[2]-.045, s2[2]-.10): ring([(z_+.012, .200, .174), (z_-.026, .206, .180)], 'spine_02' if z_ > s2[2]-.05 else 'spine_01', np.array(col)*1.25, .32, 34)
        T_([(X, -.186, s3[2]+.10), (X, -.206, s3[2]-.01), (X, -.186, s2[2]-.02)], [.004, .013, .004], trunk, BRASS, .4, 6, 7)
        for s_, k in ((1, '_l'), (-1, '_r')):
            a, b, c_ = H['upperarm'+k], H['lowerarm'+k], H['hand'+k]; ax = norm(b-a)
            for i in range(3): p = a+ax*(-.055+.055*i); T_([p-ax*.03, p, p+ax*.045], [.060+.004*i, .098-.006*i, .108-.010*i], ('clavicle' if i == 0 else 'upperarm')+k, np.array(col)*(1.2 if i % 2 else 1.), .34, 14)
            d = norm(c_-b); T_([b-d*.02, b+d*.08, c_-d*.05, c_-d*.02], [.052, .062, .050, .060], 'lowerarm'+k, col, .36, 12); T_([c_-d*.02, c_+d*.06], [.050, .042], 'hand'+k, col, .4, 9); h_, n_, f_ = H['thigh'+k], H['calf'+k], H['foot'+k]; u = norm(f_-n_); T_([n_-u*.06, n_, n_+u*.07], [.066, .082, .066], 'calf'+k, np.array(col)*1.2, .34, 12); T_([n_+u*.06, n_+u*.16, f_-u*.05], [.068, .078, .058], 'calf'+k, col, .36, 13)
    hr_ = H['hand_r']; dr = norm(H['hand_r']-H['lowerarm_r']); grip = hr_+dr*.085
    if name == 'Farmer':
        skirt(.60, .055, (.185, .135, .078)); belt(); c0 = H['head']+A(0, .005, .165); lathe_(c0, [(.006, .115), (.060, .108), (.092, .070), (.105, .010), (.112, .0), (.190, -.018), (.255, -.050), (.262, -.056)], 'head', STRAW, .95, 26); lathe_(c0, [(.108, .032), (.112, .012)], 'head', LEATHER, .8, 24); ring([(s3[2]+.15, .150, .125), (s3[2]+.06, .222, .178), (s2[2], .200, .168), (s1[2], .190, .162), (pv[2]+.02, .198, .170)], trunk, (.085, .060, .040), .93, 40, .02, 5, 0, .005, .55)
    if name == 'Merchant':
        skirt(.24, .13, (.150, .034, .034), .05, .85, .30, 9); belt(BRASS); ring([(s3[2]+.15, .160, .140), (s3[2]+.04, .250, .205), (s2[2], .235, .200), (pv[2]+.06, .222, .190)], trunk, (.150, .034, .034), .93, 40, .02, 5, 0, .005, .30); c0 = H['neck_01']+A(0, .01, -.02); n_ = 26
        for i in range(n_): t = i/n_*TAU; p = c0+A(math.sin(t)*.150, -math.cos(t)*.125, -.02*math.cos(t)-.01); blob(p, (.042, .040, .034), 'spine_03', (.16, .115, .075), .95)
        c0 = H['head']+A(0, .02, .150); lathe_(c0, [(.004, .085), (.10, .075), (.155, .035), (.150, .0), (.112, -.012)], 'head', (.045, .020, .024), .95, 22)
    if name in ('Villager', 'Elira'):
        el = name == 'Elira'; col = (.050, .070, .105) if el else (.175, .118, .080); skirt(.07, .125, col, .055, .8, None, 10); belt((.09, .05, .03)); ring([(s3[2]+.10, .150, .125), (s3[2]+.0, .196, .160), (s2[2], .172, .146), (pv[2]+.07, .166, .140)], trunk, np.array(col)*.8, .93, 34, .015, 5, 0, .004); cloth_(lambda u, v: np.stack([X+u*(.125+.05*v), -.165-.085*v+.012*np.sin(u*8), pv[2]+.08-.62*v], -1), 16, 20, hip(.75), LINEN if not el else (.24, .215, .175), 0, 3); hood((.215, .175, .130) if not el else (.085, .030, .034), .0, .012 if el else 0.)
        if el: ring([(s3[2]+.12, .20, .17), (s2[2], .26, .235), (pv[2], .30, .30), (.30, .36, .40)], lambda p: (lambda k: {'spine_03': 1-k, 'pelvis': k})(float(np.clip((s3[2]-p[2])/.7, 0, 1))), (.085, .030, .034), .94, 44, .05, 8, .03, .04, 1.05)
    if name == 'Soldier':
        plate(STEEL); helm(STEEL); skirt(.42, .07, (.050, .046, .050), .05, .85); belt(); cloth_(lambda u, v: np.stack([X+u*.115, -.215-.05*v-.01*np.cos(u*2), s3[2]+.10-.86*v], -1), 12, 30, lambda p: hip(.6)(p) if p[2] < pv[2] else trunk(p), BLOODC, 3, 4); cloth_(lambda u, v: np.stack([X+u*(.20+.06*v), .195+.10*v+.02*np.sin(u*8), s3[2]+.13-.95*v], -1), 24, 24, lambda p: hip(.4)(p) if p[2] < pv[2] else trunk(p), BLOODC, 4, 9)
        up = norm(np.cross(dr, A(0, 0, 1))*0+A(0, -1, .10)); T_([grip-up*.10, grip+up*.10], [.016, .015], 'hand_r', LEATHER, .8, 7); T_([grip+up*.10-A(.10, 0, 0), grip+up*.10, grip+up*.10+A(.10, 0, 0)], [.010, .016, .010], 'hand_r', BRASS, .4, 6); T_([grip+up*.10, grip+up*.75, grip+up*.93], [.030, .026, .001], 'hand_r', (.13, .13, .135), .22, 6, 9, flat=.22)
    if name == 'Chorister':
        skirt(.03, .13, ASHC, .05, .8, None, 9); ring([(s3[2]+.15, .165, .140), (s3[2]+.02, .262, .215), (s2[2], .240, .205), (pv[2]+.02, .232, .198)], trunk, ASHC, .95, 42, .03, 6, 0, .005); hood((.095, .088, .086), .05, .025); belt((.09, .02, .02)); c0 = H['head']+A(0, 0, .075)
        s = nv; t = np.linspace(-1.25, 1.25, 17); zz = np.linspace(.085, -.125, 9); q = np.array([[c0+A(math.sin(a)*(.098-.04*max(0, -z-.03)/.1), -math.cos(a)*.140-.02, z) for a in t] for z in zz]); add(q.reshape(-1, 3), grid(9, 17), 'head', 0); mk((.16, .15, .145), .45, s); [T_([c0+A(x, -.166+abs(x)*.42, -.04), c0+A(x, -.160+abs(x)*.42, -.105)], [.004, .004], 'head', (.002, .002, .002), .9, 5) for x in (-.045, -.027, -.009, .009, .027, .045)]; [blob(c0+A(s_*.040, -.150, .025), (.017, .010, .012), 'head', (.9, .22, .03), .9) for s_ in (-1, 1)]
        for k, s_ in (('_l', 1), ('_r', -1)): b, c_ = H['lowerarm'+k], H['hand'+k]; d = norm(c_-b); T_([H['upperarm'+k], b, b+d*.10, c_+d*.02], [.085, .082, .090, .135], lambda p, k=k, b=b, d=d: (lambda q: {'lowerarm'+k: q, 'upperarm'+k: 1-q})(float(np.clip(((p-b)@d+.05)/.10, 0, 1))), ASHC, .95, 16, 12)
        chain([(X-.06, -.20, s3[2]+.02), (X, -.235, s2[2]), (X+.06, -.20, s3[2]+.02)], trunk, .012); T_([hr_+dr*.10, hr_+dr*.10-A(0, 0, .28)], [.005, .005], 'hand_r', RUST, .6, 5); lathe_(hr_+dr*.10-A(0, 0, .42), [(.01, 0), (.055, .03), (.066, .075), (.05, .12), (.012, .15)], 'hand_r', BRASS, .4, 12); blob(hr_+dr*.10-A(0, 0, .345), (.056, .056, .030), 'hand_r', (.95, .26, .03), .9)
    if name == 'Rootwed': # he was sent to guard the shrine, and stayed when the forest came in
        plate((.060, .058, .050), .05); helm((.062, .058, .050)); skirt(.50, .06, (.040, .046, .030), .06, .85)
        def root(P_, r, w, k_=16): P_ = np.asarray(P_, float); t = np.linspace(0, 1, k_); q = np.stack([np.interp(t, np.linspace(0, 1, len(P_)), P_[:, i]) for i in range(3)], 1); q += np.stack([vn(t*7+U(0, 9), t*0, t*0+i*7.) for i in range(3)], 1)*r*1.6; T_(q, r*(1-t)**.65+.003, w, BARKC, .9, 7)
        for s_ in (-1, 1):
            c0 = H['head']+A(s_*.07, .01, .20)
            root([c0-A(0, 0, .05), c0+A(s_*.12, .02, .16), c0+A(s_*.30, -.02, .30), c0+A(s_*.34, -.10, .52)], .034, 'head', 18); root([c0+A(s_*.10, .02, .12), c0+A(s_*.10, .06, .34), c0+A(s_*.02, .02, .50)], .020, 'head', 12); root([c0+A(s_*.26, -.01, .26), c0+A(s_*.46, .05, .34), c0+A(s_*.56, .02, .48)], .017, 'head', 12); root([c0+A(s_*.17, .0, .19), c0+A(s_*.24, -.14, .30)], .014, 'head', 9)
        for i in range(5): a = i*1.3; t = np.linspace(0, 1, 9); root(np.stack([X+np.sin(a+t*3.4)*.235, -np.cos(a+t*3.4)*.205, s1[2]+.02+t*.42], 1), .024, trunk, 20)
        a, b, c_ = H['upperarm_l'], H['lowerarm_l'], H['hand_l']; d = norm(c_-b)
        for i in range(7): o = rnd.normal(0, 1, 3)*.045; root([a+o, (a+b)/2+rnd.normal(0, 1, 3)*.05, b+o], .034, 'upperarm_l', 12); e = norm(d+rnd.normal(0, 1, 3)*.30); root([b+o, (b+c_)/2+rnd.normal(0, 1, 3)*.06, c_+o, c_+e*U(.22, .46)], .040, 'lowerarm_l', 18)
        for i in range(34): p = V[rnd.integers(len(V))]; p[2] > .7 and blob(p*[1.06, 1.12, 1], (U(.03, .06), U(.03, .05), U(.012, .03)), trunk if abs(p[0]-X) < .2 else 'spine_03', MOSSC, .98) if abs(p[0]-X) < .22 else None
        for k in ('_l', '_r'): f_ = H['foot'+k]; [root([f_+A(0, 0, .22), f_+A(math.sin(q)*.10, math.cos(q)*.10, .04), f_+A(math.sin(q)*.24, math.cos(q)*.24, -.05)], .024, 'calf'+k, 9) for q in (0, 1.6, 3.2, 4.8)]
        up = norm(A(0, -1, .12)); T_([grip-up*.16, grip+up*.12], [.018, .017], 'hand_r', LEATHER, .8, 7); T_([grip+up*.12-A(.15, 0, 0), grip+up*.12, grip+up*.12+A(.15, 0, 0)], [.012, .020, .012], 'hand_r', RUST, .6, 6); T_([grip+up*.12, grip+up*.95, grip+up*1.22], [.046, .040, .004], 'hand_r', (.10, .075, .055), .45, 6, 11, flat=.22)
    extra_heads = []
    if name == 'Choir': # one voice, several mouths
        skirt(.02, .20, (.062, .050, .052), .06, .75, None, 12); belt(BRASS); ring([(s3[2]+.02, .285, .235), (s2[2], .262, .225), (pv[2]+.02, .245, .210)], trunk, (.062, .050, .052), .95, 42, .05, 7, .05, .005, .55); cloth_(lambda u, v: np.stack([X+u*.10, -.255-.07*v, s2[2]+.10-.95*v], -1), 10, 30, lambda p: hip(.6)(p) if p[2] < pv[2] else trunk(p), (.30, .25, .17), 5, 21); c0 = H['head']+A(0, .12, .16)
        for r_, w_ in ((.36, .013), (.30, .008)): t = np.linspace(0, TAU, 41); T_(np.stack([c0[0]+np.cos(t)*r_, c0[1]+0*t, c0[2]+np.sin(t)*r_], 1), [w_]*41, 'neck_01', BRASS, .4, 6)
        for i in range(17): a = -.55+i/16*(PI+1.1); d = A(math.cos(a), 0, math.sin(a)); S_(c0+d*.34, d, .26 if i % 2 == 0 else .13, .014, 'neck_01', BRASS, .4, n_=5)
        for i in range(7): a = .30+i/6*(PI-.6); p = c0+A(math.cos(a)*.36, -.02, math.sin(a)*.36); T_([p, p+A(0, 0, .13)], [.022, .019], 'neck_01', WAXC, .6, 7); blob(p+A(0, 0, .160), (.013, .013, .032), 'neck_01', (1., .5, .10), .9)
        [T_([H['neck_01']+A(s_*.03, .07, .0), c0+A(s_*.15, .0, -.10), c0+A(s_*.25, 0, .16)], [.016, .014, .012], 'neck_01', BRASS, .5, 6, 8) for s_ in (-1, 1)]
        for q in range(6): chain([(X-.24+.09*q, -.15+.05*abs(q-2.5)-.09, s3[2]+.06), (X-.24+.09*q, -.27, s2[2]-.02-.05*(q % 2))], trunk, .011)
        cl_, cr_ = H['upperarm_l'], H['upperarm_r']; extra_heads = [(cl_+A(.0, -.02, .10), (0, .55, .25), .86, 'clavicle_l'), (cr_+A(.0, -.02, .10), (0, -.60, -.25), .84, 'clavicle_r'), (cl_+A(.13, -.02, -.10), (.2, 1.25, .5), .70, 'upperarm_l'), (cr_+A(-.13, -.02, -.10), (.2, -1.25, -.5), .70, 'upperarm_r'), (A(X+.11, -.20, s3[2]+.03), (.45, .15, .15), .72, 'spine_03'), (A(X-.12, -.21, s3[2]-.03), (.5, -.2, -.15), .74, 'spine_03'), (A(X, -.22, s2[2]-.05), (.65, .0, .1), .66, 'spine_02'), (A(X+.02, .20, s3[2]+.02), (0, 0, 3.0), .78, 'spine_03')]
    # copies of his own face, grown where faces should not be
    if extra_heads:
        import bmesh
        dt = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()) if False else None; ha = np.array([o == 'head' for o in own]); fs = [p for p in me.polygons if all(ha[list(p.vertices)]) and not me.materials[p.material_index].name.startswith('scrap')]; vi_ = sorted({v for p in fs for v in p.vertices}); ix_ = {v: i for i, v in enumerate(vi_)}; uvl = me.uv_layers[0].data; hv = V[vi_]-(H['head']+A(0, 0, .03)); allv, allf, alluv, allw = [], [], [], []
        for p, r_, k_, w_ in extra_heads:
            o_ = len(allv); allv += (hv@rot(*r_).T*k_+p).tolist(); allw += [w_]*len(hv)
            for f in fs: allf.append(tuple(ix_[v]+o_ for v in f.vertices)); alluv += [tuple(uvl[l].uv) for l in f.loop_indices]
        m3 = bpy.data.meshes.new('faces'); m3.from_pydata(allv, [], allf); m3.uv_layers.new(name=me.uv_layers[0].name).data.foreach_set('uv', np.array(alluv).ravel()); m3.polygons.foreach_set('use_smooth', [True]*len(allf)); m3.materials.append([m for m in me.materials if not m.name.startswith('scrap')][0]); a3 = m3.color_attributes.new('Paint', 'FLOAT_COLOR', 'POINT'); a3.data.foreach_set('color', np.ones(len(allv)*4, np.float32)); o3 = bpy.data.objects.new('faces', m3); bpy.context.scene.collection.objects.link(o3); o3.matrix_world = ob.matrix_world; md_ = o3.modifiers.new('d', 'DECIMATE'); md_.ratio = .30
        for w_ in set(allw): o3.vertex_groups.new(name=w_).add([i for i, q in enumerate(allw) if q == w_], 1., 'REPLACE')
        bpy.ops.object.select_all(action='DESELECT'); o3.select_set(True); bpy.context.view_layer.objects.active = o3; bpy.ops.object.modifier_apply(modifier='d')
    kind = name; J = JOIN
    if old is not None: J = J.replace("np.ones(len(me.vertices)*4, np.float32)", "old.ravel()")
    if extra_heads: J = J.replace("ob.select_set(True); bpy.context.view_layer.objects.active = ob; o2.matrix_world", "ob.select_set(True); o3.select_set(True); bpy.context.view_layer.objects.active = ob; o2.matrix_world", 1)
    exec(J)
