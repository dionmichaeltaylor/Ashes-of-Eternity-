"""The screen as UI/AOEHUD.cpp and the "screen" stage of setup_project.py would draw it, copied by hand to check the look outside Unreal. Never show it as the game.
   python3 screen_see.py BACKGROUND.jpg OUT.jpg play|low|menu|title|guide|controls"""
import sys, re, numpy as np, cv2, math
UI = __file__.rsplit('/', 1)[0]+'/../../SourceArt/UI/T_HUD_'; back = cv2.resize(cv2.imread(sys.argv[1]), (1920, 1080)).astype(np.float32)/255; C = back.copy(); T = 3.1; lin = lambda c: np.asarray(c, np.float32)**2.2; pic = {}
def tex(n): pic.setdefault(n, cv2.imread(UI+n+'.png', -1).astype(np.float32)/255); return pic[n]
def put(rgb, a, x, y): # rgb already as shown
    global C; h, w = a.shape; x, y = int(round(x)), int(round(y)); x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x+w, 1920), min(y+h, 1080)
    if x1 > x0 and y1 > y0: s = (slice(y0-y, y1-y), slice(x0-x, x1-x)); k = a[s][..., None]; C[y0:y1, x0:x1] = C[y0:y1, x0:x1]*(1-k)+rgb[s]*k
def rect(c, a, x, y, w, h): 
    if w >= .5 and h >= .5: put(np.broadcast_to(np.float32(c[::-1])**(1/2.2), (max(1, round(h)), max(1, round(w)), 3)), np.full((max(1, round(h)), max(1, round(w))), a, np.float32), x, y)
def picture(n, x, y, w, h, a=1., turn=0): t = cv2.resize(tex(n), (round(w), round(h)), interpolation=cv2.INTER_AREA); t = t[:, ::-1] if turn & 1 else t; t = t[::-1] if turn & 2 else t; put(t[..., :3], t[..., 3]*a, x-w/2, y-h/2)
inl = open(__file__.rsplit('/', 1)[0]+'/../../Source/AshesOfEternity/UI/AOELetters.inl').read(); PX, RISE = [float(v) for v in re.findall(r'Letter(?:Size|Rise) = (\d+)', inl)]; LT = {int(q[0]): [float(v) for v in q[1:]] for q in (l.split(', ') for l in re.findall(r'^\t\{ ([^}]*?)f \},$', inl, re.M))}; KN = {(int(a), int(b)): float(k) for a, b, k in re.findall(r'\{ (\d+), (\d+), (-?[\d.]+)f \}', inl)}
def width(s, z): return sum(LT[ord(c)][6]+KN.get((ord(c), ord(d) if d else 0), 0) for c, d in zip(s, list(s[1:])+['']))*z/PX
def script(s, x, y, z, c, a=1., hold=0):
    k = z/PX; x -= width(s, z)*hold/2; A = tex('Letters')[..., 3]
    for off, ink, al in ((max(1, z*.055), (0, 0, 0), .85*a), (0, c, a)):
        pen = x+off
        for ch, nx in zip(s, list(s[1:])+['']):
            X, Y, W, H, l, t, st = LT[ord(ch)]
            if W > 0: px, py = pen+(l-1)*k, y+off+(RISE+t-1)*k; M = np.float32([[k, 0, px-int(px)], [0, k, py-int(py)]]); w, h = int((W+2)*k)+3, int((H+2)*k)+3; src = cv2.GaussianBlur(A[int(Y)-1:int(Y+H)+1, int(X)-1:int(X+W)+1], (0, 0), max(.01, .42/k-.3)); g = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_LINEAR); put(np.broadcast_to(np.float32(c[::-1] if any(c) else c)**(1/2.2), (h, w, 3)), g*al, int(px), int(py))
            pen += (st+KN.get((ord(ch), ord(nx) if nx else 0), 0))*k
N = lambda u, v, ch: cv2.remap(tex('Noise')[..., 2-ch], np.float32((u % 1)*tex('Noise').shape[1]), np.float32((v % 1)*tex('Noise').shape[0]), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1)); sat = lambda x: np.clip(x, 0, 1); f3 = lambda *v: np.float32(v); L = lambda a, b, t: a*(1-t[..., None])+b*t[..., None]
def grid(w, h): return np.meshgrid((np.arange(round(w))+.5)/round(w), (np.arange(round(h))+.5)/round(h))
def vial(x0, y0, w, h, Share, Trail, side):
    U, V = grid(w, h); x, y = U, V*2-1; body = np.sqrt(sat(1-y*y)); n1, n2 = N(x*.42-T*.006, V*.035+T*.004, 0), N(x*.95+T*.009, V*.08-T*.006, 1); n = n1*.6+n2*.4; edge = Share+(.0045*np.sin(y*2.3+T*2.1)+.003*np.sin(T*3.4+1)-.010*y*y-.004*y)*(.002 < Share < .998); in_ = ss(edge+.0035, edge-.0035, x); was = ss(Trail+.004, Trail-.004, x)*(1-in_); low = sat((.32-Share)*4)*(.5+.5*math.sin(T*4.2)); O = lambda a: a[..., None]
    b = L(f3(.045, .0012, .0014), f3(.36, .016, .010), sat((n-.30)*1.7))*O(.30+.85*body)*O(1.12*(1-V)+.62*V)+f3(.55, .045, .022)*O(ss(.030, 0, np.abs(edge-x))*.55*body)+f3(.30, .01, .005)*O(low*body); c = f3(.0075, .0068, .0072)*O(.6+body); c = L(c, f3(.115, .050, .022)*O(.4+.6*body), was*.85); c = L(c, b, in_); c = c+f3(.80, .86, 1.)*O(.17*ss(.16, 0, np.abs(y+.56))*(.55+.45*n2)+.030*ss(.20, 0, np.abs(y-.70))); c = np.clip(c, 0, 1)**(1/2.2); c = c[:, ::-1] if side < 0 else c; put(c[..., ::-1], np.full(U.shape, .96, np.float32), x0, y0)
