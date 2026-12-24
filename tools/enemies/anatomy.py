"""What is under everything else: starved, corded, long-dead bodies. All measures in metres; x is his left, -y is the front, z is up."""
from forge import *
def limb(l, a, b, prof, bone, k=.018, ax=(1, 0, 0)):
    """prof: along, side, front, r0, r1... each a muscle: from t0 to t1, pushed out sideways and forward."""
    a, b = np.array(a), np.array(b); d = norm(b-a); fr = norm(A(0, -1, 0)-d*(-d[1])); sd = np.cross(d, fr); Ln = np.linalg.norm(b-a)
    for i, (t0, t1, s, f, r0, r1) in enumerate(prof): # full in one place, a different one for each, and drawn out to nothing at the ends
        u = np.linspace(0, 1, 7); pk = (.34, .52, .42, .60, .38, .50)[i % 6]; w = np.where(u < pk, u/pk, (1-u)/(1-pk)); w = w*w*(3-2*w); P_ = [a+d*Ln*(t0+(t1-t0)*x)+(sd*s+fr*f)*(1+.25*y) for x, y in zip(u, w)]; l.line(P_, r0*.55+(r1-r0*.55)*w, k, bone)
def hand(l, H, s, k=1., claw=0., curl=.5, fat=1., spread=1.):
    w, e = H['hand'+s], H['lowerarm'+s]; d = norm(H['fingers'+s]-w); g = 1 if s == '_l' else -1; pal = norm(np.cross(d, A(0, 1, 0))*g); pal = norm(pal-d*(pal@d)); acr = np.cross(d, pal)*g # d down the hand, pal out of the palm (towards the body), acr towards the thumb (front)
    pal = norm(A(-g, 0, 0)-d*(A(-g, 0, 0)@d)); acr = norm(np.cross(pal, d))*g; acr = acr if acr[1] < 0 else -acr; B = 'hand'+s; f = fat*k
    l.ell(w+d*.045*k, (.016*f, .036*f, .050*k), .014, B, np.stack([pal, acr, d], 1))
    for i in range(4):
        o = (1.5-i)*.0185*f*spread; ln = (.036, .041, .039, .031)[i]*k; b0 = w+d*(.016*k)+acr*o*.55; k1 = w+d*(.082-.004*abs(i-1.2))*k+acr*o-pal*.004; l.cone(b0, k1, .0055*f, .0085*f, .007, B); l.ell(k1-pal*.002, (.0098*f,)*3, .005, B); p = k1; dd = norm(d+acr*(1.5-i)*.09*spread)
        for j in range(3): dd = norm(dd+pal*curl*(.55 if j else .25)); q = p+dd*ln*(1, .78, .62)[j]; l.cone(p, q, .0076*f*(1-.12*j), .0068*f*(1-.14*j), .004, B); l.ell(q, (.0080*f*(1-.12*j),)*3, .004, B); p = q
        if claw: l.cone(p-dd*.004, p+norm(dd+pal*.35)*.034*claw*k, .0062*f, .0010, .002, B)
    p = w+d*.022*k+acr*.026*f; dd = norm(d*.75+acr*.62+pal*.25)
    for j in range(2): q = p+dd*(.040, .032)[j]*k; l.cone(p, q, .0105*f-.002*j, .0085*f-.0012*j, .006, B); p = q; dd = norm(dd+d*.4+pal*.25)
    if claw: l.cone(p, p+dd*.028*claw*k, .0066*f, .001, .002, B)
    return w+d*.075*k+pal*.018, d, pal, acr # where something held would be
def foot(l, H, s, k=1., claw=0.):
    f, B = H['foot'+s], 'foot'+s; g = 1 if s == '_l' else -1; z0 = 0.; hl, bl = A(f[0], f[1]+.035, z0+.030), A(f[0]+g*.014, f[1]-.125*k, z0+.020)
    l.ell(hl, (.030, .038, .034), .02, B).cone(A(f[0], f[1]+.005, .085), bl, .034, .021, .03, B).ell(A(f[0]+g*.020, f[1]-.060, .024), (.032, .075, .022), .02, B)
    for i in range(5): x = bl[0]+g*(-.030+.0155*i); y = bl[1]-(.004, .0, -.004, -.012, -.022)[i]; r = .0125 if i == 0 else .0088; l.cone(A(x, y+.02, .018), A(x+g*.003*i, y-.036*k, .010), r, r*.85, .008, B); claw and l.cone(A(x, y-.034*k, .012), A(x, y-.066*k, .002), r*.7, .001, .002, B)
