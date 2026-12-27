"""Greyhaven's small things, third pass, 26 December 2026. Barrel, crate, basket and split wood follow ChatGPT's R2 and R3 designs; the shapes are made again here so that
   grain runs along every single piece, each piece has its own patch of wood, edges are worn pale, and ends show rings. Everything takes the lane's Pile and stands at c.
   Nothing here touches the lane's own dice: each thing rolls its own, from where it stands."""
import math, numpy as np
import lane
from lane import rot
PI = math.pi; A = lambda *v: np.array(v, float)
def dice(c, k=0): return np.random.default_rng([int(abs(v)*1000) % 100003 for v in c]+[k])
def quads(P, mat, V, F, U, shade=1., rnd=None, moss=0.): P.add(mat, V, F, U, moss, rnd, shade)
def facing(V, F, c): # every face looks away from c
    G, ix, k = [], [], 0
    for f in F:
        q = V[list(f)]; n = np.zeros(3)
        for i in range(1, len(f)-1): n += np.cross(q[i]-q[0], q[i+1]-q[0])
        i_ = list(range(k, k+len(f))); k += len(f); flip = np.dot(n, q.mean(0)-c) < 0; G.append(tuple(f[::-1]) if flip else tuple(f)); ix += i_[::-1] if flip else i_
    return G, ix
def endgrain(r, p, pith, size): # where on the picture of rings this cut end lies: the picture is four sawn ends, each a metre of nothing round a pith
    t = r.integers(0, 4); o = A((t % 2)*.5+.25, (t//2)*.5+.25); a = r.uniform(0, 6.28); d = (p-pith)/size*.225; return np.stack([d[:, 0]*math.cos(a)-d[:, 1]*math.sin(a), d[:, 0]*math.sin(a)+d[:, 1]*math.cos(a)], 1)+o
def plank(P, c, size, M=np.eye(3), along=0, r=None, mat='Board', worn=1., seg=1, bow=.0, bev=.006, tone=None, tilt=.0, shade=.80, split=True):
    """A sawn or cleft piece: flat faces, a worn chamfer of its own that catches the light, rings at both ends, a slight bow, no two alike."""
    r = r or dice(c); s = np.asarray(size, float)/2; ax = [along, (along+1) % 3, (along+2) % 3]; a, b, d = s[ax[0]], s[ax[1]], s[ax[2]]; e = min(bev*(.7+.6*r.random()), .32*min(b, d)); ts = np.linspace(-1, 1, seg+1)
    ring = [(b-e, d), (b, d-e), (b, -d+e), (b-e, -d), (-b+e, -d), (-b, -d+e), (-b, d-e), (-b+e, d)]; u0, v0 = r.uniform(0, 9, 2); rnd = r.uniform(.12, .95) if tone is None else tone; by, bz = r.normal(size=2)*bow; M = M@rot(r.normal()*tilt) if tilt else M; ends = r.normal(0, .004, 2)*(split*1.); peri = np.r_[0, np.cumsum([math.dist(ring[i], ring[(i+1) % 8]) for i in range(8)])]
    def at(t, q): v = np.zeros(3); v[ax[0]] = t*a+(ends[0] if t < 0 else ends[1] if t > .999 else 0); v[ax[1]] = q[0]+by*(1-t*t); v[ax[2]] = q[1]+bz*(1-t*t); return v
    C = np.asarray(c, float)
    for j in range(8):
        edge = j in (0, 2, 4, 6); q0, q1 = ring[j], ring[(j+1) % 8]; V = np.array([at(t, q) for t in ts for q in (q0, q1)]); F = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(seg)]; U = [w for i in range(seg) for w in ((peri[j]+u0, ts[i]*a+v0), (peri[j+1]+u0, ts[i]*a+v0), (peri[j+1]+u0, ts[i+1]*a+v0), (peri[j]+u0, ts[i+1]*a+v0))]
        F, ix = facing(V, F, np.zeros(3)); P.add(mat, V@M.T+C, F, [U[k] for k in ix], 0., min(1., rnd+.25*edge*worn), shade*(1.24 if edge and worn else 1.) if worn else shade)
    pith = A(r.normal()*b*2.2, -abs(d)*r.uniform(1.2, 4.))
    for t in (-1, 1): V = np.array([at(t, q) for q in ring]); F, ix = facing(V, [tuple(range(8))], np.zeros(3)); U = endgrain(r, np.array(ring), pith, max(.05, np.linalg.norm(pith)+b)); P.add('EndGrain' if mat in ('Timber', 'Board') else mat, V@M.T+C, F, [U[k] for k in ix], 0., rnd, shade*.86)
def strap(P, pts, wide, thick=.004, side=A(0, 0, 1), mat='Iron', shade=.8, nails=(), r=None):
    """A flat band of iron laid along pts; side is the direction of its width. Nails sit proud of it."""
    pts = np.asarray(pts, float); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); sd = np.broadcast_to(side, pts.shape); sd = sd-(sd*t).sum(1, keepdims=True)*t; sd = sd/np.linalg.norm(sd, axis=1, keepdims=True); n = np.cross(t, sd); w, h = wide/2, thick; pr = ((-w, 0), (-w*.86, h), (w*.86, h), (w, 0)); V = np.concatenate([pts+sd*a+n*b for a, b in pr]); m = len(pts); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    for k in range(3): V_ = np.concatenate([V[k*m:(k+1)*m], V[(k+1)*m:(k+2)*m]]); F = [(i, i+1, m+i+1, m+i) for i in range(m-1)]; U = [q for i in range(m-1) for q in ((L[i], 0), (L[i+1], 0), (L[i+1], wide), (L[i], wide))]; P.add(mat, V_, F, U, 0., .5, shade*(1.2 if k != 1 else 1.))
    for f in nails: i = min(m-2, int(f*(m-1))); g = f*(m-1)-i; p = pts[i]*(1-g)+pts[i+1]*g+n[i]*h; stud(P, p, n[i], .0085 if r is None else .0085*(.85+.3*r.random()))
