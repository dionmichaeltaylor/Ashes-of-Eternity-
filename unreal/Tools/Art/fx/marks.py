"""What blood leaves behind, sixteen shapes in one picture. R: which part arrives first (255) and last. G: how thick it lies.
   Rows from the top: spatter, thrown along +x, pools, running down a wall (down is +v)."""
import numpy as np, cv2, sys
C = 512; OUT = sys.argv[1]; Y, X = np.mgrid[0:C, 0:C].astype(np.float32)/C
def noise(r, n):
    g = r.random((n+3, n+3)).astype(np.float32); return cv2.resize(g, (C*(n+3)//n, C*(n+3)//n), interpolation=cv2.INTER_CUBIC)[:C, :C]-.5
def fbm(r, n): return noise(r, n)+.5*noise(r, n*2)+.25*noise(r, n*4)+.13*noise(r, n*8)
def drop(F, x, y, ax, ay=None, a=0., tail=0., px=X, py=Y):
    ay = ay or ax; c, s = np.cos(a), np.sin(a); u, v = (px-x)*c+(py-y)*s, -(px-x)*s+(py-y)*c
    if tail: v = v*(1+np.clip(u/ax, 0, 3)*tail)
    np.maximum(F, 1-np.sqrt((u/ax)**2+(v/ay)**2)*.62, out=F, where=(np.abs(px-x) < ax*4+.05) & (np.abs(py-y) < max(ax, ay)*4+.05))
def blobs(F, r, px, py, pts):  # touching drops flow together
    q = np.zeros((C, C), np.float32)
    for x, y, s in pts: q += np.exp(-((px-x)**2+(py-y)**2)/(s*s)*1.4)
    np.maximum(F, 1-.38*np.clip(1/np.maximum(q, 1e-3)*.42, 0, 3), out=F)
S = np.zeros((C*4, C*4, 3), np.uint8)
for row in range(4):
    for col in range(4):
        r = np.random.default_rng(100*row+col+5); k = (.075, .07, .11, .05)[row]; px, py = X+fbm(r, 7)*k, Y+fbm(r, 7)*k; F = np.zeros((C, C), np.float32)
        if row == 0:
            blobs(F, r, px, py, [(.5+r.normal()*.085, .5+r.normal()*.085, r.uniform(.012, .062)) for _ in range(17)])
            for _ in range(260): a, d = r.uniform(0, 6.28), .10+abs(r.normal())*.15; z = (.0016+.021*r.random()**5)*(1.4-d); d < .44 and drop(F, .5+np.cos(a)*d, .5+np.sin(a)*d, z*(1+d*2.2*r.random()), z, a+r.normal()*.2, .4, px, py)
        if row == 1:
            blobs(F, r, px, py, [(.14+.40*i/13+r.normal()*.015, .5+r.normal()*.035*(1+i*.2), r.uniform(.014, .05)*(1-i*.04)) for i in range(13)])
            for _ in range(330): d = r.uniform(.04, 1)**.8*.80; a = r.normal()*.16*(1.1-.4*d); z = (.0018+.017*r.random()**4)*(1.15-.7*d); x, y = .12+np.cos(a)*d, .5+np.sin(a)*d*1.35; x < .94 and .05 < y < .95 and drop(F, x, y, z*(1.8+4.5*d), z*.85, a*1.2, .55)
        if row == 2:
            pts = [(.5, .5, .15)]; 
            for _ in range(15): b = pts[r.integers(len(pts))]; a = r.uniform(0, 6.28); pts.append((np.clip(b[0]+np.cos(a)*.10, .24, .76), np.clip(b[1]+np.sin(a)*.10, .24, .76), r.uniform(.05, .115)))
            blobs(F, r, px, py, pts)
            for _ in range(40): a, d = r.uniform(0, 6.28), r.uniform(.28, .44); z = r.uniform(.003, .010); drop(F, .5+np.cos(a)*d, .5+np.sin(a)*d, z*1.4, z, a)
        if row == 3:
            blobs(F, r, px, py, [(.5+r.normal()*.10, .25+r.normal()*.055, r.uniform(.012, .05)) for _ in range(16)])
            for _ in range(110): a, d = r.uniform(0, 6.28), .06+abs(r.normal())*.13; z = .0018+.011*r.random()**4; drop(F, .5+np.cos(a)*d*1.4, .25+np.sin(a)*d*.8, z*1.3, z, a)
            late = np.zeros((C, C), np.float32)
            for _ in range(9):
                x, y0, L, w = .5+r.normal()*.11, .25+r.normal()*.04, r.uniform(.12, .62), r.uniform(.004, .0085); cx = x+.006*np.sin(Y*40+r.uniform(0, 6))+noise(r, 5)*.018; t = (Y-y0)/L; ww = w*(1-.35*np.clip(t, 0, 1))+w*1.1*np.exp(-((t-.97)/.04)**2); lane = np.where((t > 0) & (t < 1.01), 1-np.abs(X-cx)/ww*.62, 0); late = np.maximum(late, np.clip(lane, 0, 1)*np.clip(1-.75*t, 0, 1))
            F = np.maximum(F, np.where(late > 0, .38+.35*late*(1), 0)*(late > .02))
        edge = np.clip(np.minimum(np.minimum(X, 1-X), np.minimum(Y, 1-Y))/.03, 0, 1); F = np.clip(F, 0, 1)*edge
        arrive = np.clip((F-.36)/.60, 0, 1)**.8; solid = np.clip((F-.36)/.05, 0, 1); thick = np.clip((F-.36)/.34, 0, 1)*(.72+.6*np.clip(fbm(r, 14)+.5, 0, 1)); rim = np.exp(-((F-.40)/.028)**2)*.35  # blood dries darkest at its edge
        S[row*C:row*C+C, col*C:col*C+C] = np.stack([rim*255, np.clip(solid*(.18+.82*thick), 0, 1)*255, np.where(solid > 0, 8+arrive*247, 0)*solid], -1)
cv2.imwrite(OUT, S)
