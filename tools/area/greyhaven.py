"""Greyhaven: a farming settlement in the last light before the Ashfall.   python3 greyhaven.py OUT [samples] [size] [--mesh]"""
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit.py')).read()); rnd = np.random.default_rng(12); U = rnd.uniform
PATHS = [[(-34,-15),(-26,-14),(-19,-10),(-11,-8.5),(-4,-6),(2,-1.5),(6,4),(13,8),(21,8.6),(29,11),(38,12)], [(2,-1.5),(-4,2.5),(-10,5.5),(-16,9.5),(-21,12)], [(2,-1.5),(7,-5.5),(10,-12),(9,-22),(8,-30)], [(-11,-8.5),(-12,-3),(-13,1)], [(6,4),(4,9),(-1,13)], [(13,8),(15,4.5)], [(7,-5.5),(15,-6.5),(20,-6.8)]]
def pdist(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); b = np.full(np.broadcast(x, y).shape, 99.); wob = fbm(np.stack([x.ravel()*1., y.ravel()*1., np.zeros(x.size)], 1), .22, 2).reshape(x.shape)*1.6
    for p in PATHS:
        w = .0 if p is PATHS[0] else .35
        for (ax, ay), (bx, by) in zip(p[:-1], p[1:]): dx, dy = bx-ax, by-ay; t = np.clip(((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy), 0, 1); b = np.minimum(b, np.hypot(x-ax-t*dx, y-ay-t*dy)+w)
    return np.minimum(b, np.hypot((x-2.2)*.85, y+1.2)-2.6)+wob*.35
FIELD = (12.5, 29., -21.5, -10.5); PLOW = (-8., 5.5, -21.5, -11.5); inside = lambda r, x, y, m=.6: smooth(x, r[0]-m, r[0]+m)*smooth(-x, -r[1]-m, -r[1]+m)*smooth(y, r[2]-m, r[2]+m)*smooth(-y, -r[3]-m, -r[3]+m)
FLAT = [(-17,-15.2,4.2),(-8.6,-1.2,3.9),(9.2,-9.6,0),(16.8,1.9,4.),(-3.5,15,4.2),(21,-3.2,3.9),(-19.5,2.2,6.2),(-23.5,14.6,4.),(12.8,-7.8,0)]
def raw(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); p = np.stack([x.ravel(), y.ravel(), np.zeros(x.size)], 1); z = (fbm(p, .055, 3)*2.0+fbm(p, .19, 2)*.38).reshape(x.shape); e = np.maximum(np.maximum(np.abs(x+1)-30, 0)/9, np.maximum(np.maximum(y-19, -y-23.5), 0)/7); z = z+4.2*e**1.5+1.5*np.exp(-((x+23.5)**2+(y-14.6)**2)/50); return z
_fl = [(a, b, r, float(raw(a, b))) for a, b, r in FLAT if r]
def land(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); z = raw(x, y)
    for a, b, r, h in _fl: k = smooth(-np.hypot(x-a, y-b), -r-2.2, -r); z = z*(1-k)+h*k
    d = pdist(x, y); k = smooth(-d, -1.9, -.4); p = np.stack([x.ravel(), y.ravel(), np.ones(x.size)], 1); z = z-.13*k+k*(fbm(p, 1.3, 2)*.09).reshape(x.shape); f = inside(PLOW, x, y); z = z+f*.10*np.sin(x*TAU/1.05); return z+(1-k)*(fbm(p, .9, 2)*.07).reshape(x.shape)
walk = land; terrain(-40, 40, -32, 32)
# ---------------------------------------------------------------- buildings
def roof(w, d, z, rise, over=.55, mat='thatch', thick=.34, tint=1., sag=.10):
    """Two thick slopes meeting on a ridge along x, bowed with age and ragged at the eaves."""
    if mat == 'thatch': return shingles(w, d, z, rise, over, thick*.7, tint, sag)
    n, m = 25, 13; X = np.linspace(-w/2-over, w/2+over, n)
    for s in (-1, 1):
        t = np.linspace(0, 1, m); P = np.zeros((n, m, 3))
        for i, x in enumerate(X):
            sg = sag*(1-(2*x/w)**2)
            for j, k in enumerate(t): y = (d/2+over)*k; zz = z+rise*(1-k*(1+over*.0))-(over*rise/(d/2))*0-rise*over/(d/2)*k*.9-sg*(1-k)+thick; b = .05*float(vn(x*2.2, k*5+s*9, 1.))+.035*float(vn(x*7, k*16, s*3.)); P[i, j] = (x, s*(y+.03*float(vn(x*3, 4., s))*(k > .9)), zz+b+.10*math.exp(-(k/.07)**2))
        sheet(mat, P, 1., tint*U(.92, 1.06), 1., flip=s > 0); E_ = P[:, -1]; low = E_+A(0, -s*.16, 0)-ez*(thick+.05*np.array([float(vn(x*6, 2., s*5.)) for x in X]))[:, None]; sheet(mat, np.stack([E_, (E_+low)/2+A(0, s*.03, 0), low], 1), 1., tint*.72, .8, flip=s > 0)
        for e, i in ((-1, 0), (1, -1)): G = P[i]; g = G-ez*thick*.9+A(-e*.05, 0, 0); sheet(mat, np.stack([G, g], 0), 1., tint*.7, .7, flip=(s > 0) == (e > 0))
        for e in (-1, 1): beam((e*(w/2+over*.72), s*.02, z+rise-.02), (e*(w/2+over*.72), s*(d/2+over*.9), z-rise*over/(d/2)*.8), .12, .18, tint=.75)
    if mat == 'thatch':
        for i in range(int(w/.45)): x = -w/2+.2+i*.45; [beam((x-.13, s*.16, z+rise+thick+.03), (x+.13, s*.44, z+rise+thick-.16), .035, .03, tint=.8, seg=1, ends=False, dens=.5) for s in (-1, 1)]
def shingles(w, d, z, rise, over, thick, tint, sag):
    """Split boards laid course over course: none the same width, some slipped, some gone."""
    X0, X1 = -w/2-over, w/2+over; run = d/2+over; SL = math.hypot(run, rise+rise*over/(d/2)*.9); nc = int(SL/.33); at = lambda x, k, s: A(x, s*run*k, z+rise*(1-k)-rise*over/(d/2)*k*.9-sag*(1-(2*x/w)**2)*(1-k)+thick*.55)
    for s in (-1, 1):
        n_ = A(0, s*(rise*(1+over/(d/2)*.9)), run); n_ /= np.linalg.norm(n_); dn = at(0, 1, s)-at(0, 0, s); dn[0] = 0; dn /= np.linalg.norm(dn); V, F, UV, LU, TN = [], [], [], [], []
        g = np.linspace(X0, X1, 9); sheet('wood', np.array([[at(x, k, s)-n_*.02 for k in np.linspace(0, 1, 7)] for x in g]), 1., tint*.62, .5, flip=s > 0); sheet('wood', np.array([[at(x, k, s)-n_*.10 for k in np.linspace(0, 1, 4)] for x in g]), 1., tint*.4, .4, flip=s < 0)
        for j in range(nc):
            x = X0-U(0, .1); base = U(.86, 1.10)
            while x < X1-.04:
                q = min(U(.13, .30), X1+.05-x); sl = U(-.03, .035)+(U(.05, .14) if U() < .05 else 0); k0, k1 = j/nc-.012, (j+1.30)/nc; tn = tint*base*U(.62, 1.22)
                gone = U() <= .018; keep_ = rnd.bit_generator.state
                if True:
                    a, b = at(x+.006, max(0, k0), s), at(x+q-.006, max(0, k0), s); c, e = at(x+q-.006, min(1.03, k1), s)+dn*sl, at(x+.006, min(1.03, k1), s)+dn*(sl+U(-.02, .02)); up = .030+U(0, .022); a = a+n_*.004; b = b+n_*.004; c = c+n_*up; e = e+n_*(up+U(-.01, .01)); o = len(V); V += [a, b, c, e, e, c, c-n_*(up+.004), e-n_*(up+.004)]; f = [[o, o+3, o+2, o+1], [o+4, o+7, o+6, o+5]]; F += f if s < 0 else [h[::-1] for h in f]; ou = U(0, 9, 2); UV += [ou, ou+[q, 0], ou+[q, .46], ou+[0, .46], ou+[0, .46], ou+[q, .46], ou+[q, .5], ou+[0, .5]]; lx = lambda x_: np.clip((x_-X0)/(X1-X0), 0, 1); lk = lambda k_: np.clip(k_, 0, 1); LU += [(lx(x), lk(k0)), (lx(x+q), lk(k0)), (lx(x+q), lk(k1)), (lx(x), lk(k1))]+[(lx(x), lk(k1)), (lx(x+q), lk(k1))]*1+[(lx(x+q), lk(k1)), (lx(x), lk(k1))]; TN += [tn]*4+[tn*.45]*4
                if gone: rnd.bit_generator.state = keep_
                x += q
        add('wood', np.array(V), np.array(F), np.array(UV), np.array(LU), (X1-X0, SL), np.array(TN), .8)
        for e in (-1, 1): beam((e*(w/2+over*.86), s*.02, z+rise+thick*.42), at(e*(w/2+over*.86), 1.0, s)-n_*.10, .10, .22, tint=.62)
    n = int((X1-X0)/.42); [beam(at(X0+(i-.05)*(X1-X0)/n, 0, 1)+A(0, 0, .05+.02*(i % 2)), at(X0+(i+1.05)*(X1-X0)/n, 0, 1)+A(0, 0, .05+.02*(i % 2)), .24, .07, tint=tint*U(.6, .9), seg=1) for i in range(n)]
def cottage(w=5.4, d=4.2, h=2.35, rise=2.1, door=0., chim=1, tint=1., side=1, warm=True):
    def f():
        for s, a, b, L in ((-1, ex, ey, w), (1, -ex, ey, w), (1, ey, ex, d), (-1, -ey, ex, d)): # stone footing
            o = b*s*(d if L == w else w)/2-a*L/2
            for zc, hh in ((.10, .50), (.54, .37), (.87, .30)):
                q = 0.
                while q < L-.05:
                    ll = min(U(.32, .74), L-q); ll = L-q if L-q-ll < .16 else ll; c = o+a*(q+ll/2)+ez*zc
                    if not (L == w and s < 0 and abs(c[0]-door) < .48+ll/2 and zc > .3): slab(c, a, ez, ll*.98, hh*.97, 'wall', 4, tint=U(.66, 1.08), dens=.8, chip=.5)
                    q += ll
        for s, a, b, L in ((-1, ex, ey, w), (1, -ex, ey, w), (1, ey, ex, d), (-1, -ey, ex, d)):
            o = b*s*((d if L == w else w)/2-.06)-a*L/2; n = 12; t = np.linspace(0, L, n); zz = np.linspace(.40, h+.05, 6); N_ = b*s; P = np.array([[o+a*q+ez*k+N_*(.018*float(vn(q*1.4+L, k*1.7, s*4.))) for k in zz] for q in t]); sheet('plaster', P, 1., tint*U(.95, 1.05), .9)
            for q in np.linspace(.09, L-.09, 4 if L == w else 3): beam(o+a*q+N_*.05+ez*1.0, o+a*q+N_*.05+ez*(h+.05), .17, .12, tint=U(.55, .75))
            for k in (1.04, h*.76, h): L == w and s < 0 and k < 2.2 and [beam(o+a*max(0, q0)+N_*.05+ez*k, o+a*q1+N_*.05+ez*k, .12, .15, tint=U(.55, .75), seg=3) for q0, q1 in ((0, door+w/2-.6), (door+w/2+.6, L)) if q1-q0 > .3] or beam(o+N_*.05+ez*k, o+a*L+N_*.05+ez*k, .12, .15, tint=U(.55, .75), seg=4)
            q0 = L*.12; beam(o+a*q0+N_*.05+ez*1.1, o+a*(q0+L*.18)+N_*.05+ez*h*.62, .11, .11, tint=.62)
            if L == d: # gable
                G = np.array([[o+a*q+N_*.0+ez*(h+k*max(0., rise*(1-abs(q-L/2)/(L/2)))) for k in (0, .5, 1)] for q in t]); sheet('plaster', G, 1., tint*.95, .7); beam(o+a*L/2+N_*.05+ez*h, o+a*L/2+N_*.05+ez*(h+rise*.92), .13, .12, tint=.65); beam(o+a*L*.22+N_*.05+ez*(h+rise*.40), o+a*L*.78+N_*.05+ez*(h+rise*.40), .12, .12, tint=.65)
        y = -d/2; planks((door-.48, y-.02, .30), ex, ez, .96, 1.95, w=.24, tint=.70); [beam((door+s*.56, y-.06, .28), (door+s*.56, y-.06, 2.32), .16, .16, tint=.55) for s in (-1, 1)]; beam((door-.72, y-.07, 2.36), (door+.72, y-.07, 2.36), .18, .18, tint=.55); [beam((door-.40, y-.07, k), (door+.40, y-.07, k), .05, .09, 'metal', seg=1, dens=.5) for k in (.75, 1.75)]; slab((door, y-.42, .12), ex, ey, 1.3, .7, 'wall', 5, tint=.9, dens=.8)
        for x_, b_, a_ in ((door+1.65 if door < .8 else door-1.65, -1, ex), (-.3, 1, -ex)):
            c = A(x_, b_*(d/2+.0), 1.42); n_ = A(0, b_, 0); sheet('glass', np.array([[c+a_*u*.30+ez*v*.32+n_*.02 for v in (-1, 1)] for u in (-1, 1)]), 1., 1., .8); [beam(c+a_*u*.33-ez*.40+n_*.05, c+a_*u*.33+ez*.40+n_*.05, .08, .08, tint=.6, seg=1) for u in (-1, 0, 1)]; [beam(c-a_*.42+ez*v*.38+n_*.05, c+a_*.42+ez*v*.38+n_*.05, .09, .09, tint=.6, seg=1) for v in (-1, 0, 1)]
            [planks(c+a_*(u*.62-.20)-ez*.38+n_*.06, a_, ez, .40, .76, w=.13, tint=.62) for u in (-1, 1)]; warm and lights.append(('g', c+n_*.45-ez*.05, 1.6))
        roof(w, d, h, rise, tint=tint*.95); cx = chim*(w/2-.55); z = 1.4
        for a_ in range(9): zq = h-.4+a_*.34; [slab(A(cx, .35, zq)+n_*.31, t_, ez, .60, .335, 'wall', 3, tint=U(.7, 1.), dens=.7) for n_, t_ in ((ey, -ex), (-ey, ex), (ex, ey), (-ex, -ey))]
        zt = h-.4+9*.34-.17; slab((cx, .35, zt+.05), ex, ey, .78, .78, 'wall', 4, tint=.8, dens=.7); slab((cx, .35, zt+.07), ex, ey, .34, .34, 'wall', 2, tint=.05, dens=.3); mark('smoke', cx, .35, zt+.15); mark('blaze', 0, 0, h+rise*.7, w); mark('blaze', -w*.3, -d*.3, h+rise*.2, w*.7); mark('blaze', w*.32, d*.2, h+rise*.25, w*.7); box(0, 0, w+.25, d+.25); mark('door', door, y-1.0, 0.)
        lights.append(('b', A(0, -d/2-1.0, h+1.4), 1.)); lights.append(('b', A(0, d/2+1.0, h+1.4), .8)); lights.append(('b', A(0, 0, h+rise+1.6), .8))
    return f
def barn():
    w, d, h, rise = 9.6, 6.4, 3.0, 2.9
    for s, a, b, L in ((-1, ex, ey, w), (1, -ex, ey, w), (1, ey, ex, d), (-1, -ey, ex, d)):
        o = b*s*(d if L == w else w)/2-a*L/2; dr = (lambda q: None if abs(q-L/2) < 1.5 else (0, 0)) if s < 0 and L == w else None; planks(o, a, ez, L, h+.05, w=.30, tint=.85, hole=dr, miss=.02)
        for q in np.linspace(.1, L-.1, 5 if L == w else 4): beam(o+a*q+b*s*.06, o+a*q+b*s*.06+ez*h, .22, .20, tint=.62)
        beam(o+b*s*.07+ez*h, o+a*L+b*s*.07+ez*h, .2, .24, tint=.6, seg=5)
        if L == d: n = 15; q = np.linspace(0, L, n); sheet('wood', np.array([[o+a*k+ez*(h+j*rise*(1-abs(k-L/2)/(L/2))) for j in (0, .5, 1)] for k in q]), 1., .75, .7)
    y = -d/2; slab((0, 0, .02), ex, ey, w-.3, d-.3, 'ground', 3, tint=.5, dens=.4); slab((0, .6, 1.5), ex, ez, 3.2, 3., 'wood', 2, tint=.14, dens=.3); [planks((s*1.55 if s > 0 else -1.55-1.45, y-.12, .1), ex, ez, 1.45, 2.75, w=.28, tint=.70) for s in (-1, 1)]; [beam((s*2.27-.68, y-.2, .25), (s*2.27+.68, y-.2, 2.7), .07, .14, tint=.55) for s in (-1, 1)]
    roof(w, d, h, rise, .5, 'thatch', .30, .80, .20); box(0, .2, w+.2, d); mark('blaze', 0, 0, h+rise, w); mark('blaze', -3, 1, h+1, w*.6); mark('blaze', 3, -1, h+1, w*.6); lights.append(('b', A(0, -d/2-1.4, h+1.8), 1.7)); lights.append(('b', A(0, 0, h+rise+2), 1.4))
    for i, (x, yy, r) in enumerate(((-3.9, -4.2, .62), (-2.6, -4.6, .62), (4.6, -4.3, .60))): drum_hay(x, yy, r, U(0, 3))
def drum_hay(x, y, r, yaw):
    a = A(math.cos(yaw), math.sin(yaw), 0); S_ = A(-a[1], a[0], 0); n = 18; q = np.linspace(-.55, .55, 5); P = np.array([[a*k+(S_*math.cos(t)+ez*math.sin(t))*r*(1+.05*float(vn(k*4+x, t*3, y)))+A(x, y, r*.93) for t in np.linspace(0, TAU, n)] for k in q]); sheet('thatch', P, 1., U(1., 1.2), .8)
    for e in (-1, 1): sheet('thatch', np.array([[A(x, y, r*.93)+a*.55*e+(S_*math.cos(t)+ez*math.sin(t))*r*k for t in np.linspace(0, TAU, n)] for k in (.98, .5, .02)]), 1., 1.05, .7, flip=e < 0)
    solid.append(dict(k='c', x=x, z=-y, r=r+.12))
def mill():
    for i in range(7):
        z = i*.42; R = 2.15-.05*i; n = 15
        for k in range(n): a = (k+(i % 2)*.5)/n*TAU; slab(A(math.cos(a)*R, math.sin(a)*R, z+.21), A(-math.sin(a), math.cos(a), 0), ez, TAU*R/n*.97, .41, 'wall', 3, tint=U(.72, 1.05), dens=.7)
    n = 9; Z = np.linspace(2.9, 7.2, 9); P = np.array([[A(math.cos(-t)*(1.82-.105*(z-2.9)), math.sin(-t)*(1.82-.105*(z-2.9)), z)*[1, 1, 1] for z in Z] for t in np.linspace(0, TAU, 25)]); sheet('plaster', P, 1., 1., .9, flip=False)
    for k in range(8): a = k*TAU/8; beam((math.cos(a)*1.88, math.sin(a)*1.88, 2.8), (math.cos(a)*1.42, math.sin(a)*1.42, 7.25), .16, .14, tint=.6, seg=4)
    t = np.linspace(0, TAU, 25); r_ = np.array([1.86, 1.80, 1.30, .72, .10]); zz = np.array([7.05, 7.30, 8.10, 8.85, 9.35]); sheet('wood', np.array([[A(math.cos(-a)*r*(1+.03*math.sin(a*9)), math.sin(-a)*r, z) for r, z in zip(r_, zz)] for a in t]), 1., .9, .9); planks((-.5, -2.23, .1), ex, ez, 1.0, 2.0, w=.24, tint=.65); beam((-.65, -2.26, 2.15), (.65, -2.26, 2.15), .2, .2, tint=.5); beam((0, -1.0, 7.55), (0, -2.55, 7.55), .24, .24, tint=.6); mark('sails', 0, -2.55, 7.55); circle(0, 0, 2.45); mark('blaze', 0, 0, 8.6, 4.); mark('blaze', 0, -1.2, 6.4, 3.); lights.append(('b', A(0, -3.2, 5.5), 1.4)); lights.append(('b', A(0, 0, 10.2), .9)); mark('door', 0, -3.4, 0.)
def stall(col):
    def f():
        for x in (-1.25, 1.25): beam((x, -.75, 0), (x, -.75, 2.05), .09); beam((x, .75, 0), (x, .75, 2.45), .09)
        n, m = 17, 9; P = np.array([[A(-1.5+3.*i/(n-1), -1.15+2.1*j/(m-1), 2.02+.46*j/(m-1)-.11*math.sin(math.pi*((i/(n-1)*2) % 1))*math.sin(math.pi*j/(m-1))) for j in range(m)] for i in range(n)]); sheet('cloth', P, 1., col, .9); q = P[:, 0]; sheet('cloth', np.stack([q-ez*np.array([.18+.10*(i % 2) for i in range(n)])[:, None], q], 1), 1., col*.8, .7)
        planks((-1.3, -.95, .82), ex, ey, 2.6, .85, w=.21, tint=.9); planks((-1.3, -.95, 0), ex, ez, 2.6, .80, w=.24, tint=.7); [beam((x, -.10, 0), (x, -.10, .82), .10, tint=.7) for x in (-1.25, 1.25)]
        for i in range(5): x = -1.0+i*.5; [dome((x+U(-.12, .12), -.55+U(-.2, .2), .88+U(0, .05)), U(.07, .12), rnd.choice(['thatch', 'cloth', 'wood']), 5, (1, 1, .9), .15, U(0, 6), U(.9, 1.4), dens=.6) for _ in range(5)]
        box(0, -.5, 2.9, 1.0); mark('post', 0, .45, 0.); crate(1.75, .35, .55); barrel(-1.75, .3)
    return f
def well():
    for i in range(3):
        for k in range(12): a = (k+(i % 2)*.5)/12*TAU; slab(A(math.cos(a)*.95, math.sin(a)*.95, .15+i*.29), A(-math.sin(a), math.cos(a), 0), ez, .49, .28, 'wall', 3, tint=U(.8, 1.1)); i == 2 and slab(A(math.cos(a)*.84, math.sin(a)*.84, .88), A(-math.sin(a), math.cos(a), 0), A(-math.cos(a), -math.sin(a), 0), .46, .30, 'wall', 3, tint=U(.85, 1.1))
    lathe((0, 0, .35), [(.74, 0), (0, 0)], 'metal', 14, rough=0, tint=.6); [beam((s*1.0, 0, 0), (s*1.0, 0, 2.2), .14, tint=.65) for s in (-1, 1)]; tube([(-1, 0, 1.75), (1, 0, 1.75)], [.07, .07], 'wood', 8); tube([(0, 0, 1.7), (0, 0, 1.15)], [.018, .018], 'thatch', 5); lathe((0, 0, .86), [(.13, 0), (.17, .26), (.15, .26), (.12, .05), (0, .05)], 'wood', 10, rough=0); roof(2.2, 1.3, 2.15, .62, .25, 'wood', .06, .8, .03); circle(0, 0, 1.12)
def bell():
    [beam((s*.75, 0, 0), (s*.55, 0, 3.1), .20, tint=.6) for s in (-1, 1)]; beam((-.85, 0, 3.1), (.85, 0, 3.1), .22, tint=.6); roof(1.9, 1.0, 3.2, .5, .25, 'wood', .06, .7, .02); lathe((0, 0, 2.25), [(.36, 0), (.33, .06), (.25, .20), (.20, .42), (.14, .56), (0, .60)], 'metal', 18, rough=.004, tint=2.4); [slab((s*.75, 0, .1), ex, ey, .6, .6, 'wall', 4, tint=.9) for s in (-1, 1)]; mark('bell', 0, 0, 2.4); solid.append(dict(k='c', x=-.75, z=0, r=.3)); solid.append(dict(k='c', x=.75, z=0, r=.3))
def cart():
    planks((-1.1, -.6, .72), ex, ey, 2.2, 1.2, w=.2, tint=.8); [planks((-1.1, s*.6, .72), ex, ez, 2.2, .42, w=.22, tint=.75) for s in (-1, 1)]; [beam((1.1, s*.42, .74), (2.7, s*.32, .28), .08, tint=.7) for s in (-1, 1)]
    for s in (-1, 1):
        t = np.linspace(0, TAU, 17); tube(np.stack([-.1+np.cos(t)*.52, 0*t+s*.76, .54+np.sin(t)*.52], 1), [.055]*17, 'wood', 6, .7); [beam((-.1, s*.76, .54), (-.1+math.cos(a)*.5, s*.76, .54+math.sin(a)*.5), .05, tint=.7, seg=1, ends=False) for a in np.arange(8)*TAU/8]; lathe((-.1, s*.76, .46), [(.09, 0), (.09, .16)], 'wood', 8)
    P = np.array([[A(-1+2.*i/12, -.55+1.1*j/8, .8+.55*math.sin(math.pi*i/12)**.6*math.sin(math.pi*j/8)**.6+.05*float(vn(i, j, 1.))) for j in range(9)] for i in range(13)]); sheet('thatch', P, 1., 1.2, .8); box(.1, 0, 2.6, 1.5)
def logs():
    for r in range(4):
        for i in range(6-r): tube([(-.55+U(-.05, .05), -.7+i*.24+r*.12, .13+r*.21), (.55+U(-.05, .05), -.7+i*.24+r*.12, .13+r*.21)], [.12, .12], 'bark', 7, U(.8, 1.1)); lathe((.56, -.7+i*.24+r*.12, .13+r*.21), [(.11, 0), (0, 0)], 'wood', 7, tint=1.3, dens=.4)
    box(0, -.1, 1.3, 1.6)
def trough(): [planks((-.8, s*.28, .18), ex, ez, 1.6, .42, w=.4, tint=.7) for s in (-1, 1)]; [planks((s*.8, -.28, .18), ey, ez, .56, .42, w=.3, tint=.7) for s in (-1, 1)]; slab((0, 0, .46), ex, ey, 1.55, .52, 'metal', 2, tint=.9, dens=.5); [beam((s*.55, -.3, 0), (s*.55, .3, .2), .1, tint=.6) for s in (-1, 1)]; box(0, 0, 1.7, .7)
def board(): [beam((s*.7, 0, 0), (s*.7, 0, 2.0), .11, tint=.6) for s in (-1, 1)]; planks((-.75, -.03, .85), ex, ez, 1.5, .95, w=.3, tint=.8); roof(1.7, .5, 1.95, .25, .12, 'wood', .05, .7, 0.); [sheet('cloth', np.array([[A(x+u*.13, -.09, z+v*.17) for v in (-1, 1)] for u in (-1, 1)]), 1., .5, .8) for x, z in ((-.4, 1.4), (.05, 1.3), (.42, 1.45))]; box(0, 0, 1.6, .3); mark('board', 0, -.8, 0)
def lamp(): beam((0, 0, 0), (0, 0, 2.5), .12, tint=.6); beam((0, 0, 2.38), (.55, 0, 2.38), .07, tint=.6, seg=1); lathe((.48, 0, 1.92), [(.10, 0), (.12, .03), (.09, .05)], 'metal', 8, rough=0); lathe((.48, 0, 1.97), [(.075, 0), (.085, .20)], 'glass', 8, rough=0); lathe((.48, 0, 2.17), [(.12, 0), (.06, .08), (0, .14)], 'metal', 8, rough=0); mark('lamp', .48, 0, 2.06); lights.append(('g', A(.48, 0, 1.85), 2.2)); circle(0, 0, .16)
def flag(): beam((0, 0, 0), (0, 0, 4.1), .11, tint=.6); beam((-.52, 0, 3.72), (.52, 0, 3.72), .07, tint=.6, seg=1); lathe((0, 0, 4.1), [(.05, 0), (.08, .08), (0, .30)], 'metal', 6, rough=0); mark('banner', 0, -.07, 3.70, 0.); mark('bannerx', 1., -.07, 3.70, 0.); circle(0, 0, .16)
def bale(x, y, z=0., yaw=0.): c, s_ = math.cos(yaw), math.sin(yaw); a, b = A(c, s_, 0), A(-s_, c, 0); o = A(x, y, z+.24); [slab(o+n*k, t, v, w_, h_, 'thatch', 4, tint=U(1.1, 1.35), dens=.7) for n, k, t, v, w_, h_ in ((ez, .23, a, b, .94, .52), (-b, .26, a, ez, .94, .46), (b, .26, -a, ez, .94, .46), (a, .47, b, ez, .52, .46), (-a, .47, -b, ez, .52, .46))]
def bales(): [bale(*q) for q in ((0, 0, 0, .05), (1.0, .08, 0, -.04), (.1, .62, 0, .02), (1.1, .66, 0, .1), (.45, .3, .47, .12), (.5, .3, .94, -.3))]; box(.5, .3, 2.2, 1.4)
HOUSES = [(-17,-15.2,.12,5.6,4.3,.4,1,1.),(-8.6,-1.2,-1.35,5.0,4.0,-.5,1,.92),(16.8,1.9,.25,5.8,4.2,.6,-1,1.05),(-3.5,15,.05,5.4,4.3,.0,1,.96),(21,-3.2,2.95,5.2,4.1,.3,1,1.02),(12.6,-8.2,1.75,4.6,3.8,.2,-1,.9)]
for x, y, a, w, d, dr, c, t in HOUSES: place(cottage(w, d, door=dr, chim=c, tint=t), x, y, a)
place(barn, -19.5, 2.2, -.12); place(mill, -23.5, 14.6, .35); place(well, 2.4, -1.4, .3); place(bell, 5.6, .9, .5); place(stall(1.0), -1.6, 1.6, 2.6); place(stall(.75), 6.4, -3.2, -1.15); place(stall(1.25), .2, -5.2, .35); place(cart, -13.4, 5.6, .5); place(cart, 24.5, 6.2, -.4); place(logs, -12.6, -13.2, .5); place(logs, 19.8, 4.5, 1.8); place(trough, 7.0, 13.4, .2); place(trough, -15.4, -1.0, 1.4); place(board, 3.6, 2.7, .25)
for x, y in ((-14.0,-12.4),(-6.0,-3.6),(14.2,-1.2),(-6.8,12.2),(18.0,-4.9),(5.2,-4.6),(-2.9,2.7),(-14.6,-1.6),(10.0,-6.0)): place(lambda: (barrel(0, 0), barrel(.62, .15) if U() < .6 else crate(.7, .1, .55, yaw=U(0, 1)), crate(.3, .75, .5, yaw=U(0, 1)) if U() < .5 else None), x, y, U(0, 6))
for x, y, r in ((13.4,-12.0,.62),(14.8,-12.4,.6),(27.6,-12.1,.62),(-14.8,7.0,.6)): place(lambda: drum_hay(0, 0, r, U(0, 3)), x, y)
def scarecrow(): beam((0, 0, 0), (0, 0, 2.0), .08); beam((-.75, 0, 1.45), (.75, 0, 1.45), .07); P = np.array([[A(-.7+1.4*i/12, .05+.05*math.sin(i*1.3), 1.52-.75*j/6*(1 if 3 < i < 9 else .45)) for j in range(7)] for i in range(13)]); sheet('cloth', P, 1., .5); sheet('cloth', P-A(0, .12, 0), 1., .5, flip=True); dome((0, 0, 1.72), .16, 'thatch', 7, (1, 1, 1.2), .1); circle(0, 0, .2)
place(scarecrow, 20.5, -16., .4)
place(bales, -25.6, -2.2, .5); place(bales, 26.4, -8.2, 1.2); [place(flag, x, y, a) for x, y, a in ((-21.6, -8.0, .2), (11.2, 9.8, -.2), (-4.4, -3.4, .4), (27.4, 12.9, 0))]; [place(lamp, x, y, a) for x, y, a in ((-9.6, -6.2, -.6), (-.6, -3.6, .5), (8.0, 2.6, 2.), (-1.4, 10.6, 1.), (19.6, 6.6, -1.2), (11.6, -5.4, 2.4))]
rail([(3.6, 10.8), (3.2, 19.2), (16.8, 19.4), (17.6, 11.6), (12.2, 11.0)]); rail([(12.0, -10.0), (12.0, -21.8)]); rail([(-9., -11.0), (-9., -21.8)]); rail([(-29.6, -12.4), (-27.6, -11.6), (-22.6, -9.4)]); rail([(-29.5, -17.4), (-24., -16.4), (-20.6, -13.6)]); rail([(24., 8.2), (31., 10.4)]); rail([(-14.6, 13.2), (-9.6, 10.0)]); rail([(8.9, 13.6), (8.9, 13.7)])
# old stones on the northern rise: older than the village, and nobody says whose they were
def ruins():
    wall((-5, 0, 0), ex, 10, lambda a, z: abs(a-5) < 1.1 and z < 2.6, 5.4, broken=lambda a: 1.2+3.6*abs(math.sin(a*.62+.4))); arch((0, 0, 0), ex, 1.1, .5, 2.6, 11, .45); wall((-5, 6, 0), -ey, 6, None, 4., broken=lambda a: .6+2.2*abs(math.sin(a*.9))); [lathe((x, 3.6, 0), [(.6, 0), (.6, .3), (.42, .45), (.40, h), (.2, h+.12), (0, h)], 'wall', 14, flute=.1) for x, h in ((-2.5, 2.8), (2.6, 1.3), (5.2, 3.6))]; box(-3, 0, 4, 1); box(3, 0, 4, 1)
place(ruins, 24, 21.5, .3); place(ruins, -8, 25.5, -.2)
for i in range(26): x, y = U(-34, 34), U(-28, 26); (pdist(np.array([x]), np.array([y]))[0] > 2.2 and all(math.hypot(x-h[0], y-h[1]) > 5.5 for h in HOUSES)) and dome((x, y, float(land(x, y))-.05), U(.14, .5), 'wall', 9, (1, .9, .7), .5, U(0, 6), U(.8, 1.1), dens=.6)
TREES = [(-29,-20),(-33,-6),(-31,4),(-31,20),(-17,21),(-12,20.5),(3,23),(10,24),(18,23.6),(31,17),(33,3),(34,-7),(32,-16),(31,-25),(20,-26),(4,-26),(-4,-27),(-14,-25),(-23,-22),(-13.2,14.6),(27.2,2.6),(1.4,8.2),(-26.4,-4.4)]
for i, (x, y) in enumerate(TREES): tree(x, y, U(6.2, 9.), U(.24, .36), (U(-.08, .08), U(-.08, .08)), seed=i*7+1)
mark('home', -30.0, -14.6, 0); mark('elira', -3.4, 11.2, 0); mark('exit', 30.2, 11.2, 0); mark('lost', 21.6, -14.4, 0); extra = dict(field=[FIELD[0], -FIELD[3], FIELD[1], -FIELD[2]], plow=[PLOW[0], -PLOW[3], PLOW[1], -PLOW[2]], pasture=[4.4, -18.6, 16., -12.0], paths=[[[a, -b] for a, b in p] for p in PATHS])
# where the ground is mud, turned earth or standing water; and where grass may grow
W, H = 640, 512; gx, gy = np.linspace(-40, 40, W), np.linspace(32, -32, H); X, Y = np.meshgrid(gx, gy); q = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1); d = pdist(X, Y); n = fbm(q, .8, 3).reshape(X.shape); m = smooth(-d+n*1.1, -1.75, -.75); 
for h in HOUSES+[(-19.5, 2.2, 0, 9, 6), (-23.5, 14.6, 0, 5, 5)]: m = np.maximum(m, smooth(-np.hypot((X-h[0]), (Y-h[1]))+n*1.4, -max(h[3], h[4])*.5-1.5, -max(h[3], h[4])*.5-.2)*.85)
till = np.maximum(inside(PLOW, X, Y), inside(FIELD, X, Y)*.8); wet = m*smooth(fbm(q+7, .45, 3).reshape(X.shape), .08, .22)*smooth(-d, -1.2, -.3); import cv2; cv2.imwrite(f'{OUT}/greyhaven_mask.png', (np.stack([wet, till, m], -1)*255).astype(np.uint8)); extra['mask'] = [-40, -32, 80, 64]
finish('greyhaven', (.80, -.30, -.42), ((1., .62, .34), 5.2, .05), ((.46, .42, .60), .85), (-31, 31, -24, 20), fires=420., glow=16., extra=extra)
