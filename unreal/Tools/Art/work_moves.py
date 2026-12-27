"""Work done by hand, keyed here and not recorded: hammering at an anvil, tending a stall. On the knight's skeleton, 30 pictures a second, looping.
   python3 work_moves.py [Hammer|Tend|Warm|Sweep|Drink]   (SMITH=/home/claude/keeper for Sweep, labourer for Drink: each grips by his own hand)     Everything is said in metres, as he stands: x to his left, -y in front of him, z up."""
from convert import *; from motion import body, between
A = lambda *v: np.array(v, float); GRIP = json.load(open(os.environ.get('SMITH', '/home/claude/smith')+'/grip.json')); norm1 = lambda v: v/np.linalg.norm(v)
def rx(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def frame(a, b): a = norm1(A(*a)); b = A(*b); b = norm1(b-a*(a@b)); return np.stack([a, b, np.cross(a, b)], 1)
def curve(keys, n, sharp=()): # smooth through the keys and round the end; blows arrive at full speed
    ks = sorted(keys); T = np.array([k[0] for k in ks], float); V = np.array([np.ravel(k[1]) for k in ks], float); m = len(ks); out = np.zeros((n, V.shape[1])); tan = np.zeros_like(V)
    for i in range(m): a, b = (i-1) % m, (i+1) % m; dt = ((T[b]-T[i]) % n or n)+((T[i]-T[a]) % n or n); tan[i] = 0 if T[i] in sharp else (V[b]-V[a])/dt
    for f in range(n):
        i = np.searchsorted(T, f, 'right')-1; j = (i+1) % m; t0 = T[i]; L = (T[j]-t0) % n or n; u = ((f-t0) % n)/L
        if ks[j][0] in sharp: h = u**2.2; out[f] = V[i]*(1-h)+V[j]*h; continue
        h00, h10, h01, h11 = 2*u**3-3*u*u+1, u**3-2*u*u+u, -2*u**3+3*u*u, u**3-u*u; out[f] = h00*V[i]+h10*L*(tan[i] if ks[i][0] not in sharp else 0)+h01*V[j]+h11*L*tan[j]
    return out
def ortho(m): u, _, v = np.linalg.svd(m.reshape(3, 3)); return u@np.diag([1, 1, np.linalg.det(u@v)])@v
class Man:
    def __init__(s):
        s.arm, s.ob = body('Knight'); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o is not s.arm]; centimetres(s.arm); s.B = s.arm.data.bones; s.rest = {b.name: np.array(b.matrix_local) for b in s.B}; s.p0 = {k: m[:3, 3]/100 for k, m in s.rest.items()}; s.order = sorted([b.name for b in s.B], key=lambda b: len(s.B[b].parent_recursive))
        s.hold = {k: frame(GRIP['axis'][k], (s.p0['hand_'+k]-s.p0['lowerarm_'+k])) for k in 'lr'}; s.palm = {k: A(*GRIP['palm'][k]) for k in 'lr'}
    def pose(s, k): # k: pelvis offset, bend, twist, look (down, left), hands (palm place, handle way, knuckle way, elbow way), feet
        G, X = {}, {}; R = {}; bd = k['bend']; tw = k['twist']; P = s.p0; R['pelvis'] = rz(tw*.25)@rx(bd*.25)
        for b, w in (('spine_01', .5), ('spine_02', .75), ('spine_03', 1.)): R[b] = rz(tw*w)@rx(bd*w)
        for c in ('clavicle_l', 'clavicle_r'): R[c] = R['spine_03']@ry(k.get('shrug', 0)*(1 if c[-1] == 'r' else -1)*(c[-1] == 'r'))
        R['neck_01'] = rz(tw*.6+k['look'][1]*.4)@rx(bd*.7+k['look'][0]*.45); R['head'] = rz(tw*.3+k['look'][1])@rx(bd*.35+k['look'][0])
        for b in s.order:
            p = s.B[b].parent; X[b] = (P[b]+(k['hip'] if b == 'pelvis' else 0)) if not p or b == 'pelvis' else X[p.name]+R.get(p.name, G.get(p.name))@(P[b]-P[p.name]); 
            if b in R: G[b] = R[b]; continue
            G[b] = G[p.name] if p else np.eye(3)
            if b.startswith('upperarm'):
                sd = b[-1]; pl, hd, kn, el = k['hand'][sd]; Rh = frame(hd, kn)@s.hold[sd].T; W = A(*pl)-Rh@s.palm[sd]; s.limb(G, X, R, 'upperarm_'+sd, 'lowerarm_'+sd, 'hand_'+sd, W, A(*el)); R['hand_'+sd] = Rh
            if b.startswith('thigh'): sd = b[-1]; W, yaw = k['foot'][sd]; s.limb(G, X, R, 'thigh_'+sd, 'calf_'+sd, 'foot_'+sd, A(*W), A(.10*(1 if sd == 'l' else -1), -1, 0)); R['foot_'+sd] = rz(yaw)
            if b in R: G[b] = R[b]
        return G, X
    def limb(s, G, X, R, a, b, c, W, el):
        P = s.p0; l1, l2 = np.linalg.norm(P[b]-P[a]), np.linalg.norm(P[c]-P[b]); d = W-X[a]; D = np.linalg.norm(d); s.reach = max(getattr(s, 'reach', 0), D/(l1+l2)); s.each = getattr(s, 'each', {}); s.each[a] = max(s.each.get(a, 0), round(float(D/(l1+l2)), 2)); D = min(D, (l1+l2)*.995); u = norm1(d); e = norm1(el-u*(u@el)); x = (l1*l1-l2*l2+D*D)/(2*D); y = math.sqrt(max(l1*l1-x*x, 0)); m = X[a]+u*x+e*y; w = X[a]+u*D
        R[a] = between(P[b]-P[a], m-X[a]); R[b] = between(P[c]-P[b], w-m); 
        # the forearm carries half of the wrist's turn: left out, a small thing at this distance
