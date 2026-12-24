"""All the music and sound in the game, made from scratch.   python3 sound.py [music|sfx]"""
import numpy as np, os, sys, subprocess, wave
from scipy.signal import fftconvolve, butter, sosfilt, sosfiltfilt
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../crypt/audio/'); os.makedirs(OUT, exist_ok=True); SR = 44100; r = np.random.default_rng(6); TAU = 2*np.pi; what = sys.argv[1:] or ['music', 'sfx']
f = lambda n: 440.*2**((n-69)/12); T = lambda d: np.arange(int(d*SR))/SR
def flt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, 'hp', fs=SR, output='sos'), x, axis=0)
    if hi: x = sosfilt(butter(o, min(hi, SR*.45), 'lp', fs=SR, output='sos'), x, axis=0)
    return x
def env(n, a, d=0., s=1., rl=.2): e = np.ones(n)*s; A = max(1, int(a*SR)); R = max(1, int(rl*SR)); e[:A] = np.linspace(0, 1, A)[:n]**1.5; D = int(d*SR); e[A:A+D] = np.linspace(1, s, D)[:max(0, n-A)]; e[-R:] *= np.linspace(1, 0, R)[-n:]**1.3; return e
def hall(sec, bright=3800, seed=1): q = np.random.default_rng(seed); t = T(sec); h = np.stack([q.normal(0, 1, len(t)) for _ in range(2)], 1)*np.exp(-t*6.0/sec)[:, None]; h = flt(h, 140, bright, 1); h[:int(.012*SR)] = 0; return h/np.sqrt((h**2).sum(0))
HALL, CAVE = hall(3.6), hall(6.0, 2400, 2)
def wet(x, h, k): y = np.stack([fftconvolve(x[:, i], h[:, i]) for i in (0, 1)], 1); y[:len(x)] = x*(1-k*.5)+y[:len(x)]*k if False else y[:len(x)]*k+x; return y
class Track:
    """A loop: what rings past the end comes round again at the start."""
    def __init__(s, sec): s.n = int(sec*SR); s.dry = np.zeros((s.n, 2)); s.send = np.zeros((s.n, 2))
    def put(s, x, at, g=1., pan=0., sd=.35):
        x = np.asarray(x); x = x if x.ndim == 2 else np.stack([x*np.cos((pan+1)*np.pi/4), x*np.sin((pan+1)*np.pi/4)], 1)*1.2; i = (int(at*SR)+np.arange(len(x))) % s.n; np.add.at(s.dry, i, x*g); np.add.at(s.send, i, x*g*sd)
    def done(s, name, h=HALL, level=-16.):
        w = np.stack([fftconvolve(np.concatenate([s.send[:, i]]*2), h[:, i])[s.n:2*s.n] for i in (0, 1)], 1); x = flt(np.concatenate([s.dry+w]*2), 32)[s.n:]; x *= 10**(level/20)/np.sqrt((x**2).mean()); x = np.tanh(x*1.15)/1.15; print(name, round(len(x)/SR, 1), 's peak', round(float(np.abs(x).max()), 2)); write(name, x, 4)
def write(name, x, q=4): x = np.clip(x, -1, 1); p = OUT+name+'.wav'; w = wave.open(p, 'wb'); w.setnchannels(1 if x.ndim == 1 else 2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32000).astype('<i2').tobytes()); w.close(); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-c:a', 'libvorbis', '-q:a', str(q), OUT+name+'.ogg'], check=True); os.remove(p)
# ---------------------------------------------------------------- instruments
def strings(n, d, a=1.2, rl=1.4, bright=1., vib=1., v=7):
    """A section: many slightly different players, each a filtered saw."""
    t = T(d); x = np.zeros((len(t), 2)); fr = f(n)
    for i in range(v): det = 1+r.normal(0, .0028); ph = r.uniform(0, TAU); vr = r.uniform(4.6, 5.8); p = TAU*fr*det*(t+vib*.0009*np.sin(TAU*vr*t+ph)*np.clip(t/1.2, 0, 1))+ph; s = sum(np.sin(p*k)/k**(1.25/bright)*np.exp(-((fr*k)/3600)**2) for k in range(1, max(2, int(min(22, 7000/fr))))); w = r.uniform(-.8, .8); x += np.stack([s*(1-w)/2, s*(1+w)/2], 1)
    bow = flt(r.normal(0, 1, len(t)), 900, 4200)*.05; x += bow[:, None]; sw = .86+.14*np.sin(TAU*.17*t+r.uniform(0, 6)); return x*(env(len(t), a, 0, 1, rl)*sw)[:, None]/v
