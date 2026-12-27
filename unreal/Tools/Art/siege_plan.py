"""The siege as a plan: who stands where, where help comes from, where the people run, where the waves come from. Out of the same list the game is built from.   python3 siege_plan.py OUT.jpg"""
import os, sys, math, json, io, contextlib; import numpy as np, cv2; from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); os.environ['STATE'] = 'taken'; sys.argv = ['village_walk.py']
walk = os.path.join(HERE, 'village_walk.py'); G = {'__file__': walk, '__name__': 'walk'}
with contextlib.redirect_stdout(io.StringIO()): exec(compile(open(walk).read(), walk, 'exec'), G)
S = 2; T, X0, Y0, C = G['T'], G['X0'], G['Y0'], G['C']; far, lab, home, free = G['far'], G['lab'], G['home'], G['free']; h, w = far.shape; TOP = 96; LOW = 340
base = np.zeros((h, w, 3), 'u1'); base[:] = (20, 19, 18); base[(lab == home)] = (52, 50, 46); base[far <= 38] = (38, 36, 34); base[far <= 0] = (92, 78, 60); base = cv2.resize(base, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC); im = Image.new('RGB', (w * S, h * S + TOP + LOW), (14, 13, 12)); im.paste(Image.fromarray(base), (0, TOP)); d = ImageDraw.Draw(im, 'RGBA'); P = lambda p: ((p[0] - X0) / C * S, (p[1] - Y0) / C * S + TOP)
f = lambda s, b='': ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % b, s); COL = {0: (214, 208, 196), 1: (236, 178, 84), 4: (128, 186, 226), 2: (226, 116, 92), 3: (150, 206, 132)}; NAME = {0: 'The road in', 1: 'The square', 4: 'The lane', 2: "The smith's door", 3: "The merchant's corner"}
def arrow(a, b, c, wd=4, dash=0):
    (x0, y0), (x1, y1) = a, b; L = math.hypot(x1 - x0, y1 - y0); u = ((x1 - x0) / L, (y1 - y0) / L); n = max(1, int(L / dash)) if dash else 1
    for i in range(n):
        if dash and i % 2: continue
        s, e = i / n * (L - 14), (i + 1) / n * (L - 14); d.line([x0 + u[0] * s, y0 + u[1] * s, x0 + u[0] * e, y0 + u[1] * e], fill=c, width=wd)
    d.polygon([(x1, y1), (x1 - u[0] * 20 - u[1] * 9, y1 - u[1] * 20 + u[0] * 9), (x1 - u[0] * 20 + u[1] * 9, y1 - u[1] * 20 - u[0] * 9)], fill=c)
for q in T['fronts']:
    c = COL[q['group']]; x, y = P(q['heart']); r = q['reach'] / C * S; d.ellipse([x - r, y - r * .72, x + r, y + r * .72], outline=c + (150,), width=3, fill=c + (20,))
for q in T['fronts']:
    c = COL[q['group']]; run = [P(p) for p in q.get('run', [])]
    if run: d.line(run, fill=(240, 236, 224, 150), width=3, joint='curve')
for q in T['fronts']:
    c = COL[q['group']]
    for k in dict.fromkeys(q.get('answer_gates', [])):
        a, b = P(T['gates'][k]), P(q['heart']); o = {1: -14, 4: 12, 2: 26, 3: 0}[q['group']]; arrow((a[0], a[1] + o), (b[0], b[1] + o * .5), c + (205,), 4, 16)
g = f(20, '-Bold')
for p in T['posts']:
    x, y = P(p); c = COL[p[4]]; m = p[5]; d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=c + (255,) if m != 2 else (0, 0, 0, 0), outline=(12, 11, 10) if m != 2 else c, width=3)
    if m == 1: a = math.radians(p[3]); d.line([x, y, x + math.cos(a) * 26, y + math.sin(a) * 26], fill=c, width=6)
x, y = P(T['threshold']); d.rectangle([x - 34, y - 9, x + 34, y + 9], fill=(250, 226, 150)); d.text((x - 50, y - 38), 'the door', font=f(18), fill=(250, 226, 150))
for i, p in enumerate(T['gates'][:3]): x, y = P(p); d.polygon([(x, y - 17), (x + 16, y + 12), (x - 16, y + 12)], fill=(200, 64, 54), outline=(12, 11, 10)); d.text((x - 6, y - 12), str(i + 1), font=f(17, '-Bold'), fill=(255, 240, 232))
x, y = P(T['leader']); d.polygon([(x, y - 20), (x + 20, y), (x, y + 20), (x - 20, y)], fill=(160, 92, 214), outline=(12, 11, 10)); x, y = P(T['wake']); d.text((x - 34, y + 14), 'he wakes', font=f(18), fill=(214, 208, 196)); d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(214, 208, 196))
d.text((26, 18), 'The siege of Greyhaven', font=f(38, '-Bold'), fill=(236, 230, 216)); d.text((28, 64), 'Proposal in review. Drawn from the same list the game is built from. West is left; nothing of the approved village is changed.', font=f(18), fill=(160, 154, 144))
N = lambda k: sum(p[4] == k for p in T['posts']); Y = h * S + TOP + 22
for i, k in enumerate((0, 1, 4, 2, 3)):
    q = next(v for v in T['fronts'] if v['group'] == k); y = Y + i * 38; d.ellipse([30, y + 2, 52, y + 24], fill=COL[k]); d.text((66, y), NAME[k], font=f(21, '-Bold'), fill=COL[k]); d.text((380, y + 1), '%d at their posts%s' % (N(k), ', then %d who come to help' % q['answer'] if q.get('answer') else ''), font=f(19), fill=(214, 208, 196))
y = Y + 5 * 38 + 6; d.text((30, y), 'Then the tavern: 21 in three waves of 4, 7 and 10 through the red marks, never more than 6 at once. Two in three go for the door.', font=f(19), fill=(214, 208, 196)); d.text((30, y + 32), 'Then their leader, from the violet mark. At half his strength he calls two. Near his end he goes for the door himself.', font=f(19), fill=(214, 208, 196)); d.text((30, y + 64), 'White lines: the way the smith and the merchant run once their place is free.   Hollow rings: they lie among the dead and get up.   A short bar: breaking something in.', font=f(17), fill=(160, 154, 144))
im.save(out, quality=92); print(im.size)
