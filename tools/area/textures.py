"""Thatch, timber, plaster and the cards for grass, wheat and flowers.   python3 textures.py"""
import numpy as np, cv2, os, math
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../crypt/art/'); r = np.random.default_rng(4); N = 1024
def imp(n, mode=2, normal=0, mip=True): open(A+n+'.import', 'w').write(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://art/{n}"\n\n[params]\n\ncompress/mode={mode}\ncompress/high_quality=true\ncompress/lossy_quality=0.8\ncompress/hdr_compression=1\ncompress/normal_map={normal}\ncompress/channel_pack=0\nmipmaps/generate={str(mip).lower()}\nmipmaps/limit=-1\nroughness/mode=0\nprocess/fix_alpha_border=true\nprocess/premult_alpha=false\nprocess/size_limit=0\ndetect_3d/compress_to=0\n')
def tile(f0, o=6, p=.55, seed=0, sx=1, sy=1):
    q = np.random.default_rng(seed); s = np.zeros((N, N), np.float32); a = 1.
    for i in range(o):
        fx, fy = max(1, int(f0*2**i*sx)), max(1, int(f0*2**i*sy)); fx, fy = min(fx, 512), min(fy, 512); g = np.pad(q.random((fy, fx)).astype(np.float32), 3, mode='wrap'); kx, ky = N/fx, N/fy; m = np.float32([[1/kx, 0, 3-.5+.5/kx], [0, 1/ky, 3-.5+.5/ky]]); s += a*cv2.warpAffine(g, m, (N, N), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP); a *= p
    s -= s.min(); return s/s.max()
def save(n, c, h, k):
    h = h.astype(np.float32); gx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*k; gy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*k; z = np.ones_like(h); l = np.sqrt(gx*gx+gy*gy+1); nm = np.stack([-gx/l, gy/l, z/l], -1)*.5+.5
    cv2.imwrite(A+n+'.webp', np.clip(c[..., ::-1]*255, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88]); imp(n+'.webp'); cv2.imwrite(A+n+'_n.webp', np.clip(nm[..., ::-1]*255, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90]); imp(n+'_n.webp', normal=1)
def wline(img, p, q, col, w):
    for ox in (-N, 0, N):
        for oy in (-N, 0, N):
            a, b = (p[0]+ox, p[1]+oy), (q[0]+ox, q[1]+oy)
            if max(a[0], b[0]) < -4 or min(a[0], b[0]) > N+4 or max(a[1], b[1]) < -4 or min(a[1], b[1]) > N+4: continue
            cv2.line(img, (int(a[0]*8), int(a[1]*8)), (int(b[0]*8), int(b[1]*8)), col, w, cv2.LINE_AA, 3)
# thatch: layer on layer of straw, combed down the roof and gone grey
C = np.full((N, N, 3), .10, np.float32); H = np.zeros((N, N), np.float32)
for i in range(26000):
    d = i/26000; x, y = r.uniform(0, N, 2); L = r.uniform(60, 190); a = r.normal(0, .10); age = r.random(); c = np.array([.40, .33, .22])*(1-age)+np.array([.27, .25, .22])*age; c = c*r.uniform(.45, 1.15)*(.35+.65*d); w = 1 if r.random() < .55 else 2; q = (x+math.sin(a)*L, y+math.cos(a)*L); wline(C, (x, y), q, tuple(float(v) for v in c), w); wline(H, (x, y), q, float(d*.7+.3*r.random()), w)
m = tile(4, 6, seed=2); st = tile(3, 5, seed=5, sx=2.6, sy=.8); C *= (.62+.62*m)[..., None]; C = C*(1-.45*np.clip(st*2.2-1.2, 0, 1)[..., None]*np.array([.7, .45, .9])); save('thatch', C, cv2.GaussianBlur(H, (0, 0), .7), 2.2)
# timber: grain, knots, splits, silvered where the weather gets at it
g = tile(3, 7, .62, 11, sx=16, sy=.55); w = tile(3, 5, .5, 12, sx=2, sy=1); X = np.arange(N)/N; warp = tile(2, 4, .5, 13, 1, .6)-.5; ring = .5+.5*np.sin(TAU*(X[None]*14+warp*3.2+g*.8)) if (TAU := math.tau) else 0; h = .55*g+.30*ring; k = np.zeros((N, N), np.float32)
for _ in range(9): cx, cy = r.uniform(0, N, 2); s = r.uniform(9, 20); yy, xx = np.mgrid[0:N, 0:N]; dx = (xx-cx+N/2) % N-N/2; dy = (yy-cy+N/2) % N-N/2; k = np.maximum(k, np.exp(-((dx/s)**2+(dy/(s*1.7))**2)))
sp = np.zeros((N, N), np.float32)
for _ in range(46): x, y = r.uniform(0, N, 2); L = r.uniform(80, 420); wline(sp, (x, y), (x+r.normal(0, 5), y+L), float(r.uniform(.4, 1)), int(r.integers(1, 4)))
c = np.stack([.30+.20*h, .235+.165*h, .175+.135*h], -1); c = c*(1-.30*w[..., None])+np.array([.10, .105, .11])*(w*.45)[..., None]; c *= (1-.62*k)[..., None]; c *= (1-.72*np.minimum(1, sp))[..., None]; save('wood', c, h*.8-k*.4-sp*.9, 5.)
# limewash over daub: stained, patched, cracked
a, b, d = tile(3, 7, .55, 21), tile(9, 6, .6, 22), tile(4, 6, .55, 23, 1.4, .6); cr = np.clip(1-np.abs(tile(5, 5, .5, 24)-.5)*70, 0, 1)*np.clip(a*3-1.3, 0, 1); bare = np.clip((tile(3, 6, .55, 26)-.63)*14, 0, 1); c = np.array([.60, .55, .46])*(.72+.42*a)[..., None]*(1-.10*b[..., None]); c = c*(1-np.clip(d*1.9-.85, 0, 1)[..., None]*np.array([.30, .36, .42])); c = c*(1-bare[..., None])+np.array([.34, .26, .17])*(.6+.7*b)[..., None]*bare[..., None]; c *= (1-.55*cr)[..., None]; save('plaster', c, a*.35+b*.25-cr*.35-bare*.35, 4.)
# cards: four kinds of tuft in one picture, painted base to tip
def blade(im, x, y, L, bend, w, c0, c1, n=9):
    P = [(x+bend*t*t, y-L*t) for t in np.linspace(0, 1, n)]
    for i in range(n-1): t = i/(n-1); q = w*(1-t)**.7+.5; col = [float(u*(1-t)+v*t) for u, v in zip(c0, c1)]+[1.]; p0, p1 = P[i], P[i+1]; cv2.fillConvexPoly(im, np.array([[p0[0]-q, p0[1]], [p0[0]+q, p0[1]], [p1[0]+q*.8, p1[1]], [p1[0]-q*.8, p1[1]]], np.float32).__mul__(16).astype(np.int32), col, cv2.LINE_AA, 4)
S = 512; at = np.zeros((S*2, S*2, 4), np.float32)
def cell(i): return np.zeros((S, S, 4), np.float32)
im = cell(0) # tired grass
for i in range(150): x = S/2+r.normal(0, 95); L = r.uniform(120, 400)*(1-abs(x-S/2)/S); d = r.random(); blade(im, x, S-2, L, r.normal(0, 70)+(x-S/2)*.5, r.uniform(2, 4.6), (.055, .060, .025), (.23+.16*d, .235+.05*d, .085+.03*d))
at[:S, :S] = im; im = cell(1) # long pale grass gone to seed
for i in range(80): x = S/2+r.normal(0, 85); L = r.uniform(250, 480); b_ = r.normal(0, 90)+(x-S/2)*.45; blade(im, x, S-2, L, b_, r.uniform(1.4, 2.8), (.07, .065, .03), (.42, .34, .19)); [blade(im, x+b_*(1-k*.05)**2, S-2-L*(1-k*.05), 16, r.normal(0, 14), 2.6, (.36, .28, .15), (.46, .37, .22), 4) for k in range(1, 5)] if i % 2 else None
at[:S, S:] = im; im = cell(2) # wheat
for i in range(56): x = S/2+r.normal(0, 105); L = r.uniform(330, 440); b_ = r.normal(0, 40); blade(im, x, S-2, L, b_, 2., (.17, .13, .05), (.50, .37, .16)); [blade(im, x+b_*(1-k*.022)**2+(-1)**k*4, S-2-L*(1-k*.022), 26, (-1)**k*11+b_*.1, 4.4, (.46, .33, .13), (.62, .47, .22), 5) for k in range(0, 9)]
at[S:, :S] = im; im = cell(3) # wildflowers in thin grass
for i in range(60): x = S/2+r.normal(0, 95); blade(im, x, S-2, r.uniform(90, 300), r.normal(0, 60), r.uniform(1.6, 3.4), (.05, .06, .025), (.19, .24, .09))
for i in range(26):
    x = S/2+r.normal(0, 110); L = r.uniform(150, 390); b_ = r.normal(0, 45); blade(im, x, S-2, L, b_, 1.8, (.05, .07, .03), (.17, .24, .09)); c = [(.62, .56, .50), (.38, .20, .52), (.62, .42, .10), (.50, .08, .07)][i % 4]; fx, fy = x+b_, S-2-L
    for k in range(7): q = k*TAU/7; cv2.ellipse(im, (int(fx+math.cos(q)*8), int(fy+math.sin(q)*6)), (8, 5), math.degrees(q), 0, 360, [float(v*r.uniform(.7, 1.1)) for v in c]+[1.], -1, cv2.LINE_AA)
    cv2.circle(im, (int(fx), int(fy)), 4, (.30, .20, .04, 1.), -1, cv2.LINE_AA)
at[S:, S:] = im; cv2.imwrite(A+'tufts.png', (np.clip(np.dstack([at[..., 2], at[..., 1], at[..., 0], at[..., 3]]), 0, 1)*255).astype(np.uint8)); imp('tufts.png')
G = os.path.join(A, '../../game/t/')
import shutil
for n in ('dirt', 'grass', 'moss', 'bark'):
    for e in ('', '_n'): shutil.copy(G+n+e+'.webp', A+n+e+'.webp'); imp(n+e+'.webp', normal=1 if e else 0)
b = cv2.imread(G+'branch.webp', -1); cv2.imwrite(A+'branch.webp', b, [cv2.IMWRITE_WEBP_QUALITY, 90]); imp('branch.webp')
v = [cv2.resize(cv2.imread(A+n+'.webp')[..., :3], (420, 420)) for n in ('thatch', 'wood', 'plaster')]; t = cv2.imread(A+'tufts.png', -1).astype(float); k = t[..., 3:]/255; v.append(cv2.resize((t[..., :3]*k+np.array([60, 70, 75])*(1-k)).astype(np.uint8), (420, 420))); cv2.imwrite('/tmp/tx.jpg', np.hstack(v))