def write(name, n, at, SM):
    m = Man(); arm = m.arm; S = bpy.context.scene; S.render.fps = 30; S.frame_start, S.frame_end = 0, n; arm.data.pose_position = 'POSE'; act = bpy.data.actions.new(name); arm.animation_data_create(); arm.animation_data.action = act; prev = {}
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    trace = []
    for f in range(n+1):
        k = at(f % n); G, X = m.pose(k); trace.append((X['hand_r'], X['hand_l'], X['head'], G['hand_r']))
        for b in m.order:
            r0 = m.rest[b][:3, :3]; p = m.B[b].parent; Gp = G[p.name]@m.rest[p.name][:3, :3] if p else np.eye(3); L = m.rest[p.name][:3, :3].T@r0 if p else r0; q = mathutils.Matrix(((Gp@L).T@(G[b]@r0)).tolist()).to_quaternion(); q = -q if b in prev and prev[b].dot(q) < 0 else q; prev[b] = q; pb = arm.pose.bones[b]; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f)
        pb = arm.pose.bones['pelvis']; pb.location = mathutils.Vector((m.rest['pelvis'][:3, :3].T@(k['hip']*100)).tolist()); pb.keyframe_insert('location', frame=f)
    O = SA+'Characters/Residents/Anims/'; os.makedirs(O, exist_ok=True); os.environ.get('SEE') and bpy.ops.wm.save_as_mainfile(filepath=f'/tmp/en/A_Res_{name}.blend'); fbx([arm], O+f'A_Res_{name}.fbx', True); print(name, n, 'frames; arms and legs reach up to %.2f of their length' % m.reach, m.each); return m, trace
breath = lambda f, n, k=2: math.sin(f/n*k*2*math.pi)
def hammer():
    n = 126; HITS = (24, 58, 72); SM = None # two full blows and a tap; then he turns the iron and looks at it
    # his right: palm, the way the handle runs, the way the face of the hammer looks
    up1 = (A(-.33, -.16, 1.50), frame((.05, .55, .83), (.10, -.83, .55))); on = (A(-.222, -.472, .945), frame((.93, -.20, -.10), (-.08, -.12, -1.))); low = (A(-.30, -.36, 1.02), frame((.80, -.35, .30), (.30, -.10, -.95)))
    K = [(0, low), (15, up1), (24, on), (28, (on[0]+A(-.01, .02, .05), frame((.92, -.18, .16), (.16, -.10, -.98)))), (47, up1), (58, on), (62, (on[0]+A(-.01, .02, .09), frame((.90, -.18, .30), (.30, -.10, -.94)))), (72, on), (77, (on[0]+A(-.01, .02, .04), frame((.92, -.18, .12), (.14, -.10, -.98)))), (96, low), (112, low)]
    P = curve([(f, k[0]) for f, k in K], n, HITS); Q = curve([(f, k[1]) for f, k in K], n, HITS); bend = curve([(0, 13), (15, 6), (24, 19), (28, 17), (47, 5), (58, 20), (62, 17), (72, 18), (77, 17), (96, 21), (112, 18)], n, HITS)[:, 0]; tw = curve([(0, -4), (15, -20), (24, 7), (28, 5), (47, -21), (58, 8), (62, 3), (72, 6), (96, 9), (112, 4)], n, HITS)[:, 0]; dip = curve([(0, -.03), (15, -.012), (24, -.055), (28, -.05), (47, -.010), (58, -.058), (62, -.045), (72, -.052), (96, -.045), (112, -.04)], n, HITS)[:, 0]
    roll = curve([(0, 0), (78, 0), (90, 62), (104, 62), (118, 0)], n)[:, 0]; near = curve([(0, 0), (78, 0), (92, 1), (106, 1), (119, 0)], n)[:, 0]
    def at(f):
        lp = A(.415, -.44, .945)+near[f]*A(-.10, .05, .13); ld = norm1(A(0, -.52, .848)+near[f]*A(0, .02, .16)-lp); lk = rot_about(ld, roll[f])@norm1(np.cross(ld, A(0, 0, 1))*-1)
        return dict(hip=A(.012*math.sin(f/n*2*math.pi), .012, dip[f]-.01), bend=bend[f]+7+.6*breath(f, n, 3), twist=tw[f], look=(13-9*near[f], 6+6*near[f]), shrug=6*max(0, -tw[f]/20), hand=dict(r=(P[f], Q[f].reshape(3, 3)[:, 0], Q[f].reshape(3, 3)[:, 1], (-1., .45, -.55)), l=(lp, ld, lk, (.8, .55, -.7))), foot=dict(l=((.150, -.10, m0['foot_l'][2]), 12), r=((-.185, .16, m0['foot_r'][2]), -24)))
    return n, at
