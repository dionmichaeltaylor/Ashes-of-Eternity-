"""Signs for the spell buttons, drawn as light. The game gives each its school's colour.   python3 spell_icons.py"""
import numpy as np, cv2, math, os
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../crypt/art/'); r = np.random.default_rng(3); TAU = math.tau; S = 768; N = 256
def st(im, P, w0, w1=None, v=1.): # a brush stroke, thick to thin
    P = np.asarray(P, float); w1 = w0 if w1 is None else w1; t = np.linspace(0, len(P)-1, 140); q = np.stack([np.interp(t, range(len(P)), P[:, i]) for i in (0, 1)], 1); q = np.stack([np.convolve(np.pad(q[:, i], 6, mode='edge'), np.ones(13)/13, 'valid') for i in (0, 1)], 1)
    for i, p in enumerate(q): f = i/139; w = (w0*(1-f)+w1*f); cv2.circle(im, (int((p[0]*.5+.5)*S*8), int((p[1]*.5+.5)*S*8)), int(max(1, w*S*4)), v, -1, cv2.LINE_AA, 3)
ar = lambda R, a, b, n=24, c=(0, 0), sy=1.: [(c[0]+math.cos(t)*R, c[1]+math.sin(t)*R*sy) for t in np.linspace(a, b, n)]
def zig(a, b, k, amp): return [(a[0]+(b[0]-a[0])*t+(r.uniform(-1, 1)*amp if 0 < i < k else 0), a[1]+(b[1]-a[1])*t+(r.uniform(-1, 1)*amp if 0 < i < k else 0)) for i, t in enumerate(np.linspace(0, 1, k+1))]
def raw(im, P, w, v=1.): cv2.polylines(im, [np.int32([[(x*.5+.5)*S*8, (y*.5+.5)*S*8] for x, y in P])], False, v, int(w*S), cv2.LINE_AA, 3)
def save(n, im, dust=1.):
    im = np.clip(im, 0, 1); y, x = np.mgrid[0:S, 0:S]/(S/2)-1; g = cv2.resize(r.random((S//6, S//6)).astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC); g2 = cv2.resize(r.random((S//40, S//40)).astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC); core = cv2.GaussianBlur(im, (0, 0), 1.2)*(.62+.35*g+.25*g2); glow = cv2.GaussianBlur(im, (0, 0), 16)*.55+cv2.GaussianBlur(im, (0, 0), 48)*.5; v = core*.95+glow*(.7+.5*g2); edge = np.clip(1.12-np.hypot(x, y), 0, .25)/.25; v = cv2.resize((v*edge).astype(np.float32), (N, N), interpolation=cv2.INTER_AREA); c = np.clip(np.stack([v]*3, -1), 0, 1); al = np.clip(v*1.25+.10, 0, 1); cv2.imwrite(A+f'ui_s_{n}.png', (np.dstack([c**.8, al])*255).astype(np.uint8)); open(A+f'ui_s_{n}.png.import', 'w').write(open(A+'ui_i_fire.png.import').read().replace('ui_i_fire.png', f'ui_s_{n}.png'))
Z = lambda: np.zeros((S, S), np.float32)
im = Z(); [st(im, ar(R, -.35+k*.1, 2.5+k*.1, c=(-.42, -.40)), .02, .085-k*.012) for k, R in enumerate((1.02, .78, .54))]; [st(im, [(math.cos(a)*q-.42, math.sin(a)*q-.40) for q in (1.1, 1.22+.1*(i % 2))], .035, .004) for i, a in enumerate(np.linspace(0, 1.9, 8))]; save('flame_arc', im)
def flame(im, x, y, h, w): st(im, [(x, y), (x-w*.5, y-h*.35), (x+w*.35, y-h*.68), (x-w*.05, y-h)], w*.55, .006); st(im, [(x+w*.2, y), (x+w*.7, y-h*.3), (x+w*.4, y-h*.62)], w*.3, .004)
im = Z(); [flame(im, x, .42, h, .24) for x, h in ((-.52, .62), (-.16, 1.0), (.24, .84), (.56, .56))]; st(im, ar(.78, 0, TAU, 60, (0, .48), .30), .022); st(im, ar(.52, .3, 5.6, 50, (0, .48), .28), .014); save('burning_ground', im)
im = Z(); [st(im, ar(R, a, a+3.6, 60, sy=1.05), .012, w) for R, a, w in ((.70, -1.2, .10), (.70, 1.94, .10), (.44, .4, .06))]; st(im, [(0, -.30), (-.13, .02), (0, .16), (.13, .02), (0, -.30)], .045); st(im, [(0, 0), (0, .06)], .12); save('water_veil', im)
im = Z(); st(im, [(-.85, .45), (-.42, .32), (-.10, -.05), (.10, -.46), (.42, -.58), (.66, -.36), (.62, -.10), (.44, -.02), (.34, -.14)], .13, .03); st(im, [(-.85, .66), (-.30, .56), (.10, .24), (.34, .12), (.80, .30)], .07, .012); [cv2.circle(im, (int((x*.5+.5)*S), int((y*.5+.5)*S)), int(q*S), 1., -1, cv2.LINE_AA) for x, y, q in ((.78, -.62, .016), (.60, -.78, .011), (.30, -.82, .014), (.88, -.38, .010))]; save('rushing_tide', im)
im = Z()
for x0, x1, h, q in ((-.80, -.44, .62, .05), (-.40, -.06, 1.02, -.04), (-.02, .36, 1.18, .05), (.40, .78, .74, -.05)): P = np.array([[x0, .58], [x0+.03, .58-h*.7], [(x0+x1)/2+q, .58-h], [x1-.02, .58-h*.72], [x1, .58]]); cv2.fillPoly(im, [np.int32((P*.5+.5)*S*8)], .62, cv2.LINE_AA, 3); raw(im, list(P)+[P[0]], .012); raw(im, [P[2], ((x0+x1)/2-q*.5, .58)], .007, .25)
st(im, [(-.92, .64), (.92, .64)], .035); save('earthen_wall', im)
im = Z(); 
for k in range(5): a = k*TAU/5-.5*math.pi; st(im, [(math.cos(a+t*1.9)*(.86-.72*t), math.sin(a+t*1.9)*(.86-.72*t)) for t in np.linspace(0, 1, 20)], .085, .02); t = .35; p = (math.cos(a+t*1.9)*(.86-.72*t), math.sin(a+t*1.9)*(.86-.72*t)); st(im, [p, (p[0]*1.32+.10*math.sin(a), p[1]*1.32-.10*math.cos(a))], .035, .004)
st(im, ar(.13, 0, TAU, 30), .03); save('root_snare', im)
im = Z(); P = [(-.78, -.46), (-.12, -.20), (.40, -.62), (.70, .02), (.06, .34), (-.46, .66)]
for a, b in zip(P[:-1], P[1:]): raw(im, zig(a, b, 5, .085), .022); raw(im, zig(a, b, 6, .13), .008, .6)
for x, y in P: cv2.circle(im, (int((x*.5+.5)*S), int((y*.5+.5)*S)), int(.042*S), 1., -1, cv2.LINE_AA)
save('chain_spark', im)
im = Z(); [st(im, [(-.90+.08*k, y), (.05+.08*k, y)], .006, .035) for k, y in enumerate((-.42, -.14, .14, .42))]; raw(im, [(.34, -.78), (.02, .02), (.32, .02), (.06, .80), (.72, -.16), (.40, -.16), (.62, -.78), (.34, -.78)], .02); cv2.fillPoly(im, [np.int32((np.array([(.34, -.78), (.02, .02), (.32, .02), (.06, .80), (.72, -.16), (.40, -.16), (.62, -.78)])*.5+.5)*S*8)], .8, cv2.LINE_AA, 3); save('stormstep', im)
im = Z(); st(im, [(0, -.80), (.60, -.56), (.60, .06), (.36, .50), (0, .80), (-.36, .50), (-.60, .06), (-.60, -.56), (0, -.80)], .045); [st(im, [(0, 0), (math.cos(a)*q, math.sin(a)*q)], .075, .002) for a, q in [(k*TAU/8, .50 if k % 2 == 0 else .26) for k in range(8)]]; save('astral_shield', im)
im = Z(); [st(im, [(math.cos(a+t*4.4)*(.92-.72*t), math.sin(a+t*4.4)*(.92-.72*t)*.80) for t in np.linspace(0, 1, 50)], .010, .075) for a in (0, TAU/3, 2*TAU/3)]; im = im*np.clip((np.hypot(*(np.mgrid[0:S, 0:S]/(S/2)-1))-.20)*30, 0, 1).astype(np.float32); st(im, ar(.22, 0, TAU, 40), .024); save('gravity_well', im)
im = Z(); st(im, [(-.30, .50), (-.34, .10), (-.30, -.10)], .10, .085); [st(im, [(-.22+.17*k, .06), (-.20+.17*k, -.52+.10*abs(k-1.2))], .075, .06) for k in range(4)]; st(im, [(-.32, .30), (-.62, -.04), (-.66, -.12)], .075, .055); st(im, [(-.30, .30), (.30, .30)], .20, .19); st(im, [(-.26, .52), (.28, .52)], .15, .15); save('use', im)
v = [cv2.imread(A+f'ui_s_{n}.png') for n in ('flame_arc', 'burning_ground', 'water_veil', 'rushing_tide', 'earthen_wall', 'root_snare', 'chain_spark', 'stormstep', 'astral_shield', 'gravity_well', 'use')]; cv2.imwrite('/tmp/ic.jpg', cv2.resize(np.hstack(v), (1760, 160)))
