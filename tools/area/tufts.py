# Four cards of growth, painted blade by blade: short pasture, tall dry seed-grass, wheat, and heath with dead flower heads.
# Blades are thin, bent, broken and all slightly different; nothing has an outline and nothing is a pure colour.
import cairocffi as cairo, numpy as np, cv2, sys
from math import *
S = 1024; R = np.random.default_rng(11)
OUT = sys.argv[1]
def surf(): 
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); return s, cairo.Context(s)
def mixc(a, b, k): return tuple(x+(y-x)*k for x, y in zip(a, b))
def blade(c, x, y, h, lean, curl, w, col, tipc, kink=0.0, droop=0.0):
    n = 14; a = lean; px, py = x, y; P = [(x, y)]
    for i in range(n):
        t = i/n; a += curl/n*(0.4+1.6*t)+(kink if i == int(n*0.6) else 0); st = h/n
        px += sin(a)*st; py -= cos(a)*st-droop*t*t*st; P.append((px, py))
    for i in range(n): # every length of it catches the light a little differently
        t = i/n; k = mixc(col, tipc, t**1.4); g = 0.62+0.38*min(1, t*2.2); g *= 0.92+0.16*R.random()
        c.set_source_rgba(k[0]*g, k[1]*g, k[2]*g, min(1, 0.35+t*4)); c.set_line_width(max(1.0, w*(1-t**1.7)+0.8)); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(*P[i]); c.line_to(*P[i+1]); c.stroke()
    return P, a
def hay(): # straw, olive, umber: from photographs of October pasture
    q = R.random()
    base = (0.30, 0.27, 0.15) if q < .45 else (0.22, 0.235, 0.115) if q < .8 else (0.36, 0.30, 0.19)
    j = 0.82+0.36*R.random(); return tuple(min(1, v*j*(0.96+0.08*R.random())) for v in base)
def done(s):
    a = np.frombuffer(s.get_data(), np.uint8).reshape(S, S, 4).astype(np.float32)/255; al = a[..., 3:]; rgb = np.where(al > 0, a[..., :3]/np.maximum(al, 1e-3), 0)
    f = rgb*al; w = al.copy() # carry colour out under the clear parts, so the edges never go dark
    for k in (3, 9, 31, 91): f += cv2.GaussianBlur(rgb*al, (0, 0), k)*0.02; w += cv2.GaussianBlur(al[..., 0], (0, 0), k)[..., None]*0.02
    return np.dstack([np.clip(f/np.maximum(w, 1e-5), 0, 1), al[..., 0]])
def pasture():
    s, c = surf()
    for i in range(520):
        x = S*(0.5+R.normal()*0.21); d = (x/S-0.5); h = S*(0.20+0.42*R.random()**1.6)*(1-abs(d)*0.9)
        k = hay(); blade(c, x, S+4, h, d*1.3+R.normal()*0.28, R.normal()*0.8, 3.0+2.6*R.random(), k, mixc(k, (0.46, 0.40, 0.25), 0.5*R.random()), kink=(R.normal()*1.1 if R.random() < .18 else 0), droop=0.5*R.random())
    return done(s)
def dry():
    s, c = surf()
    for i in range(240):
        x = S*(0.5+R.normal()*0.2); d = x/S-0.5; k = hay(); blade(c, x, S+4, S*(0.15+0.30*R.random()), d*1.4+R.normal()*0.3, R.normal()*0.9, 3.0+2*R.random(), k, mixc(k, (0.48, 0.41, 0.27), 0.5))
    for i in range(64):
        x = S*(0.5+R.normal()*0.15); d = x/S-0.5; k = mixc(hay(), (0.42, 0.34, 0.22), 0.6); P, a = blade(c, x, S+4, S*(0.45+0.42*R.random()), d*0.9+R.normal()*0.12, d*0.9+R.normal()*0.3, 2.4, k, (0.47, 0.39, 0.27), droop=0.35)
        for j in range(26): # a loose head of seed
            t = 1-j/26*0.32; q = P[min(len(P)-1, int(t*(len(P)-1)))]; e = a+R.normal()*0.7; l = 5+12*R.random(); g = 0.8+0.35*R.random()
            c.set_source_rgba(0.44*g, 0.355*g, 0.24*g, 0.9); c.set_line_width(1.6+R.random()); px, py = q[0]+R.normal()*4, q[1]+R.normal()*14; c.move_to(px, py); c.line_to(px+sin(e)*l, py-cos(e)*l+3); c.stroke()
    return done(s)