def rot_about(a, d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3)+s*K+(1-c)*K@K
def tend():
    n = 270; top = .955 # an old man at his counter: leans on it, sets something straight, looks up the lane
    R = curve([(0, (-.27, -.30, top+.055)), (40, (-.27, -.30, top+.055)), (62, (-.08, -.40, top+.13)), (78, (-.05, -.44, top+.09)), (92, (-.07, -.42, top+.17)), (112, (.06, -.42, top+.17)), (126, (.08, -.43, top+.09)), (140, (.06, -.40, top+.13)), (168, (-.26, -.31, top+.055)), (230, (-.27, -.30, top+.055))], n); L = curve([(0, (.27, -.31, top+.055)), (180, (.27, -.31, top+.055)), (200, (.17, -.27, top+.20)), (222, (.16, -.25, top+.23)), (246, (.27, -.31, top+.055))], n); look = curve([(0, (8, -28)), (30, (10, -24)), (56, (34, 0)), (130, (34, 6)), (158, (12, 14)), (196, (6, 30)), (236, (8, 0))], n); bend = curve([(0, 15), (56, 19), (130, 20), (170, 14), (236, 12)], n)[:, 0]; sway = curve([(0, .03), (90, -.02), (180, .035), (240, 0)], n)[:, 0]
    def at(f): return dict(hip=A(sway[f], .02, -.018), bend=bend[f]+.9*breath(f, n, 3), twist=4*math.sin(f/n*2*math.pi), look=tuple(look[f]), hand=dict(r=(R[f], (.75, -.65, .05), (.35, -.55, -.75), (-1., .5, -.3)), l=(L[f], (-.75, -.65, .05), (-.35, -.55, -.75), (1., .5, -.3))), foot=dict(l=((.125, -.04, m0['foot_l'][2]), 14), r=((-.135, .05, m0['foot_r'][2]), -16)))
    return n, at
def warm():
    n = 210; hold = curve([(0, (0, 0, 0)), (60, (0, -.05, .02)), (120, (0, .02, -.02)), (170, (0, -.03, .03))], n); rub = lambda f: .022*math.sin(f/n*2*math.pi*12)*(1 if 70 < f < 140 else 0)*math.sin(max(0, min(1, (f-70)/70))*math.pi) # hands held out to a fire, rubbed together, held out again
    def at(f): o = hold[f]; j = math.sin(max(0, min(1, (f-55)/100))*math.pi)**1.5; return dict(hip=A(.02*math.sin(f/n*2*math.pi), .015, -.02), bend=9+1*breath(f, n, 3), twist=0, look=(16+4*j, 5*math.sin(f/n*2*math.pi)), hand=dict(r=(A(-.13+.085*j, -.34+rub(f), 1.10)+o, (.55-.2*j, .15, .82), (.25, -.92, .1), (-1., .3, -.7)), l=(A(.13-.085*j, -.34-rub(f), 1.10)+o, (-.55+.2*j, .15, .82), (-.25, -.92, .1), (1., .3, -.7))), foot=dict(l=((.12, 0, m0['foot_l'][2]), 12), r=((-.13, .03, m0['foot_r'][2]), -12)))
    return n, at
