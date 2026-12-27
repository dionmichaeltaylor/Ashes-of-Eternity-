"""Four sawn ends of wood on one picture, for logs, stakes and the ends of planks.  python3 endgrain.py   writes T_L_EndGrain_BaseColor and _Normal"""
import numpy as np, cv2, os
N = 1024; r = np.random.default_rng(12); fx, fy = np.meshgrid(np.fft.fftfreq(N)*N, np.fft.fftfreq(N)*N)
def noise(lo, hi, seed): q = np.random.default_rng(seed); k = np.hypot(fx, fy); n = np.fft.ifft2(np.fft.fft2(q.normal(size=(N, N)))*np.exp(-(k/hi)**2)*(1-np.exp(-(k/lo)**2))).real; return (n-n.mean())/n.std()
y, x = (np.mgrid[0:N, 0:N]+.5)/N; tx, ty = (x > .5)*1, (y > .5)*1; H = np.zeros((N, N)); C = np.zeros((N, N)); D = np.zeros((N, N)); T = np.zeros((N, N))
for t in range(4):
    m = (tx == t % 2) & (ty == t//2); cx, cy = (t % 2)*.5+.25, (t//2)*.5+.25; u, v = (x-cx)/.226, (y-cy)/.226; a = np.arctan2(v, u); d = np.hypot(u, v); ph = r.uniform(0, 6.28, 8); d_ = d*(1+.050*np.sin(2*a+ph[0])+.030*np.sin(3*a+ph[1])+.014*np.sin(7*a+ph[2]))+.012*noise(2, 9, 30+t)*np.minimum(1, d*3)
    k = np.cumsum(r.uniform(.45, 1.5, 60)); k = k/k[34]; idx = np.searchsorted(k, d_.ravel()).reshape(N, N).clip(1, 59); lo, hi = np.r_[0, k][idx], k[idx.clip(0, 59)]; f = np.clip((d_-lo)/np.maximum(hi-lo, 1e-3), 0, 1) # 0 just after winter, 1 at the end of summer
    late = f**3.2; tone = r.uniform(-.12, .12, 60)[idx]; ray = np.maximum(0, np.sin(a*r.integers(70, 90)+ph[3]+2*noise(3, 20, 50+t)))**8*np.clip(d*2, 0, 1); crack = np.zeros((N, N))
    for j in range(r.integers(5, 9)): a0 = r.uniform(-np.pi, np.pi); L = r.uniform(.35, 1.02); w = r.uniform(.010, .030); da = np.abs((a-a0-.10*np.sin(d*9+j)*(1-d)+.03*noise(3, 30, 70+t*9+j)*.4+np.pi) % (2*np.pi)-np.pi)*d; s = 1-L if j < 4 else 0; crack = np.maximum(crack, np.clip(1-da/(w*np.clip((d-s)/.5 if j < 4 else (L-d)/L, 0, 1)+1e-4), 0, 1)*((d > s) if j < 4 else (d < L)))
    saw = np.sin((u*np.cos(ph[5])+v*np.sin(ph[5])+.10*u*v)*r.uniform(70, 95)+1.2*noise(2, 12, 90+t)); heart = np.exp(-(d/.42)**2); rim = np.clip((d-.88)/.12, 0, 1)
    c = .62+.16*(1-late)-.30*late+tone+.05*ray-.10*heart+.05*rim+.030*saw+.05*noise(20, 200, 110+t)-.16*np.clip(noise(1.5, 7, 120+t)-.4, 0, 2); C[m] = (c*(1-.86*crack))[m]; H[m] = (.35*(1-late)+.25*ray*.3+.10*saw+.05*noise(40, 300, 130+t)-2.6*crack)[m]; T[m] = (heart*.5-.25*rim)[m]
C = np.clip(C, .04, 1.1); col = np.stack([C*(.36+.03*T), C*(.255+.005*T), C*(.158-.012*T)], -1) # weathered: more grey than fresh
grey = col.mean(-1, keepdims=True); w = np.clip(.42+.16*noise(1.5, 8, 7), .1, .8)[..., None]; col = col*(1-w)+grey*np.array([1.02, .98, .92])*w*.92
P = os.path.dirname(os.path.abspath(__file__))+'/../../SourceArt/World/Lane/Textures/'
b = np.clip(col, .004, 1)**(1/2.2)*255; H = cv2.GaussianBlur(H.astype(np.float32), (0, 0), .8); gx, gy = cv2.Sobel(H, cv2.CV_32F, 1, 0, ksize=3)/8, cv2.Sobel(H, cv2.CV_32F, 0, 1, ksize=3)/8; n = np.stack([-gx*1.5, gy*1.5, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
for d_ in (P, '/home/claude/lane/tex/'): os.makedirs(d_, exist_ok=True); cv2.imwrite(d_+'T_L_EndGrain_BaseColor.png', b[..., ::-1].astype(np.uint8)); cv2.imwrite(d_+'T_L_EndGrain_Normal.png', ((n*.5+.5)*255)[..., ::-1].astype(np.uint8))
print('written', b.mean((0, 1)))
