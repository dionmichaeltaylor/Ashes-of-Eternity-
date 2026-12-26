"""What is inside the cottage. Nobody can go in, but its roof and upper walls open for the camera when they hide him, and then there must be a room there.
   python3 lane_inside.py preview [samples] | export        Used by lane_more.py's previews too. Nothing in it is written or named: a poor, tidy, lived-in room."""
import sys, os; JOB = sys.argv[1:] or ['export']; sys.argv = ['lane_more.py', 'none']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_more as lm; from lane_more import *; import lane
lane.R = lm.R = R = np.random.default_rng(77); I = Pile('Inside'); h = HOUSE; M = rot(h['yaw']); T = lambda p: np.asarray(p, float)@M.T+h['at']+[0, 0, .02]; L, W = h['L']/2, h['W']/2; FL = .115; IN_LIGHTS = []
bx_ = lambda mat, c, s, r=np.eye(3), **k: box(I, mat, T(c), s, M@r, **k); rk = lambda c, s, sq=.35, r=np.eye(3), **k: rock(I, T(c), s, sq, M@r, **k); st = lambda a, b, s=.08, **k: beam(I, T(a), T(b), s, **k); tb = lambda mat, pts, rad, n=8, **k: tube(I, mat, T(pts), rad, n, **k)
def hoop(c, r, w=.009, mat='Iron', n=16, flat=1.): a = np.linspace(0, 2*PI, n+1); tb(mat, np.c_[c[0]+np.cos(a)*r, c[1]+np.sin(a)*r*flat, np.full(n+1, c[2])], [w]*(n+1), 4)
def turned(mat, c, prof, n=16, inside=None): # a vessel: outer profile (radius, height), and a dark inside
    an = np.linspace(0, 2*PI, n, endpoint=False); full = list(prof)+[(prof[-1][0]*.90, prof[-1][1]-.004)]+([(q[0]*.88, q[1]+.012) for q in prof[::-1][1:]] if inside is None else []); V = T(np.array([[c[0]+math.cos(a)*r, c[1]+math.sin(a)*r, c[2]+z] for r, z in full for a in an])); F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(full)-1) for j in range(n)]; U = [(V[k][0]+V[k][1], V[k][2]) for f in F for k in f]; sh = np.repeat([1.]*(len(prof)+1)+[.45]*(len(full)-len(prof)-1), n); I.add(mat, V, F, U, 0, R.random(), sh)
    rock(I, T((c[0], c[1], c[2]+.012)), (prof[0][0]*1.7, prof[0][0]*1.7, .02), 0, sub=1, mat='Soot' if inside is None else inside, rough=0) if inside is None else rock(I, T((c[0], c[1], c[2]+prof[-1][1]*.82)), (prof[-1][0]*1.85, prof[-1][0]*1.85, .015), 0, sub=2, mat=inside, rough=0)
# ---- floor: broad boards on joists, worn pale from the door to the hearth, one of them new, dark between
bx_('Soot', (0, 0, FL-.075), (2*L-.2, 2*W-.2, .02)); y = -W+.05; row = 0
while y < W-.05:
    w = min(R.uniform(.19, .30), W-.03-y); x = -L+.10-R.uniform(0, 1.2)
    while x < L-.10:
        ln = R.uniform(1.7, 2.9); a, b = max(x, -L+.10), min(x+ln, L-.10); x += ln
        if b-a < .12: continue
        c = ((a+b)/2, y+w/2); way = min(math.hypot(c[0]+.45, c[1]+2.2)/2.2, abs(c[1]+.6*(1-abs(c[0]-.4)/3))/1.6); new = row == 7 and a > 0
        bx_('Shake' if new else 'Timber', (c[0], c[1], FL-.024+R.normal()*.003), (b-a-.012, w-R.uniform(.008, .020), .045), rot(R.normal()*.003, R.normal()*.0015, R.normal()*.008), seg=5, wob=.0025, rnd=float(np.clip(1.0-.65*way+R.normal()*.14, .05, 1)), shade=float(np.clip(1.12-.42*way, .62, 1.1)))
        for e in (a+.05, b-.05): [rk((e, y+w*q, FL), (.016, .016, .006), 0, sub=1, mat='Iron', rough=0) for q in (.25, .75)]
    y += w; row += 1