def sweep(): # three strokes to her left, the besom lifted back between them, and a look at what is left
    n = 156; S_ = ((0, 26, 44), (44, 70, 88), (88, 114, 132)); K = []
    for j, (a, b, c) in enumerate(S_): fwd = -.46-.04*j; K += [(a, (-.30, fwd+.05, .09)), (a+6, (-.27, fwd-.01, .005)), (b-6, (.20, fwd-.08, .005)), (b, (.27, fwd-.05, .08)), ((b+c)//2+3, (.0, fwd+.02, .15))]
    K += [(134, (-.22, -.45, .02)), (150, (-.27, -.43, .03))]; br = curve(K, n); tw = curve([(0, -13), (26, 12), (44, -13), (70, 13), (88, -12), (114, 12), (134, -8)], n)[:, 0]; look = curve([(0, (24, -10)), (26, (25, 12)), (44, (24, -10)), (70, (25, 12)), (88, (24, -10)), (114, (22, 12)), (138, (6, 22))], n)
    def at(f):
        B_ = br[f]; top = A(.115+.05*math.sin(math.radians(tw[f]*4)), -.250, 1.215-.02*abs(tw[f])/13); d = norm1(B_-top); lo = B_-d*1.06; hi = lo-d*.28 # the besom is held 1.06 from its tip in the right hand, and .28 above that in the left
        return dict(hip=A(-.02+.0025*tw[f], .02, -.030), bend=19+.5*breath(f, n, 3), twist=tw[f], look=tuple(look[f]), hand=dict(r=(lo, -d, (.28, -.80, -.50), (-1., .35, -.55)), l=(hi, -d, (-.55, -.80, -.05), (1., .30, -.60))), foot=dict(l=((.115, .035, m0['foot_l'][2]), 12), r=((-.125, -.025, m0['foot_r'][2]), -10))) # close together: a long skirt hides no lunge
    return n, at
def drink(): # on the bench, elbows on the boards: he talks to nobody, looks up the lane, takes a mouthful and puts it down again
    n = 330; sit = .555-m0['pelvis'][2]; board = .768; top = m0['head']+A(0, 0, sit); rest_, mouth = A(-.17, -.42, board+.055), top+A(-.035, -.215, .012)
    P = curve([(0, rest_), (112, rest_), (134, (-.13, -.34, board+.22)), (150, mouth+A(0, -.01, -.03)), (160, mouth), (182, mouth), (200, (-.14, -.35, board+.20)), (222, rest_), (300, rest_)], n); up = curve([(0, (0, 0, 1)), (112, (0, 0, 1)), (150, (0, .30, .95)), (164, (0, .72, .69)), (180, (0, .78, .62)), (200, (0, .15, 1)), (222, (0, 0, 1)), (300, (0, 0, 1))], n); kn = curve([(0, (.30, -.95, 0)), (112, (.30, -.95, 0)), (150, (.62, -.55, .30)), (182, (.66, -.45, .45)), (222, (.30, -.95, 0)), (300, (.30, -.95, 0))], n)
    look = curve([(0, (14, -4)), (40, (8, -30)), (92, (10, -26)), (128, (15, 0)), (160, (-7, 0)), (182, (-10, 0)), (206, (12, 0)), (240, (16, 8)), (280, (7, 26)), (312, (10, 18))], n); bend = curve([(0, 19), (110, 18), (160, 10), (182, 9), (222, 18), (300, 20)], n)[:, 0]
    def at(f): return dict(hip=A(.006*math.sin(f/n*2*math.pi), .02, sit), bend=bend[f]+.7*breath(f, n, 4), twist=3*math.sin(f/n*2*math.pi+1), look=tuple(look[f]), hand=dict(r=(P[f], up[f], kn[f], (-1., .55, -.75)), l=(A(.13, -.37, board+.035), (-.80, -.55, .05), (-.52, -.80, -.25), (1., .5, -.75))), foot=dict(l=((.165, -.47, m0['foot_l'][2]), 14), r=((-.150, -.36, m0['foot_r'][2]), -10)))
    return n, at
if __name__ == '__main__':
    m0 = Man().p0
    for nm, fn in (('Hammer', hammer), ('Tend', tend), ('Warm', warm), ('Sweep', sweep), ('Drink', drink)):
        if sys.argv[1:] and nm not in sys.argv[1:]: continue
        n, at = fn(); m, tr = write(nm, n, at, None)
        if nm == 'Hammer':
            for f in (24, 58, 72): k = at(f); G, X = m.pose(k); o = {}; [o.__setitem__(d, (X['hand_'+d]+G['hand_'+d]@m.palm[d], G['hand_'+d]@A(*GRIP['axis'][d]), G['hand_'+d]@norm1((lambda a, v: v-a*(a@v))(A(*GRIP['axis'][d]), m.p0['hand_'+d]-m.p0['lowerarm_'+d])))) for d in 'lr']; print(f, 'face of the hammer', (o['r'][0]+o['r'][1]*.235+o['r'][2]*.072).round(3), 'iron from', (o['l'][0]+o['l'][1]*.43).round(3), 'to', (o['l'][0]+o['l'][1]*.62).round(3))
