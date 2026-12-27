"""What people have put along the lane: a well, a seller's stall, a sheltered bench, a smithy, a board, the last lantern.
Laid out on the far side from the camera, so nothing tall stands between it and the player. Also the hooks the first lanterns lacked.
   python3 lane_more.py preview [samples] [x,y,z] | export          Uses lane.py's ground and tools, and changes nothing there."""
import sys, os; MODE = sys.argv[1:] or ['export']; sys.argv = ['lane.py', 'none']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane; from lane import *; import cv2
lane.R = R = np.random.default_rng(31); g = lambda x, y: G(x, y); P = Pile('More'); SOL, LI, EAVES, SPOTS = [], [], [], {}
GRIDS = []; LOOK['Canvas'] = (1.0, .95)
def canvas_tile(N=1024): # old sacking: a plain weave with uneven threads, rain marks and grime. Tiles, 1.25 m across
    q = np.random.default_rng(5); fx, fy = np.meshgrid(np.fft.fftfreq(N)*N, np.fft.fftfreq(N)*N)
    def noise(lo, hi, ax=1., ay=1.): r = np.sqrt((fx*ax)**2+(fy*ay)**2); n = np.fft.ifft2(np.fft.fft2(q.normal(size=(N, N)))*np.exp(-(r/hi)**2)*(1-np.exp(-(r/lo)**2))).real; return n/n.std()
    x, y = np.meshgrid(np.arange(N), np.arange(N)); T_ = 160; wx_, wy_ = noise(1, 5)*1.6, noise(1, 5)*1.6; u, v = (x+wx_)*T_/N, (y+wy_)*T_/N; over = (np.floor(u)+np.floor(v)) % 2; warp, weft = 1-np.abs(u % 1*2-1)**2, 1-np.abs(v % 1*2-1)**2; hgt = np.where(over > 0, warp*(.6+.4*weft), weft*(.6+.4*warp))
    tone = q.normal(size=T_); tone2 = q.normal(size=T_); thread = np.where(over > 0, tone[np.floor(u).astype(int) % T_], tone2[np.floor(v).astype(int) % T_]); grime, streak = noise(1, 6), noise(2, 40, 1., .12); ring = np.exp(-(noise(1, 4)/.10)**2)
    lum = (.50+.50*hgt)*(1+.10*thread)*np.clip(1+.16*grime+.10*streak+.05*noise(20, 200), .35, 1.6)*(1-.22*ring); c = np.stack([lum*k*(1+t*np.clip(grime, -1.5, 1.5)) for k, t in ((.098, -.02), (.150, 0), (.205, .02))], -1); cv2.imwrite(TEX+'T_L_Canvas_BaseColor.png', (np.clip(c, 0, 1)**(1/2.2)*255).astype(np.uint8))
    h = hgt*1.1+noise(2, 14)*.9; gx, gy = np.roll(h, -1, 1)-np.roll(h, 1, 1), np.roll(h, -1, 0)-np.roll(h, 1, 0); n = np.stack([-gx, gy, np.ones_like(gx)*1.2], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); cv2.imwrite(TEX+'T_L_Canvas_Normal.png', ((n[..., ::-1]*.5+.5)*255).astype(np.uint8))
canvas_tile()
import props3
def line(a, b, s=.1, **k): return beam(P, a, b, s, **k)
def cord(pts, r=.012, mat='Bark'): tube(P, mat, pts, [r]*len(pts), 5, rnd=.8)
def cloth(corner, nu=16, nv=12, sag=.10, drop=.18, seed=0, sway=1., shade=1.): # four corners; hangs between them, with a torn valance along the front
    q = np.random.default_rng(seed); a, b, c, d = [np.asarray(p, float) for p in corner]; u, v = np.meshgrid(np.linspace(0, 1, nu+1), np.linspace(0, 1, nv+1), indexing='ij'); p = (a*(1-u)[..., None]+b*u[..., None])*(1-v)[..., None]+(d*(1-u)[..., None]+c*u[..., None])*v[..., None]; bow = np.sin(u*PI)*np.sin(v*PI); p[..., 2] -= sag*bow+.018*np.sin(u*17+q.uniform(0, 6))*np.sin(v*PI); front = p[:, 0].copy(); GRIDS.append(p.copy()); rows = [p]; n = 3; edge = drop*(.65+.55*np.abs(np.sin(np.linspace(0, 1, nu+1)*PI*4.5+q.uniform(0, 3))))*q.uniform(.75, 1.2, nu+1); hang = np.stack([front-np.outer(edge*(k/n), [0, 0, 1.])+np.outer(np.sin(np.linspace(0, 19, nu+1))*.02*k/n, [0, -1., 0]) for k in range(n, 0, -1)], 1); p = np.concatenate([hang, p], 1); nv2 = p.shape[1]
    w = np.concatenate([np.repeat(np.linspace(1, .55, n)[None], nu+1, 0), bow*.45], 1)*sway; L = np.linalg.norm(b-a); Lv = np.linalg.norm(d-a)+drop; uv = np.stack([np.repeat(np.linspace(0, L, nu+1)[:, None], nv2, 1), np.repeat(np.linspace(0, Lv, nv2)[None], nu+1, 0)], -1)*.8+q.uniform(0, 3)
    for side in (0, 1):
        V = p.reshape(-1, 3)-[0, 0, .010*side]; F, U = [], []
        for i in range(nu):
            for j in range(nv2-1): f = [i*nv2+j, (i+1)*nv2+j, (i+1)*nv2+j+1, i*nv2+j+1]; f = f if side == 0 else f[::-1]; F.append(tuple(f)); U += [uv.reshape(-1, 2)[k] for k in f]
        P.add('Canvas', V, F, U, np.clip(w.ravel(), 0, 1), q.random(), shade if side == 0 else shade*.5)