# ---- the walls from within: limewash over daub, smoke-stained upwards and black by the hearth
HX, HY = L*.52, .95
def plaster(a, b, n, z0=.70, z1=2.62, gap=None):
    a, b, n = np.array(a, float), np.array(b, float), np.array(n, float); nx, nz = int(np.linalg.norm(b-a)/.11), int((z1-z0)/.11); u, v = np.meshgrid(np.linspace(0, 1, nx+1), np.linspace(0, 1, nz+1)); p = a+(b-a)*u[..., None]; z = z0+(z1-z0)*v; k = p[..., 0]+p[..., 1]*1.7; bump = (fbm(k*1.3+8, z*1.3, 3)-.5)*.05+(fbm(k*6, z*6, 1)-.5)*.014; q = p+n*bump[..., None]; V = T(np.c_[q.reshape(-1, 2), z.ravel()]); F, U = [], []
    for j in range(nz):
        for i in range(nx):
            f = [j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i]
            if gap and gap[0] < p[j, i, 0] < gap[1] and z[j, i] < gap[2]: continue
            F.append(tuple(f)); U += [(k.ravel()[g_], z.ravel()[g_]) for g_ in f]
    n3 = np.array([*n, 0])@M.T; G_, ix = fix(V, F, V.mean(0)-n3*5); near = np.exp(-((p[..., 0]-HX)**2+(p[..., 1]-HY)**2)/2.6); sh = np.clip((.80+.30*(fbm(k*1.5, z*.7, 2)-.5))*(1-.45*smooth(1.5, 2.7, z))*(1-.55*near*smooth(.5, 2., z)), .12, 1); I.add('Plaster', V, G_, [U[i] for i in ix], 0, .5, sh.ravel())
e = .13; plaster((-L+e, W-e), (L-e, W-e), (0, -1)); plaster((L-e, -W+e), (L-e, W-e), (-1, 0)); plaster((-L+e, -W+e), (-L+e, W-e), (1, 0)); plaster((-L+e, -W+e), (L-e, -W+e), (0, 1), gap=(-1.15, .30, 2.2))
for x in (-L*.36, L*.30): st((x, W-.10, .70), (x, W-.10, 2.66), .17, seg=3); st((x, -W+.1, 2.72), (x, W-.1, 2.72), .19, seg=5)
st((-L+.1, W-.12, .74), (L-.1, W-.12, .74), .13, seg=6); st((L-.12, -W+.1, .74), (L-.12, W-.1, .74), .13, seg=5)
# ---- the hearth under the chimney: a raised stone bed, open towards the room, two piers and a back, a smoke hood on a beam
for r_ in range(2):
    for a in np.arange(-.72, .73, .29):
        for s in (-1, 1): rk((HX+s*.62, HY+a+.1*(r_ % 2), FL+.09+r_*.17), (.27, .30, .19), .62, rot(R.normal()*.03), shade=.72 if s > 0 else .85); 
        rk((HX+a*.8, HY-.70, FL+.09+r_*.17), (.28, .24, .19), .62, rot(R.normal()*.03), shade=.82)
[rk((HX+a, HY+b, FL+.335+R.normal()*.004), (.36, .34, .07), .7, rot(R.normal()*.05), shade=.42) for a in (-.5, -.17, .17, .5) for b in (-.52, -.18, .17, .5)]
z = FL+.36
while z < 1.62:
    hh = R.uniform(.17, .23)
    for a in np.arange(-.62, .63, .31): rk((HX+.60, HY+a+R.normal()*.02, z+hh/2), (.26, .33, hh*1.05), .62, rot(R.normal()*.03), shade=.45)
    for s in (-1, 1): rk((HX+.28, HY+s*.66, z+hh/2), (.40, .24, hh*1.05), .62, rot(R.normal()*.03), shade=.55)
    z += hh