def wheat():
    s, c = surf()
    for i in range(110):
        x = S*(0.03+0.94*R.random()); k = mixc((0.40, 0.31, 0.17), (0.33, 0.27, 0.16), R.random()); P, a = blade(c, x, S+4, S*(0.58+0.24*R.random()), R.normal()*0.07, R.normal()*0.35, 3.4, k, (0.50, 0.39, 0.22), droop=0.2*R.random())
        x0, y0 = P[-1]; b = a+R.normal()*0.25; n = 9
        for j in range(n):
            t = j/n; b += 0.05; x0 += sin(b)*7.5; y0 -= cos(b)*7.5
            for sd in (-1, 1): # grains, then the beard
                g = 0.78+0.4*R.random(); c.set_source_rgba(0.53*g, 0.405*g, 0.225*g, 1); c.save(); c.translate(x0+sd*3.4*(1-t*0.5), y0); c.rotate(b+sd*0.32); c.scale(2.7, 6.2); c.arc(0, 0, 1, 0, tau); c.fill(); c.restore()
                c.set_source_rgba(0.56*g, 0.45*g, 0.28*g, 0.75); c.set_line_width(1.1); c.move_to(x0, y0); l = 34+22*R.random(); c.line_to(x0+sin(b+sd*(0.16+0.12*R.random()))*l, y0-cos(b+sd*0.16)*l); c.stroke()
        if R.random() < .5: blade(c, x, S*(0.95-0.3*R.random()), S*0.26, R.normal()*0.9, R.normal()*1.5, 4.0, k, (0.45, 0.36, 0.22), droop=1.0)
    return done(s)
def heath():
    s, c = surf()
    for i in range(330):
        x = S*(0.5+R.normal()*0.2); d = x/S-0.5; k = mixc(hay(), (0.16, 0.165, 0.10), 0.5); blade(c, x, S+4, S*(0.16+0.30*R.random()), d*1.4+R.normal()*0.35, R.normal(), 3.2+2*R.random(), k, mixc(k, (0.36, 0.33, 0.21), 0.4))
    for i in range(46):
        x = S*(0.5+R.normal()*0.19); d = x/S-0.5; P, a = blade(c, x, S+4, S*(0.30+0.40*R.random()), d*1.0+R.normal()*0.16, R.normal()*0.4, 2.4, (0.20, 0.17, 0.11), (0.27, 0.22, 0.15))
        hue = [(0.34, 0.255, 0.33), (0.40, 0.37, 0.32), (0.255, 0.20, 0.145), (0.31, 0.22, 0.30)][int(R.random()*4)]
        for j in range(30): # small spent heads up the stem
            t = 1-0.34*R.random(); q = P[min(len(P)-1, int(t*(len(P)-1)))]; g = 0.65+0.6*R.random(); c.set_source_rgba(hue[0]*g, hue[1]*g, hue[2]*g, 0.95); c.arc(q[0]+R.normal()*7, q[1]+R.normal()*12, 2.0+2.2*R.random(), 0, tau); c.fill()
    return done(s)
im = np.vstack([np.hstack([pasture(), dry()]), np.hstack([wheat(), heath()])])
im = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA); im[..., 3] = np.clip(im[..., 3]*1.25, 0, 1)
cv2.imwrite(OUT, (im*255).astype(np.uint8))
