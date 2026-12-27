"""Rain, wind and the smithy, made from scratch: no recordings are used.   python3 place_sounds.py [name ...]"""
import numpy as np, wave, os, sys
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100; TAU = 2*np.pi; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../SourceArt/Audio/'); os.makedirs(OUT, exist_ok=True); r = np.random.default_rng(12)
def band(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, 'hp', fs=SR, output='sos'), x, axis=0)
    if hi: x = sosfilt(butter(o, min(hi, SR*.45), 'lp', fs=SR, output='sos'), x, axis=0)
    return x
def loop(n, lo=None, hi=None, o=2): x = r.normal(0, 1, (n*2, 2)); x = band(x, lo, hi, o)[n//2:n//2+n+SR]; k = np.linspace(0, 1, SR)[:, None]; y = x[:n].copy(); y[:SR] = y[:SR]*np.sqrt(k)+x[n:n+SR]*np.sqrt(1-k); return y/np.sqrt((y**2).mean())
def swell(n, knots, lo, hi): p = r.uniform(lo, hi, knots); t = np.linspace(0, knots, n, endpoint=False); i = t.astype(int); f = t-i; f = f*f*(3-2*f); return (p[i]*(1-f)+p[(i+1) % knots]*f)[:, None]
def scatter(n, count, make, pan=.9): # many small sounds, wrapped round the end so the loop has no seam
    y = np.zeros((n, 2))
    for _ in range(count): s = make(); i = (r.integers(n)+np.arange(len(s))) % n; p = r.uniform(-pan, pan); g = np.sqrt([(1-p)/2, (1+p)/2]); np.add.at(y, i, s[:, None]*g)
    return y
def bank(m, k): return [m() for _ in range(k)]
def write(name, x, db=-20., peak=.92):
    x = np.asarray(x); x = x*10**(db/20)/np.sqrt((x**2).mean()) if db is not None else x/np.abs(x).max()*peak; x = np.where(np.abs(x) > .8, np.sign(x)*(.8+.18*np.tanh((np.abs(x)-.8)/.18)), x); w = wave.open(OUT+name+'.wav', 'wb'); w.setnchannels(1 if x.ndim == 1 else 2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1)*32000).astype('<i2').tobytes()); w.close(); print(name, '%.1f s, peak %.2f' % (len(x)/SR, np.abs(x).max()))
def drop(lo, hi, d=.05, water=.6): # a drop landing: a tick, and the bubble it traps, which rises in pitch
    m = int(d*SR); t = np.arange(m)/SR; f = r.uniform(lo, hi); s = np.sin(TAU*f*(t+3.2*t*t))*np.exp(-t*r.uniform(70, 150)); k = min(m, 90); s[:k] += r.normal(0, 1, k)*np.exp(-np.arange(k)/14.)*(1-water)*2; return s*r.uniform(.15, 1.)**2
def patter(hi=6500): m = int(r.uniform(.002, .007)*SR); return band(r.normal(0, 1, m+40), 700, hi, 1)*np.exp(-np.arange(m+40)/(m*.3))*r.uniform(.1, 1.)**2
def knock(modes, d, bright=0.): t = np.arange(int(d*SR))/SR; s = sum(a*np.sin(TAU*f*t+r.uniform(0, .4))*np.exp(-t*q) for f, a, q in modes); return s+bright*r.normal(0, 1, len(t))*np.exp(-t*900)
want = sys.argv[1:]; do = lambda n: not want or n in want
if do('rain_light'): # single drops can still be heard: on earth, on leaves, on the wooden roof
    n = 26*SR; roof = bank(lambda: knock(((r.uniform(260, 420), .8, 90), (r.uniform(600, 950), .5, 140)), .06, .5)*r.uniform(.1, .8), 60); pt = bank(patter, 300); dr = bank(lambda: drop(900, 3200), 120); g = r.integers
    write('rain_light', loop(n, 900, 7000, 1)*.20*swell(n, 9, .75, 1.15)+loop(n, 200, 900, 1)*.05+scatter(n, 15000, lambda: pt[g(300)])*.75+scatter(n, 1700, lambda: roof[g(60)])*.22+scatter(n, 900, lambda: dr[g(120)])*.25, -25)
if do('rain_heavy'):
    n = 28*SR; pt = bank(lambda: patter(5200), 300); roof = bank(lambda: knock(((r.uniform(180, 340), .9, 70), (r.uniform(500, 800), .5, 120)), .07, .6)*r.uniform(.2, 1.), 80); g = r.integers; sw = swell(n, 11, .72, 1.18)
    write('rain_heavy', (loop(n, 500, 6200, 1)*.62+loop(n, 110, 700, 1)*.34)*sw+scatter(n, 34000, lambda: pt[g(300)])*.8+scatter(n, 7000, lambda: roof[g(80)])*.20, -21)
if do('drips'): # after rain: a few places that keep letting go, each with its own beat
    n = 24*SR; y = loop(n, 1200, 5000, 1)*.006
    for _ in range(9):
        every = r.uniform(.55, 2.6); f = r.uniform(520, 1900); p = r.uniform(-.9, .9); at = r.uniform(0, every); lv = r.uniform(.25, 1.)
        while at < 24: s = drop(f*.93, f*1.08, .09, .85)*2*lv; i = (int(at*SR)+np.arange(len(s))) % n; np.add.at(y, i, s[:, None]*np.sqrt([(1-p)/2, (1+p)/2])); at += every*r.uniform(.8, 1.25)
    h = np.exp(-np.arange(int(.35*SR))/(.07*SR))[:, None]*r.normal(0, 1, (int(.35*SR), 2)); h /= np.sqrt((h**2).sum(0)); w = np.stack([fftconvolve(np.r_[y[:, c], y[:, c]], h[:, c])[n:2*n] for c in (0, 1)], 1); write('drips', y+.16*w, None, .5)