def stud(P, p, n, s): # the head of a hand-made nail: four facets
    n = n/np.linalg.norm(n); a = np.cross(n, (.3, .2, .9)); a /= np.linalg.norm(a); b = np.cross(n, a); V = np.array([p+a*s, p+b*s, p-a*s, p-b*s, p+n*s*.6]); F, ix = facing(V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], p-n*s); P.add('Iron', V, F, [(0, 0)]*12, 0., .8, 1.)
def barrel(P, c, s=1., yaw=0., lying=False, full=False, lid=True, M=None):
    """Sixteen coopered staves that swell in the middle, four riveted hoops, a head of three boards let into the top."""
    r = dice(c); c = np.asarray(c, float); n = 16; M = rot(yaw or r.uniform(0, 6)) if M is None else M; M = (M@rot(0, PI/2, 0)) if lying else M; H = .84*s; prof = lambda h: s*(.236+.066*math.sin(PI*min(1, max(0, .06+.88*h)))); hs = np.linspace(0, 1, 7); o = c+(M@A(0, 0, -H/2)+A(0, 0, .302*s) if lying else 0)
    put = lambda V: V@M.T+o
    for i in range(n):
        a0, a1 = (i+.012)/n*2*PI, (i+.988)/n*2*PI; am = (a0+a1)/2; dr = r.normal()*.0016*s; u0, v0 = r.uniform(0, 9, 2); rnd = r.uniform(.1, .9); up, dn = r.normal(0, .004, 2)*s; cols = ((a0, -.0055), (a0+.05, 0), (am, .0015), (a1-.05, 0), (a1, -.0055)); V = np.array([[math.cos(a)*(prof(h)+dr+k*s), math.sin(a)*(prof(h)+dr+k*s), h*H+(up if h == 1 else dn if h == 0 else 0)] for h in hs for a, k in cols])
        for j in range(4): e = j in (0, 3); W = np.concatenate([V[j::5], V[j+1::5]]); m = len(hs); F = [(q, m+q, m+q+1, q+1) for q in range(m-1)]; F, ix = facing(W, F, A(0, 0, H/2)); u = [(am+(cols[j+x][0]-am))*.29*s+u0 for x in (0, 1)]; U = [w for q in range(m-1) for w in ((u[0], hs[q]*H+v0), (u[1], hs[q]*H+v0), (u[1], hs[q+1]*H+v0), (u[0], hs[q+1]*H+v0))]; P.add('Board', put(W), F, [U[k] for k in ix], 0., min(1, rnd+.2*e), .80 if not e else .52)
        for top in (0, 1): # the cut end and the inside of the rim
            R0 = prof(top)+dr; z = H*top+(up if top else dn); q = [(a0, R0-.0055*s), (am, R0+.0015*s), (a1, R0-.0055*s), (a1, R0-.026*s), (am, R0-.024*s), (a0, R0-.026*s)]; V = np.array([[math.cos(a)*k, math.sin(a)*k, z] for a, k in q]); F, ix = facing(V, [tuple(range(6))], A(0, 0, H/2)); U = endgrain(r, np.array([[(a-am)*.25, k-R0] for a, k in q]), A(.0, -.3), .4); P.add('EndGrain', put(V), F, [U[k] for k in ix], 0., rnd, .95)
            z2 = z-(.040 if top else -.040)*s; V = np.array([[math.cos(a)*(R0-.026*s), math.sin(a)*(R0-.026*s), z_] for z_ in (z, z2) for a in (a0, a1)]); F, ix = facing(V, [(0, 1, 3, 2)], np.array([math.cos(am)*2, math.sin(am)*2, z])); P.add('Board', put(V), F, [[(u0, v0), (u0+.1, v0), (u0+.1, v0+.05), (u0, v0+.05)][k] for k in ix], 0., rnd, .5)
    for h, w_ in ((.075, .040), (.245, .034), (.755, .034), (.925, .040)): an = np.linspace(0, 2*PI, 25); tl = r.normal(0, .003, 2)*s; pts = np.array([[math.cos(a)*(prof(h)+.0035*s), math.sin(a)*(prof(h)+.0035*s), h*H+tl[0]*math.cos(a)+tl[1]*math.sin(a)] for a in an]); strap(P, put(pts), w_*s, .0035*s, M@A(0, 0, 1), nails=(.02, .055), r=r, shade=.85)
    for top in ((1, 0) if lid else (0,)): # the heads: boards cut to a round
        z = H*top+(-.036 if top else .036)*s; rr = prof(top)-.024*s; bw = [-1.01, -.30, .36, 1.01]; ya = r.uniform(0, PI)
        for k in range(3):
            x0, x1 = bw[k]*rr, bw[k+1]*rr; g = .0022*s; x0, x1 = max(x0+g, -rr*.999), min(x1-g, rr*.999); xs = np.linspace(x0, x1, 5); y = np.sqrt(np.maximum(rr*rr-xs*xs, 0)); V = np.r_[np.c_[xs, y, 0*xs+z+r.normal()*.002], np.c_[xs[::-1], -y[::-1], 0*xs+z]]; V[5:, 2] = V[0, 2]; Q = V@rot(ya).T; F, ix = facing(Q, [tuple(range(10))], A(0, 0, H/2)); u0, v0 = r.uniform(0, 9, 2); P.add('Water' if full and top else 'Board', put(Q), F, [(V[j, 0]+u0, V[j, 1]+v0) for j in ix], 0., r.uniform(.2, .9), .62 if not full else .9)
