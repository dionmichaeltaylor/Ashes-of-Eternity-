"""Lightning, drawn as it grows.   python3 bolts.py OUT.png
Eight different strokes, one under another, each 2048 x 256: from the left edge to the right one. The way wanders at every scale, as a real channel does, and throws off side
channels that fork again and die in the air.
R: the channel itself, G: the light round it, B: when the leader gets there (0 to 1), A: how much of the current runs in it (1 in the channel that connects, less in what dies)."""
import sys
import cv2
import numpy as np
W, H, UP, N = 2048, 256, 2, 8


def way(a, b, g, rough, n=9):
    """From a to b, bent at every scale."""
    p = np.array([a, b], float)
    for i in range(n):
        d = p[1:]-p[:-1]; l = np.hypot(d[:, 0], d[:, 1]); side = np.stack([-d[:, 1], d[:, 0]], 1)/np.maximum(l, 1e-6)[:, None]
        m = (p[1:]+p[:-1])/2+side*(l*rough*(.62 if i == 0 else 1.)*g.standard_normal(len(l)))[:, None]+d*(g.uniform(-.14, .14, len(l)))[:, None]
        q = np.empty((len(p)*2-1, 2)); q[::2] = p; q[1::2] = m; p = q
        if l.mean() < 5: break
    return p


def draw(p, t0, t1, wide, amps, im, tm, am, thin=.35):
    n = len(p); t = np.linspace(t0, t1, n); w = wide*np.linspace(1, thin, n)
    for i in range(n-1):
        a, b = tuple(int(v*16) for v in p[i]), tuple(int(v*16) for v in p[i+1]); layer = float(min(1., w[i]))
        k = max(1, int(round(w[i])))
        x0, x1 = int(max(0, min(p[i, 0], p[i+1, 0])-4)), int(max(p[i, 0], p[i+1, 0])+5); y0, y1 = int(max(0, min(p[i, 1], p[i+1, 1])-4)), int(max(p[i, 1], p[i+1, 1])+5)
        if x1 <= x0 or y1 <= y0 or y0 >= im.shape[0] or x0 >= im.shape[1]: continue
        c = np.zeros((min(y1, im.shape[0])-y0, min(x1, im.shape[1])-x0), np.uint8)
        if not c.size: continue
        cv2.line(c, (a[0]-x0*16, a[1]-y0*16), (b[0]-x0*16, b[1]-y0*16), 255, k, cv2.LINE_AA, 4); v = c.astype(np.float32)/255*layer*(.35+.65*amps); s = np.s_[y0:y0+c.shape[0], x0:x0+c.shape[1]]; new = v > im[s]
        im[s] = np.maximum(im[s], v); tm[s] = np.where(new, t[i], tm[s]); am[s] = np.where(new, amps*(1-.5*(1-thin)*i/n), am[s])


def branch(p, t0, t1, wide, amps, g, level, out):
    out.append((p, t0, t1, wide, amps))
    if level > 3: return
    n = len(p); many = g.poisson([9, 3.2, 1.8, .8][level]); total = np.hypot(*(p[-1]-p[0]))
    for i in sorted(g.integers(int(n*.04), int(n*.92), many)):
        d = p[min(i+max(3, n//40), n-1)]-p[max(i-2, 0)]; a = np.arctan2(d[1], d[0])+g.choice([-1, 1])*np.radians(g.uniform(18, 52)); L = total*g.uniform(.05, .30)*(1-.5*i/n)*(1.5 if level else 1)
        e = p[i]+L*np.array([np.cos(a), np.sin(a)]); e[1] = np.clip(e[1], 10*UP, (H-10)*UP); t = t0+(t1-t0)*i/n
        branch(way(p[i], e, g, .20), t, min(1, t+(t1-t0)*L/total*1.25), max(wide*g.uniform(.38, .62), .55), amps*g.uniform(.28, .55), g, level+1, out)


rows = []
for k in range(N):
    g = np.random.default_rng(100+k); im, tm, am = (np.zeros((H*UP, W*UP), np.float32) for _ in range(3)); out = []
    while True: # one that keeps inside the picture
        p = way((W*UP*.012, H*UP/2), (W*UP*.988, H*UP/2), g, .105)
        if np.abs(p[:, 1]-H*UP/2).max() < H*UP*.36: break
    branch(p, 0, 1, 4.6, 1., g, 0, out)
    for q in out[::-1]: draw(*q, im, tm, am)
    f = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
    core = f(im); lit = im*(.25+.75*am); glow = sum(w*cv2.GaussianBlur(lit, (0, 0), s*UP) *s for w, s in ((1.6, 2.2), (1.2, 6.), (.9, 15.))); glow = f(glow); edge = np.minimum(np.arange(H), np.arange(H)[::-1])/14.; glow *= np.clip(edge, 0, 1)[:, None]; ex = np.minimum(np.arange(W), np.arange(W)[::-1])/20.; glow *= np.clip(ex, 0, 1)[None]
    # when and how much: carried out into the light round the channel, so the glow comes and goes with what makes it
    ws = [cv2.GaussianBlur(im, (0, 0), s*UP)+1e-7 for s in (3, 14, 40)]; T = np.zeros_like(im); Q = np.zeros_like(im); left = np.ones_like(im)
    for s, w in zip((3, 14, 40), ws): a = np.clip(w*40*s/3, 0, 1)*left; T += a*cv2.GaussianBlur(im*tm, (0, 0), s*UP)/w; Q += a*cv2.GaussianBlur(im*am, (0, 0), s*UP)/w; left = left-a
    T += left*np.linspace(0, 1, W*UP)[None]; Q += left*.5
    rows.append(np.dstack([np.clip(core, 0, 1), np.clip(glow/3.2, 0, 1)**.6, np.clip(f(T), 0, 1), np.clip(f(Q), 0, 1)])); print(k, len(out), 'channels', round(float(glow.max()), 2))
a = (np.vstack(rows)*255).round().astype(np.uint8); cv2.imwrite(sys.argv[1], a[..., [2, 1, 0, 3]])
