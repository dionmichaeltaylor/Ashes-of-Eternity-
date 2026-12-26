"""How he holds the sword and the bow, posed from the very numbers in Weapons/AOEStaffMoves.cpp and AOEStaffComponent.cpp. A check outside Unreal: the arms are solved here by other code, so it shows the intent, not the result.
   SMITH=/home/claude/vessel python3 arms_see.py OUT.jpg [Move:key ...]"""
import sys, os, re, json, math, subprocess; OUT = sys.argv[1]; JOBS = sys.argv[2:]; sys.argv = sys.argv[:1]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import numpy as np
import work_moves as W; W.fbx = lambda *a, **k: None; os.environ['SEE'] = '1'
src = open(HERE+'/../../Source/AshesOfEternity/Weapons/AOEStaffMoves.cpp').read(); V = r'FVector\(([-\d., ]+)\)'
MV = {m[1]: [[float(q[1])]+[[float(x) for x in q[k].split(',')] for k in (2, 3)]+[float(q[k]) for k in (4, 5, 6)] for q in re.finditer(r'\{ ([\d.]+)f, '+V+', '+V+r', ([-\d.]+)f, ([-\d.]+)f, ([-\d.]+)f \}', m[2])] for m in re.finditer(r'\{ TEXT\("(\w+)"\), [\d.]+f, [\d.]+f, [^\n]*\n\s*\{\n(.*?)\n\s*\} \}', src, re.S)}
for n, k in re.findall(r'static const FAOEStaffKey (Sword|Bow) = (.*?);', src): q = re.search(V+', '+V, k); MV['Rest'+n] = [[0., [float(x) for x in q[1].split(',')], [float(x) for x in q[2].split(',')], 0., 0., 0.]]
F = np.diag([1., -1, 1]); n1 = W.norm1; A = W.A; m0 = W.Man().p0; ARMS = {}; poses = []
def at_(job):
    name, key = job.split(':'); K = MV[name]; i = int(key); k = K[i]; bow = 'Bow' in name or name in ('Shoot', 'ShootFull', 'DrawCharge'); mid = np.array(k[1]); d = n1(np.array(k[2])); draw = k[3] if bow else 0.
    if bow: X = n1(A(1, 0, 0)-d*d[0])
    else: a, b = K[max(i-1, 0)], K[min(i+1, len(K)-1)]; tip = lambda q: np.array(q[1])+n1(np.array(q[2]))*78; g = tip(b)-tip(a); g = g-d*(g@d); X = n1(g) if np.linalg.norm(g) > 4 else n1(A(0, 0, -1)-d*-d[2])
    M = np.stack([X, np.cross(d, X), d], 1); put = lambda p, R: [(F@R@F).tolist(), (F@np.asarray(p, float)/100).tolist()]; L = [['SM_Bow' if bow else 'SM_Sword', *put(mid, M)]]
    way = lambda v: F@np.array(v, float); sh = lambda s, p: n1(p-m0['upperarm_'+s]); r = F@mid/100; hd = {}; low = lambda s: (F@A(42*(1 if s == 'l' else -1), 8, 92)/100, (0, 0, 1), (0, -.2, -1), (.5*(1 if s == 'l' else -1), .8, -.3))
    if bow:
        nock = mid+M@A(0, -15-48*draw, 0); hd['l'] = (r, way(d), sh('l', r), way((.65, -.20, -.85))); rr = F@(nock+A(-1.5, -2, 0))/100; hd['r'] = (rr, way(d), n1(rr-m0['upperarm_r']+A(0, -.4, 0)), way((-.80, -.65, .15))) if draw > .05 else low('r')
        ends = [mid+M@A(0, -15, s*64) for s in (1, -1)]; L += [['string', (F@e/100).tolist(), (F@nock/100).tolist()] for e in ends]
        if draw > .05: w = n1(mid+M@A(0, 0, 3)-nock); u = n1(A(0, 0, 1)-w*w[2]); L.append(['SM_Arrow', *put(nock+w*39, np.stack([u, np.cross(w, u), w], 1))])
    else: l = F@(mid-d*11)/100; hd['r'] = (r, way(d), sh('r', r), way((-.75, -.35, -.75))); hd['l'] = (l, way(d), sh('l', l), way((.85, -.20, -.65))) if k[3] > .5 else low('l')
    return dict(hip=A(0, -.42*k[5]*.6, -.03-abs(k[5])*.2), bend=math.degrees(k[5])+4, twist=math.degrees(k[4]), look=(4, -math.degrees(k[4])*.6), hand=hd, foot=dict(l=((.17, -.16, m0['foot_l'][2]), 16), r=((-.17, .20, m0['foot_r'][2]), -34))), L
for i, j in enumerate(JOBS): p, ARMS[i] = at_(j); poses.append(p)
W.write('ArmsSee', len(JOBS), lambda f: poses[min(f, len(JOBS)-1)], None); json.dump(ARMS, open('/tmp/en/arms_see.json', 'w'))
