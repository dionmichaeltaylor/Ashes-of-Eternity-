"""Sawn boards, weathered but sound: the grain of slats, staves and bench tops. One metre square, repeats, grain runs up the picture.  python3 board.py"""
import numpy as np, cv2, os
N = 1024; r = np.random.default_rng(5); fx, fy = np.meshgrid(np.fft.fftfreq(N)*N, np.fft.fftfreq(N)*N)
def noise(lo, hi, seed, ax=1., ay=1.): q = np.random.default_rng(seed); k = np.hypot(fx*ax, fy*ay); n = np.fft.ifft2(np.fft.fft2(q.normal(size=(N, N)))*np.exp(-(k/hi)**2)*(1-np.exp(-(k/lo)**2))).real; return ((n-n.mean())/n.std()).astype(np.float32)
y, x = (np.mgrid[0:N, 0:N].astype(np.float32)+.5)/N
g = x*22+1.15*noise(1, 3, 1, 1, 3)+.42*noise(2, 9, 2, 1, 5)+.10*noise(8, 40, 3, 1, 9) # which year of growth: bends slowly along the board
kn = np.zeros((N, N), np.float32); 
for i in range(7): # knots push the grain aside
    a, b, s = r.random(), r.random(), r.uniform(.010, .024); dx, dy = (x-a+.5) % 1-.5, (y-b+.5) % 1-.5; d = np.hypot(dx, dy*.42); g += np.sign(dx)*2.6*np.exp(-(d/(s*2.6))**2)*(1-np.exp(-(np.abs(dx)/(s*.4))**2)); kn = np.maximum(kn, np.exp(-(np.hypot(dx, dy*.62)/s)**4)); g = np.where(np.hypot(dx, dy*.62) < s, np.hypot(dx, dy*.62)/s*4+i*3, g)
f = g % 1; late = np.clip(f, 0, 1)**3; late = np.where(f > .94, (1-f)/.06, late); year = np.random.default_rng(8).uniform(-1, 1, 400)[(np.floor(g).astype(int)+50) % 400]
fibre = noise(60, 420, 4, 1, 40); pore = np.clip(noise(120, 500, 5, 1, 22)-1.35, 0, 2); streak = noise(2, 14, 6, 1, 14); wash = noise(1, 5, 7)
crack = np.clip(1-np.abs(noise(2, 26, 9, 1, 22))/.045, 0, 1)*np.clip((noise(1, 5, 10, 1, 2)-.95)*2, 0, 1) # checks that follow the grain, few
C = .56-.17*late+.045*year+.040*fibre-.10*np.minimum(pore, 1)+.040*streak+.035*wash-.24*kn; C = np.clip(C*(1-.72*crack), .05, 1.)
warm = np.stack([C*.40, C*.285, C*.182], -1); grey = C[..., None]*np.array([.292, .272, .244]); w = np.clip(.50+.17*wash+.10*streak, .15, .9)[..., None]; col = warm*(1-w)+grey*w
H = (-.55*late+.10*fibre-.35*np.minimum(pore, 1)-2.4*crack-.3*kn).astype(np.float32); H = cv2.GaussianBlur(np.tile(H, (3, 3))[N-8:2*N+8, N-8:2*N+8], (0, 0), .9); gx, gy = (cv2.Sobel(H, cv2.CV_32F, *o, ksize=3)[8:-8, 8:-8]/8 for o in ((1, 0), (0, 1))); n = np.stack([-gx*1.25, gy*1.25, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
b = np.clip(col, .004, 1)**(1/2.2)*255
for d_ in (os.path.dirname(os.path.abspath(__file__))+'/../../SourceArt/World/Lane/Textures/', '/home/claude/lane/tex/'): cv2.imwrite(d_+'T_L_Board_BaseColor.png', b[..., ::-1].astype(np.uint8)); cv2.imwrite(d_+'T_L_Board_Normal.png', ((n*.5+.5)*255)[..., ::-1].astype(np.uint8))
print('written', b.mean((0, 1)))