def body(H, gaunt=1., bulk=1., res=.0042, head=True, belly=0., claws=0., feet=True, curl=.55, hands=True, limbs=('_l', '_r'), tris=6500, ribs=1.):
    """gaunt 1 is skin on bone; 0 is a strong man."""
    l = Layer('body', 'skin', res, tris); s3, s2, s1, pv, nk, hd = [H[k] for k in ('spine_03', 'spine_02', 'spine_01', 'pelvis', 'neck_01', 'head')]; g_, m = gaunt, (1.22-.36*gaunt)*bulk
    tw = norm(s3-s1); up = norm(nk-s3); Rb = frame(up, (1, 0, 0)); bk = Rb[:, 1]; bk = bk if bk[1] > 0 else -bk; rc = s3+up*.015
    Rq = np.stack([A(1, 0, 0), bk, up], 1); l.ell(rc, (.138*bulk**.5, .100*bulk**.5, .172), .02, 'spine_03', Rq); l.ell(s2+A(0, .004, .01), (.108+.03*belly, .076+.05*belly, .11), .05, 'spine_02'); l.ell(s1+A(0, .0, .02), (.112+.03*belly, .078+.05*belly, .085), .05, 'spine_01'); l.ell(pv+A(0, .008, -.005), (.138, .092, .085), .04, 'pelvis')
    if g_ > .3: l.ell(s2+A(0, -.092, -.02), (.080, .045*g_, .085), .05, None, op=1) # the hollow under the ribs
    for s in (-1, 1): # hip bones, collar bones, shoulder blades, chest, back
        k = '_l' if s > 0 else '_r'; sh = H['upperarm'+k]; l.line([pv+A(s*.055, -.070, -.035), pv+A(s*.105, -.066, .045), pv+A(s*.124, -.010, .062), pv+A(s*.09, .062, .050)], [.010, .013, .013, .010], .045, 'pelvis')
        l.line([rc+A(s*.018, -.082, .118), rc+A(s*.075, -.092, .128), sh+A(-s*.035, -.012, .034)], [.010, .0085, .011], .010+.02*(1-g_), 'clavicle'+k)
        l.ell(rc+bk*.078+A(s*.082, .0, .052), (.055, .014, .072), .022, 'clavicle'+k, Rq@rot(0, s*.18, s*.30)); l.line([rc+bk*.092+A(s*.032, 0, .066), rc+bk*.088+A(s*.10, 0, .098), sh+A(s*.012, .024, .030)], [.007, .009, .013], .012, 'clavicle'+k)
        l.ell(rc-bk*.074+A(s*.070, 0, .058), (.066*m, .020*m, .046*m), .04, 'spine_03', Rq@rot(0, -s*.35, s*.30)); l.cone(nk+A(s*.030, .020, .035), sh+A(-s*.030, .012, .035), .026*m, .022*m, .04, 'clavicle'+k); l.cone(rc+bk*.050+A(s*.115, 0, .02), s1+A(s*.055, .055, .05), .028*m, .018*m, .035, 'spine_02')
        l.line([s3+bk*.075+A(s*.022, 0, .10), s2+A(s*.024, .068, 0), pv+A(s*.026, .078, .03)], [.017*m, .020*m, .016*m], .02, 'spine_02')
        l.ell(sh+A(s*.012, 0, -.022), (.037*m, .042*m, .058*m), .035, 'upperarm'+k, rot(0, s*.35, 0)) # shoulder
        l.ell(pv+A(s*.062, .062, -.065), (.062*m, .050*m, .070*m), .03, 'pelvis')
        if ribs*g_ > .3: # the ribs, each running round and down to the breastbone
            for i in range(8):
                z = .118-.036*i; w = .134*bulk**.5*math.sqrt(max(.02, 1-(z/.185)**2)); dp = .098*bulk**.5*math.sqrt(max(.02, 1-(z/.185)**2)); a = np.linspace(.35, 2.92-.10*max(0, i-4), 9); pts = [rc+Rq@A(s*math.sin(t)*w, -(-math.cos(PI-t))*0+math.cos(t)*dp, z-.050*(t/PI)**1.4+(.035*max(0, i-4)*.35*(t/PI)**3)) for t in a]; l.line(pts, .0068*ribs, .0085, 'spine_03')
    l.line([rc-bk*.094+A(0, 0, .10), rc-bk*.104+A(0, 0, -.02), rc-bk*.098+A(0, 0, -.075)], [.013, .011, .007], .014, 'spine_03')
    ch = np.array([pv+A(0, .080, .00), s1+A(0, .084, .03), s2+A(0, .082, .03), s3+bk*.098, s3+bk*.104+up*.08, nk+A(0, .062, .0), nk+(hd-nk)*.5+A(0, .050, 0)]); u = np.linspace(0, 1, 17) # the spine
    for i, t in enumerate(u): q = A(*[np.interp(t, np.linspace(0, 1, len(ch)), ch[:, j]) for j in range(3)]); l.ell(q, (.0095, .013*(.6+.6*g_), .012), .009, ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_03', 'neck_01'][min(5, int(t*6))])
    top = hd+A(0, .012, .045); l.cone(nk+A(0, .012, -.02), top, .046*m**.5, .043*m**.5, .025, 'neck_01'); l.cone(nk+A(0, -.030, .01), hd+A(0, -.040, .012), .017, .015, .02, 'neck_01'); l.ell((nk+hd)/2+A(0, -.046, .004), (.010, .010, .013), .010, 'neck_01')
    [l.line([nk+A(s*.012, -.060, -.012), nk+(hd-nk)*.5+A(s*.032, -.030, .01), hd+A(s*.052, .012, .050)], [.0075, .0105, .010], .010, 'neck_01') for s in (-1, 1)]
    grip = {}
    for s in ('_l', '_r'):
        if s in limbs: # arms
            a, b, c = H['upperarm'+s], H['lowerarm'+s], H['hand'+s]; l.cone(a, b, .026*m, .019*m, .03, 'upperarm'+s); limb(l, a, b, [(.10, .95, 0, .013*m, .014, .027*m), (.05, .98, 0, -.016*m, .014, .025*m), (.45, .98, .010, .0, .010, .016*m)], 'upperarm'+s, .014)
            l.ell(b+A(0, .018, .004), (.017, .015, .021), .012, 'lowerarm'+s); limb(l, b, c, [(.0, .62, .010, .009, .018, .025*m), (.02, .58, -.012, -.004, .016, .022*m), (.0, 1.0, .009, -.002, .012, .0125), (.0, 1.0, -.009, .002, .012, .0115), (.35, 1., 0, .010, .004, .0060), (.35, 1., .004, -.011, .004, .0055)], 'lowerarm'+s, .010); l.ell(c, (.017, .023, .016), .012, 'hand'+s)
            if hands: grip[s] = hand(l, H, s, claw=claws, curl=curl, fat=.92+.12*bulk)
        a, b, c = H['thigh'+s], H['calf'+s], H['foot'+s]; g = 1 if s == '_l' else -1; l.ell(a+A(g*.045, 0, .0), (.022, .034, .050), .05, 'thigh'+s); l.cone(a+A(0, 0, .0), b, .046*m, .030*m, .04, 'thigh'+s)
        limb(l, a, b, [(.05, .98, .0, .024*m, .020, .036*m), (.15, .92, .026*m*g, .010, .018, .031*m), (.10, .90, -.028*m*g, .006, .018, .032*m), (.08, 1.0, .012, -.026*m, .018, .034*m), (.08, 1.0, -.014, -.024*m, .018, .032*m)], 'thigh'+s, .016)
        l.ell(b+A(0, -.030, .006), (.021, .014, .026), .012, 'calf'+s); l.cone(b, c, .030, .019, .02, 'calf'+s); l.line([b+A(0, -.026, -.04), (b+c)/2+A(0, -.020, 0), c+A(0, -.014, .02)], [.011, .0085, .008], .008, 'calf'+s); limb(l, b, c, [(.03, .62, .014*g, -.026*m, .014, .031*m), (.03, .56, -.016*g, -.024*m, .014, .029*m)], 'calf'+s, .014); l.line([(b+c)/2+A(0, .030, -.02), c+A(0, .036, -.02)], [.010, .0085], .010, 'calf'+s); [l.ell(c+A(q*.026, .004, -.008), (.013, .015, .015), .010, 'calf'+s) for q in (-1, 1)]
        if feet: foot(l, H, s, claw=claws*.6)
    if head: l.head = face(Layer('head', 'skin', .0023, 3000, dens=1.7), H, gaunt, **(head if isinstance(head, dict) else {}))
    l.grip = grip; l.bk = bk; l.up = up; return l
def face(l, H, gaunt=1., wide=1., long_=1., jaw=1., open_=.22, nose=.35, brow=1., K=1.):
    """A head that has been dead a good while: sockets, cheekbones, teeth, whatever is left of a nose."""
    h = H['head']; q = lambda x, y, z: h+A(x*wide, y, z*long_)*K; B = 'head'; j = lambda x, y, z: h+A(x*wide*jaw, y-.010*open_, (z-.034*open_*(1 if y < .0 else .3))*long_)*K; k = K
    l.ell(q(0, .010, .120), (.069*wide*k, .088*k, .080*long_*k), .02, B).ell(q(0, -.052, .098), (.053*wide*k, .036*k, .050*long_*k), .03, B).cone(q(0, -.040, .050), q(0, -.074, .036), .031*k, .024*k, .025, B)
    for s in (-1, 1):
        l.line([q(s*.058, -.020, .072), q(s*.054, -.056, .068), q(s*.032, -.081, .062)], np.array([.0095, .0120, .0085])*k, .009, B); l.line([q(s*.010, -.093, .106), q(s*.030, -.090, .112), q(s*.054, -.062, .104)], np.array([.0085, .0100, .0080])*brow*k, .009, B)
        l.ell(q(s*.0285, -.092, .087), (.0165*k, .022*k, .0125*k), .007, None, op=1); l.ell(q(s*.052, -.050, .040), (.020*k, .034*k*max(.2, gaunt), .026*k), .018, None, op=1); l.ell(q(s*.067, -.040, .118), (.012*k, .026*k, .026*k), .02, None, op=1)
        l.ell(q(s*.0285, -.075, .087), (.0125*k,)*3, .0025, B); l.line([q(s*.012, -.0915, .083), q(s*.029, -.0915, .0745), q(s*.044, -.079, .082)], .0032*k, .004, B); l.line([q(s*.013, -.093, .092), q(s*.029, -.0935, .0985), q(s*.045, -.080, .092)], .0036*k, .004, B)
        l.ell(q(s*.071, .012, .080), (.007*k, .018*k, .028*k), .006, B, rot(0, s*.10, s*.35)); l.ell(q(s*.078, .006, .080), (.006*k, .010*k, .018*k), .004, None, op=1)
        l.line([j(s*.054, .004, .048), j(s*.051, -.010, .006), j(s*.030, -.060, -.020), j(0, -.080, -.024)], np.array([.010, .0115, .0115, .0135])*k, .014, 'jaw'); l.cone(q(s*.048, -.030, .066), j(s*.046, -.020, .004), .013*k, .011*k, .016, 'jaw'); l.cone(q(s*.040, -.062, .058), j(s*.034, -.060, -.012), .0062*k*(1.6-gaunt*.9), .0065*k, .012, 'jaw'); l.ell(q(s*.030, -.070, .050), (.018*k, .018*k, .020*k), .014, B)
    if nose > .5: l.line([q(0, -.092, .098), q(0, -.108, .074), q(0, -.112, .062)], np.array([.0075, .0085, .0105])*k, .008, B); [l.ell(q(s*.0085, -.104, .060), (.0075*k,)*3, .005, B).ell(q(s*.006, -.110, .053), (.0040*k, .006*k, .005*k), .002, None, op=1) for s in (-1, 1)]
    else: l.line([q(0, -.092, .100), q(0, -.101, .084)], np.array([.0070, .0055])*k, .006, B); l.ell(q(0, -.098, .067), (.0105*k, .016*k, .0135*k), .003, None, op=1); l.box(q(0, -.092, .068), (.0012*k, .010*k, .012*k), None, .001, .002, B)
    l.ell(q(0, -.072, .018-.017*open_), (.030*k, .034*k, (.0075+.017*open_)*k), .007, None, op=1) # the mouth
    for i in range(12): # teeth, worn and uneven
        a = (i-5.5)/5.5*1.12; x, y = math.sin(a)*.0285, -.0885+(1-math.cos(a))*.040; r2 = .5+.5*math.sin(i*7.3)
        if i not in (2, 9) or gaunt < .5: l.cone(q(x, y, .037), q(x*.98, y-.001, .0195-.004*r2), .0040*k, .0024*k, .0012, B)
        if i % 5 != 3: l.cone(j(x*.94, y+.004, -.004), j(x*.95, y+.002, .0135+.004*r2), .0038*k, .0022*k, .0012, 'jaw')
    return l
if __name__ == '__main__':
    import clay; H = skeleton(); b = body(H).mesh(); h = b.head.mesh(); print(len(b.V), len(h.V)); clay.show([b, h], '/tmp/en/body.jpg', zoom=2.05, views=((0, -1), (.75, -.66))); clay.show([b, h], '/tmp/en/head.jpg', zoom=.42, cz=1.63, views=((0, -1), (.8, -.6)), res=(1500, 900))