def stone(xm, ym, s, Share):
    U, V = grid(s, s); g = cv2.resize(tex('Gem'), (round(s),)*2, interpolation=cv2.INTER_AREA); n = N(U*.13+T*.004, V*.13-T*.006, 0); high = g[..., 0]+(n-.5)*.10+.008*np.sin(T*1.9+U*9); in_ = ss(Share+.035, Share-.035, high)*(Share > .004); cr, li = g[..., 1], g[..., 2]; r = np.sqrt(sat(1-(U*2-1)**2-(V*2-1)**2)); beat = .8+.2*np.sin(T*1.3+n*5); O = lambda a: a[..., None]
    d = f3(.030, .027, .034)*O(.35+1.6*li)+f3(.075, .032, .16)*O(cr*.5); l = f3(.085, .020, .26)*O(.25+2.1*li*li+.9*n*r)+f3(.62, .30, 1.)*O(cr*beat*.95)+f3(.30, .12, .70)*O(ss(.05, 0, np.abs(high-Share))*.6); put((np.clip(L(d, l, in_), 0, 1)**(1/2.2))[..., ::-1], g[..., 3], xm-s/2, ym-s/2)
def wound(Shown):
    U, V = grid(1920, 1080); p, q = (U-.5)*2, (V-.5)*2; n1, n2, n3 = N(U*2.6, V*1.5, 0), N(U*6.4+.37, V*3.6+.37, 1), N(U*13+.11, V*7.3+.11, 0); a = (np.abs(p)**3.2+np.abs(q)**3.)**.42+(n1-.5)*.42+(n2-.5)*.22; reach = 1.02*(1-Shown)+.66*Shown; wet = ss(reach-.10, reach+.42, a); th = ss(reach-.22, reach+.05, a)*ss(.58, .72, n3*.6+n2*.4); c = L(f3(.060, .002, .002), f3(.010, .0004, .0005), sat(wet*1.2-.25))*(.7+.6*n2)[..., None]; put((c**(1/2.2))[..., ::-1].astype(np.float32), (sat(wet*.88+th*.40)*sat(Shown*1.6)).astype(np.float32), 0, 0)
Pale, Gold, OldGold, Dim, Owned = (.78, .70, .57), (.84, .66, .36), (.62, .43, .18), (.36, .32, .27), (.72, .48, .18)
def vitals(H, Tr, M, St, hurt=0.):
    near = sat((.32-H)/.32); s_ = max(hurt, near*.66); s_ > .01 and wound(float(s_)); k, X, Y = .86, 960., 1080-104.
    for sd in (-1, 1): lo = 312*k; fr = X+sd*60*k; vial(fr if sd > 0 else fr-lo, Y-12.5*k, lo, 25*k, H, Tr, sd); th = 238*k; rt = X+sd*68*k; rect((.010, .009, .008), .85, rt if sd > 0 else rt-th, Y+23.5*k, th, 4*k); rect((.40, .29, .12), .95, rt if sd > 0 else rt-th*St, Y+24.2*k, th*St, 2.4*k)
    stone(X, Y, 92*k, M); picture('Frame', X, Y, 1024*k, 256*k)
def prompt(s, key='E'): z, p = 27, 50; w = p+14+width(s, z); x, y = (1920-w)/2, 1080*.66; picture('Key', x+p/2, y, p*256/168, p*256/168); script(key, x+p/2, y-15, 25, Gold, 1, 1); script(s, x+p+14, y-17, z, Pale)
def enemy(x, y, share, name): rect((.008, .006, .006), .85, x-48, y-3.5, 96, 7); rect((.23, .010, .008), 1, x-48, y-3.5, 96*share, 7); rect((.44, .035, .022), 1, x-48, y-3, 96*share, 2); picture('Enemy', x, y, 170.7, 42.7); script(name, x, y-42, 21, Pale, .95, 1)
mode = sys.argv[3]
if mode == 'play': vitals(.78, .90, .62, .85); prompt('Draw water'); enemy(1330, 330, .55, 'Ashen Hollow'); rect((0, 0, 0), .6, 960-198, 1056, 396, 2); rect((.60, .45, .22), .9, 960-198, 1056, 396*.4, 2)
if mode == 'guide':
    vitals(1, 1, 1, 1); p, y, x, t = 44, 1080-118, 62, 'Walk'; w = p*1.08*4+12+width(t, 27); [rect((0, 0, 0), .034, 0, y-46+1.1*b, x+w*(1.45-.034*b), 118-2.2*b) for b in range(24)]
    for k in 'WASD': picture('Key', x+p/2, y, p*256/168, p*256/168); script(k, x+p/2, y-13, 22, Gold, 1, 1); x += p*1.08
    script(t, x+12, y-17, 27, Pale); script('Down arrow to hide', 64, y+27, 19, (.50, .45, .38))
