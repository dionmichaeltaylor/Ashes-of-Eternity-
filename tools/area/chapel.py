"""The Forsaken Chapel: a forest track, a broken wall, a courtyard gone to root, a nave without a roof, and the shrine.   python3 chapel.py OUT [samples] [size] [--mesh]"""
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit.py')).read().replace("_s[_s.index(\"def wall(o, u, L\"):_s.index(\"door = lambda a, z\")]", "_s[_s.index(\"def wall(o, u, L\"):_s.index(\"door = lambda a, z\")].replace('4 if w2 > .5 else 3', '3 if z < 3.2 and w2 > .5 else 2')")); rnd = np.random.default_rng(31); U = rnd.uniform; PI = math.pi
PATH = [(-7, -44), (-8, -37), (-3, -32), (4, -28), (5, -23), (0, -18.5), (0, -11), (0, 3)]
NX, N0, N1, S1 = 6.6, 5.0, 25.0, 39.0  # nave half width, facade, end of the nave, back of the shrine
def pdist(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); b = np.full(np.broadcast(x, y).shape, 99.)
    for (ax, ay), (bx, by) in zip(PATH[:-1], PATH[1:]): dx, dy = bx-ax, by-ay; t = np.clip(((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy), 0, 1); b = np.minimum(b, np.hypot(x-ax-t*dx, y-ay-t*dy))
    return b
smin = lambda x, a, b: smooth(-np.asarray(x, float), -b, -a)
inside = lambda x, y, m=.8: np.maximum(smin(np.abs(x), NX+.4, NX+.4+m)*smooth(y, N0-.6-m, N0-.6)*smin(y, S1+.4, S1+.4+m), smooth(x, 5, 6)*smin(x, 16.2, 16.2+m)*smooth(y, 11.0-m, 11.)*smin(y, 20.2, 20.2+m))
def land(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); p = np.stack([x.ravel(), y.ravel(), np.zeros(x.size)], 1); z = (fbm(p, .075, 3)*2.2+fbm(p, .3, 3)*.55).reshape(x.shape)+.030*(y+14); d = pdist(x, y); e = np.maximum(np.abs(x-np.where(y < -13, 0, 0))-15, 0)/7; z = z+3.4*e**1.4; k = smin(d, 1.0, 3.2); z = z*(1-k)+(.030*(y+14)+(fbm(p, .12, 2)*.7).reshape(x.shape)*smin(y, -14, -10))*k; c = smooth(y, -12, -9)*smin(np.abs(x), 12, 15); z = z*(1-c)+(.10+.018*(y+10)+(fbm(p, .4, 2)*.20).reshape(x.shape))*c; i = inside(x, y); z = z*(1-i)+.55*i; return z-3.2*smooth(x, 12.2, 12.8)*smin(x, 15.7, 16.2)*smooth(y, 17.2, 17.6)*smin(y, 19.2, 19.6)
STEP = lambda y: np.interp(y, [N0-2.2, N0-1.8, N0-1.79, N0-1.4, N0-1.39, N0-1.0], [.36, .36, .46, .46, .56, .56])
def walk(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); z = land(x, y); st = (np.abs(x) < 3.2) & (y > N0-2.2) & (y < N0-.4); z = np.where(st, np.maximum(z, STEP(y)), z); i = inside(x, y, .05) > .5; z = np.where(i, .58, z)
    for k, (w, y0) in enumerate(((5.0, 32.2), (4.2, 32.9), (3.4, 33.6))): z = np.where((np.abs(x) < w) & (y > y0) & (y < S1), .58+.17*(k+1), z)
    return z
terrain(-32, 32, -48, 48)
def pave(x0, x1, y0, y1, z=.58, tn=1., lost=.05):
    y = y0
    while y < y1-.05:
        d = min(U(.75, 1.2), y1-y); d = y1-y if y1-y-d < .4 else d; x = x0+U(-.4, 0)
        while x < x1-.05:
            w = min(U(.8, 1.5), x1-x); w = x1-x if x1-x-w < .4 else w
            if U() > lost and not (x+w/2 > 12.3 and abs(y+d/2-18.4) < 1.2 and z > .5): t = U(-.014, .014, 2); slab((x+w/2, y+d/2, z+U(-.02, .012)), np.array([1, 0, t[0]]), np.array([0, 1, t[1]]), w, d, 'floor', 4, gap=.09, tint=tn*U(.70, 1.12), chip=.8, floor=True, dens=.8)
            x += w
        y += d
pave(-NX, NX, N0-.6, S1); pave(NX+.6, 16, 11.2, 20, tn=.9, lost=.10)
# flagstones drowning in the track
for (ax, ay), (bx, by) in zip(PATH[2:-1], PATH[3:]):
    L = math.hypot(bx-ax, by-ay); a0 = math.atan2(by-ay, bx-ax)
    for i in range(int(L/.62)):
        for j in (-1, 0, 1):
            if U() < (.46 if ay < -18 else .20): continue
            t = (i+.5)/int(L/.62); x, y = ax+(bx-ax)*t-math.sin(a0)*j*.86+U(-.1, .1), ay+(by-ay)*t+math.cos(a0)*j*.86+U(-.08, .08); a = a0+U(-.16, .16); u, v = A(math.cos(a), math.sin(a), U(-.05, .05)), A(-math.sin(a), math.cos(a), U(-.05, .05)); y < N0-2.4 and slab((x, y, float(land(x, y))+.045), u, v, U(.5, .72), U(.6, .9), 'floor', 4, gap=.07, tint=U(.7, 1.05), chip=.9, dens=.8)
for k, y0 in enumerate((N0-2.2, N0-1.8, N0-1.4)): # steps to the door
    z = .36+.10*k
    for i in range(7): w = 6.4/7; x = -3.2+(i+.5)*w; slab((x, (y0+N0-.5)/2, z+U(-.012, .008)), ex, ey, w, N0-.5-y0, 'floor', 4, gap=.05, tint=U(.75, 1.05), floor=True); slab((x, y0, z-.12), ex, ez, w, .24, 'wall', 3, bev=.02, tint=U(.75, 1.))
def w_(o, u, L, H, hole=None, br=None, both=True, base=0.):
    """A wall with two faces and a broken top, and the ground it blocks."""
    o, u = A(*o), A(*u); n = np.cross(u, ez); wall(o+n*.28, u, L, hole, H, base, br); wall(o+u*L-n*.28, -u, L, (lambda a, z: hole(L-a, z)) if hole else None, H, base, (lambda a: br(L-a)) if br else None)
    for a in np.arange(.4, L, .72): h = br(a) if br else H; (not (hole and hole(a, h-.2))) and h > .4 and slab(o+u*a+ez*(h+U(-.10, .04)), u, np.cross(ez, u), .76, .60, 'wall', 4, tint=U(.7, 1.05), chip=.9)
def pier(x, y, h, r=.44, z=.58, tilt=(0, 0), solid_=True): lathe((x, y, z), [(r*1.5, 0), (r*1.5, .18), (r*1.2, .26), (r*1.22, .40), (r, .50)]+[(r*(1-.04*k), .5+(h-.5)*k) for k in np.linspace(.15, 1, 6)]+[(r*.6, h+U(0, .14)), (0, h)], 'wall', 16, flute=.13, tint=U(.8, 1.), tilt=tilt); solid_ and circle(x, y, r*1.35)
def lancet(c, u, w, z0, h, depth=.4, glow=False, v=0.):
    """A pointed window frame with a mullion."""
    c, u = A(*c), A(*u); n = np.cross(u, ez)
    for s in (-1, 1):
        for i in range(int(h/.42)): slab(c+u*s*(w/2+.10)+ez*(z0+.21+i*.42)+n*(.30), u, ez, .24, .41, 'wall', 3, tint=U(.8, 1.1)); slab(c+u*s*(w/2+.10)+ez*(z0+.21+i*.42)-n*(.30), -u, ez, .24, .41, 'wall', 3, tint=U(.8, 1.1))
        for i in range(7): t = (i+.5)/7; a = t*1.05; P0 = c+u*(s*(w/2)-s*w*(1-math.cos(a)))+ez*(z0+h+w*math.sin(a)); T_ = -u*s*math.sin(a)+ez*math.cos(a); N_ = u*s*math.cos(a)+ez*math.sin(a); [slab(P0+N_*.12+n*q*.30, (T_ if q*s > 0 else -T_), N_, w*.16, .26, 'wall', 3, tint=U(.8, 1.1)) for q in (-1, 1)]
    tube([c+ez*z0, c+ez*(z0+h+w*.55)], [.055, .05], 'wall', 6, .9, .8, .05); [tube([c+ez*(z0+h*.98), c+u*s*w*.22+ez*(z0+h+w*.30), c+u*s*w*.42+ez*(z0+h+.02)], [.045]*3, 'wall', 5, .9, .8, .05) for s in (-1, 1)]
    if glow: q = [[c-u*w/2*(1-max(0, (z-h)/(w*.86))**1.6)*1.+ez*(z0+z), c+u*w/2*(1-max(0, (z-h)/(w*.86))**1.6)+ez*(z0+z)] for z in np.linspace(0, h+w*.84, 14)]; sheet('glass', np.array(q).transpose(1, 0, 2), 1., 1., .7)
pt = lambda w, h, z0, c: (lambda a, z: abs(a-c) < w/2+.16 and z0 < z < z0+h+w*.62-abs(a-c)*.6)
# ---------------------------------------------------------------- boundary wall and fallen gate
brk = lambda s: (lambda a: 1.0+1.6*abs(math.sin(a*.55+s))*(.4+.6*abs(math.sin(a*1.7+s*2))))
for o, L, s in (((-17, -11.4, 0), 14.6, 1.), ((2.7, -11.4, 0), 14.6, 2.4)): w_(o, ex, L, 3.2, None, brk(s)); box(o[0]+L/2, o[1], L, .8)
for s in (-1, 1): block((s*2.75, -11.4, 0), 1.15, 1.15, 2.9 if s < 0 else 1.7, .95); circle(s*2.75, -11.4, .72)
lathe((-2.75, -11.4, 2.95), [(.40, 0), (.30, .12), (.34, .3), (.10, .62), (.0, .66)], 'wall', 10); drum((3.9, -13.4, float(land(3.9, -13.4))+.3), 1.4, .36, .7); circle(3.9, -13.4, .6)
for i in range(11): t = i/10*PI*.62; p = A(-2.3+1.9*(1-math.cos(t))*1.3, -11.4+U(-.05, .05), 2.9+1.25*math.sin(t)); slab(p+A(0, -.27, 0), A(math.sin(t), 0, math.cos(t)), A(-math.cos(t), 0, math.sin(t)), .46, .38, 'wall', 3, tint=U(.8, 1.05)); slab(p+A(0, .27, 0), A(-math.sin(t), 0, -math.cos(t)), A(-math.cos(t), 0, math.sin(t)), .46, .38, 'wall', 3, tint=U(.8, 1.05))
def gate(x, y, a, lean): c, s_ = math.cos(a), math.sin(a); u = A(c, s_, 0); up = norm_(A(-s_*lean, c*lean, 1.)); o = A(x, y, float(land(x, y))+.05); [beam(o+u*k*.24, o+u*k*.24+up*(2.0+.1*(k % 2)), .035, .035, 'metal', .9, 2, .02, .5) for k in range(6)]; [beam(o+up*z, o+u*1.25+up*z, .045, .06, 'metal', .9, 1, .0, .5) for z in (.25, 1.5)]
norm_ = lambda v: v/np.linalg.norm(v)
gate(-2.1, -11.0, 1.2, .1); gate(1.0, -10.2, .5, 3.2)
# ---------------------------------------------------------------- the front of the chapel
HX = 1.30; door = lambda a, z: abs(a-8.2) < HX+.12 and z < 3.3+HX*1.72-abs(a-8.2)*1.2; rose = lambda a, z: math.hypot(a-8.2, z-7.9) < 1.42; side = lambda a, z: pt(1.1, 2.2, 1.7, 3.4)(a, z) or pt(1.1, 2.2, 1.7, 13.0)(a, z)
top = lambda a: max(3.0, 11.0-abs(a-8.2)*(1.05 if a < 8.2 else 1.45)+.6*math.sin(a*2.1))
w_((-8.2, N0, .4), ex, 16.4, 11.4, lambda a, z: door(a, z-.0) or rose(a, z) or side(a, z), top); [box(s*(HX+(8.2-HX)/2), N0, 8.2-HX, .85) for s in (-1, 1)]
for r_, dep in ((HX, .34), (HX+.22, .46), (HX+.44, .56)): # three orders of stone round the door
    for s in (-1, 1):
        lathe((s*(r_+.12), N0-dep, .56), [(.17, 0), (.17, .10), (.105, .18), (.10, 2.9), (.17, 3.05), (.17, 3.2)], 'wall', 9, rough=.01, tint=U(.85, 1.05))
        for i in range(9): t = (i+.5)/9*1.05; w = 2*r_; p = A(s*r_-s*w*(1-math.cos(t)), N0-dep, 3.72+w*math.sin(t)); T_ = A(-s*math.sin(t), 0, math.cos(t)); N_ = A(s*math.cos(t), 0, math.sin(t)); slab(p+N_*.12, T_ if s > 0 else -T_, N_, w*.122, .25, 'wall', 3, tint=U(.8, 1.05))
for k in range(20): t = k/20*TAU; d = A(math.cos(t), 0, math.sin(t)); [slab(A(0, N0-.34, 8.3)+d*(1.52+.24*j), A(math.sin(t), 0, -math.cos(t))*-1, d, .47+.07*j, .24, 'wall', 3, tint=U(.85, 1.1)) for j in (0, 1)]
for k in range(8): t = k/8*TAU; d = A(math.cos(t), 0, math.sin(t)); c0 = A(0, N0-.30, 8.3); tube([c0+d*.34, c0+d*1.40], [.05, .055], 'wall', 6, 1., .8, .03); q = np.linspace(0, TAU, 13); m = t+TAU/16; e = A(math.cos(m), 0, math.sin(m)); tube([c0+e*1.02+(d*0+A(math.cos(a), 0, math.sin(a)))*.31 for a in q], [.035]*13, 'wall', 5, 1., .8, .03)
tube([A(math.cos(a)*.34, N0-.30, 8.3+math.sin(a)*.34) for a in np.linspace(0, TAU, 17)], [.05]*17, 'wall', 6, 1., .8, .03); q = np.linspace(0, TAU, 25); sheet('glass', np.array([[A(math.cos(-a)*r, N0-.12, 8.3+math.sin(-a)*r) for r in (1.42, .8, .02)] for a in q]), 1., 1., .7)
for s in (-1, 1): lancet((s*4.8, N0, 0), ex, 1.1, 2.1, 2.2)
for s, h in ((-1, 8.6), (1, 5.2)): block((s*8.5, N0-.2, 0), 1.7, 1.9, h*.55, .92); block((s*8.5, N0-.1, h*.55), 1.35, 1.5, h*.45, .92); circle(s*8.5, N0-.2, 1.15)
lights += [('v', A(0, N0-1.3, 2.4), 1.0), ('v', A(0, N0+1.6, 2.6), 1.2), ('v', A(0, N0-1.4, 8.0), .7)]
# ---------------------------------------------------------------- broken arcades on both sides of the court
def arcade(x0, y0, x1, y1, n, keep, hh=3.0):
    u = A(x1-x0, y1-y0, 0); L = np.linalg.norm(u); u /= L; m = np.cross(u, ez); st_ = L/n
    for i in range(n+1): p = A(x0, y0, 0)+u*i*st_; z = float(land(p[0], p[1])); h = hh if keep[min(i, n-1)] or keep[max(i-1, 0)] else U(.7, 1.9); pier(p[0], p[1], h, .34, z-.1)
    for i in range(n):
        if not keep[i]: q = A(x0, y0, 0)+u*(i+.5)*st_+m*U(-1, 1); z = float(land(q[0], q[1])); drum((q[0], q[1], z+.26), U(.8, 1.4), .33, U(0, 6)); circle(q[0], q[1], .5); continue
        c = A(x0, y0, 0)+u*(i+.5)*st_; z = float(land(c[0], c[1])); w = st_-.6
        for s in (-1, 1):
            for j in range(7): a = (j+.5)/7*1.05; d_ = u*s*math.cos(a)+ez*math.sin(a); t_ = -u*s*math.sin(a)+ez*math.cos(a); p = c+u*(-s*w/2)+d_*w+ez*(z+hh-.05); [slab(p+d_*.16+m*q*.24, t_ if q*s > 0 else -t_, d_, w*.155, .34, 'wall', 3, tint=U(.75, 1.05)) for q in (-1, 1)]
arcade(-9.6, 2.2, -9.6, -8.6, 3, (1, 1, 0)); arcade(9.6, 2.2, 9.6, -8.6, 3, (1, 0, 1)); arcade(-16.4, 3.4, -10.4, 3.4, 2, (1, 1)); arcade(10.6, 3.4, 16.4, 3.4, 2, (1, 0))
# ---------------------------------------------------------------- the nave: no roof, pillars, windows on both sides, roots coming through
WY = (8.4, 13.6, 18.8, 23.2); nh = lambda s: (lambda a: 5.0+1.7*math.sin(a*.7+s)+.9*math.sin(a*1.9+s*3)-(3.2 if s > 1 and 7.4 < a < 12.0 else 0)-(1.8 if s < 1 and 13 < a < 17 else 0))
hl = lambda a, z: any(pt(1.2, 2.3, 2.0, y-N0)(a, z) for y in WY)
gap = lambda a, z: abs((20.-a)-10.4) < 1.15 and z < 2.7+.3*math.sin(a*7) # the way through to the side room
w_((-NX-.35, N1, .4), -ey, 20., 8., lambda a, z: any(pt(1.2, 2.3, 2.0, N1-y)(a, z) for y in WY), lambda a: nh(.4)(20-a)); w_((NX+.35, N0, .4), ey, 20., 8., lambda a, z: (hl(a, z) and not 6.4 < a < 14.5) or abs(a-10.4) < 1.15 and z < 2.7+.3*math.sin(a*7), nh(2.))
box(-NX-.35, (N0+N1)/2, .8, 20); box(NX+.35, (N0+14.25)/2, .8, 14.25-N0); box(NX+.35, (16.55+N1)/2, .8, N1-16.55)
for y in WY: lancet((-NX-.35, y, 0), -ey, 1.2, 2.3, 2.3); (y < 12 or y > 19) and lancet((NX+.35, y, 0), ey, 1.2, 2.3, 2.3)
for i, y in enumerate((8.6, 12.6, 16.6, 20.6)):
    for s in (-1, 1): h = (5.4, 4.6, 5.6, 2.2, 5.0, 5.8, 1.5, 5.2)[i*2+(s > 0)]; pier(s*4.1, y, h, .42)
for y0, s in ((8.6, -1), (12.6, 1)):  # two arches of the arcade still up
    for q in (-1, 1):
        for j in range(8): a = (j+.5)/8*1.05; w = 3.3; d_ = ey*q*math.cos(a)+ez*math.sin(a); t_ = -ey*q*math.sin(a)+ez*math.cos(a); p = A(s*4.1, y0+2, 5.1)+ey*(-q*w/2)+d_*w; [slab(p+d_*.18+ex*k*.28, t_ if k*q < 0 else -t_, d_, w*.137, .38, 'wall', 3, tint=U(.75, 1.05)) for k in (-1, 1)]
drum((-1.9, 18.6, 1.0), 2.0, .42, .5); drum((1.2, 11.2, .98), 1.2, .42, 2.2); circle(-2.3, 18.3, .62); circle(-1.4, 18.9, .62); circle(1.2, 11.2, .72)
for x, y, a in ((-2.5, 8.2, .1), (-2.5, 10.0, -.06), (2.5, 8.4, .05), (2.4, 14.6, .4), (-2.4, 14.6, -.12), (2.6, 17.2, -.05), (-2.6, 21.6, .2), (2.5, 21.8, .0)): # pews
    place(lambda: (planks((-1.2, -.22, .44), ex, ey, 2.4, .44, w=.22, tint=.55, miss=.12), planks((-1.2, .20, .44), ex, ez, 2.4, .55, w=.28, tint=.5, miss=.12), [beam((k, 0, 0), (k, 0, .44), .10, .40, tint=.5, seg=1) for k in (-1.1, 1.1)], box(0, 0, 2.4, .5)), x, y, a, .58)
def candle(x, y, z, h=None): h = h or U(.08, .30); lathe((x, y, z), [(.040, 0), (.038, h), (.026, h+.004), (0, h-.01)], 'wax', 8, rough=.004, tint=U(.8, 1.1)); mark('flame', x, y, z+h+.045, U(.8, 1.2))
def candles(x, y, z, n, r, li=1.2):
    for _ in range(n): d = abs(rnd.normal(0, r)); a = U(0, TAU); candle(x+math.cos(a)*d, y+math.sin(a)*d, z)
    lights.append(('g', A(x, y, z+.55), li))
for x, y in ((-5.6, 10.6), (5.5, 18.6), (-5.6, 22.6), (5.6, 23.4)): candles(x, y, .60, 6, .28)
# roots pouring over the walls and across the floor
def root(P_, r, n=26, m=9.): P_ = [A(*p) for p in P_]; t = np.linspace(0, 1, n); u = np.linspace(0, 1, len(P_)); q = np.stack([np.interp(t, u, [p[i] for p in P_]) for i in range(3)], 1); q = np.array([q[max(0, i-2):i+3].mean(0) for i in range(n)]); s = U(0, 99); q[:, 0] += vn(t*m+s, 0, 0)*r*1.7; q[:, 1] += vn(t*m+s, 5, 0)*r*1.7; tube(q, r*(1-t*.86)+.008, 'bark', 8, U(.7, 1.05), .7, .3)
for i in range(7): y = 13.0+i*.55; root([(-8.8, y-1, 5.5), (-7.4, y-.4, 5.4+U(0, .5)), (-6.5, y, 3.2), (-6.0, y+U(-.6, .6), .72), (-4.6+U(-1, 1), y+U(-1.4, 1.4), .62), (-2.6+U(-1, 1.5), y+U(-2.4, 2.4), .56)], U(.11, .24), 30)
for i in range(6): x = -3.4+i*1.3; root([(x, S1+1.4, 6.6), (x+U(-.4, .4), S1+.1, 6.3), (x+U(-.6, .6), S1-.5, 3.4), (x*1.35+U(-.4, .4), S1-.7, 1.1), (x*1.7+U(-1, 1), S1-2.4+U(-1, 1), .66)], U(.10, .22), 28)
for i in range(16): a = U(0, TAU); x, y = (U(-12, 12), U(-9, 2)); g_ = lambda p, q: float(land(p, q)); L = U(1.5, 3.4); abs(x) > 2 and root([(x+math.cos(a)*L*k, y+math.sin(a)*L*k, g_(x+math.cos(a)*L*k, y+math.sin(a)*L*k)+.10*math.sin(k*3.1)-.02) for k in np.linspace(0, 1, 7)], U(.07, .16), 22)
tree(-10.6, 14.2, 11., .72, (.10, -.02), True, seed=5, z=.2); solid[-1]['r'] = .1
# ---------------------------------------------------------------- side room behind the fallen stones: the reliquary, and the stair to the crypt
w_((NX+.7, 11.0, .4), ex, 9.6, 5, None, lambda a: 3.0+.8*math.sin(a*1.1)); w_((16.6, 11., .4), ey, 9.4, 5, None, lambda a: 3.2+.7*math.sin(a*.9+1)); w_((16.6, 20.4, .4), -ex, 9.6, 5, None, lambda a: 3.8+.5*math.sin(a*1.4)); box(11.6, 11., 10, .8); box(16.6, 15.7, .8, 10); box(11.6, 20.4, 10, .8)
for i in range(9): slab((12.6+i*.36, 18.4, .50-.20*i), ey, -ex, 1.9, .40, 'floor', 3, tint=.9-.07*i, chip=.8); slab((12.42+i*.36, 18.4, .40-.20*i), ey, ez, 1.9, .2, 'wall', 2, tint=.7-.07*i)
slab((14.3, 18.4, -1.6), ex, ey, 4, 1.9, 'floor', 2, tint=.03, dens=.3); [block((14.2, 18.4+s*1.12, .58), 3.9, .30, .52, .95) for s in (-1, 1)]; block((16.1, 18.4, .58), .3, 2.3, .52, .95); box(14.6, 18.4, 3.0, 2.5); mark('stair', 12.0, 18.4, 0)
block((14.9, 13.2, .58), 1.5, .9, .92, 1.); box(14.9, 13.2, 1.7, 1.1); mark('relic', 14.9, 13.2, 1.50); candles(13.6, 12.2, .60, 8, .3); candles(15.6, 14.6, .60, 7, .3); lights.append(('v', A(14.9, 13.2, 2.1), .55))
def skullp(c, yaw, s=.115): dome(c, s, 'bone', 10, (1.12, .8, 1), .05, yaw, U(.8, 1.1), None, dens=1.8)
for x, y, n in ((8.4, 12.2, 16), (9.0, 19.4, 13), (-5.7, 37.4, 12), (5.7, 37.2, 12)):
    for i in range(n): d = abs(rnd.normal(0, .42)); a = U(0, TAU); skullp((x+math.cos(a)*d, y+math.sin(a)*d, .62+max(.03, .30-d*.4)), U(0, 6))
# ---------------------------------------------------------------- the shrine
w_((-NX-.35, S1, .4), -ey, S1-N1, 10, None, lambda a: 7.4+.8*math.sin(a*.8)); w_((NX+.35, N1, .4), ey, S1-N1, 10, None, lambda a: 6.6+1.2*math.sin(a*.7+2)); box(-NX-.35, (S1+N1)/2, .8, S1-N1); box(NX+.35, (S1+N1)/2, .8, S1-N1)
wh = lambda a, z: any(pt(w, h, 2.6, 7.3+c)(a, z) for c, w, h in ((0, 1.7, 4.4), (-2.9, 1.2, 3.2), (2.9, 1.2, 3.2))); w_((-7.3, S1+.3, .4), ex, 14.6, 11, wh, lambda a: 9.8-.35*abs(a-7.3)+.4*math.sin(a*1.7)); box(0, S1+.3, 15, .8)
for c, w, h in ((0, 1.7, 4.4), (-2.9, 1.2, 3.2), (2.9, 1.2, 3.2)): lancet((c, S1+.3, 0), ex, w, 3.0, h, glow=True)
cg = lambda a, z: abs(a-7.3) < 3.3 and z < 4.6+3.0-abs(a-7.3)*.95; w_((-7.3, N1, .4), ex, 14.6, 9, cg, lambda a: 7.2+1.4*math.sin(a*.8+1)-(4. if a > 11.5 else 0)); box(-5.4, N1, 3.4, .8); box(5.4, N1, 3.4, .8); [pier(s*3.6, N1-.1, 5., .40) for s in (-1, 1)]
for k, (w, y0) in enumerate(((5.0, 32.2), (4.2, 32.9), (3.4, 33.6))):
    z = .58+.17*(k+1); n = int(w*2/.95)
    for i in range(n):
        x = -w+(i+.5)*2*w/n; slab((x, y0, z-.085), ex, ez, 2*w/n, .17, 'wall', 3, bev=.02, tint=U(.85, 1.05))
        for j, yy in enumerate(np.arange(y0, S1-.4, .95)): nw = ((4.2, 32.9), (3.4, 33.6), (0, 99))[k]; (abs(x)+w/n < nw[0]-.02 and yy > nw[1]-.05) or slab((x, yy+.475, z+U(-.008, .004)), ex, ey, 2*w/n, .95, 'floor', 3, gap=.05, tint=U(.75, 1.05), floor=True)
    for s in (-1, 1): [slab((s*w, yy+.475, z-.085), ey*s, ez, .95, .17, 'wall', 2, bev=.02, tint=.9) for yy in np.arange(y0, S1-.4, .95)]
block((0, 36.3, 1.09), 2.7, 1.1, 1.05, 1.1); box(0, 36.3, 3.0, 1.4); mark('shrine', 0, 34.6, 1.1); mark('orb', 0, 36.3, 3.15); lathe((0, 36.3, 2.14), [(.34, 0), (.34, .05), (.10, .12), (.08, .34), (.22, .44), (.26, .56), (.20, .56), (0, .50)], 'metal', 16, rough=.004, tint=1.3)
def statue(x, y, yaw, z=.58, s=1.0): # a hooded figure, hands held out, face worn away
    def f():
        block((0, 0, 0), 1.35, 1.35, .95, .95); t = np.linspace(0, TAU, 25); zz = np.linspace(0, 1, 13); fold = lambda a, k: 1+.075*np.sin(a*9+k*2)*(1-k*.6)+.03*np.sin(a*17+k)
        R_ = np.interp(zz, [0, .1, .45, .62, .80, .90, 1.], [.60, .54, .42, .44, .47, .34, .16]); P_ = np.array([[A(math.sin(-a)*R_[i]*fold(a, k), math.cos(-a)*R_[i]*.80*fold(a, k), .95+2.35*k) for i, k in enumerate(zz)] for a in t]); sheet('wall', P_, 1., .92, 1.1)
        dome((0, -.06, 3.42), .36, 'wall', 13, (.95, 1.05, 1.15), .05, 0, .92, lambda d, V: V-np.outer(np.exp(-((d[:, 1]+.85)**2/.16+d[:, 0]**2/.18+(d[:, 2]-.05)**2/.35)), [0, -.62, 0])); 
        for q in (-1, 1): tube([(q*.40, -.02, 2.75), (q*.50, -.26, 2.30), (q*.26, -.62, 2.20), (q*.10, -.78, 2.26)], [.17, .165, .15, .06], 'wall', 9, .92, 1., .12); sheet('wall', np.array([[A(q*.50-q*.30*k, -.26-.40*k, 2.22-.02*k-j*(.55-.35*k)) for j in np.linspace(0, 1, 5)] for k in np.linspace(0, 1, 6)]), 1., .85, .9, flip=q < 0)
        lathe((0, -.80, 2.20), [(.03, 0), (.10, .05), (.13, .12), (.10, .12), (0, .08)], 'wall', 10, rough=.004); mark('flame', 0, -.80, 2.42, 1.7); box(0, 0, 1.4, 1.4)
    place(f, x, y, yaw, z); lights.append(('g', A(x, y, z+3.2)+A(math.sin(yaw), -math.cos(yaw), 0)*1.3, 1.3))
statue(-5.1, 30.6, .9); statue(5.1, 30.6, -.9); statue(-5.0, 36.6, .5); statue(5.0, 36.6, -.5)
for x, y, z, n in ((-1.9, 36.2, 1.09, 10), (1.9, 36.2, 1.09, 10), (-3.0, 34.4, 1.09, 7), (3.0, 34.4, 1.09, 7), (-4.6, 33.2, .75, 6), (4.6, 33.2, .75, 6), (-5.8, 27.4, .6, 7), (5.8, 27.2, .6, 7)): candles(x, y, z, n, .26, 1.5)
for x in (-1.1, -.8, .75, 1.05): candle(x, 36.15, 2.14, .22)
lights += [('v', A(0, 35.2, 4.2), 3.0), ('v', A(-2.9, S1-1., 5.), 1.0), ('v', A(2.9, S1-1., 5.), 1.0), ('v', A(0, 30., 5.), 1.2)]
# ---------------------------------------------------------------- graves in the court, stones and rubble
def grave(h=.95, w=.55, t=1.): slab((0, -.07, h/2), ex, ez, w, h, 'wall', 5, tint=t); slab((0, .07, h/2), -ex, ez, w, h, 'wall', 4, tint=t); dome((0, 0, h-.05), w*.52, 'wall', 7, (1, .20, .8), .08, 0, t); circle(0, 0, .3)
for x, y, a in ((-6.4, -7.2, .2), (-4.6, -5.4, -.2), (-6.9, -4.2, .1), (-5.0, -2.0, .3), (5.2, -7.4, -.1), (6.8, -5.6, .25), (4.9, -3.6, -.3), (6.9, -1.6, .05), (-13.4, -6, .4), (13., -5, -.2), (13.8, -1, .3), (-12.6, -1., -.1)): place(lambda: grave(U(.7, 1.15), U(.46, .64), U(.75, 1.05)), x, y, a)
mark('epitaph', -5.0, -2.9, 0)
for i in range(120):
    x, y = U(-16, 16), U(-44, 4); d = float(pdist(np.array([x]), np.array([y]))[0]); r = U(.10, .34) if U() < .75 else U(.5, 1.15)
    if d < 1.6+r*1.3 or (abs(x) < 3.4 and y > -13): continue
    dome((x, y, float(land(x, y))-r*.12), r, 'wall', 8 if r < .4 else 12, (1, U(.75, 1.1), U(.5, .8)), .42, U(0, 6), U(.7, 1.05), dens=.7); r > .4 and circle(x, y, r*1.02)
for i in range(130):
    s = rnd.choice([-1, 1]); x = s*(NX+.1-abs(rnd.normal(0, .8))); y = U(N0+.6, S1-.6); r = U(.05, .22); dome((x, y, .58+r*.2), r, 'wall', 5 if r < .12 else 7, (1, U(.7, 1), U(.6, .9)), .4, U(0, 6), U(.65, 1.05), dens=.7)
for x, y, r in ((-5.4, 6.6, .7), (5.4, 13.0, .75), (5.6, 10.8, .5), (-5.5, 24.0, .5), (8.0, 17.4, .55)): [dome((x+U(-.5, .5), y+U(-.5, .5), .58+U(0, .35)), U(.15, .42), 'wall', 7, (1, U(.7, 1.1), U(.6, .9)), .42, U(0, 6), U(.7, 1.05)) for _ in range(9)]; circle(x, y, r)
# ---------------------------------------------------------------- the forest
g2 = np.random.default_rng(77); n_t = 0; TR = []
for i in range(900):
    x, y = g2.uniform(-27, 27), g2.uniform(-46, 44); d = float(pdist(np.array([x]), np.array([y]))[0])
    if d < 3.0 or (abs(x) < 17.6 and y > -12.6) or (abs(x) < 19.5 and y > 5) or any(math.hypot(x-a, y-b) < 3.7 for a, b in TR): continue
    TR.append((x, y)); near = d < 9 and y < -10; tree(x, y, g2.uniform(7.5, 11.5), g2.uniform(.26, .5) if near else g2.uniform(.22, .36), (g2.uniform(-.07, .07), g2.uniform(-.07, .07)), True, dead=g2.random() < .22, seed=i, twigs=5 if near else 3)
    if len(TR) >= 74: break
tree(-12.2, -8.2, 9.5, .55, (.12, .02), seed=901); tree(12.6, -9.2, 8.6, .48, (-.10, .04), seed=902)
for i in range(150):
    x, y = U(-20, 20), U(-45, 4); d = float(pdist(np.array([x]), np.array([y]))[0]); (d > 2.0 and not (abs(x) < 3 and y > -12)) and mark('shrub', x, y, float(land(x, y)), U(.55, 1.25), float(U() < .42))
[mark('shrub', x, y, .55, U(.4, .7), 1.) for x, y in ((-6.0, 14.6), (-5.6, 16.4), (-5.9, 12.6), (6.0, 9.2), (-5.8, 19.6))]
def flag(): beam((0, 0, 0), (0, 0, 4.0), .10, tint=.5); beam((-.52, 0, 3.72), (.52, 0, 3.72), .06, tint=.5, seg=1); mark('banner', 0, -.07, 3.70, 0.); mark('bannerx', 1., -.07, 3.70, 0.); circle(0, 0, .16)
[place(flag, x, y, a) for x, y, a in ((-4.4, -9.4, .15), (4.6, -9.6, -.2), (-7.2, 3.3, .1), (7.2, 3.3, -.1))]
mark('home', -6.4, -39.5, 0); mark('exit', -7.6, -42.5, 0); mark('door', 0, N0, 0); W, H = 512, 768; gx, gy = np.linspace(-32, 32, W), np.linspace(48, -48, H); X, Y = np.meshgrid(gx, gy); q = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1); d = pdist(X, Y); n = fbm(q, .8, 3).reshape(X.shape); m = smooth(-d+n*1.2, -1.6, -.6)*.9; rough_ = smooth(fbm(q+31, .35, 3).reshape(X.shape), -.02, .16); wet = m*smooth(fbm(q+7, .5, 3).reshape(X.shape), .06, .2); inn = inside(X, Y); m = np.maximum(m, inn); import cv2; cv2.imwrite(f'{OUT}/chapel_mask.png', (np.stack([wet, rough_*(1-m), m], -1)*255).astype(np.uint8))
finish('chapel', (.52, .30, -.80), ((.60, .74, 1.), 2.6, .06), ((.30, .38, .52), .75), (-18, 18, -44, S1+1), fires=150., glow=22., extra=dict(mask=[-32, -48, 64, 96], court=[-9, -4, 9, 10], nave=[-NX, -N1, NX, -N0], shrineroom=[-NX, -S1, NX, -N1]))
