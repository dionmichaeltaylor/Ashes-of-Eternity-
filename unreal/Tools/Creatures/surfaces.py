"""Skin, bone and cloth out of the owner's own Ashen Hollow sheet: evened out and stitched into tiles.   python3 surfaces.py SHEET.png OUTDIR"""
import cv2, numpy as np, sys, os
S = cv2.imread(sys.argv[1])[..., ::-1].astype(np.float32)/255; O = sys.argv[2]; os.makedirs(O, exist_ok=True)
AREAS = dict(skin=([(1254, 494, 1506, 680), (472, 190, 498, 262), (742, 160, 790, 240)], 58, 20), bone=([(1262, 106, 1330, 170), (1380, 108, 1508, 180), (1385, 222, 1440, 288), (1440, 180, 1508, 215)], 34, 12), cloth=([(1254, 305, 1370, 478), (1412, 330, 1506, 478)], 56, 20))
def tile(name, areas, B, O_, N=1024, up=2.6):
    rng = np.random.default_rng(3); src = []; tone = []
    for x0, y0, x1, y1 in areas:
        c = cv2.resize(S[y0:y1, x0:x1], None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
        if min(c.shape[:2]) < B*up*.8: continue
        c = np.clip(c, .004, 1)**2.2; tone.append(c.mean((0, 1))); l = c.mean(2, keepdims=True); c = c/(cv2.GaussianBlur(l[..., 0], (0, 0), B*up*.42)[..., None]+.004); src.append(np.clip(c, 0, 4))
    B, O_ = int(B*up*.8), int(O_*up*.8); st = B-O_; n = N//st+2; out = np.zeros((n*st+O_, n*st+O_, 3), np.float32); W = np.array([s.shape[0]*s.shape[1] for s in src], float); W /= W.sum()
    def pick(): s = src[rng.choice(len(src), p=W)]; h, w = s.shape[:2]; y, x = rng.integers(0, max(1, h-B)), rng.integers(0, max(1, w-B)); p = s[y:y+B, x:x+B]; return p if p.shape[:2] == (B, B) else cv2.resize(p, (B, B))
    def cut(e):
        c = e.copy()
        for i in range(1, len(c)): p = np.pad(c[i-1], 1, constant_values=1e9); c[i] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
        m = np.zeros_like(e); j = c[-1].argmin()
        for i in range(len(c)-1, -1, -1):
            m[i, j:] = 1
            if i: a = max(0, j-1); j = a+c[i-1, a:j+2].argmin()
        return m
    for r in range(n):
        for q in range(n):
            y, x = r*st, q*st; T = out[y:y+B, x:x+B]; best = None
            for _ in range(90):
                p = pick(); e = (((p[:, :O_]-T[:, :O_])**2).sum() if q else 0)+(((p[:O_]-T[:O_])**2).sum() if r else 0)
                if best is None or e < best[0]: best = (e, p)
            p = best[1]; m = np.ones((B, B), np.float32)
            if q: m[:, :O_] *= cut(((p[:, :O_]-T[:, :O_])**2).sum(2))
            if r: m[:O_] *= cut(((p[:O_]-T[:O_])**2).sum(2).T).T
            m = cv2.GaussianBlur(m, (5, 5), 0)[..., None]; out[y:y+B, x:x+B] = T*(1-m)+p*m if (q or r) else p
    f = 96; t = out[:N+f, :N+f]
    for ax in (0, 1): t = np.moveaxis(t, ax, 0); w = np.linspace(0, 1, f)[:, None, None]; h = t[:N].copy(); h[:f] = t[:f]*w+t[N:N+f]*(1-w); t = np.moveaxis(h, 0, ax)
    lo = cv2.GaussianBlur(np.tile(t.mean(2), (3, 3)), (0, 0), 90)[N:2*N, N:2*N, None]; t = t/lo; t /= t.mean(); np.save(f'{O}/{name}.npy', t.astype(np.float32)); print(name, t.shape, 'tone', np.mean(tone, 0).round(3), 'spread', t.std().round(2)); cv2.imwrite(f'{O}/{name}.jpg', np.clip(t[..., ::-1]*np.mean(tone, 0)[::-1]*1.4, 0, 1)**(1/2.2)*255)
[tile(k, *v) for k, v in AREAS.items()]