if mode == 'low': vitals(.16, .30, .25, .3); enemy(1330, 330, .8, 'Ashen Hollow')
if mode == 'title':
    rect((0, 0, 0), .38, 0, 0, 1920, 1080)
    for b in range(24): t = 1080*.018*(24-b); rect((0, 0, 0), .045, 0, 0, 1920, t); rect((0, 0, 0), .045, 0, 1080-t, 1920, t)
    t = cv2.resize(tex('Title'), (1262, 631), interpolation=cv2.INTER_AREA); l = t[..., :3]**2.2; b, g, r = l[..., 0], l[..., 1], l[..., 2]; v = sat((np.minimum(r, b)-g*1.35)*5)*(b >= g+.03); put(np.clip(l*(1+v[..., None]*1.6), 0, 1)**(1/2.2), t[..., 3], 960-631, 1080*.44-315); picture('Rule', 960, 1080*.775, 768, 48, .9); script('Press any button', 960, 1080*.81, 34, Pale, .85, 1)
if mode in ('menu', 'controls'):
    rect((0, 0, 0), .62, 0, 0, 1920, 1080); L_, R_, Tp, F_ = 260, 1660, 60, 1020; rect((.0075, .007, .0078), .95, L_, Tp, 1400, 960); [rect((.10, .085, .075), .010, L_, Tp, 1400, 960*.045*(b+1)) for b in range(10)]; [rect((.035, .032, .033), 1, L_, e, 1400, 3) for e in (Tp, F_-3)]; [rect((.035, .032, .033), 1, e, Tp, 3, 960) for e in (L_, R_-3)]; I = 61; [picture('Corner', x, y, 240, 240, 1, t) for x, y, t in ((L_+I, Tp+I, 0), (R_-I, Tp+I, 1), (L_+I, F_-I, 2), (R_-I, F_-I, 3))]
    script('Controls' if mode == 'controls' else 'Fire: level 3', 960, Tp+26, 48, Pale, 1, 1); picture('Rule', 960, Tp+126, 1216, 76); script('Level 4', L_+92, Tp+52, 26, Owned); script('Perk points 2', R_-92, Tp+52, 26, Owned, 1, 2); rows = [('Row one', '1 / 3', 'Enter to learn', 'What it does is written here in one line.', 1, 1), ('Row two', '0 / 2', 'Enter to learn', 'What it does is written here in one line.', 0, 1), ('Row three', '0 / 1', 'Needs level 5', 'What it does is written here in one line.', 0, 0), ('Row four', '0 / 1', 'Needs level 7', 'What it does is written here in one line.', 0, 0)]; 
    if mode == 'controls': cpp = open(__file__.rsplit('/', 1)[0]+'/../../Source/AshesOfEternity/UI/AOECharacterMenu.cpp').read(); rows = [(q[0], q[1], '', q[3] if q[3] else '', 0, 1) for q in ([(re.findall(r'"([^"]*)"\)', c)+['', '', '', ''])[:4] for c in re.findall(r'\t\tAdd\((.*)\);', cpp)])]
    y, rh = Tp+172, min(96, (F_-74-Tp-172)/len(rows)); ty = min(30, max(15, rh*.36)); i0, i1 = L_+74, R_-74
    for i, (a, b, c, d, own, av) in enumerate(rows):
        ch = i == 1; [rect((.12, .007, .006), .032, i0-20, y-5, (i1-i0+40)*(1-.0235*q), rh-6) for q in range(40)] if ch else i and rect((.10, .085, .07), .35, i0, y-5, i1-i0, 1); ch and rect(OldGold, 1, i0-20, y-5, 2.5, rh-6); col = Owned if own else Pale if av else Dim; script(a, i0, y, ty, col); script(b, i0+(i1-i0)*.34, y, ty*.86, col); script(c, i1, y, ty*.8, OldGold if ch else Dim, 1, 2); script(d, i0, y+ty*1.22, ty*.72, (.50, .45, .38) if ch else Dim); y += rh
    script('Arrows to move   \u00b7   Enter to choose   \u00b7   K to close', 960, F_-54, 22, Dim, 1, 1)
cv2.imwrite(sys.argv[2], (np.clip(C, 0, 1)*255).astype(np.uint8), [1, 93])