def barrel_(x, y, s=1., full=False, z0=0.):
    k_ = P.mark(); z = g(x, y)+z0; n = 14
    for i in range(n): a = i/n*2*PI; pts = [np.array([x+math.cos(a)*r*s, y+math.sin(a)*r*s, z+h*s]) for r, h in ((.235, 0), (.285, .22), (.300, .42), (.285, .62), (.240, .84))]; [box(P, 'Timber', (p+q)/2, (.128*s, .026*s, np.linalg.norm(q-p)+.004), rot(a+PI/2)@rot(0, 0, 0), 1, 0, .2, rnd=.25+.4*R.random(), along=2) for p, q in zip(pts[:-1], pts[1:])]
    for h, r in ((.10, .262), (.27, .300), (.57, .300), (.74, .268)): an = np.linspace(0, 2*PI, 17); tube(P, 'Iron', [(x+math.cos(a)*r*s, y+math.sin(a)*r*s, z+h*s) for a in an], [.016*s]*17, 4)
    rock(P, (x, y, z+(.76 if full else .70)*s), (.47*s, .47*s, .05), 0, sub=2, mat='Water' if full else 'Timber', rough=0); P.back(k_); props3.barrel(P, (x, y, z), s*1.02, full=full); SOL.append((x, y, z+.4*s, .6*s, .6*s, .9*s, 0))
def crate_(x, y, s, yaw, z0=0., open_=False):
    k_ = P.mark(); z = g(x, y)+z0; M = rot(yaw)
    for sx, sy, lx in ((0, -1, 1), (0, 1, 1), (-1, 0, 0), (1, 0, 0)):
        for k in range(4): box(P, 'Timber', np.array([x, y, z])+M@np.array([sx*s/2, sy*s/2, s*(.13+.245*k)]), (s*1.02, .024, s*.225) if lx else (.024, s*1.02, s*.225), M, 1, 0, .1, rnd=.3+.4*R.random(), along=0 if lx else 1)
    for a in (-1, 1):
        for b in (-1, 1): box(P, 'Timber', np.array([x, y, z])+M@np.array([a*s*.47, b*s*.47, s*.5]), (.05, .05, s), M, 1, 0, .1, along=2)
    if not open_: [box(P, 'Timber', np.array([x, y, z+s*1.01])+M@np.array([0, (k-1.5)*s*.25, 0]), (s*1.04, s*.235, .024), M, 1, 0, .1, rnd=.3+.4*R.random()) for k in range(4)]
    P.back(k_); props3.crate(P, (x, y, z), s, yaw, open_, h=.98); return np.array([x, y, z+s*.9])
def pot(c, r, h, neck=.55, mat='Clay'):
    n = 14; pr = [(.55, 0), (.92, .22), (1., .45), (.86, .70), (neck, .86), (neck*1.15, 1.)]; an = np.linspace(0, 2*PI, n, endpoint=False); V = np.array([[c[0]+math.cos(a)*r*k, c[1]+math.sin(a)*r*k, c[2]+h*z] for k, z in pr for a in an]); F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(pr)-1) for j in range(n)]; U = []
    for f in F: U += [(V[k][0]+V[k][1], V[k][2]) for k in f]
    P.add(mat, V, F, U, 0, R.random()); P.add('Soot', V[-n:]-[0, 0, .01], [tuple(range(n))], [(0, 0)]*n, 0, .5)
def lamp_post(x, y, h, reach, yaw=0., s=1.15, energy='lantern'): # a leaning post, an arm pinned to it with a brace, a hook, and the lantern on the hook
    z = g(x, y); d = np.array([math.cos(yaw), math.sin(yaw), 0]); t = np.array([x, y, z+h]); line((x, y, z-.25), t+d*.04, .15, seg=5); e = t+d*reach-[0, 0, .08]; line(t-d*.12-[0, 0, .14], e, .09, seg=3); line(t-[0, 0, .62], t+d*reach*.55-[0, 0, .12], .07, seg=2); hook(e-d*.04-[0, 0, .03], .17); c = e-d*.04-[0, 0, .20+.21*s]; lantern(P, c, s); LI.append((*c, energy)); SOL.append((x, y, z+h/2, .3, .3, h, 0)); return c
def hook(at, L): at = np.asarray(at, float); cord([at+[0, 0, .05], at, at-[0, 0, L*.5], at-[0, 0, L]], .011, 'Iron'); an = np.linspace(0, 2*PI, 11); tube(P, 'Iron', [at-[0, 0, L]+np.array([math.cos(a)*.030, 0, math.sin(a)*.030-.02]) for a in an], [.008]*11, 4)
# ================= the hooks the first two lanterns should have had
h = HOUSE; M = rot(h['yaw']); T = lambda p: np.asarray(p, float)@M.T+h['at']+[0, 0, .02]; L_, W_ = h['L']/2, h['W']/2; x0 = -L_*.36+.35; hook(T((x0+1.42, -W_-.48, 2.46)), .20); line(T((x0+1.42, -W_, 2.08)), T((x0+1.42, -W_-.40, 2.44)), .055)
x, y = 13.4, curve(13.4)+1.9; z = G(x, y); hook((x-.04, y-.66, z+2.60), .10); line((x+.03, y-.02, z+2.02), (x-.02, y-.52, z+2.56), .065)
# ================= the well, at the bend
wx, wy = 16.15, 3.15; z = g(wx, wy); SPOTS['well'] = (wx, wy-1.15, g(wx, wy-1.15))
for row in range(4):
    n = 13; [rock(P, (wx+math.cos(a)*.78, wy+math.sin(a)*.78, z+.02+row*.215), (.40, .30, .235), .55, rot(a+PI/2), 2, moss=.55 if row < 2 else .25, rnd=R.random()) for a in (np.arange(n)+.5*(row % 2))/n*2*PI]