def crate(P, c, s, yaw=0., open_=False, h=.86, fill=None):
    """Slats nailed to corner posts, gaps between them, a brace across two sides, iron on the corners."""
    r = dice(c, 1); c = np.asarray(c, float); M = rot(yaw); hh = s*h; W = lambda *v: c+M@A(*v); t = .020*s/.55; g = [r.uniform(.88, 1.) for _ in range(9)]
    for a in (-1, 1):
        for b in (-1, 1): plank(P, W(a*(s/2-.055*s), b*(s/2-.055*s), hh/2), (.075*s, .075*s, hh*.985), M, 2, r, worn=0, shade=.62)
    for side, (nx, ny) in enumerate(((0, -1), (0, 1), (-1, 0), (1, 0))):
        for k in range(4):
            z = hh*(.125+.25*k); at_ = W(nx*(s/2-t*.4), ny*(s/2-t*.4), z+r.normal()*.003); L = s*r.uniform(.985, 1.015); size = (L, t, hh*.235*g[k]) if ny else (t, L-t*1.6, hh*.235*g[k]); plank(P, at_, size, M@rot(0, r.normal()*.010, 0) if ny else M@rot(0, 0, r.normal()*.010), 0 if ny else 1, r, bev=.0045)
        out = M@A(nx, ny, 0); sd = M@A(-ny, nx, 0)
        for a in (-1, 1): base = W(nx*(s/2+t*.62), ny*(s/2+t*.62), hh/2)+sd*a*(s*.457+t*.3); plank(P, base, (.085*s, t*.9, hh) if ny else (t*.9, .085*s, hh), M, 2, r, bev=.0045); [stud(P, base+out*t*.46+A(0, 0, hh*(q-.5))+sd*r.normal()*.008, out, .0075) for q in (.12, .37, .63, .88)]
        if side in (0, 3): an = math.atan2(hh*.86, s*.70); plank(P, W(nx*(s/2+t*.60), ny*(s/2+t*.60), hh/2), (math.hypot(s*.70, hh*.80), t*.8, .080*s) if ny else (t*.8, math.hypot(s*.70, hh*.80), .080*s), M@(rot(0, -an, 0) if ny else rot(0, 0, an)), 0 if ny else 1, r, bev=.0045)
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): # iron at the corners: a plate on each face, nailed
        for z in (.075, .925):
            for ny in (0, 1):
                e = s/2+t*1.10; at_ = W(a*(e-.050*s), b*(e+.0012), hh*z) if ny else W(a*(e+.0012), b*(e-.050*s), hh*z); plank(P, at_, (.105*s, .0032, .048*s) if ny else (.0032, .105*s, .048*s), M, 0 if ny else 1, r, mat='Iron', bev=.0014, tilt=.01, shade=.8, split=False); out = M@(A(0, b, 0) if ny else A(a, 0, 0)); stud(P, at_+out*.002-(M@(A(a, 0, 0) if ny else A(0, b, 0)))*.028*s, out, .0062)
    plank(P, W(0, 0, .03), (s*.92, s*.92, .02), M, 0, r, worn=0, shade=.4)
    if not open_:
        for k in range(4): plank(P, W(r.normal()*.004, (k-1.5)*s*.252, hh+t*.45+r.normal()*.0015), (s*r.uniform(1.03, 1.07), s*.242*g[4+k], t), M@rot(r.normal()*.008), 0, r, bev=.0045)
        for a in (-1, 1): plank(P, W(a*s*.36, 0, hh+t*1.35), (.085*s, s*1.02, t*.9), M, 1, r, bev=.0045); [stud(P, W(a*s*.36, q*s, hh+t*1.82), A(0, 0, 1.), .0075) for q in (-.38, -.13, .13, .38)]