if do('gusts'): # wind pushing through a narrow place, and the timber answering
    n = 30*SR; y = np.zeros((n, 2))
    for lo, hi, g_, k in ((60, 240, 1., 13), (240, 620, .55, 17), (620, 1500, .22, 21)): y += loop(n, lo, hi, 2)*g_*swell(n, k, .15, 1.)**1.6
    creak = lambda: (lambda t: np.sin(TAU*np.cumsum(r.uniform(150, 230)*(1+.25*np.sin(TAU*1.3*t)))/SR)*(np.mod(t*r.uniform(38, 60), 1) < .22)*np.hanning(len(t)))(np.arange(int(r.uniform(.5, 1.1)*SR))/SR)
    write('gusts', y+band(scatter(n, 6, creak), 180, 1600)*.35, -21)
if do('forge'): # coals: a low roar with a crackle in it
    n = 20*SR; pop = bank(lambda: patter(7000)*r.uniform(.2, 2.), 200); write('forge', loop(n, 70, 420, 1)*.9*swell(n, 15, .7, 1.2)+loop(n, 420, 2400, 1)*.16*swell(n, 19, .5, 1.2)+scatter(n, 420, lambda: pop[r.integers(200)], .5)*1.3, -23)
for i in range(3):
    if do('hammer%d' % i): f = (1480, 1390, 1555)[i]; m = [(f*k*r.uniform(.995, 1.005), a, q) for k, a, q in ((1, .8, 9), (1.51, .5, 13), (2.32, .55, 17), (2.98, .3, 24), (4.13, .28, 34), (5.6, .15, 50))]; s = knock(m, .9, 1.2)+.9*np.r_[knock(((170, 1., 45), (310, .6, 60)), .3), np.zeros(int(.6*SR))][:int(.9*SR)]; write('hammer%d' % i, s*np.minimum(1, np.arange(len(s))/40.), None, .8)
if do('bellows'): t = np.arange(int(1.5*SR))/SR; e = np.sin(np.pi*np.clip(t/1.35, 0, 1))**1.3; s = band(r.normal(0, 1, len(t)), 180, 1500, 1)*e+.25*np.sin(TAU*np.cumsum(120+40*e)/SR)*(np.mod(t*34, 1) < .2)*np.exp(-((t-.15)/.12)**2); write('bellows', s, None, .6)
if do('quench'): t = np.arange(int(2.6*SR))/SR; s = band(r.normal(0, 1, len(t)), 1100, 9000, 1)*np.exp(-t*1.9)*np.minimum(1, t*60)*(1+.5*band(r.normal(0, 1, len(t)), None, 30, 1)*18); b = np.zeros(len(t)); [np.add.at(b, np.clip(int(a*SR)+np.arange(2200), 0, len(t)-1), drop(300, 900, .05, .9)[:2200]) for a in r.exponential(.5, 60)]; write('quench', s+b*.8, None, .7)
for n, f in (('coin', (3900, 5200, 6900)), ):
    if do(n): a = knock([(q*r.uniform(.98, 1.02), .6, 22+i*8) for i, q in enumerate(f)], .5, .5); y = np.zeros(int(.8*SR)); [np.add.at(y, int(t*SR)+np.arange(len(a)), a*g) for t, g in ((0, 1.), (.07, .6), (.16, .75), (.23, .3))]; write(n, y, None, .45)
if do('wood'): write('wood', knock(((190, 1., 28), (410, .6, 45), (730, .3, 70)), .35, .7), None, .6)
if do('bucket'): t = np.arange(int(1.7*SR))/SR; s = np.r_[knock(((230, 1., 20), (520, .5, 40)), .4, .5), np.zeros(int(1.3*SR))][:len(t)]*.7; [np.add.at(s, np.clip(int(a*SR)+np.arange(2200), 0, len(t)-1), drop(260, 800, .05, .9)[:2200]*1.4) for a in .3+r.gamma(2., .16, 90)]; s += band(r.normal(0, 1, len(t)), 500, 4500, 1)*np.exp(-((t-.55)/.22)**2)*.35; write('bucket', s, None, .6)
if do('cloth'): t = np.arange(int(.5*SR))/SR; write('cloth', band(r.normal(0, 1, len(t)), 900, 6000, 1)*np.sin(np.pi*t/.5)**2*(1+.6*np.sin(TAU*17*t)), None, .35)
for i in range(2): # a besom over wet stones: a rush of small twigs, louder in the middle of the stroke
    if do('sweep%d' % i): d_ = (.62, .74)[i]; t = np.arange(int(d_*SR))/SR; e = np.sin(np.pi*np.clip(t/d_, 0, 1))**1.6; twigs = np.zeros(len(t)); [np.add.at(twigs, np.clip(int(a*SR)+np.arange(260), 0, len(t)-1), r.normal(0, 1, 260)*np.exp(-np.arange(260)/60.)*r.uniform(.1, 1.)) for a in r.beta(2.2, 2.2, 420)*d_]; write('sweep%d' % i, band(r.normal(0, 1, len(t)), 1300, 6200, 1)*e*.8+band(twigs, 700, 5200, 1)*.9, None, .4)
if do('mug'): write('mug', knock(((310, 1., 34), (640, .7, 52), (1290, .35, 80), (170, .6, 30)), .28, .6), None, .5)