rock(P, (wx, wy, z+.34), (1.25, 1.25, .04), 0, sub=2, mat='Water', rough=0)
for s in (-1, 1): line((wx+s*1.02, wy, z-.2), (wx+s*.96, wy+.02, z+2.10), .15, seg=4); line((wx+s*1.0, wy+.03, z+1.55), (wx+s*.62, wy+.02, z+2.02), .08)
line((wx-1.25, wy, z+2.06), (wx+1.25, wy, z+2.12), .15, seg=5); tube(P, 'Bark', [(wx-1.02, wy, z+1.30), (wx, wy, z+1.29), (wx+1.02, wy, z+1.31)], [.085, .09, .085], 9); cord([(wx+1.02, wy, z+1.31), (wx+1.24, wy, z+1.31), (wx+1.24, wy-.02, z+1.02), (wx+1.42, wy-.02, z+1.02)], .02, 'Iron')
for k in range(11): an = np.linspace(0, 2*PI, 10); tube(P, 'Bark', [(wx-.16+k*.030, wy+math.cos(a)*.105, z+1.295+math.sin(a)*.105) for a in an], [.014]*10, 4, rnd=.95)
SPOTS['rope'] = (wx+.11, wy-.10, z+1.28)
def bucket(c, s=1., P=P):
    c = np.asarray(c, float)
    for i in range(10): a = i/10*2*PI; box(P, 'Timber', c+[math.cos(a)*.135*s, math.sin(a)*.135*s, .15*s], (.092*s, .018*s, .30*s), rot(a+PI/2), 1, 0, .2, rnd=.3+.4*R.random(), along=2)
    for hh in (.06, .24): an = np.linspace(0, 2*PI, 13); tube(P, 'Iron', [c+[math.cos(a)*.148*s, math.sin(a)*.148*s, hh*s] for a in an], [.010*s]*13, 4)
    an = np.linspace(0, PI, 9); tube(P, 'Iron', [c+[math.cos(a)*.14*s, 0, .29*s+math.sin(a)*.15*s] for a in an], [.007*s]*9, 4); rock(P, c+[0, 0, .22*s], (.25*s, .25*s, .02), 0, sub=1, mat='Water', rough=0)
HUNG = Pile('Bucket'); bucket((0, 0, -.44), P=HUNG); bucket((wx-.95, wy-.92, g(wx-.95, wy-.92)), 1.05); SOL.append((wx, wy, z+.5, 1.9, 1.9, 1.1, 0))
# ================= the seller's stall, its back to the stone wall
sx, sy = 19.3, 3.35; z = g(sx, sy-.3); SPOTS['merchant'] = (sx+.98, sy+.14, g(sx+.98, sy+.14)); SPOTS['counter'] = (sx, sy-1.45, g(sx, sy-1.45)); f, b = sy-.72, sy+.72; tl, tr = sx-1.45, sx+1.45
for px, py, hh in ((tl, f, 2.02), (tr, f, 2.10), (tl+.04, b, 2.72), (tr-.05, b, 2.62)): line((px, py, g(px, py)-.2), (px+R.normal()*.03, py, z+hh), .105, seg=4)
line((tl-.18, f, z+1.98), (tr+.18, f, z+2.06), .085, seg=5); line((tl-.12, b, z+2.68), (tr+.12, b, z+2.58), .085, seg=4); [line((q, f-.10, z+2.02), (q, b+.1, z+2.66), .055, seg=3) for q in (tl+.02, sx, tr-.03)]
cloth([(tl-.24, f-.22, z+2.09), (sx-.06, f-.20, z+2.12), (sx-.08, b+.14, z+2.76), (tl-.20, b+.14, z+2.79)], seed=1); EAVES.append((sx-.75, f-.24, z+1.98, .85, 0.))
# The other half is rolled back over the rear beam and tied: he stands there, and from above he must be seen.
RP = [np.array([sx+.02+i*.125, b-.02+.012*math.sin(i*1.9), z+2.745-.007*i+.010*math.sin(i*2.7)]) for i in range(14)]; tube(P, 'Canvas', RP, [.085, .105, .112, .100, .094, .108, .114, .104, .095, .106, .112, .103, .110, .088], 12); [tube(P, 'Bark', [RP[k]+[0, math.cos(a)*.118, math.sin(a)*.118] for a in np.linspace(0, 2*PI, 13)], [.012]*13, 4, rnd=.9) for k in (3, 6, 10)]; cloth([(sx+.20, b-.16, z+2.47), (tr-.10, b-.15, z+2.36), (tr-.08, b-.10, z+2.66), (sx+.20, b-.10, z+2.70)], nv=5, sag=.02, drop=.16, seed=2, shade=.75)
def on(gr, u_, v_, up=.012): # a point lying on a cloth
    a_, b_ = min(max(u_, 0), .999)*(gr.shape[0]-1), min(max(v_, 0), .999)*(gr.shape[1]-1); i, j = int(a_), int(b_); a_, b_ = a_-i, b_-j; return (gr[i, j]*(1-a_)+gr[i+1, j]*a_)*(1-b_)+(gr[i, j+1]*(1-a_)+gr[i+1, j+1]*a_)*b_+[0, 0, up]