def basket(P, c, r0, h, fill=None, handles=True):
    """Willow, woven: upright stakes, rods that pass in front of one and behind the next, a twisted rim."""
    r = dice(c, 2); c = np.asarray(c, float); n = 18; prof = lambda q: r0*(.74+.26*q**.8); rows = max(6, int(h/.021)); an = np.linspace(0, 2*PI, n*2+1)
    for k in range(rows): q = (k+.5)/rows; ph = k*PI; pts = np.array([[c[0]+math.cos(a)*(prof(q)+.0062*math.cos(a*n/1.+ph)), c[1]+math.sin(a)*(prof(q)+.0062*math.cos(a*n/1.+ph)), c[2]+h*q+.002*math.sin(a*3+k)] for a in an]); tube(P, 'Willow', pts, [h/rows*.56]*len(an), 4, r.uniform(.2, .9), r)
    for i in range(n): a = (i+.0)/n*2*PI; tube(P, 'Willow', [[c[0]+math.cos(a)*prof(q), c[1]+math.sin(a)*prof(q), c[2]+h*q] for q in (0, .5, 1.03)], [.0065]*3, 4, r.uniform(.2, .8), r)
    for ph in (0, PI): a_ = np.linspace(0, 2*PI, 49); tube(P, 'Willow', [[c[0]+math.cos(a)*(prof(1)+.006*math.cos(a*15+ph)), c[1]+math.sin(a)*(prof(1)+.006*math.cos(a*15+ph)), c[2]+h*1.03+.006*math.sin(a*15+ph)] for a in a_], [.0085]*49, 5, .8, r)
    for s_ in ((0, PI) if handles else ()): a_ = np.linspace(-.42, .42, 9); tube(P, 'Willow', [[c[0]+math.cos(a+s_)*prof(1)*(1+.10*math.cos(a/.42*PI/2)), c[1]+math.sin(a+s_)*prof(1)*(1+.10*math.cos(a/.42*PI/2)), c[2]+h*(1.0+.30*math.cos(a/.42*PI/2))] for a in a_], [.0095]*9, 5, .7, r)
    V = np.array([[c[0]+math.cos(a)*prof(q)*.965, c[1]+math.sin(a)*prof(q)*.965, c[2]+h*q] for q in (.02, .97) for a in an[:-1]]); m = len(an)-1; F = [(i, (i+1) % m, m+(i+1) % m, m+i) for i in range(m)]; P.add('Willow', V, F+[tuple(range(m))], [(0, 0)]*(4*m+m), 0., .2, .30) # dark behind the weave
def tube(P, mat, pts, rad, n, rnd, r, shade=.85, close=True, spin=0.):
    pts, rad = np.asarray(pts, float), np.asarray(rad, float); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-9; up = A(.13, .22, .97) if abs(t[0][2]) < .9 else A(1., .1, 0); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; an = np.linspace(0, 2*PI, n, endpoint=False)+spin; V = []; u0, v0 = r.uniform(0, 9, 2); w = 2*PI*rad.max()
    for i in range(len(pts)): a = np.cross(t[i], up); a /= np.linalg.norm(a)+1e-9; b = np.cross(a, t[i]); V.append(pts[i]+(np.cos(an)[:, None]*a+np.sin(an)[:, None]*b)*rad[i])
    V = np.concatenate(V); F, U = [], []
    for i in range(len(pts)-1):
        for j in range(n): j2 = (j+1) % n; F.append((i*n+j2, i*n+j, i*n+n+j, i*n+n+j2)); U += [((j+1)/n*w+u0, v0+L[i]), (j/n*w+u0, v0+L[i]), (j/n*w+u0, v0+L[i+1]), ((j+1)/n*w+u0, v0+L[i+1])]
    if close: F += [tuple(range(n)), tuple((len(pts)-1)*n+j for j in range(n))[::-1]]; U += [(u0+math.cos(a)*rad[0], v0+math.sin(a)*rad[0]) for a in an]+[(u0+math.cos(a)*rad[-1], v0+math.sin(a)*rad[-1]) for a in an[::-1]]
    P.add(mat, V, F, U, 0., rnd, shade)
