"""The menu theme, played by recorded instruments.   python3 theme.py VSCO_DIR OUT_DIR
Recordings: Versilian Studios Chamber Orchestra 2 Community Edition (CC0) and the Fluid R3 set (MIT) for the choir and the lute.
Written for this game: a rising fifth that never quite gets home, and falls back through the flat second."""
import numpy as np, soundfile as sf, glob, os, re, sys, subprocess, mido, tempfile
from scipy.signal import resample_poly, butter, sosfilt, fftconvolve
VS, OUT = sys.argv[1:3]; SR = 44100; r = np.random.default_rng(4); N0 = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11); f = lambda n: 440*2**((n-69)/12)
def flt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, 'hp', fs=SR, output='sos'), x, axis=0)
    if hi: x = sosfilt(butter(o, hi, 'lp', fs=SR, output='sos'), x, axis=0)
    return x
def pitch(x, guess): # the true pitch of a recording, near one of the octaves its name allows
    m = x.mean(1) if x.ndim > 1 else x; a = np.argmax(np.abs(m) > .25*np.abs(m).max()); m = m[a+SR//4:a+SR//4+2**17]; m = np.pad(m, (0, max(0, 2**17-len(m)))); S = np.abs(np.fft.rfft(m*np.hanning(len(m)), 2**19)); fr = SR/2**19; best = None; pk = lambda g: S[max(1, int(g/fr)-1):int(g/fr)+3].max()
    for k in (-24, -12, 0, 12, 24):
        for c in np.arange(-60, 61, 4): g = f(guess+k+c/100); sc = -1e9 if not 18 < g < 2600 else sum(pk(g*h)/h**.35 for h in range(1, 9) if g*h < SR/2.2)-.8*sum(pk(g*(h-.5)) for h in range(1, 5)); best = max(best, (sc, guess+k+c/100)) if best else (sc, guess+k+c/100)
    return best[1]
class Inst:
    def __init__(s, d, layer=None, oct_=None):
        s.S = {}; vote = []; L = []
        for p in sorted(glob.glob(f'{VS}/{d}/*.wav')):
            b = os.path.basename(p); m = re.search(r'_([A-G]#?)(-?\d)(?=[_.])', b); v = re.search(r'_(v\d|pp|p|mf|mp|f|ff)(?=[_.])', b)
            if not m or (layer and v and v.group(1) not in layer): continue
            L.append((p, N0[m.group(1)[0]]+('#' in m.group(1))+12*(int(m.group(2))+1)))
        for p, n in L[::max(1, len(L)//8)]: x, _ = sf.read(p); vote.append(round((pitch(x, n)-n)/12)*12)
        s.o = max(set(vote), key=vote.count) if oct_ is None else oct_
        for p, n in L:
            x, _ = sf.read(p); q = pitch(x, n+s.o); q = q if abs(q-n-s.o) < .7 else n+s.o; m = np.abs(x).max(1); a = max(0, np.argmax(m > .03*m.max())-int(.004*SR)); x = x[a:]; s.S.setdefault(n+s.o, (x/np.sqrt((x[:SR*3]**2).mean()+1e-9)*.12, q))
        print(d, 'octave', s.o, 'range', min(s.S), max(s.S), len(s.S))
    def play(s, n, d, a=.05, rl=.5, vib=0.):
        k = min(s.S, key=lambda q: abs(q-n)+(.3 if q > n else 0)); x, q = s.S[k]; rt = 2**((n-q)/12); m = int((d+rl)*SR); t = np.arange(m)*rt
        if t[-1] > len(x)-SR*.6: # a long note: the held part comes round again, faded across itself
            e = len(x)-int(SR*.7); b = int(e*.35); w = int(SR*.6); y = x.copy()
            while len(y) < t[-1]+10: j = len(y) if len(y) != len(x) else e; g = np.linspace(0, 1, w)[:, None]; y = np.concatenate([y[:j-w], y[j-w:j]*np.sqrt(1-g)+x[b:b+w]*np.sqrt(g), x[b+w:e]])
            x = y
        i = t.astype(int); u = (t-i)[:, None]; y = x[i]*(1-u)+x[i+1]*u; e = np.ones(m); A = int(a*SR); R = int(rl*SR); e[:A] = np.sin(np.linspace(0, np.pi/2, A))**2; e[-R:] *= np.cos(np.linspace(0, np.pi/2, R))**2; return y*e[:, None]
def soundfont(prog, notes, sec): # notes: (time, length, pitch, how hard)
    mf = mido.MidiFile(ticks_per_beat=960); t = mido.MidiTrack(); mf.tracks.append(t); t.append(mido.MetaMessage('set_tempo', tempo=1000000)); t.append(mido.Message('program_change', program=prog)); ev = [(a, 1, n, v) for a, d, n, v in notes]+[(a+d, 0, n, 0) for a, d, n, v in notes]; ev.sort(key=lambda e: (e[0], e[1])); p = 0
    for a, on, n, v in ev: t.append(mido.Message('note_on' if on else 'note_off', note=n, velocity=int(v), time=int(round((a-p)*960)))); p = a
    d = tempfile.mkdtemp(); mf.save(d+'/a.mid'); subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '.7', '-r', str(SR), '-F', d+'/a.wav', '/usr/share/sounds/sf2/FluidR3_GM.sf2', d+'/a.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); x, _ = sf.read(d+'/a.wav'); x = np.concatenate([x, np.zeros((max(0, int(sec*SR)-len(x)), 2))]); return x
def hall(sec, bright, dark, seed): # early reflections off stone, then the long tail, which loses its brightness as it goes
    q = np.random.default_rng(seed); t = np.arange(int(sec*SR))/SR; h = np.zeros((len(t), 2)); 
    for a, b, g in ((90, 700, 1.), (700, 2600, .8), (2600, bright, .42)): n = q.normal(0, 1, (len(t), 2)); h += flt(n, a, b, 2)*np.exp(-t*6.9/(sec*{90: 1., 700: .78, 2600: .42}[a]))[:, None]*g
    h *= (1-np.exp(-t*28))[:, None]; [h.__setitem__((int(q.uniform(.011, .085)*SR), int(q.integers(2))), q.uniform(-1, 1)*7*dark) for _ in range(26)]; return h/np.sqrt((h**2).sum(0))
BAR = 3*60/63; BARS = 42; LEN = BAR*BARS; n_ = int(LEN*SR); at = lambda bar, beat=0.: (bar+beat/3)*BAR
dry = np.zeros((n_, 2)); near = np.zeros((n_, 2)); far = np.zeros((n_, 2))
def put(x, t, g, pan=0., rv=.35, fr=.0):
    L, R = np.cos((pan+1)*np.pi/4)*1.414, np.sin((pan+1)*np.pi/4)*1.414; mid = x.mean(1, keepdims=True); x = (mid+(x-mid)*.8)*[L, R]; i = (int(max(0, t)*SR)+np.arange(len(x))) % n_; dr = 1-fr; np.add.at(dry, i, x*g*dr); np.add.at(near, i, x*g*rv); np.add.at(far, i, x*g*fr)
def swell(x, a, b, c=None): t = np.linspace(0, 1, len(x)); return x*np.interp(t, [0, .5, 1] if c is not None else [0, 1], [a, b, c] if c is not None else [a, b])[:, None]
VC, VA, VN, CB = Inst('Strings/Cello Section/susvib', ('v1',)), Inst('Strings/Viola Section/susvib', ('v1',)), Inst('Strings/Violin Section/susVib', ('v1',)), Inst('Strings/Solo Contrabass/SusVib', ('v1',)); VCf, VNf, VAf = Inst('Strings/Cello Section/susvib', ('v3', 'v2')), Inst('Strings/Violin Section/susVib', ('v2', 'v3')), Inst('Strings/Viola Section/susvib', ('v2',)); SV = Inst('Strings/Solo Violin/Arco Vib', ('p',)); HN, TB, TU = Inst('Brass/F Horn/sus', ('v1',)), Inst('Brass/Tenor Trombone/sus', ('v1',)), Inst('Brass/Tuba/sus', ('v1',)); HP = Inst('Strings/Harp')
D2, A2, D3, F3, G3, A3, B3, C4, D4, E4, F4, G4, A4, B4, C5, C5s, D5, Eb4, E5, F5 = 38, 45, 50, 53, 55, 57, 58, 60, 62, 64, 65, 67, 69, 70, 72, 73, 74, 63, 76, 77
A_ = [(0, 2, D4), (2, 1, A4), (3, 1.5, B4), (4.5, .5, A4), (5, 1, G4), (6, 2, F4), (8, 1, E4), (9, 3, D4), (12, 2, F4), (14, 1, C5), (15, 1.5, D5), (16.5, .5, C5), (17, 1, A4), (18, 1, B4), (19, 1, G4), (20, 1, Eb4), (21, 3, D4)]
B_ = [(0, 2, A4), (2, 1, D5), (3, 1.5, E5), (4.5, .5, F5), (5, 1, D5), (6, 2, C5), (8, 1, A4), (9, 3, B4), (12, 1, G4), (13, 1, B4), (14, 1, D5), (15, 2, C5s), (17, 1, A4), (18, 1, B4), (19, 1, G4), (20, 1, Eb4), (21, 3, D4)]
HA = [(D2, (D3, F3, A3)), (43, (D3, G3, B3)), (34, (D3, F3, B3)), (45, (D3, E4-12, A3)), (41, (C4-12, F3, A3)), (34, (D3, F3, B3)), (39, (Eb4-12, G3, B3)), (D2, (D3, F3, A3))]
HB = [(D2, (D3, F3, A3)), (34, (D3, F3, B3)), (41, (C4-12, F3, A3)), (43, (D3, G3, B3)), (39, (Eb4-12, G3, B3)), (45, (C5s-24, E4-12, A3)), (39, (Eb4-12, G3, B3)), (D2, (D3, F3, A3))]
# ---- who plays when.  0-3 the bell and the empty hall; 4-11 the lute alone; 12-19 the cellos; 20-27 the monks; 28-37 everyone; 38-41 what is left
def pads(b0, H, g, who, shape=(1, 1)):
    for i, (bs, ch) in enumerate(H):
        k = g*np.interp(i/len(H), [0, 1], shape); t = at(b0+i); d = BAR*1.04
        if 'b' in who: put(CB.play(bs if bs >= 34 else bs+12, d, .25, .7), t, k*.62, .25, .3)
        if 'c' in who: put(VC.play(ch[0], d, .5, .9), t, k*.40, .35, .5)
        if 'v' in who: put(VA.play(ch[1], d, .55, .9), t, k*.34, .1, .5); put(VA.play(ch[2], d, .6, .9), t+.02, k*.32, -.1, .5)
        if 'n' in who: put(VN.play(ch[2]+12 if ch[2]+12 >= 62 else ch[2]+24, d, .7, 1.), t, k*.20, -.45, .6)
def harp(b0, H, g, up=0):
    for i, (bs, ch) in enumerate(H):
        c = sorted({bs+12, *ch, ch[0]+12, ch[1]+12}); pat = [0, 1, 2, 3, 4, 3] if i % 2 == 0 else [0, 2, 3, 4, 3, 1]
        for j, q in enumerate(pat): put(HP.play(c[min(q, len(c)-1)]+up, 2.6, .002, 1.2), at(b0+i, j*.5)+r.normal(0, .010), g*(.50 if j == 0 else .34)*r.uniform(.85, 1.1), -.35, .45)
for b0 in (0, 4, 8): put(CB.play(D2, BAR*4.1, 1.2, 1.6), at(b0), .30, .2, .4)
for b0 in (36, 39): put(CB.play(D2, BAR*3.2, .8, 1.8), at(b0), .36, .2, .4)
# the lute: courses of two strings, never quite together, plucked by a person
lute = []; lo = []
def pluck_(t, n, v, d=2.2): lute.append((max(0, t+r.normal(0, .009)), d, n, v)); lo.append((max(0, t+.013+abs(r.normal(0, .005))), d, n, v*.62))
for rep, b0 in ((0, 4),):
    for b, d, n in A_: pluck_(at(b0, b), n, 88+6*(d > 1), 1.2+d); (d >= 2 and pluck_(at(b0, b+1.5), n-5 if n in (D4, A4) else n-3, 46))
    for i, (bs, ch) in enumerate(HA): pluck_(at(b0+i), bs+12 if bs < 40 else bs, 74, 3.4); pluck_(at(b0+i, 1), ch[1], 52); pluck_(at(b0+i, 1.5), ch[2], 48); pluck_(at(b0+i, 2.5), ch[1], 44)
for b, n, v in ((0, D3, 62), (1.5, A3, 50), (3, D4, 54), (6, Eb4, 50), (7, D4, 46), (9, A3, 44)): pluck_(at(38.6, b), n, v, 3.5)
for k, (l, g, pn) in enumerate(((lute, .95, -.12), (lo, .75, .10))): x = soundfont(24, l, LEN+6); x = flt(x, 85, 6800); x *= (1 if k == 0 else 2**0); put(x, 0, 1.7*g, pn, .42)
# the cellos take it
pads(12, HA, .62, 'bv', (.7, 1.)); harp(12, HA, .62)
for b, d, n in A_: put(swell(VCf.play(n-12, d*BAR/3*1.06, .10 if d < 1.5 else .16, .35), .8, 1.12, .85), at(12, b)+r.normal(0, .012), .74, .30, .42)
for b, d, n in A_[8:]: put(swell(SV.play(n, d*BAR/3*1.05, .18, .4), .7, 1., .8), at(12, b), .24, -.30, .7)
# the monks: one line and its fifth, moving together as they did before harmony
CH = [(0, 1, D3), (1, 1, F3), (2, 1, G3), (3, 2, A3), (5, 1, G3), (6, 1, F3), (7, 1, E4-12), (8, 1, C4-12), (9, 3, D3), (12, 1, D3), (13, 1, F3), (14, 1, A3), (15, 2, B3), (17, 1, A3), (18, 1, G3), (19, 1, F3), (20, 1, Eb4-12), (21, 3, D3)]
men = [(at(20, b)+r.uniform(0, .03), d*BAR/3*1.02, n, 84) for b, d, n in CH]; fifth = [(t+.015, d, n+7 if n != Eb4-12 else n+7, 70) for t, d, n, v in men]; low = [(t, d, n-12, 74) for t, d, n, v in men]
_fl = {}
def flat(prog, n): # how far below its name this voice sings, in cents; the recordings of the low men sag
    if (prog, n) not in _fl: x = soundfont(prog, [(0, 4, n, 80)], 5).mean(1)[SR//2:SR*4]; S = np.abs(np.fft.rfft(x*np.hanning(len(x)), 2**19))**2; fr = SR/2**19; w = c_ = 0.; [None for _ in ()]; hs = [(h, S[int(f(n)*h*.955/fr):int(f(n)*h*1.045/fr)]) for h in (1, 2, 3, 4)]; w = sum(a.sum() for _, a in hs); _fl[prog, n] = sum((1200*np.log2(np.arange(int(f(n)*h*.955/fr), int(f(n)*h*.955/fr)+len(a))*fr/(f(n)*h))*a).sum() for h, a in hs)/w
    return _fl[prog, n]
def sung(prog, notes, sec): # each pitch on its own, put right, then together
    y = np.zeros((int(sec*SR)+SR, 2))
    for n in sorted({q[2] for q in notes}): x = soundfont(prog, [q for q in notes if q[2] == n], sec); k = 2**(-flat(prog, n)/1200); L_ = []; [None for _ in ()]; y += np.stack([sum_(x[:, i], k, [q for q in notes if q[2] == n], len(y)) for i in (0, 1)], 1)
    return y[:int(sec*SR)]
def sum_(x, k, notes, m): # pitch is corrected within each note, so its place in time does not move
    o = np.zeros(m); st = sorted(q[0] for q in notes)
    for i, a in enumerate(st): p = int(a*SR); e = int((st[i+1] if i+1 < len(st) else a+30)*SR); e = min(e, len(x)); u = p+np.arange(e-p)*k; ok = u < len(x)-1; o[p:p+ok.sum()] += np.interp(u[ok], np.arange(p, e+2)[:len(x[p:e+2])], x[p:e+2])
    return o
def voices(notes, g, pan, fr, prog=52, lo=110, hi=3600): x = sung(prog, notes, LEN+6); y = np.zeros_like(x); print('cents', {k[1]: round(v) for k, v in _fl.items()}); [y.__iadd__(np.roll(np.stack([np.interp(np.arange(len(x))*c, np.arange(len(x)), x[:, i]) for i in (0, 1)], 1), int(s_*SR), 0)*[1-.3*p, 1+.3*p]) for c, s_, p in ((1., 0, 0), (1.0000011, .021, 1), (.9999990, .034, -1))]; put(flt(y/2, lo, hi), 0, g, pan, .5, fr)
voices(men, .95, .15, .55); voices(fifth, .62, -.2, .6); voices(low, .55, .3, .55, 53, 60, 1800)
pads(20, HA, .46, 'b', (1, 1)); [put(HN.play(n, BAR*2.05, .5, 1.2), at(b), .22, -.55, .8) for b, n in ((24, A3), (26, G3), (27, A3))]
# everyone
W = [(28, HB, .92, (.9, 1.05)), ]; pads(28, HB, .95, 'bcvn', (.85, 1.12)); harp(28, HB, .66, 0)
for b, d, n in B_:
    x = at(28, b)+r.normal(0, .008); q = np.interp(b, [0, 8, 14, 18, 24], [.85, .95, 1.12, 1.15, .8]); put(swell(VNf.play(n, d*BAR/3*1.05, .12, .35), .85, 1.1, .85), x, .54*q, -.40, .5); put(swell(VNf.play(n+12, d*BAR/3*1.05, .16, .35), .85, 1.05, .8), x+.012, .20*q, -.55, .6); put(VAf.play(n-12 if n-12 >= 48 else n, d*BAR/3*1.05, .12, .35), x+.008, .34*q, .05, .5); put(VCf.play(n-12, d*BAR/3*1.05, .12, .35), x, .34*q, .38, .45)
for i, (bs, ch) in enumerate(HB): k = np.interp(i, [0, 4, 6, 7], [.65, 1., 1.05, .7]); put(HN.play(ch[1], BAR*1.03, .30, .8), at(28+i), .34*k, -.6, .6); put(HN.play(ch[2], BAR*1.03, .32, .8), at(28+i), .30*k, -.5, .6); put(TB.play(ch[0] if ch[0] < 52 else ch[0]-12, BAR*1.03, .25, .8), at(28+i), .30*k, .55, .55); put(TU.play(bs, BAR*1.03, .22, .8), at(28+i), .30*k, .5, .5)
wom = [(at(28, i*3)+.05, BAR*1.0, n, 80) for i, n in enumerate((A4, B4, C5, B4, G4, A4, B4, A4))]+[(at(28, i*3)+.05, BAR*1.0, n, 72) for i, n in enumerate((D5, D5, F5-0, D5, Eb4+12, E5, Eb4+12, D5))]; wm = [(at(28+i), BAR*1.0, ch[0], 78) for i, (bs, ch) in enumerate(HB)]+[(at(28+i), BAR*1.0, ch[2], 74) for i, (bs, ch) in enumerate(HB)]
voices(wom, .70, -.1, .6, 52, 240, 5200); voices(wm, .62, .2, .55)
# what is left: one violin, the women's voices thinning out, the lute under it
for b, d, n in ((0, 2, D4), (2, 1, A4), (3, 2, B4), (5, 1, A4), (6, 1, G4), (7, 2, Eb4), (9, 5, D4)): put(swell(SV.play(n, d*BAR/3*1.06, .22, .7), .8, 1., .5), at(36, b), .40, -.18, .75)
voices([(at(36), BAR*2, A4, 66), (at(38), BAR*3, D4, 58), (at(36), BAR*2, D4, 60)], .45, 0, .75)
pads(36, [(D2, (D3, F3, A3)), (39, (Eb4-12, G3, B3)), (D2, (D3, F3, A3))], .42, 'v', (1, .5))
# drums and bells
bd = sorted(glob.glob(f'{VS}/VSCO 1 Percussion/drums/bass/*_p_*.wav')+glob.glob(f'{VS}/VSCO 1 Percussion/drums/bass/*_mp_*.wav')+glob.glob(f'{VS}/VSCO 1 Percussion/drums/bass/*_pp_*.wav')); tm = sorted(glob.glob(f'{VS}/Percussion/Timpani/Timpani1_Hit_v1*.wav')); rl = sorted(glob.glob(f'{VS}/Percussion/Timpani/Rolls/Timpani1_Roll_v3*.wav')); rd = lambda p: (lambda x: x/np.abs(x).max()*.5)(sf.read(p)[0])
for b in range(20, 28): put(rd(bd[b % len(bd)]), at(b), .50, 0, .7, .3); (b % 2) and put(rd(bd[(b+1) % len(bd)]), at(b, 2), .26, .1, .7, .3)
for b in range(28, 36): put(rd(bd[b % len(bd)]), at(b), .72, 0, .6, .2); (b < 35) and put(rd(tm[b % len(tm)]), at(b, 2.5 if b % 2 else 2), .20, .3, .6, .2)
x = rd(rl[0]); m = int(BAR*1.0*SR); x = x[:m] if len(x) >= m else np.pad(x, ((0, m-len(x)), (0, 0))); put(x*np.linspace(0, 1, m)[:, None]**2, at(27), .34, .3, .6, .2)
def bell(n, d=11.): t = np.arange(int(d*SR))/SR; y = sum(a*np.sin(2*np.pi*f(n)*k*t+r.uniform(0, 6))*np.exp(-t*q)*(1+.10*np.sin(2*np.pi*w*t+k)) for k, a, q, w in ((.5, .60, .26, .5), (1, .9, .42, .9), (1.183, .75, .62, 1.3), (1.506, .34, .95, .7), (2., .62, 1.05, 1.7), (2.514, .28, 1.7, 2.1), (2.662, .20, 1.9, 1.1), (3.011, .20, 2.4, 1.), (4.166, .13, 3.6, 1.), (5.43, .07, 5., .8))); k = flt(r.normal(0, 1, len(t)), 700, 3200)*np.exp(-t*70)*.25; y = (y+k)*np.minimum(1, t*700)*np.minimum(1, (d-t)*2); return np.stack([y, np.roll(y, 23)], 1)*.12
for b, n, g in ((0, 50, .85), (2, 50, .50), (11.4, 50, .34), (19.6, 45, .40), (28, 50, .46), (36, 50, .80), (39, 45, .5)): put(bell(n), at(b), g, .35, .4, .8)
org = Inst('Keys/Organ/Quiet') if False else None
def wrap(x, h): y = np.stack([fftconvolve(np.concatenate([x[:, i]]*2), h[:, i])[n_:2*n_] for i in (0, 1)], 1); return y
mix = dry+wrap(near, hall(2.9, 6200, 1., 1))*.85+wrap(far, hall(6.2, 3200, .4, 2))*1.05
two = np.concatenate([mix, mix]); two = flt(two, 30); low_ = flt(two, None, 180, 1); two = two-low_*.10; air = flt(two, 2400, None, 1); two = two+air*.55; mix = two[n_:]
e = np.sqrt(np.convolve(np.pad((mix**2).mean(1), SR//2, mode='wrap'), np.ones(SR)/SR, 'same')[SR//2:-SR//2]+1e-9); g = (e/np.median(e))**-.22; mix = mix*g[:, None]; mix *= 10**(-18.5/20)/np.sqrt((mix**2).mean()); mix = np.tanh(mix*1.1)/1.1; print('length', LEN, 'peak', np.abs(mix).max(), 'seam', np.abs(mix[0]-mix[-1]).max()); sf.write(OUT+'/menu.wav', mix, SR, subtype='PCM_16'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', OUT+'/menu.wav', '-c:a', 'libvorbis', '-q:a', '6', OUT+'/menu.ogg'], check=True)
