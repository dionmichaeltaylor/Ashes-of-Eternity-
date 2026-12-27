"""Can everyone get where they have to? Reads the level's own lists through the import script's own code, stands a man of 38 cm radius on every spot, and draws where he can walk.
   [STATE=taken] python3 village_walk.py [OUT.png]"""
import json, math, sys, os, numpy as np, cv2; HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE+'/../../SourceArt/World/Lane/'; J = lambda n: json.load(open(D+n+'.json'))
src = open(HERE+'/../setup_project.py').read(); ns = {'math': math}; exec(src[src.index('def add_more'):src.index('def indoors')], ns); L = J('layout'); ns['add_more'](L, J('more')); ns['add_village'](L, J('village')); STATE = os.environ.get('STATE', 'back'); L['solid'] += L['states'][STATE]['solid']; print('Greyhaven', dict(taken='under attack', back='set free')[STATE]); T = J('story'); L['solid'] += [[-900, 200, 200, 50, 4000, 1200, 0], [2900, 200, 200, 50, 4000, 1200, 0], [1000, -1000, 200, 4200, 50, 1200, 0], [1000, 1500, 200, 4200, 50, 1200, 0]]
C = 4.; X0, Y0, W, H = -950, -1050, 3950, 2650; x, y = np.meshgrid(X0+np.arange(int(W/C))*C, Y0+np.arange(int(H/C))*C); far = np.full(x.shape, 1e6)
for sx, sy, sz, l, d, h, a in L['solid']: c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); u, v = np.abs((x-sx)*c+(y-sy)*s)-l/2, np.abs((y-sy)*c-(x-sx)*s)-d/2; far = np.minimum(far, np.hypot(np.maximum(u, 0), np.maximum(v, 0))+np.minimum(np.maximum(u, v), 0))
free = (far > 38).astype(np.uint8); n, lab = cv2.connectedComponents(free, connectivity=4); at = lambda p: (int(round((p[1]-Y0)/C)), int(round((p[0]-X0)/C))); home = lab[at(T['wake'])]; bad = 0
# Left out: places right up against their work, reached by standing beside them. They were so before the square was made.
who = {'wakes': T['wake'], 'leader': T['leader'], 'start': L['start'], 'arena': L['arena'], **{'post %d' % i: p for i, p in enumerate(T['posts'])}, **{'arm '+a['kind']: a['at'] for a in T['arms']}, **{'film %d' % i: p for i, p in enumerate(L['film'])}, **{'spot '+k: v for k, v in L['spots'].items() if k not in ('seat', 'sweep', 'rope', 'strike', 'porch', 'bellows', 'work', 'merchant', 'well', 'smith', 'anvil', 'shelter')}}
if STATE == 'taken': who = {k: p for k, p in who.items() if 'film' not in k and k != 'spot door'}; L['film'] = [] # the door is barred, and those films are of the village set free
for k, p in who.items():
    j = at(p); ok = lab[j] == home and free[j]; bad += not ok; print('%-16s %6.1f %6.1f  %4d cm to the nearest solid %s' % (k, p[0]/100, p[1]/100, far[j], '' if ok else '<-- NOT REACHED'))
for name, line in (('film', L['film']), ('stroll', [L['spots']['stroll%d' % i] for i in range(7)])):
    for a, b in zip(line, line[1:]): near = min(far[at([a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t])] for t in np.linspace(0, 1, 60)); print(name, 'leg', [round(q/100, 1) for q in a[:2]], '->', [round(q/100, 1) for q in b[:2]], 'nearest solid', int(near), 'cm', '' if near > 38 else '<-- BLOCKED'); bad += near <= 38
back = (lab == home) & (y > 1240) & (x > 90) & (x < 2860); print('ground open behind the southern houses:', round(float(back.sum())*C*C/1e4, 1), 'square metres'); print('faults:', bad)
if len(sys.argv) > 1:
    im = np.zeros((*x.shape, 3), np.uint8); im[:] = (40, 36, 34); im[lab == home] = (92, 120, 96); im[(free == 1) & (lab != home)] = (60, 50, 120); im[far <= 0] = (90, 130, 170)
    for k, p in who.items(): j = at(p); cv2.circle(im, (j[1], j[0]), 5, (60, 220, 250) if 'film' in k else (80, 80, 255) if 'post' in k or 'lead' in k else (250, 220, 120), -1, cv2.LINE_AA)
    cv2.imwrite(sys.argv[1], im)