def sack(P, c, s=1., yaw=None, lean=0., slump=.35, tied=True):
    """Grain in coarse cloth: heavy at the foot, sagging over itself, gathered into a tied neck, a seam down the side."""
    r = dice(c, 3); c = np.asarray(c, float); n, m = 36, 24; H = .62*s; yaw = r.uniform(0, 6.28) if yaw is None else yaw; ph = r.uniform(0, 6.28, 8); an = np.linspace(0, 2*PI, n+1); ts = np.linspace(0, 1, m+1); neck = .80; V, U = [], []; v = 0.; last = None
    k1, k2 = 11, 17
    for t in ts:
        if t < neck: q = t/neck; body = (1-(1-min(1, q/.16))**2.2)**.5 if q < .16 else 1.; rad = .215*s*body*(1+.10*slump*math.exp(-((q-.22)/.2)**2))*(1-.80*max(0, (q-.42)/.58)**2.1); z = H*(.0+q*.80)
        elif t < neck+.05: rad = .043*s; z = H*(.80+(t-neck)*.9)
        else: q = (t-neck-.05)/(1-neck-.05); rad = s*(.043+.062*q**.7); z = H*(.845+.155*q)
        g = max(0, (t-.45)/(neck-.45)) if t < neck else 1.; ring = []
        for a in an:
            fold = (.055*math.cos(k1*a+ph[0]+.6*math.sin(a+ph[1]))+.035*math.cos(k2*a+ph[2]))*g**1.5*(1.7 if t < neck else 1.+2.2*max(0, t-neck-.05)/.15); dent = (.050*math.sin(2*a+ph[3]+t*2.6)+.035*math.sin(3*a+ph[4]-t*3.4)+.018*math.sin(5*a+ph[5]+t*7))*math.sin(PI*min(1, t/neck))**.6; sag = .030*math.exp(-((t-.30-.05*math.sin(2*a+ph[6]))/.05)**2)-.026*math.exp(-((t-.42-.05*math.sin(2*a+ph[6]))/.045)**2); R_ = rad*(1+fold+dent+(sag if t < neck else 0)); ring.append([math.cos(a)*R_*1.10, math.sin(a)*R_*.90, z+(.012*s*math.sin(a*3+ph[7]) if t > .97 else 0)+.010*s*math.sin(2*a+ph[2])*math.sin(PI*min(1, t/neck))])
        ring = np.array(ring); ring[-1] = ring[0]; v += 0 if last is None else np.linalg.norm(ring-last, axis=1).mean(); last = ring; V.append(ring); U.append([(a*.20*s, v) for a in an])
    V = np.concatenate(V); lx = lean*V[:, 2]**1.4; V[:, 0] += lx; V = V@rot(yaw).T+c; U = sum(U, []); w = n+1; F = [(i*w+j, i*w+j+1, (i+1)*w+j+1, (i+1)*w+j) for i in range(m) for j in range(n)]; fu = [U[k] for f in F for k in f]; sh = np.repeat(.62+.38*np.clip(ts*4, 0, 1), w)*np.repeat(np.where(np.abs(ts-neck-.02) < .035, .6, 1.), w); u0 = r.uniform(0, 5, 2); P.add('Canvas', V, F, [(a+u0[0], b+u0[1]) for a, b in fu], 0., r.uniform(.2, .9), sh*.95)
    if tied: a_ = np.linspace(0, 2*PI*2.1, 30); q = np.stack([np.cos(a_)*.052*s, np.sin(a_)*.045*s, H*(.822+.010*a_/(2*PI))], 1); q[:, 0] += lean*q[:, 2]**1.4; tube(P, 'Willow', q@rot(yaw).T+c, [.0062*s]*30, 5, .9, r); e = q[-1]; tube(P, 'Willow', np.array([e, e+[.02, .012, -.01], e+[.035, .02, -.05], e+[.03, .025, -.10]])@rot(yaw).T+c, [.0055*s, .0055*s, .005*s, .003*s], 4, .9, r)
