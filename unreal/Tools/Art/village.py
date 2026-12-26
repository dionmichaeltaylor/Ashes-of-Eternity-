"""Packet 017, agreed by the owner on 26 December 2026: Greyhaven round its tavern square, on the ground that was already there.
The tavern (tavern.py), five homes, the walls that close what the camera could not follow, the tables, the cobbles; and a list of what moves and what goes. setup_project.py reads the list.
   python3 village.py see OUT samples "x,y,z" [distance]     the whole lane through the game's camera, outside Unreal: never show it as the game
   python3 village.py export                                  writes the meshes and village.json
Where things stand comes from village_plan.py. Metres: x along the road, y to the south. The camera looks from the north-west, so of every house it sees the roof, the north side and the west gable."""
import sys, os, json, math; JOB = sys.argv[1:] or ['none']; sys.argv = ['lane_more.py', 'none']; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lane, village_plan as VP; import numpy as np
smooth, fbm = lane.smooth, lane.fbm
def inside(poly, x, y): # how far inside the outline, in metres; outside it is negative
    x, y = np.asarray(x, float), np.asarray(y, float); q = np.array(poly, float); d = np.full(x.shape, 1e9); into = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(q, np.roll(q, -1, 0)):
        t = np.clip(((x-ax)*(bx-ax)+(y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2), 0, 1); d = np.minimum(d, np.hypot(x-ax-t*(bx-ax), y-ay-t*(by-ay)))
        if ay != by: into ^= ((ay > y) != (by > y)) & (x < (bx-ax)*(y-ay)/(by-ay)+ax)
    return np.where(into, d, -d)
# The square, the side lane behind the merchant, and a trodden corner of the yard with the old graves.
PAVED = [VP.SQUARE, [(14.4, 2.6), (15.1, 4.3), (17.4, 4.7), (23.0, 4.8), (23.0, 2.6), (24.0, 2.4), (24.3, 5.2), (24.0, 6.6), (17.2, 7.2), (15.4, 5.6)], [(1.0, 4.6), (2.9, 5.2), (2.7, 6.9), (1.0, 6.9)]]
def pave(x, y): # laid by hand and never mended: whole in the middle, gone to earth in patches, uneven at the edge
    edge = (fbm(x*.9+3, y*.9, 3)-.5)*1.5; worn = 1-.85*smooth(.57, .70, fbm(x*.50+2, y*.55, 9)); return np.max([smooth(-.20, .45, inside(p, x, y)+edge)*(worn if i == 0 else .35+.65*worn) for i, p in enumerate(PAVED)], axis=0)
lane.PAVE = pave
COT = next(q for q in VP.HOUSES if q[0] == 'Cottage'); MOVED = [COT[1]-float(lane.HOUSE['at'][0]), COT[2]-float(lane.HOUSE['at'][1]), -.02]
G = lane.G; Z = lambda q: G(q[1], q[2]-q[4]/2+.4) if q[2] > 0 else G(q[1], q[2]) # the height of a house's floor
for q in VP.HOUSES: lane.PADS.append((q[1], q[2], q[3]/2-.25, q[4]/2-.25, math.radians(q[7]), (MOVED[2] if q[0] == 'Cottage' else Z(q))-.12))
SOLIDS, LIGHTS, SMOKE = [], [], []

def build(): # after lane.py and lane_more.py have had their turn
    import tavern as t; from tavern import stones, daub, window, slates, cap, stack, rock, tube, box, rot, beam; made = {}
    t.shades(); tav = t.make(); made['SM_L_Tavern'] = tav; SOLIDS.extend(t.SOL); LIGHTS.extend([(*l[:3], dict(window='pane', lantern='porch', door='door', great='great')[l[3]]) for l in t.LAMPS]); SMOKE.extend(t.SMOKES)
    N_, S_, W_, E_ = (0, -1), (0, 1), (-1, 0), (1, 0)
    def home(k, q, seed, tile, base=.70, hole=.205, door=None, chim=(.3, .2), lit=True, lean=False):
        _, x, y, ln, dp, wall, ridge, yaw, _ = q; R = np.random.default_rng(seed); t.R = lane.R = t.M_.R = R; t.M = rot(math.radians(yaw)); z0 = Z(q); t.O_ = np.array([x, y, z0]); P = t.P = t.M_.P = lane.Pile('Home'); t.LAMPS = []; t.SMOKES = []; t.TILE[:] = tile; B, T = t.B, t.T; L, D = ln/2-.35, dp/2-.35
        # field stone below: laid with care where people see it
        stones((-L, -D), (L, -D), -.55, base, N_, [(door-.50, door+.50, -.6, 2.)] if door is not None else []); stones((-L, D), (-L, -D), -.55, base, W_); stones((L, -D), (L, D), -.55, base, E_, big=1.6); stones((L, D), (-L, D), -.55, base, S_, big=1.6)
        s = (ridge-wall-.10)/D; top = lambda p: ridge-.16-np.abs(p[:, 1])*s; ov = .46
        # frame, never quite upright
        lx = R.normal()*.05
        for yy in (-D, D): B((-L-.14, yy, base+.04), (L+.14, yy, base+.03), .20, seg=6); B((-L-.16, yy, wall), (L+.16, yy, wall+.02), .21, seg=6)
        for xx in (-L, L): B((xx, -D-.1, base+.04), (xx, D+.1, base+.04), .20, seg=5); B((xx, -D-.1, wall), (xx, D+.1, wall), .20, seg=5); B((xx, 0, base), (xx+lx, 0, ridge-.35), .18, seg=4); [B((xx, u*(D+ov-.08), wall-ov*s), (xx+(-.30 if xx < 0 else .30), 0, ridge+.02), .17, seg=5) for u in (-1, 1)]
        posts = [-L, -L*.42, L*.18, L]; posts = [p for p in posts if door is None or abs(p-door) > .62]+([door-.55, door+.55] if door is not None else [])
        for p in posts: B((p, -D, base-.02), (p+lx*.6, -D, wall), .18, seg=4)
        for yy in (-D*.5, D*.5): B((-L, yy, base), (-L, yy, wall+(ridge-wall)*.45), .15, seg=3)
        B((-L+.1, -D-.01, base+.12), (-L*.55, -D-.01, wall-.1), .14, seg=2); B((L-.1, -D-.01, base+.12), (L*.55, -D-.01, wall-.1), .14, seg=2); B((-L-.01, -D+.1, base+.12), (-L-.01, -D*.4, wall-.05), .13, seg=2); B((-L-.01, D-.1, base+.12), (-L-.01, D*.4, wall-.05), .13, seg=2)
        daub((-L, -D), (L, -D), base, wall, N_, .03); daub((-L, D), (-L, -D), base, ridge-.1, W_, .03, top); daub((L, -D), (L, D), base, ridge-.1, E_, -.2, top); daub((L, D), (-L, D), base, wall, S_, -.2)
        # openings
        at = [p for p in ((-L*.72, -L*.12, L*.60) if door is not None else (-L*.70, L*.42)) if door is None or abs(p-door) > 1.05]; mid = (base+wall)/2+.08; hh = min(.78, wall-base-.62)
        for i, p in enumerate(at): window((p, -D-.04, mid), N_, .66, hh, shut=True, lit=lit and i == 0, lamp='home' if lit and i == 0 and q[2] > 0 else None)
        window((-L-.04, D*.05-.55, mid), W_, .60, hh, shut=True, lit=lit and door is None); window((-L-.04, -.32 if ridge-wall > 2.2 else -.28, wall+.55), W_, .36, .42, bars=2, shut=False, lit=False)
        if lit and q[2] < 0: LIGHTS.append((*T((L*.25, D+.75, 1.35)), 'home')); box(P, 'Pane', T((L*.25, D+.07, mid)), (.66, .03, hh), t.M)
        if door is not None:
            for i in range(5): box(P, 'Timber', T((door-.36+i*.18, -D-.02, 1.0)), (.172, .05, 1.98+R.normal()*.015), t.M, 2, .003, along=2, rnd=.2+.4*R.random())
            for z in (.42, 1.55): box(P, 'Iron', T((door, -D-.055, z)), (.80, .02, .06), t.M)
            B((door-.55, -D-.02, 2.05), (door+.55, -D-.02, 2.05), .19, seg=2); rock(P, T((door, -D-.42, -.02)), (1.15, .60, .22), .55, t.M, 3, moss=.3, rough=1.2); box(P, 'Glow', T((door+.30, -D+.02, .015)), (.42, .02, .03), t.M)
        # roof, on a ridge that has settled
        for u in (-1, 1): sg = slates((0, 0, ridge), 'x', L+.40, D+ov, ridge, wall-ov*s, u, gaps=hole+(.03 if u > 0 else 0))
        cap((0, 0, ridge), 'x', L+.36, ridge, sg)
        for i in range(int(L*2/.62)): xx = -L+.2+i*.62; [B((xx, u*(D-.1), wall+.02), (xx, u*(D+ov-.05), wall-(ov-.05)*s+.02), .085, seg=1) for u in (-1, 1)] # rafter ends
        stack(chim[0]*L, chim[1]*D, wall-.2, ridge+.55, .36)
        if not lit: t.SMOKES = []
        if lean: # a pent roof on posts, and what is kept under it
            for yy in (-D+.2, D-.5): B((-L-1.35, yy, -.2), (-L-1.35, yy, 1.62), .14, seg=3)
            B((-L-1.35, -D+.05, 1.66), (-L-1.35, D-.35, 1.66), .14, seg=4); [box(P, 'Shake', T((-L-.72, -D+.1+i*.30, 1.98)), (1.75, .31, .032), t.M@rot(R.normal()*.02, .30, R.normal()*.05), 4, .012, along=0, moss=.5*R.random(), rnd=R.random()*.6) for i in range(int((2*D-.4)/.30))]
            for j in range(5): [tube(P, 'Bark', [T((-L-.85+R.normal()*.02, -D+.45+i*.23+(j % 2)*.11, .02+j*.15)), T((-L-.30, -D+.45+i*.23+(j % 2)*.11, .02+j*.15))], [R.uniform(.075, .10)]*2, 7, moss=.2*R.random()) for i in range(int((2*D-1.2)/.23)) if R.random() > .07*j]
            SOLIDS.append((*T((-L-.7, -.1, .8)), 1.5, 2*D-.4, 1.8, math.radians(yaw)))
        SOLIDS.append((*T((0, 0, 1.4)), 2*L+.45, 2*D+.45, 3.6, math.radians(yaw))); LIGHTS.extend(t.LAMPS); SMOKE.extend(t.SMOKES[:1]); made['SM_L_Home'+k] = lane.join(P.done(), 'SM_L_Home'+k)
    H = [q for q in VP.HOUSES if q[0] == 'Home']; SL, SH = ['Slate', .20, .38], ['Shake', .13, .28]
    home('A', H[0], 41, SL, door=-.9, chim=(.5, .15)); home('B', H[1], 42, SH, chim=(-.45, .2), hole=.25); home('C', H[2], 43, SL, chim=(.45, -.1), lean=True); home('D', H[3], 44, SH, chim=(-.1, .25), hole=.30, lit=False); home('E', H[4], 45, SL, chim=(.5, .1), hole=.24)
    # ---- walls, tables, woodpiles, washing: one piece
    R = np.random.default_rng(1717); t.R = lane.R = t.M_.R = R; P = t.P = t.M_.P = lane.Pile('Yard'); t.M = np.eye(3); t.O_ = np.zeros(3); t.TILE[:] = SL; t.SMOKES = []
    def wall(a, b, full=.95, seed=0): # dry stone, two faces, a rough top; here and there it has come down
        a, b = np.array(a, float), np.array(b, float); ln = np.linalg.norm(b-a); d = (b-a)/ln; n = np.array([-d[1], d[0]]); u = 0; Q = rot(math.atan2(d[1], d[0]))
        while u < ln:
            w = R.uniform(.28, .55); c = a+d*(u+w/2)+n*.10*math.sin(u*.8+seed); z = G(*c)-.12; h = full*float(np.clip(fbm(np.float64(u*.45+seed), np.float64(3.), 5)*2.0-.10, .62, 1.05)); up = z
            while up < z+h: hh = R.uniform(.15, .25); [rock(P, (*(c+n*k*.18+R.normal(size=2)*.025), up+hh/2), (w*1.05, .40, hh*1.1), .55, Q@rot(R.normal()*.08, R.normal()*.04, R.normal()*.05), 1, moss=.6*(R.random() < .4), shade=R.uniform(.78, 1.)) for k in (-1, 1)]; up += hh
            u += w*.92
        m = (a+b)/2; SOLIDS.append((*m, G(*m)+.45, ln+.2, .62, 1.7, math.atan2(d[1], d[0])))
    wall((.78, 3.55), (.80, 14.9), seed=2); wall((.95, 13.0), (2.9, 13.05), .8, 5); wall((25.2, 8.6), (26.7, 8.5), 1.1, 7)
    for i, g_ in enumerate([((5.75, -4.35), (7.45, -4.45)), ((14.0, -4.6), (15.95, -4.35)), ((22.1, -4.3), (24.2, -4.35))]): wall(*g_, full=.85, seed=11+i*3)
    def table(x, y, a): # two boards short of a proper table
        Q = rot(a); q = lambda u, v, z: (*(np.array([x, y])+(Q@[u, v, 0])[:2]), G(x, y)+z); [box(P, 'Timber', q(R.normal()*.04, v, .74), (1.75, .21, .055), Q@rot(R.normal()*.01), 2, .006, rnd=.3+.3*R.random()) for v in (-.23, 0, .23)]; [beam(P, q(u, v*.28, 0), q(u, v*.12, .72), .09, 1) for u in (-.68, .68) for v in (-1, 1)]
        for v in (-.64, .64): box(P, 'Timber', q(R.normal()*.06, v, .43), (1.7, .25, .055), Q@rot(R.normal()*.06), 2, .006, rnd=.3); [beam(P, q(u, v, 0), q(u, v, .42), .09, 1) for u in (-.65, .65)]
        [t.pot(np.array(q(u, v, .77)), .05, .11, .9) for u, v in ((-.5, .1), (.3, -.12))]; SOLIDS.append((x, y, G(x, y)+.4, 1.8, .85, .9, a))
    table(8.6, -3.35, .12); table(11.3, -3.75, -.22)
    # a stool on its side, and a bench thrown over: people left in a hurry
    x, y = 10.0, -2.35; Q = rot(.9, 0, 1.45); c = np.array([x, y, G(x, y)+.17]); box(P, 'Timber', c, (1.5, .26, .05), Q, 2, .006, rnd=.4); [beam(P, c+Q@np.array([u, 0, 0]), c+Q@np.array([u*1.05, 0, .40]), .08, 1) for u in (-.55, .55)]
    for x, y, n, a in ((13.05, -4.35, 7, 0.), (24.6, -4.15, 6, .05)): # split wood against the house walls on the square's edge
        for j in range(4): [tube(P, 'Bark', [np.array([x+i*.19+(j % 2)*.09, y-.22, G(x, y)+.08+j*.15]), np.array([x+i*.19+(j % 2)*.09, y+.22, G(x, y)+.08+j*.15])], [R.uniform(.07, .095)]*2, 7, moss=.2*R.random()) for i in range(n-j)]
    lane.G and [t.barrel_(x, y, s) for x, y, s in ((5.1, -3.45, 1.), (5.55, -3.2, .85), (21.6, -3.5, .95))]; t.crate_(4.45, -3.35, .55, .3); SOLIDS.extend([(5.3, -3.35, G(5.3, -3.3)+.4, 1., .8, 1.1, 0), (4.45, -3.35, G(4.45, -3.35)+.25, .55, .55, .6, .3), (21.6, -3.5, G(21.6, -3.5)+.4, .6, .6, 1.1, 0)])
    made['SM_L_Yard'] = lane.join(P.done(), 'SM_L_Yard'); return made

def data(): # what the level has to know. Everything in centimetres
    cm = lambda q: [round(float(v)*100, 1) for v in q]; deg = lambda s: cm(s[:6])+[round(math.degrees(s[6]), 1)]; t = sys.modules['tavern']; q = VP.HOUSES[0]; Mt, Ot = rot2(t.YAW), np.array([*t.AT, G(*t.AT)+.03]); T = lambda *p: np.array(p)@Mt.T+Ot
    on = lambda x, y, up=0.: cm((x, y, G(x, y)+up)); feet = [cm((q[1], q[2], q[3]/2+.35, q[4]/2+.35))+[q[7]] for q in VP.HOUSES]+[cm((9.0, 3.9, 2.9, 1.5))+[-2.6], cm((19.0, 9.6, 0, 0))+[0]]
    lean = lane.HOUSE; a = lean['yaw']; c = np.array([COT[1], COT[2]])+np.array([math.cos(a), math.sin(a)])*(-3.7-.95); SOLIDS.append((*c, G(*c)+.9, 2.1, 4.4, 2.2, a)) # firewood under the cottage's pent roof. It closes the way between tavern and cottage
    stops = [(1.2, .3), (4.2, .5), (7.4, .1), (9.0, 1.4), (9.05, 3.6), (9.2, 1.5), (14.2, 1.7), (14.4, 4.5), (15.5, 4.8), (16.6, 5.4), (20.4, 5.7), (23.6, 5.2), (23.6, 3.1), (22.6, .9)]
    return dict(moved=cm(MOVED), lights=[cm(l[:3])+[l[3]] for l in LIGHTS], smoke=[cm(s) for s in SMOKE], solid=[deg(s) for s in SOLIDS], feet=feet, paved=[[cm(p) for p in q] for q in PAVED], meshes=['SM_L_Tavern', *['SM_L_Home'+k for k in 'ABCDE'], 'SM_L_Yard'], film=[on(x, y, .95) for x, y in stops],
        spots=dict(square=on(9.0, .2), door=on(9.1, 2.3), sidelane=on(19.4, 5.6), sidemouth=on(14.4, 4.5), yard=on(2.0, 5.6), porch=cm(T(0, -4.2, 1.2))), burning=cm(T(-4.3, -3.9, 2.35)), eaves=[cm((*T(x, -3.75, 4.55)[:2], 4.55))+[290] for x in (-4.4, 4.4)])
def rot2(a): return lane.rot(a)

if __name__ == '__main__' and JOB[0] in ('see', 'export'):
    import village as V; sys.modules['village'] = V; src = open(HERE+'/village_see.py').read(); head = "import village as V_\nMADE = {}\n"
    src = src.replace("R_ = lane.R; lane.R =", "import village as V_; R_ = lane.R; lane.R =", 1); cut = src.index("ats = [np.array"); see = src[cut:]; src = src[:cut]
    src = src.replace("ns['add_more'](L, X)", "MADE = V_.build(); L.update(surface=lane.PLACE['surface']); D_ = V_.data(); ns['add_more'](L, X); ns['add_village'](L, D_)"); assert 'add_village' in src
    if JOB[0] == 'see':
        ns_ = dict(__name__='see', __file__=HERE+'/village_see.py'); sys.argv = ['village_see.py', *JOB[1:]]; see = see.replace("hearth=0)", "hearth=0, pane=34, porch=60, door=130, great=80, home=60)"); place = "\nfor o_ in one+[]:\n    if o_.name == 'SM_L_Cottage': o_.matrix_world = Matrix.Translation((D_['moved'][0]/100, -D_['moved'][1]/100, D_['moved'][2]/100))@o_.matrix_world\n"; exec(compile(src+place+see, HERE+'/village_see.py', 'exec'), ns_)
    else:
        ns_ = dict(__name__='see', __file__=HERE+'/village_see.py'); sys.argv = ['village_see.py']; exec(compile(src, HERE+'/village_see.py', 'exec'), ns_); import bpy; from convert import fbx, centimetres; from mathutils import Matrix
        S = bpy.context.scene; D = ns_['D_']; D['surface'] = lane.PLACE['surface']; one = {o.name: o for o in ns_['one']}; [setattr(o, 'hide_render', True) for o in ns_['kit'].values()]; ns_['hung'].hide_render = True
        o = one['SM_L_Cottage']; o.matrix_world = Matrix.Translation((D['moved'][0]/100, -D['moved'][1]/100, D['moved'][2]/100))@o.matrix_world
        w = bpy.data.worlds.new('w'); S.world = w; S.render.engine = 'CYCLES'; S.cycles.samples = 40; w.light_settings.distance = 1.1; todo = {**ns_['MADE'], 'SM_L_Props': one['SM_L_Props'], 'SM_L_Ground': one['SM_L_Ground']}
        for n, o in todo.items(): # the shade in the corners, worked out with everything standing where it will stand
            me = o.data; a = me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a; me.attributes.active_color_name = 'AO'; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
            c = me.color_attributes['Color']; k = np.empty(len(me.vertices)*4, np.float32); q = k.copy(); c.data.foreach_get('color', k); me.color_attributes['AO'].data.foreach_get('color', q); k, q = k.reshape(-1, 4), q.reshape(-1, 4)
            if n == 'SM_L_Ground': k[:, 3] = np.clip(q[:, 0], .15, 1)
            else: k[:, 0] *= np.clip(q[:, 0]*1.05, .12, 1)
            c.data.foreach_set('color', k.ravel()); me.color_attributes.remove(me.color_attributes['AO']); me.color_attributes.active_color = me.color_attributes['Color']; print(n, sum(len(p.vertices)-2 for p in me.polygons), 'triangles, shade', round(float(q[:, 0].mean()), 2), sorted(m.name for m in me.materials), flush=True)
        for n, o in todo.items(): centimetres(None, o); fbx([o], lane.OUT+n+'.fbx')
        json.dump(D, open(lane.OUT+'village.json', 'w')); print('written', {n: os.path.getsize(lane.OUT+n+'.fbx')//1000 for n in todo}, 'lights', len(D['lights']), 'solids', len(D['solid']), 'trees out', ns_['L']['trees_out'])