def choir(n, d, vow='o', a=1.6, rl=1.8, v=8, breath=.5):
    F = dict(o=[(430, 70, 1.), (820, 90, .45), (2600, 160, .10), (3300, 200, .05)], a=[(720, 90, 1.), (1150, 100, .55), (2700, 170, .16), (3400, 200, .08)], u=[(320, 60, 1.), (700, 80, .28), (2400, 150, .05)])[vow]; t = T(d); x = np.zeros((len(t), 2)); fr = f(n)
    for i in range(v): det = 1+r.normal(0, .0042); ph = r.uniform(0, TAU, 40); dr = np.cumsum(r.normal(0, 1, len(t)//400+2)); dr = np.interp(np.arange(len(t)), np.arange(len(dr))*400, dr)*.00012; p = TAU*fr*det*np.cumsum(1+dr+.0045*np.sin(TAU*r.uniform(4.8, 5.9)*t+ph[0]))/SR; s = sum(np.sin(p*k+ph[k])*sum(g*np.exp(-((fr*k-c)/b/1.3)**2) for c, b, g in F)*1.+np.sin(p*k+ph[k])*.02/k for k in range(1, min(38, int(4200/fr)+2))); w = r.uniform(-.9, .9); x += np.stack([s*(1-w)/2, s*(1+w)/2], 1)
    b = flt(r.normal(0, 1, len(t)), 500, 2600)*.06*breath; return (x/v**.7+b[:, None])*env(len(t), a, 0, 1, rl)[:, None]
def pluck(n, d=3.5, soft=.5, body=1.):
    fr = f(n); N = SR/fr; L = int(N); m = int(d*SR); b = flt(r.uniform(-1, 1, L*2), None, 1500+5200*(1-soft))[L:]; y = np.zeros(m+L+2); y[:L] = b-b.mean(); fd = N-L; g = .9965 if fr < 200 else .9945
    from scipy.signal import lfilter
    ex = np.zeros(m); ex[:L] = y[:L]; a = np.zeros(L+3); a[0] = 1; a[L] = -g*(1-fd)*.5; a[L+1] = -g*.5; a[L+2] = -g*fd*.5; y = lfilter([1.], a, ex); bd = sosfilt(butter(1, [95, 260], 'bp', fs=SR, output='sos'), y); y = (y+bd*.9*body)*env(m, .001, 0, 1, .4); return y/np.abs(y).max()
def drum(fr=58, d=1.6, hit=.5, drop=1.7): t = T(d); p = TAU*np.cumsum(fr*(1+drop*np.exp(-t*26)))/SR; x = np.sin(p)*np.exp(-t*4.2)+.4*np.sin(p*1.59)*np.exp(-t*8)+.22*np.sin(p*2.31)*np.exp(-t*13); return x+flt(r.normal(0, 1, len(t)), 180, 2600)*np.exp(-t*48)*hit
def tolling(n=43, d=9., g=1.): t = T(d); fr = f(n); return g*sum(a*np.sin(TAU*fr*k*t+r.uniform(0, 6))*np.exp(-t*q)*(1+.12*np.sin(TAU*b*t)) for k, a, q, b in ((.5, .7, .28, .6), (1, 1., .5, .9), (1.19, .75, .75, 1.3), (1.5, .4, 1.1, .7), (2.0, .65, 1.2, 1.7), (2.52, .3, 1.9, 2.), (3.01, .22, 2.6, 1.), (4.1, .16, 4., 1.)))*np.minimum(1, t*400)*.35
def drone(n, d, dark=300): t = T(d); fr = f(n); x = sum(np.sin(TAU*fr*k*t*(1+e)+r.uniform(0, 6))/k**1.1 for k in (1, 2, 3, 4, 5) for e in (-.0011, .0009)); n_ = flt(r.normal(0, 1, len(t)), 40, dark)*2.2; m = .7+.3*np.sin(TAU*t/d*3); return flt(x*.35+n_*.3, 30, dark*2.2)*m
def whisper(d): t = T(d); x = flt(r.normal(0, 1, len(t)), 1600, 5200); s = np.zeros(len(t)); p = 0; 
    # broken syllables, no words
def whispers(d):
    t = T(d); s = np.zeros(len(t)); p = .1
    while p < d-.5: k = r.uniform(.05, .16); i = int(p*SR); m = int(k*SR); lo = r.uniform(900, 2600); q = sosfilt(butter(2, [lo, lo*r.uniform(1.6, 2.4)], 'bp', fs=SR, output='sos'), r.normal(0, 1, m))*np.hanning(m); s[i:i+m] += q[:len(s)-i]; p += k*r.uniform(.8, 1.5)+(r.uniform(.3, 1.1) if r.random() < .16 else 0)
    return s*env(len(t), .8, 0, 1, .8)
if 'music' in what:
    # menu: D minor, slow; a bell a long way off
    K = Track(64.); K.put(np.tile(drone(26, 32., 260), 2)[:int(64*SR)], 0, .30, 0, .2)
    for i, ch in enumerate(((38, 45, 50, 53), (34, 41, 50, 53), (43, 46, 50, 55), (33, 45, 49, 52))*2):
        t0 = i*8.; [K.put(strings(n, 9.6, 2.2, 2.6, .85), t0, .34 if n > 40 else .5, 0, .45) for n in ch]
        if i % 4 != 3 or i > 3: K.put(choir(ch[2]+(12 if i > 3 else 0), 8.8, 'o' if i < 4 else 'a', 2.6, 2.6), t0+.4, .30, 0, .7)
    for i, (n, d) in enumerate(((62, 3), (65, 1), (64, 2), (60, 2), (62, 4), (57, 4), (58, 3), (62, 1), (61, 4), (62, 8))): K.put(strings(n, d*1.0+1.6, .5, 1.1, .8, 1.6, 4), 32+sum(q for _, q in ((62, 3), (65, 1), (64, 2), (60, 2), (62, 4), (57, 4), (58, 3), (62, 1), (61, 4), (62, 8))[:i]), .42, -.15, .6)
    for t0 in (0, 16, 32, 48): K.put(tolling(38, 10), t0, .55, .3, 1.2)
    for t0 in (30.5, 31.25, 62.5, 63.25): K.put(drum(46, 2.4, .2), t0, .6, 0, .6)
    K.done('menu', CAVE, -17.)
    # Greyhaven: a lute somebody plays most evenings, over a drone that nobody mentions
    G = Track(72.); G.put(np.tile(drone(33, 36., 190), 2)[:int(72*SR)], 0, .13, 0, .3); q = 72./96
    mel = [(0,57),(1,60),(2,64),(3,65),(4,64),(6,60),(7,62),(8,59),(10,55),(12,57),(13,60),(14,64),(15,69),(16,67),(18,65),(19,64),(20,62),(22,64),(24,65),(25,64),(26,62),(27,60),(28,59),(30,62),(32,64),(34,60),(36,57),(37,59),(38,60),(39,62),(40,64),(42,56),(44,57)]
    for rep in (0, 1):
        for b, n in mel: G.put(pluck(n+(12 if rep and b % 8 == 0 else 0), 3.2, .55), (b+rep*48)*q+r.normal(0, .012), .50*r.uniform(.8, 1.1), -.2, .5)
        for b, ns in ((0,(45,52)),(4,(41,48)),(8,(43,50)),(12,(45,52)),(16,(48,55)),(20,(38,50)),(24,(41,53)),(28,(43,47)),(32,(40,52)),(36,(45,52)),(40,(40,47)),(44,(45,57))):
            for k, n in enumerate(ns): G.put(pluck(n, 4., .7), (b+rep*48+k*1.0)*q+r.normal(0, .01), .42, .1, .45); G.put(pluck(ns[0]+12, 3., .75), (b+rep*48+2+k)*q+r.normal(0, .01), .22, .15, .5)
        for b, n in ((0,57),(8,55),(16,60),(24,53),(32,52),(40,56)): G.put(strings(n, 6.8, 2.4, 2.6, .6, 1., 5), (b+rep*48)*q, .15 if not rep else .24, 0, .6); rep and G.put(choir(n+7 if n != 56 else 59, 6.4, 'u', 2.6, 2.4), (b+rep*48)*q, .10, .2, .8)
    G.done('greyhaven', HALL, -20.)
    # the Ashfall: drums that do not stop, strings climbing
    W = Track(48.); b = .5
    for i in range(96):
        k = i % 8; g = {0: 1., 3: .75, 4: .55, 6: .85, 7: .45}.get(k, 0)
        if g: W.put(drum(50 if k in (0, 6) else 66, 1.3, .7), i*b, .85*g, r.uniform(-.2, .2), .28)
        if i % 2 == 0 or i > 48: W.put(drum(150, .3, 1.4, .3), i*b+.25*(i % 3 == 0), .16, r.uniform(-.6, .6), .3)
    for i, n in enumerate((38, 38, 39, 38, 41, 39, 38, 37)*2):
        for j in range(12): W.put(strings(n+(12 if j % 3 == 2 else 0), .34, .02, .12, 1.25, .3, 5), i*3.+j*.25, .55, -.3+.05*j, .15)
        W.put(strings(n+24, 3.4, .5, .6, 1.1, 1.6), i*3., .30, .2, .5); W.put(strings(n+31+(i % 4 == 3), 3.4, .7, .6, 1.1, 1.6), i*3., .24, -.2, .5); i > 7 and W.put(choir(n+24, 3.2, 'a', .3, .7), i*3., .42, 0, .6)
    for t0 in (0, 24): W.put(tolling(43, 8), t0, .5, 0, .9)
    W.done('ashfall', HALL, -15.)
    # the chapel: almost nothing, and then a voice
    P_ = Track(80.); P_.put(np.tile(drone(24, 40., 170), 2)[:int(80*SR)], 0, .42, 0, .3)
    for t0, n, v in ((4,50,'u'),(14,51,'u'),(24,50,'o'),(33,56,'o'),(44,50,'u'),(52,57,'a'),(62,56,'o'),(70,49,'u')): P_.put(choir(n, 9., v, 3., 4., breath=1.2), t0, .30, r.uniform(-.4, .4), 1.3); P_.put(choir(n+7 if t0 % 4 else n+1, 7., 'u', 3., 3.4), t0+2.4, .13, r.uniform(-.7, .7), 1.6)
    for t0 in (9, 29, 41, 58, 73): P_.put(whispers(5.), t0, .055, r.uniform(-.9, .9), .8)
    for t0, n in ((0,62),(20,63),(37,57),(60,68)): P_.put(tolling(n, 7, .5), t0, .20, r.uniform(-.6, .6), 1.8)
    for t0 in (18.5, 49, 66): P_.put(strings(86+int(r.integers(0, 3)), 5., 2., 2.6, .5, 2.5, 4), t0, .05, .5, 1.5)
    P_.done('chapel', CAVE, -20.)
    # the thing in the chapel
    B = Track(51.2); b = .4
    for i in range(128):
        k = i % 16; g = {0: 1., 2: .5, 6: .9, 8: .8, 11: .6, 12: .85, 14: .5}.get(k, 0); g and B.put(drum(44 if k in (0, 8) else 60, 1.5, .8), i*b, .95*g, r.uniform(-.15, .15), .3); k in (4, 12) and B.put(drum(110, .5, 2.2, .5), i*b, .42, 0, .5)
    for i, n in enumerate((36, 37, 36, 34, 36, 39, 38, 37)): 
        B.put(choir(n+24, 6.8, 'a', .25, 1.1, 10), i*6.4, .75, 0, .6); B.put(choir(n+31, 6.8, 'a', .35, 1.1), i*6.4, .5, .3, .6); B.put(choir(n+12, 6.8, 'o', .3, 1.1), i*6.4, .6, -.3, .5); [B.put(strings(n, .5, .015, .16, 1.3, .2, 6), i*6.4+j*.4, .75 if j % 4 == 0 else .45, 0, .15) for j in range(16)]; B.put(strings(n+36+(i % 2), 3.4, 1.2, .8, 1.1, 2.), i*6.4+3.0, .26, .3, .6)
    B.put(tolling(36, 9), 0, .8, 0, .9); B.put(tolling(36, 9), 25.6, .8, 0, .9); B.done('boss', CAVE, -14.)
if 'sfx' in what:
    def sv(n, x, pk=.85, h=None, k=.35, q=3):
        x = np.asarray(x, float)
        if h is not None: y = np.concatenate([x, np.zeros(int(1.6*SR))]); w = fftconvolve(y, h[:, 0])[:len(y)]; x = y+w*k; e = np.where(np.abs(x) > np.abs(x).max()*.004)[0]; x = x[:e[-1]+1]
        m = min(len(x), int(.02*SR)); x[-m:] *= np.linspace(1, 0, m); write(n, x/np.abs(x).max()*pk, q)
    nz = lambda d: r.normal(0, 1, int(d*SR)); room = hall(1.3, 3200, 5)
    def sweep(d, a, b, w=.6, pw=1.):
        t = np.linspace(0, 1, int(d*SR)); x = nz(d); y = np.zeros(len(x)); K = 24
        for i in range(K): s = slice(int(len(x)*i/K), int(len(x)*(i+1)/K)); 
        fc = a*(b/a)**(t**pw); ph = TAU*np.cumsum(fc)/SR; bw = flt(nz(d), None, 420*w)*6; bw2 = flt(nz(d), None, 420*w)*6; return bw*np.sin(ph)+bw2*np.cos(ph)
    crack = lambda d, rate, lo=900: (lambda x: flt(x, lo, 9000))(sum([np.zeros(int(d*SR))]+[np.pad((r.normal(0, 1, 260)*np.exp(-np.arange(260)/r.uniform(12, 60)))*r.uniform(.1, 1)**2, (i, int(d*SR)-i-260)) for i in r.integers(0, int(d*SR)-300, int(rate*d))]))
    for i in range(3): t = T(.22); sv(f'step{i}', flt(nz(.22), 60, 700)*np.exp(-t*34)+flt(nz(.22), 1800, 5200)*np.exp(-t*60)*.16+np.sin(TAU*(78+i*7)*t)*np.exp(-t*42)*.7, .5, q=2); sv(f'mud{i}', flt(nz(.24), 90, 1100)*np.exp(-((t_ := T(.24))-.035)**2/.0012)+flt(nz(.24), 300, 1900)*np.exp(-((t_-.10)**2)/.0006)*.55, .4, q=2)
    t = T(.5); sv('staff', sweep(.5, 260, 900, .8)*np.sin(np.pi*t/.5)**2, .45, q=2)
    t = T(.9); sv('fire', sweep(.9, 420, 160, 1.6)*np.exp(-t*4.5)*np.minimum(1, t*40)+crack(.9, 70)*np.exp(-t*3)*2., .7, q=3); t = T(2.6); sv('blast', drum(40, 2.6, 1.2, 3.)*1.4+flt(nz(2.6), 40, 900)*np.exp(-t*3.4)*1.2+crack(2.6, 60)*np.exp(-t*2)*1.2, .95, room)
    t = T(1.0); bub = sum(np.pad(np.sin(TAU*np.cumsum(np.linspace(f0, f0*2.1, 2200))/SR)*np.hanning(2200)*r.uniform(.2, 1), (i, len(t)-i-2200)) for i, f0 in zip(r.integers(0, len(t)-2300, 26), r.uniform(280, 1100, 26))); sv('water', bub*.55+sweep(1., 900, 380, 1.8)*np.sin(np.pi*t**.6)**2*.8, .6, room, .25); t = T(1.5); sh = sum(np.sin(TAU*fq*t)*np.exp(-t*q)*np.minimum(1, t*900)*a for fq, q, a in zip(r.uniform(2100, 7200, 22), r.uniform(5, 16, 22), r.uniform(.2, 1, 22))); sv('ice', sh*.12+crack(1.5, 160, 2200)*np.exp(-t*6)*1.6+flt(nz(1.5), 200, 1600)*np.exp(-t*18)*.6, .75, room)
    t = T(1.4); sv('earth', drum(48, 1.4, .8)+flt(nz(1.4), 50, 520)*np.exp(-t*4)*.9+flt(crack(1.4, 90, 200), None, 1600)*np.exp(-t*2.4)*3., .9, room, .2)
    t = T(.5); bz = np.sign(np.sin(TAU*np.cumsum(90+60*r.random(len(t)))/SR))*(r.random(len(t)//200+1).repeat(200)[:len(t)] > .4); sv('zap', (flt(nz(.5), 1400, 9000)*(.4+.6*(r.random(len(t)//150+1).repeat(150)[:len(t)]))+flt(bz, 300, 5000)*.5)*np.exp(-t*11), .65, room, .2); t = T(3.4); sv('thunder', flt(nz(3.4), 900, 9000)*np.exp(-t*26)*1.4+flt(nz(3.4), 25, 260)*(np.exp(-t*1.3)*(1+.8*np.interp(t, np.linspace(0, 3.4, 26), r.uniform(-1, 1, 26))))*2.2+drum(36, 3.4, .4)*.7, .95, CAVE, .5)
    t = T(1.8); sv('star', sum(np.sin(TAU*f(n)*t+.6*np.sin(TAU*f(n)*2.01*t)*np.exp(-t*3))*np.exp(-t*2.6)*np.minimum(1, np.maximum(0, t-i*.045)*300)*np.exp(-i*.1) for i, n in enumerate((74, 81, 86, 89, 93))), .5, HALL, .6); t = T(2.6); sv('void', drone(24, 2.6, 240)*np.sin(np.pi*t/2.6)+sweep(2.6, 1500, 60, .7)*(t/2.6)**2*.7, .8, CAVE, .5)
    t = T(.35); sv('hit', flt(nz(.35), 80, 1500)*np.exp(-t*30)+np.sin(TAU*np.cumsum(120*np.exp(-t*14)+42)/SR)*np.exp(-t*16)*1.1, .75, q=2); t = T(.6); sv('gore', flt(nz(.6), 200, 2600)*(np.exp(-((t-.03)/.02)**2)+.6*np.exp(-((t-.13)/.03)**2)+.35*np.exp(-((t-.26)/.05)**2))+bub[:len(t)]*.35+np.sin(TAU*62*t)*np.exp(-t*20)*.6, .8, q=2); t = T(.8); sv('hurt', drum(70, .8, 1.)+sum(np.sin(TAU*q*t)*np.exp(-t*k) for q, k in ((523, 9), (1187, 12), (1931, 16), (2740, 20)))*.22, .7, room, .2)
    for i in range(3):
        d = 1.0+i*.25; t = T(d); base = (92, 74, 118)[i]; p = TAU*np.cumsum(base*(1+.22*np.sin(np.pi*t/d)+.10*flt(nz(d), None, 28)*4))/SR; v = sum(np.sin(p*k+r.uniform(0, 6))*sum(g*np.exp(-((base*k-c)/w)**2) for c, w, g in ((520, 170, 1), (1050, 260, .6), (2400, 420, .22))) for k in range(1, 40)); v = np.tanh(v*(1.6+flt(nz(d), None, 60)*3))*1.; sv(f'moan{i}', (v+flt(nz(d), 500, 2600)*.35)*np.sin(np.pi*(t/d)**.7)**1.2, .55, room, .35)
    t = T(2.6); p = TAU*np.cumsum(np.interp(t, [0, .3, 1.4, 2.6], [70, 165, 120, 48])*(1+.12*flt(nz(2.6), None, 34)*4))/SR; roar = np.tanh(sum(np.sin(p*k*q_+k)/k**.6 for k in range(1, 22) for q_ in (1, 1.012, .985))*.6+flt(nz(2.6), 200, 2400)*1.4)*np.sin(np.pi*(t/2.6)**.6); sv('roar', flt(roar, 50, 3800), .95, CAVE, .45); d = 3.2; sv('scream', sum((choir(n, d, 'a', .10, 1.2, 5)[:, 0]) for n in (57, 58, 63, 64, 69, 70))+flt(nz(d), 1800, 5200)*env(int(d*SR), .1, 0, 1, 1.2)*.10, .85, CAVE, .5)
    sv('bell', tolling(45, 7.), .8, HALL, .5, 4); t = T(1.6); sv('unlock', sum(np.sin(TAU*f(n)*t)*np.exp(-np.maximum(0, t-i*.13)*2.4)*(t > i*.13) for i, n in enumerate((50, 57, 62, 65, 69)))*np.minimum(1, t*80), .5, HALL, .8); t = T(.12); sv('tap', (np.sin(TAU*420*t)+.5*np.sin(TAU*1130*t))*np.exp(-t*60)+flt(nz(.12), 600, 4000)*np.exp(-t*120)*.5, .35, q=2); t = T(1.1); sv('sheep', np.tanh(sum(np.sin(TAU*np.cumsum(310*(1+.05*np.sin(TAU*9*t)))/SR*k)*np.exp(-((310*k-900)/600)**2) for k in range(1, 12)))*np.sin(np.pi*(t/1.1)**.6)*(1+.4*np.sin(TAU*9*t)), .35, q=2)
    # beds that loop
    def bed(n, x, lv): m = int(1.5*SR); y = x[:-m].copy(); w = np.linspace(0, 1, m); w = w.reshape(-1, 1) if x.ndim == 2 else w; y[:m] = y[:m]*np.sqrt(w)+x[-m:]*np.sqrt(1-w); y *= lv/np.sqrt((y**2).mean()); write(n, np.tanh(y), 3)
    d = 17.5; t = T(d); gust = np.stack([np.interp(t, np.linspace(0, d, 16), r.uniform(.25, 1, 16)) for _ in range(2)], 1); wn = np.stack([flt(nz(d), 120, 620) for _ in range(2)], 1); wh = np.stack([sosfilt(butter(2, [520, 760], 'bp', fs=SR, output='sos'), nz(d)) for _ in range(2)], 1); bed('wind', wn*gust+wh*gust**3*.35, .09); bird = np.zeros(int(d*SR))
    for _ in range(15): i = int(r.uniform(0, d-1.2)*SR); f0 = r.uniform(2300, 4200); [bird.__setitem__(slice(i+k*3600, i+k*3600+2600), bird[i+k*3600:i+k*3600+2600]+np.sin(TAU*np.cumsum(np.linspace(f0, f0*r.uniform(.8, 1.3), 2600))/SR)*np.hanning(2600)*r.uniform(.2, .8)) for k in range(int(r.integers(2, 6)))]
    ck = crack(d, 9, 2800)*.0; cr = np.sin(TAU*4300*t)*(np.sin(TAU*17*t) > .3)*(np.sin(TAU*.43*t) > .55); bed('dusk', wn*gust*.6+np.stack([bird*.10+flt(cr, 3000)*.012, np.roll(bird, 900)*.07+flt(cr, 3000)*.02], 1), .07); bed('blaze', np.stack([flt(nz(d), 60, 480)*(.7+.3*gust[:, i])+crack(d, 46, 700)*2.4 for i in (0, 1)], 1), .16)
print(sorted((f_, os.path.getsize(OUT+f_)//1024) for f_ in os.listdir(OUT) if f_.endswith('.ogg')))