def split_log(P, c, L, rad, d, r, whole=False, up=None):
    """One piece of firewood. Cleft along the grain: bark on the round, pale wood on the split, rings that run round the true heart."""
    d = d/np.linalg.norm(d); up = A(0, 0, 1) if up is None else up; s_ = np.cross(d, up); s_ /= np.linalg.norm(s_); u_ = np.cross(s_, d); a0 = r.uniform(0, 6.28); sw = 2*PI if whole else r.choice([PI*.5, PI*.62, PI*.95]); nb = 12 if whole else max(4, int(sw/PI*9)); th = np.linspace(a0, a0+sw, nb+(0 if whole else 1), endpoint=not whole); wob = 1+.05*np.sin(th*2+r.uniform(0, 6))+.03*np.sin(th*5+r.uniform(0, 6)); arc = np.stack([np.cos(th)*rad*wob, np.sin(th)*rad*wob], 1); heart = r.normal(0, rad*.06, 2); mid = np.array([math.cos(a0+sw/2), math.sin(a0+sw/2)])*rad*(0 if whole else .42)
    cut = [] if whole else [heart+r.normal(0, rad*.05, 2)]; prof = np.r_[arc, np.array(cut).reshape(-1, 2)]; rows = (-1, -.33, .33, 1); tap = r.uniform(.90, 1.04); tw = r.normal()*.10; C = np.asarray(c, float)
    def at(t, p): q = (p-mid)*(1+(tap-1)*t*.5); a = tw*t*.5; q = np.array([q[0]*math.cos(a)-q[1]*math.sin(a), q[0]*math.sin(a)+q[1]*math.cos(a)]); return C+d*(t*L/2+(.006*math.sin(p[0]*90)*rad if abs(t) == 1 else 0))+s_*q[0]+u_*q[1]
    np_ = len(prof); u0, v0 = r.uniform(0, 9, 2); per = np.r_[0, np.cumsum([math.dist(prof[i], prof[(i+1) % np_]) for i in range(np_)])]
    for j in range(np_):
        bark = whole or j < nb; q = (prof[j], prof[(j+1) % np_]); V = np.array([at(t, p) for t in rows for p in q]); F = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(3)]; F, ix = facing(V, F, C); U = [w for i in range(3) for w in ((per[j]+u0, rows[i]*L/2+v0), (per[j+1]+u0, rows[i]*L/2+v0), (per[j+1]+u0, rows[i+1]*L/2+v0), (per[j]+u0, rows[i+1]*L/2+v0))]; P.add('Bark' if bark else 'Board', V, F, [U[k] for k in ix], 0., .5 if bark else 1., .85 if bark else 1.)
    t_ = r.integers(0, 4); o = A((t_ % 2)*.5+.25, (t_//2)*.5+.25); ro = r.uniform(0, 6)
    for t in (-1, 1): V = np.array([at(t, p) for p in prof]); F, ix = facing(V, [tuple(range(np_))], C); w = (prof-heart)/rad*.226; w = np.stack([w[:, 0]*math.cos(ro)-w[:, 1]*math.sin(ro), w[:, 0]*math.sin(ro)+w[:, 1]*math.cos(ro)], 1)+o; P.add('EndGrain', V, F, [w[k] for k in ix], 0., .75, .95)
def woodpile(P, c, wide, high, yaw=0., L=.42, k=0):
    """Stacked by hand: the big ones below, gaps where they do not fit, one slipped at the end."""
    r = dice(c, 4+k); M = rot(yaw); c = np.asarray(c, float); x = z = 0.; row = 0; d = M@A(0, 1, 0); n = 0
    while z < high-.05:
        w = wide-z*.62; x = z*.31+r.uniform(0, .04); hi = 0.
        while x < z*.31+w-.06: rad = r.uniform(.060, .098); split_log(P, c+M@A(x+rad*.80-wide/2, r.normal()*.018, z+rad*.72), L*r.uniform(.92, 1.06), rad, d+M@A(r.normal()*.05, 0, r.normal()*.03), r, whole=r.random() < .22); x += rad*1.52; hi = max(hi, rad*1.22); n += 1
        z += hi*.92; row += 1
    split_log(P, c+M@A(wide/2+.12, -.10, .06), L, .08, M@A(.5, 1, 0), r); return n
def rounded(w, d, r_, n=3): # a rectangle with round corners
    out = []
    for sx, sy, a in ((1, 1, 0), (-1, 1, PI/2), (-1, -1, PI), (1, -1, 1.5*PI)): out += [(sx*(w/2-r_)+math.cos(a+k*PI/2/n)*r_, sy*(d/2-r_)+math.sin(a+k*PI/2/n)*r_) for k in range(n+1)]
    return np.array(out)
def loft(P, mat, rings, shade=.8, rnd=.5, caps=(True, True), hard=()): # rings of equal length; hard: rows between which the light breaks
    V = np.concatenate(rings); n = len(rings[0]); mid = V.mean(0); cuts = [0, *hard, len(rings)-1]
    for a, b in zip(cuts[:-1], cuts[1:]):
        W = np.concatenate(rings[a:b+1]); F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(b-a) for j in range(n)]; axis = rings[b].mean(0)-rings[a].mean(0); G, U = [], []
        for f in F:
            q = W[list(f)]; nn = np.cross(q[1]-q[0], q[2]-q[0]); i = f[0]//n; ctr = (rings[a+i].mean(0)+rings[a+i+1].mean(0))/2; g = f if np.dot(nn, q.mean(0)-ctr) >= 0 else f[::-1]; G.append(tuple(g)); U += [(W[k][0]+W[k][1], W[k][2]) for k in g]
        P.add(mat, W, G, U, 0., rnd, shade)
    for on, R_, s in ((caps[0], rings[0], rings[1]), (caps[1], rings[-1], rings[-2])):
        if on: F, ix = facing(R_, [tuple(range(n))], s.mean(0)); P.add(mat, R_, F, [(R_[k][0], R_[k][1]) for k in [tuple(range(n))[i] for i in ix]], 0., rnd, shade)
def anvil(P, c, yaw=0., s=1.):
    """A smith's anvil as they were forged: broad feet, a drawn-in waist, a long flat face worn bright, a horn, a square hole at the heel. c is the middle of its foot; the face lies .285 s above."""
    c = np.asarray(c, float); M = rot(yaw); put = lambda q, z: np.c_[q, np.full(len(q), z)]*s@M.T+c
    B = [(.300, .215, .030, 0), (.300, .215, .030, .034), (.270, .190, .030, .046), (.185, .118, .030, .086), (.165, .104, .028, .125), (.190, .108, .026, .160), (.285, .114, .020, .192), (.330, .118, .012, .206)]
    loft(P, 'Iron', [put(rounded(w, d, r_)+A(0. if z < .15 else -.018*(z-.15)/.056, 0), z) for w, d, r_, z in B], .78, .35, hard=(1, 2))
    face = [(.352, .122, .010, .206), (.352, .122, .010, .272), (.340, .110, .008, .285)]; loft(P, 'Steel', [put(rounded(w, d, r_)+A(-.018, 0), z) for w, d, r_, z in face], .95, .8, hard=(1,))
    an = np.linspace(0, 2*PI, 12, endpoint=False); H = [(.155, .058, .046, .243), (.215, .052, .043, .246), (.275, .040, .034, .254), (.330, .024, .021, .264), (.368, .006, .006, .272)]
    loft(P, 'Steel', [(np.stack([np.full(12, x), np.cos(an)*ry, z+np.sin(an)*rz*(1-.25*(np.sin(an) > .3))], 1)*s)@M.T+c for x, ry, rz, z in H], .85, .7)
    q = A((-.013, -.013, 0), (.013, -.013, 0), (.013, .013, 0), (-.013, .013, 0)); V = (q+A(-.155, 0, .2856))*s@M.T+c; P.add('Soot', V, [(0, 1, 2, 3)], [(0, 0)]*4, 0., .2, .5)
def stump(P, c, h, rad, seed=0):
    r = dice(c, 7); c = np.asarray(c, float); n = 22; an = np.linspace(0, 2*PI, n, endpoint=False); w = 1+.05*np.sin(an*2+1)+.03*np.sin(an*5+2)+.015*np.sin(an*9); hs = (-.06, .03, .18, h-.012, h); rs = (1.16, 1.09, 1.0, .98, .955); R_ = [np.stack([np.cos(an)*rad*w*k, np.sin(an)*rad*w*k, np.full(n, z)], 1)+c for k, z in zip(rs, hs)]; V = np.concatenate(R_); u0, v0 = r.uniform(0, 9, 2); F, U = [], []
    for i in range(4):
        for j in range(n): j2 = (j+1) % n; F.append((i*n+j, i*n+j2, i*n+n+j2, i*n+n+j)); U += [(j/n*2*PI*rad+u0, hs[i]+v0), ((j+1)/n*2*PI*rad+u0, hs[i]+v0), ((j+1)/n*2*PI*rad+u0, hs[i+1]+v0), (j/n*2*PI*rad+u0, hs[i+1]+v0)]
    P.add('Bark', V, F, U, 0., .4, .85); top = R_[-1]; g = [(math.cos(a)*.226*k+.25, math.sin(a)*.226*k+.75) for a, k in zip(an, w)]; P.add('EndGrain', top, [tuple(range(n))], g, 0., .45, .85)
    a_ = np.linspace(0, 2*PI, 29); W = 1+.05*np.sin(a_*2+1)+.03*np.sin(a_*5+2)+.015*np.sin(a_*9); strap(P, np.stack([np.cos(a_)*rad*W*1.005, np.sin(a_)*rad*W*1.005, np.full(29, h-.07)], 1)+c, .045, .005, A(0, 0, 1.), nails=(.02, .06), r=r)
def hammer(P, at, d, L=.34, head=.11, r=None, big=1.): # lying: at is the middle of the head, d points down the handle
    r = r or dice(at, 8); d = np.asarray(d, float)/np.linalg.norm(d); up = A(0, 0, 1.); s_ = np.cross(d, up); s_ /= np.linalg.norm(s_); at = np.asarray(at, float); u_ = np.cross(s_, d); oc = lambda k: np.array([(k*math.cos(a), k*math.sin(a)) for a in np.linspace(PI/8, 2*PI+PI/8, 8, endpoint=False)]); w = .022*big; hd = head*big
    rings = [at+s_*x*hd+d*o[:, :1]+u_*o[:, 1:] for x, o in ((-.50, oc(w*.86)), (-.44, oc(w)), (-.18, oc(w*.86)), (0, oc(w*1.02)), (.20, oc(w*.84)), (.50, oc(w)*A(.32, 1.05)))]; loft(P, 'Steel', rings, .8, .5, hard=(1,)); t = np.linspace(-.06, 1, 6); tube(P, 'Board', [at+d*L*k+u_*(.004*math.sin(k*3)) for k in t], np.array([.0115, .0115, .0105, .0125, .0145, .0125])*big, 7, .85, r, .9)
def tongs(P, at, d, L=.46, r=None, gape=.05):
    r = r or dice(at, 9); d = np.asarray(d, float)/np.linalg.norm(d); s_ = np.cross(d, (0, 0, 1.)); s_ /= np.linalg.norm(s_); at = np.asarray(at, float)
    for k in (-1, 1): tube(P, 'Iron', [at-d*.105+s_*k*.004, at-d*.075-s_*k*.022, at-d*.02-s_*k*.012, at+s_*k*.004+A(0, 0, k*.005), at+d*L*.35+s_*k*gape*.6, at+d*L+s_*k*gape], [.007, .0085, .0095, .0095, .0065, .0055], 6, .5, r)
    stud(P, at+A(0, 0, .012), A(0, 0, 1.), .012)
def horseshoe(P, at, yaw=0., s=1., flat=True):
    a = np.linspace(.62, 2*PI-.62, 15); q = np.stack([np.cos(a)*.052*s, np.sin(a)*.047*s*(1+.12*np.cos(a)), 0*a], 1); M = rot(yaw); strap(P, q@M.T+np.asarray(at, float), .022*s, .007, (M@A(1, 0, 0))*0+np.array([[math.cos(k), math.sin(k), 0] for k in a])@M.T, shade=.7)
def bench(P, c, yaw=0., L=1.35, W=.58, H=.86):
    """The smith's bench: a thick top of three boards, legs let into it, a shelf, a leg vice, and what he used last."""
    r = dice(c, 10); c = np.asarray(c, float); M = rot(yaw); w = lambda *v: c+M@A(*v)
    for k in range(3): plank(P, w(r.normal()*.008, (k-1)*W/3, H-.034+r.normal()*.002), (L*r.uniform(.98, 1.02), W/3-.004, .068), M, 0, r, bev=.009, seg=2, bow=.002)
    for a in (-1, 1):
        for b in (-1, 1): plank(P, w(a*(L/2-.13), b*(W/2-.085), (H-.07)/2), (.085, .085, H-.07), M@rot(0, a*.03, 0), 2, r, bev=.008)
        plank(P, w(a*(L/2-.13), 0, H-.13), (.050, W-.20, .10), M, 1, r, bev=.006); plank(P, w(a*(L/2-.13), 0, .21), (.045, W-.20, .070), M, 1, r, bev=.006)
    [plank(P, w(r.normal()*.01, (k-.5)*.19, .256), (L-.20, .175, .026), M, 0, r, bev=.005) for k in range(2)]
    q = w(L/2-.22, -W/2-.03, 0); tube(P, 'Iron', [q+[0, 0, .04], q+[0, 0, .55], q+[0, 0, H-.10]], [.016, .020, .026], 7, .5, r); [plank(P, q+M@A(0, k*.030-.004, H-.03), (.105, .036, .11), M, 0, r, mat='Steel', bev=.006, shade=.8) for k in (-1, 1)]; tube(P, 'Iron', [q+M@A(0, -.17, H-.13), q+M@A(0, .02, H-.13)], [.013, .013], 7, .6, r); tube(P, 'Iron', [q+M@A(-.10, -.165, H-.13), q+M@A(.10, -.165, H-.13)], [.006, .006], 5, .7, r)
    top = H+.001; hammer(P, w(-.38, .05, top+.022), M@A(.9, .35, 0), r=r); hammer(P, w(-.10, .16, top+.030), M@A(.8, -.25, 0), .38, .13, r, 1.25); tongs(P, w(-.22, -.14, top+.012), M@A(1., .12, 0), r=r); [horseshoe(P, w(.32+.03*k, .10-.05*k, top+.003+.007*k), yaw+k*.7) for k in range(3)]; [plank(P, w(.12+.06*k, -.18+.015*k, top+.008), (.20-.03*k, .014, .014), M@rot(.2*k), 0, r, mat='Iron', bev=.003) for k in range(3)] # punches and a chisel
def stake(P, foot, tip, rad, r, lash=None):
    """A sharpened stake: bark left on it, axe cuts at the point showing pale wood."""
    foot, tip = np.asarray(foot, float), np.asarray(tip, float); d = tip-foot; L = np.linalg.norm(d); d /= L; tube(P, 'Bark', [foot, foot+d*L*.4+r.normal(0, .010, 3), tip-d*rad*4.6], [rad*1.12, rad*1.02, rad*.94], 9, .5, r, .85, close=False); s_ = np.cross(d, (.2, .9, .1)); s_ /= np.linalg.norm(s_); u_ = np.cross(s_, d); n = 6; base = tip-d*rad*4.6; a0 = r.uniform(0, 6)
    for k in range(n): a, b = a0+k/n*2*PI, a0+(k+1)/n*2*PI; V = np.array([base+(s_*math.cos(a)+u_*math.sin(a))*rad*.97, base+(s_*math.cos(b)+u_*math.sin(b))*rad*.97, base+d*rad*1.6+(s_*math.cos((a+b)/2)+u_*math.sin((a+b)/2))*rad*.74, tip+r.normal(0, .003, 3)]); F, ix = facing(V, [(0, 1, 2), (1, 3, 2), (3, 0, 2)], base); u0 = r.uniform(0, 5, 2); U = [(u0[0]+((v-base)@s_), u0[1]+(v-base)@d) for v in V]; q = [0, 1, 2, 1, 3, 2, 3, 0, 2]; P.add('Board', V, F, [U[q[i]] for i in ix], 0., 1., 1.)
def lashing(P, c, d1, d2, rad, r): # rope wound where two poles cross
    c = np.asarray(c, float); d1, d2 = [np.asarray(v, float)/np.linalg.norm(v) for v in (d1, d2)]; n = np.cross(d1, d2); n /= np.linalg.norm(n)
    for k, s_ in enumerate((d1+d2, d1-d2)): s_ = s_/np.linalg.norm(s_); a = np.linspace(0, 2*PI*3, 34); e = np.cross(s_, n); tube(P, 'Willow', c+np.cos(a)[:, None]*e*rad*1.12+np.sin(a)[:, None]*n*rad*2.05+s_*((a/(6*PI)-.5)*rad*1.3)[:, None], [rad*.17]*34, 4, .9, r, close=False)
def axe(P, at, yaw=0.): # left standing in the block
    r = dice(at, 11); at = np.asarray(at, float); M = rot(yaw); w = lambda *v: at+M@A(*v); d = M@A(.80, .10, .55); d /= np.linalg.norm(d); head = w(0, 0, .055); tube(P, 'Board', [head-d*.05, head+d*.25+A(0, 0, .012), head+d*.52, head+d*.68-A(0, 0, .015)], [.013, .012, .0125, .016], 7, .8, r, .85)
    s_ = np.cross(d, (0, 0, 1.)); s_ /= np.linalg.norm(s_); u = np.cross(s_, d); rings = [head+u*x+d*(o[:, :1]+k)+s_*o[:, 1:] for x, o, k in ((.030, rounded(.050, .036, .006, 2), 0.), (0., rounded(.052, .040, .006, 2), 0.), (-.045, rounded(.062, .020, .004, 2), .004), (-.085, rounded(.105, .004, .0015, 2), .010))]; loft(P, 'Steel', rings, .85, .6)