for gi, cu, cv, w_, h_, a, sh in ((0, .34, .34, .30, .22, .10, .62), (0, .70, .70, .20, .26, -.12, 1.3), (0, .72, .30, .20, .18, -.08, .50), (0, .25, .76, .24, .18, .16, .8)): # patches, stitched on
    gr, n = GRIDS[gi], 9; q_ = lambda i, j, k=1.: on(gr, cu+((i/(n-1)-.5)*w_*math.cos(a)-(j/(n-1)-.5)*h_*math.sin(a))*k, cv+((i/(n-1)-.5)*w_*math.sin(a)+(j/(n-1)-.5)*h_*math.cos(a))*k); V = np.array([q_(i, j) for i in range(n) for j in range(n)]); F = [(i*n+j, (i+1)*n+j, (i+1)*n+j+1, i*n+j+1) for i in range(n-1) for j in range(n-1)]; o_ = R.uniform(0, 4, 2); P.add('Canvas', V, F, [(o_[0]+(k//n)/(n-1)*w_*1.3, o_[1]+(k % n)/(n-1)*h_*1.3) for f_ in F for k in f_], .3, R.random(), sh)
    for e_ in np.arange(.3, n-1, .55): [cord([q_(*p_, .95)+[0, 0, .006], q_(*p_, 1.10)+[0, 0, .004]], .0045) for p_ in ((e_, 0), (e_, n-1), (0, e_), (n-1, e_))]
for k in range(4): box(P, 'Timber', (sx+R.normal()*.02, sy-.62+k*.17-.12, z+.90), (2.62, .165, .045), rot(R.normal()*.004), 3, .004, rnd=.3+.4*R.random())
for px in (tl+.22, tr-.22): line((px, sy-.68, z-.05), (px, sy-.68, z+.88), .085); line((px, sy-.16, z-.05), (px, sy-.16, z+.88), .085); line((px, sy-.68, z+.30), (px, sy-.16, z+.30), .06)
[box(P, 'Timber', (sx, sy-.71, z+.16+k*.22), (2.36, .028, .20), np.eye(3), 3, .004, rnd=.2+.5*R.random()) for k in range(3)]
def basket(c, r, h_): 
    k_ = P.mark()
    for k in range(6): an = np.linspace(0, 2*PI, 21); q = .80+.20*k/5; tube(P, 'Bark', [(c[0]+math.cos(a)*r*q, c[1]+math.sin(a)*r*q, c[2]+h_*k/5+.012*math.sin(a*10+k*PI)) for a in an], [.017]*21, 4, rnd=.9)
    P.back(k_); props3.basket(P, c, r, h_)
tz = z+.925; basket((sx-1.02, sy-.42, tz), .19, .16); [rock(P, (sx-1.02+R.uniform(-.10, .10), sy-.42+R.uniform(-.10, .10), tz+.13+R.uniform(0, .06)), (.085, .085, .08), 0, sub=2, mat='Apple', rough=.3) for _ in range(13)]
basket((sx-.55, sy-.50, tz), .15, .12); [rock(P, (sx-.55+R.uniform(-.07, .07), sy-.50+R.uniform(-.07, .07), tz+.11+R.uniform(0, .04)), (.16, .10, .075), 0, R_=rot(R.uniform(0, 3)), sub=2, mat='Bread', rough=.5) for _ in range(5)]
[pot((sx+px, sy+py, tz), r_, h_) for px, py, r_, h_ in ((-.18, -.30, .075, .20), (-.02, -.42, .060, .15), (.10, -.26, .085, .24), (.26, -.44, .050, .12))]
for k, (px, w_) in enumerate(((.62, .30), (.95, .26), (.80, .28))): tube(P, 'Canvas', [(sx+px, sy-.56, tz+.075+(.12 if k == 2 else 0)), (sx+px+.01, sy-.40, tz+.075+(.12 if k == 2 else 0)), (sx+px, sy-.24, tz+.075+(.12 if k == 2 else 0))], [.078, .080, .078], 10)
barrel_(sx-1.95, sy-.35, .95); crate_(sx+1.92, sy-.30, .55, .12); crate_(sx+1.90, sy-.28, .40, -.25, .56, True); crate_(sx-1.9, sy+.55, .60, .3); [cord([(tl+.35+i*.55, f+.05, z+1.98), (tl+.35+i*.55, f+.05, z+1.72)], .008) for i in range(3)]; pot((tl+.35, f+.05, z+1.56), .055, .15); lantern(P, (sx+.10, f+.02, z+1.60), .9); hook((sx+.10, f+.02, z+2.0), .18); LI.append((sx+.10, f+.02, z+1.60, 'stall')); rock(P, (tl+1.45, f+.05, z+1.62), (.12, .10, .24), .1, sub=2, mat='Canvas'); SOL.append((sx, sy-.35, z+.6, 3.0, .95, 1.4, 0))
# ================= somewhere dry to sit
bx, by = 22.15, 3.55; z = g(bx, by); SPOTS['rest'] = (bx, by-.75, g(bx, by-.75))
for s in (-1, 1): line((bx+s*.98, by-.48, g(bx+s*.98, by-.48)-.2), (bx+s*.96, by-.46, z+1.92), .10, seg=3); line((bx+s*1.0, by+.42, z-.2), (bx+s*1.0, by+.42, z+2.28), .10, seg=3); line((bx+s*.98, by-.66, z+1.90), (bx+s*1.0, by+.60, z+2.32), .08)
for k in range(8): box(P, 'Shake', (bx+R.normal()*.03, by-.62+k*.165, z+1.93+k*.054+.012*(k % 2)), (2.36+R.normal()*.08, .20, .026), rot(0)@rot(0, 0, math.atan2(.42, 1.26)), 3, .004, rnd=R.random(), moss=.5*(R.random() < .5))
EAVES.append((bx, by-.74, z+1.86, 1.15, 0.)); box(P, 'Timber', (bx, by+.10, z+.47), (1.75, .34, .055), rot(.01), 4, .006, rnd=.4, moss=.15); [rock(P, (bx+s*.62, by+.10, z+.20), (.34, .32, .46), .6, sub=2, moss=.4) for s in (-1, 1)]; box(P, 'Timber', (bx+.02, by+.36, z+.86), (1.80, .035, .20), np.eye(3), 3, .004, rnd=.5); SOL.append((bx, by+.2, z+.5, 1.9, .55, 1., 0))
# ================= the smithy: a lean-to open to the lane, stone hearth at the back
fx, fy = 25.7, 3.85; z = g(fx, fy-1.); SPOTS['smith'] = (fx-.25, fy-.55, z); SPOTS['anvil'] = (fx-.55, fy-1.45, g(fx-.55, fy-1.45)); lx, rx, fr, bk = fx-1.95, fx+1.95, fy-.55, fy+1.45
for px, py, hh in ((lx, fr, 2.30), (rx, fr, 2.36), (lx, bk, 3.05), (rx, bk, 3.10)): line((px, py, g(px, py)-.25), (px+R.normal()*.03, py, z+hh), .17, seg=5)
line((lx-.25, fr, z+2.26), (rx+.25, fr, z+2.34), .15, seg=6); line((lx-.2, bk, z+3.02), (rx+.2, bk, z+3.08), .15, seg=5)
[line((q, fr-.22, z+2.32), (q, bk+.2, z+3.16), .085, seg=4) for q in np.linspace(lx, rx, 5)]; [line((q, fr+.02, z+1.75), (q+s*.5, fr, z+2.24), .09) for q, s in ((lx, 1), (rx, -1))]
ang = math.atan2(.80, 2.2)
for k in range(13):
    u_ = lx-.30
    while u_ < rx+.30: w_ = R.uniform(.13, .26); box(P, 'Shake', (u_+w_/2, fr-.26+k*.176, z+2.36+k*.064+R.uniform(0, .012)), (w_*.96, .30+R.uniform(-.03, .03), .022), rot(R.normal()*.02)@rot(0, 0, ang-.05), 1, 0, .1, rnd=R.random(), moss=.6*(R.random() < .3), along=1) if R.random() > .03 else None; u_ += w_
EAVES.append((fx, fr-.40, z+2.24, 2.1, 0.))
for k in range(8): box(P, 'Timber', (fx+R.normal()*.03, bk+.05, z+.16+k*.27), (3.86, .035, .255), np.eye(3), 5, .005, rnd=.15+.5*R.random(), moss=.2*(k < 2)) # back wall
hx, hy = fx+.55, fy+.80 # hearth
for row in range(4):
    for a in np.arange(-.82, .83, .30): [rock(P, (hx+a+.1*(row % 2), hy+s*.46, z+.10+row*.215), (.31, .24, .225), .62, rot(R.normal()*.03), 2, rnd=R.random(), shade=.62) for s in (-1, 1)]
    for a in (-.25, .05): [rock(P, (hx+s*.88, hy+a+.1*(row % 2), z+.10+row*.215), (.24, .31, .225), .62, rot(R.normal()*.03), 2, rnd=R.random(), shade=.62) for s in (-1, 1)]
box(P, 'Soot', (hx, hy, z+.72), (1.62, .80, .10)); [rock(P, (hx+R.uniform(-.55, .55), hy+R.uniform(-.26, .26), z+.80+R.uniform(0, .05)), (.13, .11, .10), .2, sub=1, mat='Soot', rough=1.4) for _ in range(95)]; [rock(P, (hx+R.normal()*.17, hy+R.normal()*.11, z+.83+R.uniform(0, .05)), (.10, .09, .08), .2, sub=1, mat='Coal', rough=1.4) for _ in range(46)]
LI.append((hx, hy-.10, z+1.16, 'forge')); SOL.append((hx, hy, z+.5, 1.95, 1.05, 1.1, 0)); V0 = [(hx-.86, hy-.36), (hx+.86, hy-.36), (hx+.86, hy+.56), (hx-.86, hy+.56)]; V1 = [(hx-.30, hy+.06), (hx+.30, hy+.06), (hx+.30, hy+.50), (hx-.30, hy+.50)]
for i in range(4): # hood
    a, b_ = np.array([*V0[i], z+1.62]), np.array([*V0[(i+1) % 4], z+1.62]); c, d = np.array([*V1[(i+1) % 4], z+2.50]), np.array([*V1[i], z+2.50]); P.add('Iron', np.array([a, b_, c, d]), [(0, 1, 2, 3), (3, 2, 1, 0)], [(0, 0), (1, 0), (1, 1), (0, 1)]*2, 0, .4)
for row in range(8): [rock(P, (hx+qx, hy+.28+qy, z+2.50+row*.20), (.30 if qy else .24, .24 if qy else .30, .215), .6, rot(R.normal()*.03), 2, rnd=R.random(), shade=.7, moss=.2) for qx, qy in ((-.16, -.22), (.16, -.22), (-.16, .22), (.16, .22), (-.30, 0), (.30, 0))]
SMOKE = (hx, hy+.28, z+4.15); [line((hx+s*.80, hy-.34, z+.82), (hx+s*.82, hy-.34, z+1.64), .06, mat='Iron') for s in (-1, 1)]
# bellows beside it, on a frame, its nose in the coals
bl = np.array([hx-1.30, hy-.02, z+.92]); an = np.linspace(0, 2*PI, 15, endpoint=False)
for k, zz in ((0, -.20), (1, .20)): V = np.array([bl+[math.cos(a)*.44*(1 if math.cos(a) < .2 else .8), math.sin(a)*.27*(1-.45*max(0, math.cos(a))), zz*(1-.55*max(0, math.cos(a)))] for a in an]); V = np.r_[V, V+[0, 0, .035]]; n = 15; F = [tuple(range(n))[::-1], tuple(range(n, 2*n))]+[(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]; U = []; [U.extend([(V[q][0], V[q][1]) for q in f]) for f in F]; P.add('Timber', V, F, U, 0, .5)
ring = [np.array([bl+[math.cos(a)*(.44 if math.cos(a) < .2 else .35)*k_, math.sin(a)*.27*(1-.45*max(0, math.cos(a)))*k_, zz*(1-.55*max(0, math.cos(a)))] for a in an]) for k_, zz in ((.97, -.17), (.84, -.10), (1., -.03), (.84, .04), (1., .11), (.94, .19))]; V = np.concatenate(ring); F = [(i*15+j, i*15+(j+1) % 15, (i+1)*15+(j+1) % 15, (i+1)*15+j) for i in range(5) for j in range(15)]; U = []; [U.extend([(V[q][0]*2, V[q][2]*2) for q in f]) for f in F]; P.add('Leather', V, F, U, 0, .5); tube(P, 'Iron', [bl+[.36, 0, 0], bl+[.70, 0, -.05]], [.040, .024], 7)
for s in (-1, 1): line(bl+[s*.28, -.20, -.95], bl+[s*.28, -.20, -.20], .06); line(bl+[s*.28, .20, -.95], bl+[s*.28, .20, -.20], .06)
line(bl+[-.42, 0, .24], bl+[-.95, -.05, .42], .045); SPOTS['bellows'] = tuple(bl+[-.75, -.35, -.92]); SOL.append((*bl[:2], z+.5, 1.0, .6, 1., 0))
# anvil on its block, in the open where he can be seen at work
ax, ay = fx-.55, fy-1.10; az = g(ax, ay); k_ = P.mark(); tube(P, 'Bark', [(ax, ay, az-.1), (ax+.01, ay, az+.24), (ax, ay, az+.50)], [.31, .27, .28], 14); [tube(P, 'Iron', [(ax+math.cos(a)*.292, ay+math.sin(a)*.292, az+hh) for a in np.linspace(0, 2*PI, 17)], [.014]*17, 4) for hh in (.13, .40)]
for c, s_ in (((0, 0, .54), (.34, .24, .08)), ((0, 0, .635), (.19, .13, .12)), ((-.02, 0, .745), (.46, .155, .115))): box(P, 'Iron', (ax+c[0], ay+c[1], az+c[2]), s_, rot(.12), 1, 0, .22)
tube(P, 'Iron', [(ax+.20, ay+.025, az+.755), (ax+.33, ay+.04, az+.765), (ax+.47, ay+.055, az+.785)], [.072, .050, .010], 9); P.back(k_); props3.stump(P, (ax, ay, az), .5175, .275); props3.anvil(P, (ax, ay, az+.5175), .12); props3.hammer(P, (ax-.20, ay-.17, az+.541), (.5, -.8, 0), .30); props3.tongs(P, (ax-.42, ay-.36, az+.012), (.9, .45, 0)); props3.tongs(P, (ax+.44, ay+.30, az+.012), (.3, .95, 0), .52); [props3.horseshoe(P, (ax+.36+.05*k, ay-.30-.03*k, az+.006+.007*k), k*1.1) for k in range(3)]; props3.bench(P, (lx+.64, bk-.34, z), 0., .74, .44); SOL.append((lx+.64, bk-.34, z+.45, .74, .44, .9, 0)); SOL.append((ax, ay, az+.4, .6, .6, .9, 0)); SPOTS['strike'] = (ax, ay, az+.86); SPOTS['work'] = (ax, ay+.525, az)
box(P, 'Timber', (ax-.76, ay+.16, g(ax-.76, ay+.16)+.24), (.95, .44, .44), rot(1.62), 3, .006, rnd=.2, moss=.2); rock(P, (ax-.76, ay+.16, g(ax-.76, ay+.16)+.455), (.84, .34, .03), .75, rot(1.62), 2, mat='Water', rough=0); SOL.append((ax-.76, ay+.16, az+.25, .5, 1., .6, 3)) # quenching trough, turned end-on so the side lane comes out beside it
rz = z+1.35; line((lx+.10, bk-.03, rz), (fx-.55, bk-.03, rz+.02), .07) # tools on the back wall
for i in range(7): q = lx+.28+i*.20; L__ = R.uniform(.42, .62); cord([(q, bk-.10, rz+.03), (q+.01, bk-.11, rz-L__*.5), (q+R.normal()*.02, bk-.10, rz-L__)], .011, 'Iron'); box(P, 'Iron', (q, bk-.11, rz-L__), (R.uniform(.04, .13), .04, R.uniform(.05, .09)), rot(0, R.normal()*.2), 1, 0, .2)
[rock(P, (rx-.32+R.normal()*.20, fr+.38+R.normal()*.20, z+.06+R.uniform(0, .22)*math.exp(-abs(R.normal()))), (.17, .14, .13), .2, sub=1, mat='Soot', rough=1.5) for _ in range(120)]; [line((rx+.35+R.normal()*.02, fr+.2+i*.07, z), (rx+.10, fr+.4+i*.07, z+1.5+R.uniform(-.2, .3)), .032, mat='Iron') for i in range(5)]; barrel_(rx+.55, fr-.15, .95, True); c = lamp_post(rx-.35, fr-.95, 2.30, .78, PI+.12); LI.append((ax-.10, ay-.12, az+1.02, 'iron')) # what the hot metal gives off
# ================= a board with nothing on it yet
nx, ny = 1.15, 2.20; z = g(nx, ny); SPOTS['board'] = (nx, ny-.95, g(nx, ny-.95))
for s in (-1, 1): line((nx+s*.62, ny, z-.25), (nx+s*.60, ny+.01, z+1.95), .11, seg=4)
[box(P, 'Timber', (nx+R.normal()*.01, ny-.03, z+.88+k*.185), (1.30, .035, .175), rot(R.normal()*.003), 3, .003, rnd=.2+.5*R.random(), moss=.12*(k < 1)) for k in range(5)]
for s in (-1, 1): [box(P, 'Shake', (nx-.02+R.normal()*.01+i*.195-.62, ny+s*.10-.02, z+2.02-.03), (.19, .30, .022), rot(0)@rot(0, 0, -s*.45), 1, 0, .1, rnd=R.random(), moss=.4*(R.random() < .4), along=1) for i in range(8)]
for k in range(4): c = np.array([nx+(-.42, -.10, .22, .47)[k], ny-.055, z+(1.30, 1.45, 1.22, 1.52)[k]]); w_, h_ = (.10, .12, .09, .07)[k], (.13, .10, .12, .09)[k]; q = rot(0, (.06, -.09, .14, -.2)[k]); V = np.array([c+q@np.array([a*w_, -.004-.010*(a*b), b*h_]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); P.add('Canvas', V, [(0, 1, 2, 3), (3, 2, 1, 0)], [(0, 0), (.2, 0), (.2, .2), (0, .2)]*2, 0, .95, 1.5); box(P, 'Iron', c+[0, -.01, h_*.8], (.014, .02, .014))
SOL.append((nx, ny, z+1., 1.4, .2, 2., 0))
# where someone may stroll, clear of everything
for i, (x_, d_) in enumerate(((1.4, .95), (5.0, .55), (9.0, .80), (12.6, .55), (16.05, 1.05), (19.2, 1.05), (22.0, 1.15))): SPOTS['stroll%d' % i] = (x_, float(curve(x_))+d_, g(x_, float(curve(x_))+d_))
SPOTS['shelter'] = (bx+.35, by-.28, g(bx+.35, by-.28))
# ================= the way in and the way on; wood stacked; a hurdle
c = lamp_post(28.3, curve(28.3)+2.35, 2.75, .75, -PI/2+.15, 1.25); [line((-6.6, curve(-6.6)+s*2.35, g(-6.6, curve(-6.6)+s*2.35)-.3), (-6.6+R.normal()*.05, curve(-6.6)+s*2.30, g(-6.6, curve(-6.6)+s*2.35)+(1.9 if s < 0 else 2.5)), .20, seg=6, moss=.4) for s in (-1, 1)]; [SOL.append((-6.6, curve(-6.6)+s*2.35, g(-6.6, 0)+1., .3, .3, 2.2, 0)) for s in (-1, 1)]
k_ = P.mark()
for row in range(5): # firewood under the smithy's end wall
    for i in range(11-row % 2): r = R.uniform(.055, .085); q = np.array([rx+.30, fr+.75+i*.15+(row % 2)*.07, z+.08+row*.135]); tube(P, 'Bark', [q, q+[.22, 0, 0], q+[.45, R.normal()*.01, 0]], [r]*3, 7, moss=.2*R.random())
P.back(k_); props3.woodpile(P, (rx+.52, fr+1.5, z), 1.70, .74, PI/2)
SOL.append((rx+.52, fr+1.5, z+.35, .5, 1.8, .7, 0))
def looks(): # what the preview needs that lane.py has no picture of
    for n, c_, rough in (('Clay', (.20, .095, .055), .8), ('Apple', (.13, .022, .016), .5), ('Bread', (.26, .145, .065), .9), ('Leather', (.060, .034, .021), .7), ('Soot', (.012, .011, .011), .95), ('Water', (.010, .013, .014), .06)):
        m = bpy.data.materials.new('M_L_'+n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c_, 1); b.inputs['Roughness'].default_value = rough; MATS[n] = m
    m = bpy.data.materials.new('M_L_Coal'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.02, .01, .01, 1); b.inputs['Emission Color'].default_value = (1, .16, .02, 1); b.inputs['Emission Strength'].default_value = 7; MATS['Coal'] = m
    import lane as L__; L__.LOOK['Canvas'] = (1.0, .95); src = open(lane.__file__).read(); real = lane.material
    def material_(n):
        if n in MATS: return MATS[n]
        if n != 'Canvas': return real(n)
        m = bpy.data.materials.new('M_L_Canvas'); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .95; uv = N.new('ShaderNodeUVMap'); t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX+'T_L_Canvas_BaseColor.png'); K.new(uv.outputs[0], t.inputs[0]); K.new(t.outputs[0], b.inputs['Base Color']); MATS[n] = m; return m
    lane.material = material_
if __name__ == '__main__':
    looks(); hung = lane.join(HUNG.done(), 'SM_L_Bucket'); more = lane.join(P.done(), 'SM_L_More'); tris = sum(len(p.vertices)-2 for p in more.data.polygons); print('more:', tris, 'triangles', [m.name for m in more.data.materials])
    if MODE[0] == 'preview':
        hung.location = (SPOTS['rope'][0], -SPOTS['rope'][1], SPOTS['rope'][2]-.30)
        from mathutils import Vector
        t = lane.terrain()[0]
        def lamp(kind, at, e, col, size): l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('l', l); o.location = (at[0], -at[1], at[2]); S.collection.objects.link(o); (setattr(l, 'angle', size) if kind == 'SUN' else setattr(l, 'shadow_soft_size', size)); return o
        k = lamp('SUN', (0, 0, 9), 2.6, (.70, .80, 1.), .05); k.rotation_euler = Vector((-.62, .62, -.60)).to_track_quat('-Z', 'Y').to_euler(); [lamp('POINT', l[:3], dict(forge=260, stall=70, lantern=110)[l[3]], (1, .47, .16), .08) for l in LI]; S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.24, .30, .42, 1); S.world.node_tree.nodes['Background'].inputs[1].default_value = .8
        cam = bpy.data.cameras.new('c'); cam.lens_unit = 'FOV'; cam.angle = math.radians(40); c = bpy.data.objects.new('c', cam); S.collection.objects.link(c); S.camera = c; ims = []
        for at in [eval(a) for a in MODE[2:]] or [(18.5, 2., 1.), (25., 2.4, 1.)]:
            yaw, pitch, dist = math.radians(42), math.radians(-50), 14.; f_ = np.array([math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)]); p = np.array(at)-f_*dist; c.location = (p[0], -p[1], p[2]); c.rotation_euler = Vector((f_[0], -f_[1], f_[2])).to_track_quat('-Z', 'Y').to_euler(); S.render.engine = 'CYCLES'; S.cycles.samples = int(MODE[1]); S.cycles.use_denoising = True; S.cycles.max_bounces = 4; S.render.resolution_x, S.render.resolution_y = 1200, 720; S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = 1.0; S.render.filepath = '/tmp/h1/more_t.png'; bpy.ops.render.render(write_still=True); ims.append(cv2.imread('/tmp/h1/more_t.png'))
        cv2.imwrite('/tmp/h1/more.jpg', np.hstack(ims), [1, 92])
    else:
        import shutil; from convert import fbx, centimetres
        w = bpy.data.worlds.new('w'); S.world = w; S.render.engine = 'CYCLES'; S.cycles.samples = 48; w.light_settings.distance = 1.1; hung.location = (0, 0, 60); me = more.data; a = me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a; me.attributes.active_color_name = 'AO'; bpy.ops.object.select_all(action='DESELECT'); more.select_set(True); bpy.context.view_layer.objects.active = more; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); c = me.color_attributes['Color']; k = np.empty(len(me.vertices)*4, np.float32); q = k.copy(); c.data.foreach_get('color', k); me.color_attributes['AO'].data.foreach_get('color', q); k, q = k.reshape(-1, 4), q.reshape(-1, 4); k[:, 0] *= np.clip(q[:, 0]*1.05, .12, 1); c.data.foreach_set('color', k.ravel()); me.color_attributes.remove(me.color_attributes['AO']); me.color_attributes.active_color = me.color_attributes['Color']; hung.location = (0, 0, 0); bpy.context.view_layer.update(); [(centimetres(None, o), fbx([o], OUT+o.name+'.fbx')) for o in (more, hung)]; os.makedirs(OUT+'Textures', exist_ok=True); [shutil.copy(TEX+f'T_L_Canvas_{q}.png', OUT+'Textures/') for q in ('BaseColor', 'Normal')]
        cm = lambda p: [round(float(v)*100, 1) for v in p]
        # Trees that stood between the camera and the lane, cut off at the bottom of the picture: they move out behind the camera.
        moved = [((5.2, -6.2), (5.6, -11.6)), ((13.5, -6.), (14.2, -11.7)), ((20.5, -5.2), (23., -10.8)), ((-3.5, -6.5), (-4.8, -11.6)), ((28., -3.8), (27.5, -10.5)), ((-10., -3.8), (-10.2, 3.6))]
        was = json.load(open(OUT+'more.json')) if os.path.exists(OUT+'more.json') else {} # the lights lane_inside.py put there stay
        json.dump(dict({k: v for k, v in was.items() if k == 'inside'}, trees=[[cm(a), cm((*b, G(*b)-.05))] for a, b in moved], solid=[cm(q[:6])+[q[6]] for q in SOL], lights=[cm(l[:3])+[l[3]] for l in LI], eaves=[cm(e[:4]) for e in EAVES], spots={n: cm(v) for n, v in SPOTS.items()}, smoke=cm(SMOKE)), open(OUT+'more.json', 'w'), indent=1); print('written', os.path.getsize(OUT+'SM_L_More.fbx')//1000, 'KB')
