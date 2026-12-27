"""The cobbles of Greyhaven, second making: field stones split and fitted by hand, worn flat by feet, bedded in packed earth. Repeats every 4 m.
   The fitted layout is ChatGPT's idea (GreyhavenOpeningKit/Refinement2); everything on the stones is made here.   python3 cobbles.py [OUTDIR]"""
import numpy as np, cv2, sys, os
from scipy.spatial import cKDTree
N = 2048; T = 4.; px = T/N; r = np.random.default_rng(41); fx, fy = np.meshgrid(np.fft.fftfreq(N)*N, np.fft.fftfreq(N)*N); K = np.hypot(fx, fy)
def noise(lo, hi, seed): q = np.random.default_rng(seed); n = np.fft.ifft2(np.fft.fft2(q.normal(size=(N, N)))*np.exp(-(K/hi)**2)*(1-np.exp(-(K/lo)**2))).real; return ((n-n.mean())/n.std()).astype(np.float32)
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def blur(a, s): k = int(s*4)|1; return cv2.GaussianBlur(np.pad(a, k, 'wrap').astype(np.float32), (0, 0), s)[k:-k, k:-k]
# where the stones lie: large and small, pushed apart until they fit
n = 500; rad = np.clip(r.lognormal(np.log(.086), .27, n), .046, .165); P = r.uniform(0, T, (n, 2))
for it in range(420): d = (P[:, None]-P[None]+T/2) % T-T/2; L = np.hypot(d[..., 0], d[..., 1])+1e-9; o = np.clip((rad[:, None]+rad[None])*1.03-L, 0, None); np.fill_diagonal(o, 0); P = (P+(d/L[..., None]*o[..., None]).sum(1)*.30) % T
tile = np.array([(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])*T; Q = (P[None]+tile[:, None]).reshape(-1, 2); own = np.tile(np.arange(n), 9); keep = ((Q > -.6) & (Q < T+.6)).all(1); Q, own = Q[keep], own[keep]; W = rad[own]**2
y, x = (np.mgrid[0:N, 0:N].astype(np.float32)+.5)*px; wx, wy = .0055*noise(3, 13, 1)+.0010*noise(20, 70, 2), .0055*noise(3, 13, 3)+.0010*noise(20, 70, 4); X = np.stack([x+wx, y+wy], -1).reshape(-1, 2)
# weighted cells: how far each spot is from its stone's edge, with the corners rounded off
M = Q.shape[0]; tree = cKDTree(np.c_[Q, np.sqrt(W.max()-W)]); near = np.empty((N*N, 7), np.int32); 
for a in range(0, N*N, 1 << 19): near[a:a+(1 << 19)] = tree.query(np.c_[X[a:a+(1 << 19)], np.zeros(len(X[a:a+(1 << 19)]))], k=7, workers=-1)[1]
c0 = Q[near[:, 0]]; d0 = ((X-c0)**2).sum(1)-W[near[:, 0]]; E = []
for j in range(1, 7): cj = Q[near[:, j]]; E.append((((X-cj)**2).sum(1)-W[near[:, j]]-d0)/(2*np.linalg.norm(cj-c0, axis=1)+1e-6))
E = np.stack(E, 1); k = .0062; edge = (-k*np.log(np.exp(-E/k).sum(1))).reshape(N, N).astype(np.float32); who = own[near[:, 0]].reshape(N, N); rel = (np.stack([x, y], -1)-c0.reshape(N, N, 2)+T/2) % T-T/2
g = lambda f: f[who] # one number for each stone
gone = g((r.random(n) < .012).astype(np.float32)); joint = g(r.uniform(.0030, .0080, n).astype(np.float32))+.0012*noise(8, 40, 5); t = edge-joint; R_ = g(r.uniform(.020, .042, n).astype(np.float32)); on = sm(-.0015, .0045, t)*(1-gone)
rise = g(np.clip(r.normal(.0155, .0058, n), .003, .028).astype(np.float32)); tilt = (rel*g(r.normal(0, .060, (n, 2)).astype(np.float32))).sum(-1); q = np.clip(t/R_, 0, 1); shoulder = np.sqrt(np.clip(1-(1-q)**2.4, 0, 1)); worn = .0030*np.exp(-(np.linalg.norm(rel, axis=-1)/(g(rad.astype(np.float32))*.8))**2); chip = np.clip(noise(8, 34, 6)-1.25, 0, 1.4)*sm(.040, .006, t)*.0075; pit = np.clip(noise(70, 300, 7)-1.7, 0, 1.5)
top = rise*shoulder+tilt*q-worn*q-chip+.0010*noise(10, 60, 8)*q+.00045*noise(60, 330, 9)*q-.0012*pit*q
bed = -.0030+.0034*noise(4, 30, 10)+.0015*noise(40, 260, 11)+.0105*np.clip(noise(1.2, 5, 21)*.8+noise(4, 16, 22)*.5-.35, 0, 2.2); # dirt trodden and washed over the low ones
grit = np.zeros((N, N), np.float32); gt = np.zeros((N, N), np.float32) # packed earth, with small stones trodden into it
for _ in range(5200):
    a, b, s = r.uniform(0, N), r.uniform(0, N), r.uniform(1.2, 5.2)*(2.2 if r.random() < .05 else 1); i0 = int(s+2); yy, xx = np.mgrid[-i0:i0+1, -i0:i0+1]; m = np.clip(1-((xx+(a % 1)-.5)**2+((yy+(b % 1)-.5)*r.uniform(1, 1.7))**2)/s**2, 0, 1)**.5*s*px*.62; iy, ix = (int(b)+yy) % N, (int(a)+xx) % N; old = grit[iy, ix]; grit[iy, ix] = np.maximum(old, m); gt[iy, ix] = np.where(m > old, r.uniform(.6, 1.5), gt[iy, ix])
bed = bed+grit*.8; S_ = sm(-.0012, .0028, top-bed)*on; H = np.maximum(top, bed)*on+bed*(1-on); on = S_
# shade: what lies deeper than what is round it sees less of the sky
ao = np.ones_like(H)
for s, w in ((3, .30), (9, .34), (26, .26)): ao -= w*np.clip((blur(H, s)-H)/(px*s*.55), 0, 1)
ao = np.clip(ao, .12, 1)
hue = np.array([(.118, .112, .103), (.096, .094, .092), (.128, .116, .099), (.108, .098, .085), (.140, .133, .122), (.080, .080, .082)]); pick = r.choice(6, n, p=(.30, .24, .16, .13, .08, .09)); base = g((hue[pick]*np.clip(r.normal(.97, .17, n), .55, 1.45)[:, None]).astype(np.float32)); ang = g(r.uniform(0, np.pi, n).astype(np.float32)); band = np.sin((rel[..., 0]*np.cos(ang)+rel[..., 1]*np.sin(ang))*g(r.uniform(60, 190, n).astype(np.float32))+1.6*noise(5, 30, 12))*g((r.random(n) < .35).astype(np.float32))
stone = base*(1+.13*noise(6, 40, 13)+.11*noise(60, 340, 14)+.10*band)[..., None]; stone *= (1+.30*np.clip(noise(150, 700, 15)-1.2, 0, 2)-.28*pit)[..., None]; stone *= (.80+.34*q**.6)[..., None]*(1+.16*sm(.6, 1., q)*np.clip(noise(3, 14, 16)*.5+.5, 0, 1))[..., None] # the crown is rubbed pale, dirt stays at the edges
earth = np.array([.047, .035, .026])*(1+.22*noise(4, 30, 17)+.16*noise(40, 300, 18))[..., None]; earth = np.where((grit > .0008)[..., None], np.array([.084, .076, .066])*gt[..., None], earth); lichen = sm(1.25, 2.1, noise(9, 60, 19))*on*.45; stone = stone*(1-lichen[..., None])+np.array([.118, .124, .090])*lichen[..., None]
C = stone*on[..., None]+earth*(1-on[..., None]); C = np.clip(C, .004, .6)*(1+.10*noise(1, 4, 23))[..., None]; C *= .072/C.mean()
gx = (np.roll(H, -1, 1)-np.roll(H, 1, 1))/(2*px); gy = (np.roll(H, -1, 0)-np.roll(H, 1, 0))/(2*px); nn = np.stack([-gx, -gy, np.ones_like(gx)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
z = np.clip((H+.008)/.036, 0, 1); srgb = lambda a: np.where(a <= .0031308, a*12.92, 1.055*np.maximum(a, 1e-6)**(1/2.4)-.055); u8 = lambda a: np.clip(a*255+.5, 0, 255).astype(np.uint8)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/cob/'; os.makedirs(OUT, exist_ok=True); cv2.imwrite(OUT+'/T_L_cobble_BaseColor.png', u8(srgb(C))[..., ::-1]); cv2.imwrite(OUT+'/T_L_cobble_AOH.png', u8(np.stack([z*0, z, ao], -1))); cv2.imwrite(OUT+'/T_L_cobble_Normal.png', u8(nn*.5+.5)[..., ::-1])
print('stones', n, 'mean colour', C.mean((0, 1)).round(3), 'height on stone %.2f joint %.2f' % (np.median(z[on > .9]), np.median(z[on < .1])), 'earth %.0f%%' % (100*(on < .5).mean()))