st((HX-.62, HY-.92, 1.66), (HX-.62, HY+.92, 1.68), .20, seg=4); [st((HX-.62, HY+s*.80, FL), (HX-.62, HY+s*.80, 1.62), .13, seg=3) for s in (-1, 1)]
for a, b in (((-.72, -.86), (-.72, .86)), ((-.72, .86), (.72, .86)), ((.72, .86), (.72, -.86)), ((.72, -.86), (-.72, -.86))): V = T(np.array([(HX+a[0], HY+a[1], 1.72), (HX+b[0], HY+b[1], 1.72), (HX+b[0]*.72, HY+b[1]*.60, 2.72), (HX+a[0]*.72, HY+a[1]*.60, 2.72)])); I.add('Plaster', V, [(0, 1, 2, 3), (3, 2, 1, 0)], [(0, 0), (1.6, 0), (1.3, 1), (.3, 1)]*2, 0, .5, np.array([.30, .30, .55, .55]))
[rk((HX-.05+R.normal()*.16, HY+R.normal()*.18, FL+.39+R.uniform(0, .05)), (.10, .09, .07), .2, sub=1, mat='Soot', rough=1.4) for _ in range(70)]; [rk((HX-.05+R.normal()*.10, HY+R.normal()*.12, FL+.42+R.uniform(0, .05)), (.085, .08, .06), .2, sub=1, mat='Coal', rough=1.4) for _ in range(38)]
for a, l, up in ((.5, .30, .06), (-.7, .28, .10), (1.6, .26, .13), (2.6, .24, .05)): d = np.array([math.cos(a), math.sin(a), 0])*l; c = np.array([HX-.05, HY, FL+.46+up]); tb('Bark', [c-d-[0, 0, up*.6], c, c+d+[0, 0, up*.3]], [.050, .055, .046], 9)
# a pot over it, on a chain from an iron bar
tb('Iron', [(HX-.05, HY-.62, 1.52), (HX-.05, HY, 1.50), (HX-.05, HY+.62, 1.52)], [.016]*3, 6); tb('Iron', [(HX-.05, HY, 1.50), (HX-.05, HY, 1.20)], [.008]*2, 5); a = np.linspace(0, PI, 11); tb('Iron', np.c_[np.full(11, HX-.05), HY+np.cos(a)*.17, .98+np.sin(a)*.22], [.009]*11, 5); turned('Iron', (HX-.05, HY, .72), [(.07, 0), (.15, .035), (.195, .12), (.185, .21), (.160, .255), (.180, .275)], 18, inside='Leather')
for k_, (o_, w_, h__) in enumerate(((-.10, .44, .50), (.06, .52, .62), (-.16, .30, .36))): # flames: cards square to the only way the camera looks
    r_ = np.array([-math.sin(math.radians(42)), math.cos(math.radians(42)), 0]); c = T((HX-.05, HY, FL+.44))+o_*np.array([math.cos(math.radians(42)), math.sin(math.radians(42)), 0]); I.add('Flame', np.array([c-r_*w_/2, c+r_*w_/2, c+r_*w_/2+[0, 0, h__], c-r_*w_/2+[0, 0, h__]]), [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0, (.17, .52, .83)[k_])
IN_LIGHTS.append((*T((HX-.42, HY-.02, FL+.80)), 'hearth')); IN_FIRE = T((HX-.05, HY, FL+.50))
for i in range(13): r = R.uniform(.045, .07); q = np.array([HX-.35+R.normal()*.02+(i % 5)*.135, HY+1.13, FL+r+(i//5)*.115]); tb('Bark', [q-[0, .19, 0], q, q+[0, .20+R.normal()*.02, 0]], [r]*3, 8)
# ---- table, two benches, what is left of a meal, one candle
tx, ty = -.05, .55; tz = FL+.70; Q = rot(.05); at = lambda x, y, z: np.array([tx, ty, 0])+Q@np.array([x, y, 0])+[0, 0, z]
[bx_('Timber', at(0, (k-1.5)*.195, tz), (1.62, .185, .05), Q@rot(R.normal()*.003), seg=4, wob=.003, rnd=.55+.4*R.random()) for k in range(4)]; [st(at(sx*.66, sy*.28, FL), at(sx*.60, sy*.25, tz-.02), .085, seg=2) for sx in (-1, 1) for sy in (-1, 1)]; [st(at(sx*.62, -.27, FL+.16), at(sx*.62, .27, FL+.16), .06) for sx in (-1, 1)]; st(at(-.62, 0, FL+.16), at(.62, 0, FL+.17), .055)
for s in (-1, 1): bx_('Timber', at(-.05*s, s*.62, FL+.43), (1.42, .25, .05), Q@rot(.02*s), seg=4, wob=.004, rnd=.5+.3*R.random()); [st(at(sx*.55-.05*s, s*.62+sy*.07, FL), at(sx*.50-.05*s, s*.62+sy*.05, FL+.42), .06) for sx in (-1, 1) for sy in (-1, 1)]
top = tz+.027; turned('Clay', at(-.42, -.16, top), [(.04, 0), (.085, .03), (.105, .065)], inside='Leather'); turned('Timber', at(.28, -.20, top), [(.045, 0), (.080, .03), (.095, .055)]); turned('Clay', at(.05, .16, top), [(.055, 0), (.085, .06), (.080, .13), (.045, .19), (.055, .22)])
rk(at(-.14, -.06, top+.045), (.24, .16, .10), .1, rot(.6), sub=3, mat='Bread', rough=.5); bx_('Shake', at(-.14, -.06, top+.006), (.36, .22, .014), rot(.5), rnd=.8); bx_('Iron', at(-.02, -.21, top+.006), (.16, .018, .004), rot(-.5)); bx_('Timber', at(.09, -.27, top+.010), (.09, .022, .018), rot(-.5), rnd=.2); [rk(at(-.30+R.uniform(-.08, .2), -.10+R.uniform(-.12, .06), top+.004), (.014, .012, .008), 0, sub=1, mat='Bread') for _ in range(16)]
turned('Clay', at(.50, .06, top), [(.055, 0), (.070, .010), (.066, .022)]); tb('Wax', [at(.50, .06, top+.01), at(.50, .06, top+.05), at(.502, .06, top+.085)], [.026, .021, .019], 10); [rk(at(.50+math.cos(a)*.028, .06+math.sin(a)*.028, top+.02), (.02, .02, .02), 0, sub=1, mat='Wax') for a in (.3, 2.2, 4.4)]; rk(at(.502, .06, top+.108), (.012, .012, .032), 0, sub=2, mat='Glow', rough=0); IN_LIGHTS.append((*T(at(.50, .02, top+.20)), 'candle'))
# ---- the bed in the far corner: a low frame, a straw sack, a dark blanket thrown back
cx, cy = -L+1.18, W-.72
for s in (-1, 1): bx_('Timber', (cx, cy+s*.50, FL+.30), (1.98, .06, .20), seg=4, wob=.003, rnd=.35); [st((cx+s*.98, cy+q*.50, FL), (cx+s*.98, cy+q*.50, FL+(.92 if s < 0 else .62)), .085) for q in (-1, 1)]
[bx_('Timber', (cx-.98, cy, FL+.40+k*.20), (.035, .96, .18), rnd=.3+.3*R.random(), along=1) for k in range(3)]; bx_('Timber', (cx+.98, cy, FL+.38), (.035, .96, .30), rnd=.4, along=1)
def pad(mat, x0, x1, y0, y1, base, top_, seed, lumps=.02, over=0., nx=30, ny=22, shade=1., uv=1.): # a stuffed or draped thing: a lumpy top that turns down over its edges
    u, v = np.meshgrid(np.linspace(0, 1, nx+1), np.linspace(0, 1, ny+1), indexing='ij'); eu, ev = np.minimum(u, 1-u)*(x1-x0), np.minimum(v, 1-v)*(y1-y0); d = np.minimum(eu, ev); r = .09; f = np.sqrt(np.clip(1-(1-np.clip(d/r, 0, 1))**2, 0, 1)); X, Y = x0+(x1-x0)*u, y0+(y1-y0)*v; z = base+(top_-base)*f+lumps*(fbm(X*3+seed, Y*3, seed % 7)-.5)*2*f+lumps*.5*(fbm(X*9+seed, Y*9, 3)-.5)*f; V = T(np.c_[X.ravel(), Y.ravel(), z.ravel()]); n = ny+1; F = [(i*n+j, (i+1)*n+j, (i+1)*n+j+1, i*n+j+1) for i in range(nx) for j in range(ny)]; I.add(mat, V, F, [(X.ravel()[k]*uv, Y.ravel()[k]*uv) for q in F for k in q], 0, .5, (shade*(.55+.45*f)).ravel())
pad('Canvas', cx-.95, cx+.95, cy-.47, cy+.47, FL+.30, FL+.50, 3, .025); pad('Canvas', cx-.90, cx-.52, cy-.32, cy+.34, FL+.46, FL+.60, 9, .02, shade=1.25)
def blanket(): # over the foot of the bed and down its near side, with folds
    nx, ny = 44, 46; u, v = np.meshgrid(np.linspace(0, 1, nx+1), np.linspace(0, 1, ny+1), indexing='ij'); X = cx-.20+.10*np.sin(v*7)*(1-u)+u*1.19; arc = v*1.42; ytop = cy+.46-arc; edge = cy-.535; down = np.maximum(edge-ytop, 0); Y = np.maximum(ytop, edge-.030-.022*np.sin(u*17+1)*np.clip(down*5, 0, 1)); Zz = FL+.562+.014*(fbm(X*3, ytop*3, 5)-.5)*2+.016*np.sin(X*13+ytop*8)*np.clip(1-down*4, 0, 1)-down*(1-.0*u); Zz = np.maximum(Zz, FL+.03); V = T(np.c_[X.ravel(), Y.ravel(), Zz.ravel()]); n = ny+1; F = [(i*n+j, (i+1)*n+j, (i+1)*n+j+1, i*n+j+1) for i in range(nx) for j in range(ny)]; F = [q[::-1] for q in F]; I.add('Cloth', V, F, [(X.ravel()[k], arc.ravel()[k]) for q in F for k in q], 0, .5, np.clip(.75+8*(Zz-FL-.562)*(down < .02), .4, 1.).ravel())
blanket()
# ---- a chest at its foot, shelves on the back wall, a barrel, a broom, a stool, a basket, a bucket
gx, gy = -L+2.72, W-.62; [bx_('Timber', (gx, gy, FL+.09+k*.17), (.52, .86, .165), seg=2, wob=.002, rnd=.25+.2*R.random(), along=1) for k in range(2)]; [bx_('Timber', (gx+(k-1)*.17, gy, FL+.40+(.035 if k == 1 else .012)), (.175, .90, .05), rot(0, -(k-1)*-.28), rnd=.45, along=1) for k in range(3)]; [bx_('Iron', (gx, gy+s*.30, FL+.20), (.54, .035, .36)) for s in (-1, 1)]; bx_('Iron', (gx-.272, gy, FL+.30), (.02, .10, .12))
for k, zz in enumerate((.62, .98, 1.34)): bx_('Timber', (.55, W-.30, FL+zz), (1.25, .28, .035), rot(0, R.normal()*.004), seg=3, wob=.003, rnd=.4+.3*R.random())
for s in (-1, 1): bx_('Timber', (.55+s*.60, W-.30, FL+.70), (.04, .27, 1.42), rnd=.3, along=2)
POT = [[(.05, 0), (.09, .05), (.10, .11), (.06, .18), (.07, .20)], [(.06, 0), (.07, .02), (.07, .14), (.075, .15)], [(.035, 0), (.06, .04), (.05, .10), (.025, .15), (.03, .17)], [(.05, 0), (.10, .03), (.12, .06)]]
for zz in (.62, .98, 1.34):
    x = .55-.50
    while x < 1.05: p = POT[R.integers(4)]; k = R.uniform(.8, 1.15); x += p[-2][0]*k+.05; x < 1.02 and turned('Clay' if R.random() < .7 else 'Timber', (x, W-.30+R.normal()*.02, FL+zz+.018), [(a*k, b*k) for a, b in p], 12); x += p[-2][0]*k+R.uniform(.02, .10)
def cask(c, r, hh, n=14, lid='Timber', keep=None):
    for i in range(n):
        a = i/n*2*PI; pts = [np.array([c[0]+math.cos(a)*r*q, c[1]+math.sin(a)*r*q, c[2]+zq*hh]) for q, zq in ((.84, 0), (1, .3), (1.02, .55), (.86, 1))]
        for p, q in zip(pts[:-1], pts[1:]): bx_('Timber', (p+q)/2, (2*PI*r/n*1.0, .022, np.linalg.norm(q-p)+.004), rot(a+PI/2), bev=.2, rnd=.25+.4*R.random(), along=2)
    [hoop((c[0], c[1], c[2]+zq*hh), r*q+.014, .010) for q, zq in ((.90, .12), (1.01, .36), (1.02, .62), (.92, .88))]; rk((c[0], c[1], c[2]+hh*.93), (r*1.66, r*1.66, .03), 0, sub=2, mat=lid, rough=0)
cask((L-.62, W-.55, FL), .27, .78); cask((L-1.15, W-.50, FL), .19, .42, 11, lid='Water'); cask((L-.60, -W+.65, FL), .24, .60, 12, lid='Straw')
sx_, sy_ = HX-1.15, HY-.62; tb('Timber', [(sx_, sy_, FL+.36), (sx_, sy_, FL+.40)], [.17, .17], 14); [st((sx_+math.cos(a)*.15, sy_+math.sin(a)*.15, FL), (sx_+math.cos(a)*.10, sy_+math.sin(a)*.10, FL+.37), .040) for a in (.4, 2.5, 4.6)]
tb('Timber', [(-L*.36-.30, W-.28, FL+.30), (-L*.36-.24, W-.17, 1.55)], [.014, .013], 6); [tb('Straw', [(-L*.36-.31+R.normal()*.01, W-.29, FL+.36), (-L*.36-.33+R.normal()*.05, W-.33+R.normal()*.03, FL+.02)], [.004, .003], 3) for _ in range(60)] # broom
for k in range(7): hoop((-1.95, -W+.62, FL+.03+k*.035), .16+.05*k/6, .014, 'Bark', 18)
[rk((-1.95+R.normal()*.07, -W+.62+R.normal()*.07, FL+.16+R.uniform(0, .10)), (.10, .085, .08), 0, sub=2, mat='Apple' if R.random() < .15 else 'Bark', rough=.6) for _ in range(20)] # roots in a basket
bx_('Timber', (-L+.62, -.62, FL+.40), (.62, 1.05, .05), seg=2, wob=.002, rnd=.5, along=1); [st((-L+.62+sx*.24, -.62+sy*.44, FL), (-L+.62+sx*.24, -.62+sy*.44, FL+.38), .06) for sx in (-1, 1) for sy in (-1, 1)]; pad('Canvas', -L+.36, -L+.86, -1.02, -.55, FL+.43, FL+.60, 14, .03, nx=14, ny=14, shade=.9); tb('Canvas', [(-L+.45, -.36, FL+.49), (-L+.62, -.35, FL+.50), (-L+.80, -.36, FL+.49)], [.055, .062, .055], 10) # a side table with folded cloth and a roll
tb('Bark', [(-L+.35, -1.9, FL), (-L+.24, -1.92, 1.6)], [.02, .017], 7); pad('Cloth', -.75, .15, -W+.32, -W+.80, FL+.002, FL+.020, 21, .006, nx=16, ny=10, shade=.7) # a staff by the wall; a mat inside the door
for x in (-L*.36, L*.30): # bunches hung to dry from the beams
    for y_ in (-1.2, -.3, .4): c = np.array([x+R.normal()*.03, y_+R.normal()*.1, 2.60]); tb('Bark', [c, c-[0, 0, .10]], [.005]*2, 4); [tb('Straw', [c-[0, 0, .09], c-[0, 0, .22]+[R.normal()*.025, R.normal()*.025, 0], c-[0, 0, .38]+[R.normal()*.06, R.normal()*.06, 0]], [.004, .006, .003], 4) for _ in range(22)]
for _ in range(420): # rushes on the floor, swept to the edges by feet
    x, y_ = R.uniform(-L+.2, L-.2), R.uniform(-W+.2, W-.2); away = abs(y_+.5)/1.6+.15
    if R.random() > away or (HX-.8 < x < HX+.8 and HY-.9 < y_ < HY+.9): continue
    a, l = R.uniform(0, PI), R.uniform(.05, .16); d = np.array([math.cos(a), math.sin(a), 0])*l; tb('Straw', [np.array([x, y_, FL+.004])-d, np.array([x, y_, FL+.010]), np.array([x, y_, FL+.004])+d], [.003]*3, 3)
if __name__ == '__main__':
    looks(); keep_ = lane.material; MATS['Straw'] = m = bpy.data.materials.new('M_L_Straw'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.22, .155, .062, 1); MATS['Flame'] = m = bpy.data.materials.new('M_L_Flame'); m.use_nodes = True; b_ = m.node_tree.nodes['Principled BSDF']; b_.inputs['Alpha'].default_value = 0.; room = lane.join(I.done(), 'SM_L_Inside'); print('room:', sum(len(p.vertices)-2 for p in room.data.polygons), 'triangles', [q.name for q in room.data.materials])
    if JOB[0] == 'preview':
        from mathutils import Vector
        def lamp(p, e_, col, size): l = bpy.data.lights.new('l', 'POINT'); l.energy = e_; l.color = col; l.shadow_soft_size = size; o = bpy.data.objects.new('l', l); o.location = (p[0], -p[1], p[2]); S.collection.objects.link(o)
        house = lane.join(lane.cottage(), 'house'); bm = bmesh.new(); bm.from_mesh(house.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 1.25], context='FACES'); bm.to_mesh(house.data); bm.free()
        bpy.ops.mesh.primitive_plane_add(size=40, location=(9, -6, 0)); [lamp(l[:3], dict(hearth=120, candle=16)[l[3]], (1, .45, .15), .06) for l in IN_LIGHTS]; S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.20, .27, .40, 1); S.world.node_tree.nodes['Background'].inputs[1].default_value = .5
        cam = bpy.data.cameras.new('c'); cam.lens_unit = 'FOV'; cam.angle = math.radians(40); c = bpy.data.objects.new('c', cam); S.collection.objects.link(c); S.camera = c; yaw, pitch = math.radians(42), math.radians(-50); f_ = np.array([math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)]); p = h['at']+[0, 0, .6]-f_*11.5; c.location = (p[0], -p[1], p[2]); c.rotation_euler = Vector((f_[0], -f_[1], f_[2])).to_track_quat('-Z', 'Y').to_euler(); S.render.engine = 'CYCLES'; S.cycles.samples = int(JOB[1]) if len(JOB) > 1 else 32; S.cycles.use_denoising = True; S.cycles.max_bounces = 5; S.render.resolution_x, S.render.resolution_y = 1600, 900; S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = 1.; S.render.filepath = '/tmp/h1/inside.png'; bpy.ops.render.render(write_still=True); import cv2; cv2.imwrite('/tmp/h1/inside.jpg', cv2.imread('/tmp/h1/inside.png'), [1, 92])
    else:
        from convert import fbx, centimetres
        w = bpy.data.worlds.new('w'); S.world = w; S.render.engine = 'CYCLES'; S.cycles.samples = 48; w.light_settings.distance = .8; me = room.data; a = me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a; me.attributes.active_color_name = 'AO'; bpy.ops.object.select_all(action='DESELECT'); room.select_set(True); bpy.context.view_layer.objects.active = room; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        c = me.color_attributes['Color']; k = np.empty(len(me.vertices)*4, np.float32); q = k.copy(); c.data.foreach_get('color', k); me.color_attributes['AO'].data.foreach_get('color', q); k, q = k.reshape(-1, 4), q.reshape(-1, 4); k[:, 0] *= np.clip(q[:, 0]*1.05, .15, 1); c.data.foreach_set('color', k.ravel()); me.color_attributes.remove(me.color_attributes['AO']); me.color_attributes.active_color = me.color_attributes['Color']; centimetres(None, room); fbx([room], OUT+'SM_L_Inside.fbx')
        J = json.load(open(OUT+'more.json')); J['inside'] = [[round(float(v)*100, 1) for v in l[:3]]+[l[3]] for l in IN_LIGHTS]; json.dump(J, open(OUT+'more.json', 'w'), indent=1); print('written', os.path.getsize(OUT+'SM_L_Inside.fbx')//1000, 'KB', J['inside'])
