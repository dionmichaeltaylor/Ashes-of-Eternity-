"""The sky over Greyhaven at the end of the day, with the hills and the old towers on them.   python3 sky.py"""
import numpy as np, cv2, os, math
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../crypt/art/'); W, H = 2048, 1024; HZ = .62; r = np.random.default_rng(8)
def tile(fx, fy, o=6, p=.55, seed=0):
    q = np.random.default_rng(seed); s = np.zeros((H, W), np.float32); a = 1.
    for i in range(o): gx, gy = min(W//2, int(fx*2**i)), min(H//2, int(fy*2**i)); g = np.pad(q.random((gy, gx)).astype(np.float32), ((3, 3), (3, 3)), mode='wrap'); m = np.float32([[gx/W, 0, 2.5+.5*gx/W], [0, gy/H, 2.5+.5*gy/H]]); s += a*cv2.warpAffine(g, m, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP); a *= p
    s -= s.min(); return s/s.max()
u, v = np.meshgrid((np.arange(W)+.5)/W, (np.arange(H)+.5)/H); el = (HZ-v)/.9; su, se = .307, .13; du = (u-su+.5) % 1-.5; ds = np.hypot(du*TAU if (TAU := 2*math.pi) else 0, (el-se)*1.15); side = np.exp(-(du/.17)**2); e = np.clip(el, 0, 1)
mix = lambda a, b, t: np.array(a)*(1-t[..., None])+np.array(b)*t[..., None]
c = mix((.95, .34, .16), (.42, .20, .27), np.clip(e/.26, 0, 1)); c = mix((.40, .17, .20), (1, 1, 1), np.zeros_like(e)) * (1-side)[..., None]+c*side[..., None]; c = c*(1-np.clip(e/.55, 0, 1)**.8)[..., None]+np.array([.115, .105, .185])*(np.clip(e/.55, 0, 1)**.8)[..., None]
n = tile(7, 16, 7, .56, 3)*.6+tile(15, 40, 6, .55, 5)*.4; band = np.clip((n-.45+.10*np.exp(-((e-.20)/.12)**2))*4.2, 0, 1); edge = np.clip((np.roll(n, 9, 0)-n)*9+.35, 0, 1); under = np.exp(-(ds/.75)**2); cl = mix((.17, .105, .14), (1.15, .42, .20), np.clip(edge*under*1.5, 0, 1)); c = c*(1-band*.80)[..., None]+cl*(band*.80)[..., None]
c += np.exp(-(ds/.38)**2)[..., None]*np.array([.60, .24, .07])+np.exp(-(ds/.12)**2)[..., None]*np.array([.9, .50, .20]); c = np.where((ds < .038)[..., None], np.array([2.2, 1.6, .9]), c)
for k, (h, f, col, haze) in enumerate(((.085, 5, (.22, .115, .145), .62), (.058, 8, (.115, .066, .085), .38), (.030, 13, (.045, .032, .036), .14))): # three lines of hills, each nearer and darker
    ln = h*(.45+1.0*tile(f, 2, 6, .5, 20+k)[H//2]); px = ln.copy()
    if k == 1: # what is left of somebody's towers, dark against the sun
        for x0, w, t in ((.262, .0065, .040), (.272, .010, .024), (.281, .0045, .058), (.2865, .0045, .036), (.293, .012, .020), (.333, .007, .046), (.341, .011, .022), (.3495, .0045, .032), (.86, .006, .030), (.868, .010, .016)): m = np.abs(np.arange(W)/W-x0) < w/2; base = ln[m].mean(); rag = .008*r.random(m.sum()); px[m] = np.maximum(px[m], base+t-rag)
    if k == 2: tr = np.zeros(W); [np.maximum.at(tr, (np.arange(-7, 8)+int(q)) % W, z*np.clip(1-np.abs(np.arange(-7, 8)/7.), 0, 1)**.7) for q, z in zip(r.uniform(0, W, 420), r.uniform(.004, .014, 420))]; px = px+tr
    m = np.clip((px[None]-el)*H*.9, 0, 1); hz = np.clip(haze*(1-(el/np.maximum(px[None], 1e-3))*.5), 0, 1)*(.45+.75*side); cc = np.array(col)*(1-hz[..., None])+np.array([.78, .32, .20])*hz[..., None]*.62; c = c*(1-m[..., None])+cc*m[..., None]
c = np.where((el < 0)[..., None], np.array([.035, .026, .028]), c); out = np.clip(c, 0, None); out = 1-np.exp(-out*1.15); out = np.clip(out, 0, 1)**(1/2.2); g_ = out.mean(2, keepdims=True); out = np.clip(g_+(out-g_)*1.45, 0, 1)**1.45; out += (r.random(out.shape)-.5)/255; cv2.imwrite(A+'sky_dusk.webp', np.clip(out[..., ::-1]*255, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
open(A+'sky_dusk.webp.import', 'w').write(open(A+'moss.webp.import').read().replace('moss.webp', 'sky_dusk.webp').replace('mipmaps/generate=true', 'mipmaps/generate=false')); cv2.imwrite('/tmp/s.jpg', cv2.resize(np.clip(out[..., ::-1]*255, 0, 255).astype(np.uint8)[200:700], (1600, 390)))
