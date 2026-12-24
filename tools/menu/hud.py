"""Iron for the interface, and the pictures inside it.  python3 hud.py OUT ART(2x) STAFF.glb SMOKE EXPLOSION"""
import sys, os, math, numpy as np
AR = sys.argv[1:]; sys.argv = ['x', AR[0], '512', '32']; src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'knight.py')).read(); exec(src[:src.index("if PART in ('all', 'knight'):")]); exec(src[src.index("# ================================================================ camera, lights"):src.index('def storm(')]); exec(src[src.index('def cam('):src.index('LIT = {}')])
import cv2; OUT, ART, STAFF, SMOKE, BOOM = AR; rnd = np.random.default_rng(8); S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_depth = '8'; S.view_settings.view_transform = 'Standard'; S.cycles.max_bounces = 5
RIM = metal('rim', (.075, .073, .080), .32, .5); SILVER = metal('silver', (.26, .245, .235), .28, .5)
def ice(col, e): M = bpy.data.materials.new('ice'); M.use_nodes = True; N, L = M.node_tree.nodes, M.node_tree.links; b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = .12; b.inputs['Transmission Weight'].default_value = .55; b.inputs['Emission Color'].default_value = (*col, 1); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 4; m = N.new('ShaderNodeMath'); m.operation = 'POWER'; m.inputs[1].default_value = 4; L.new(n.outputs[0], m.inputs[0]); k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = e; L.new(m.outputs[0], k.inputs[0]); L.new(k.outputs[0], b.inputs['Emission Strength']); return M
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def area(p, e, col, z, look=(0, 0, 0)): l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.color = col; l.size = z; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(look)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
def shoot(n, w, h, scale, spp=48):
    cam((0, -8, 0), (0, 0, 0), .4); S.camera.data.type = 'ORTHO'; S.camera.data.ortho_scale = scale; S.render.resolution_x = w; S.render.resolution_y = h; S.cycles.samples = spp; BG.inputs[0].default_value = (.05, .05, .065, 1); BG.inputs[1].default_value = 1; area((-3, -4, 5), 420, (1, .94, .88), 1.4); area((4, -3, -1), 150, (1, .42, .2), 1.5); area((-2, 2, -4), 160, (.5, .3, 1), 2.); S.render.filepath = f'{OUT}/{n}.png'; bpy.ops.render.render(write_still=True); clear()
def ringed(R, r, m, n=96, wob=0.): a = np.linspace(0, TAU, n+1); limb(np.stack([np.cos(a)*R, 0*a, np.sin(a)*R], 1), [r]*(n+1), m, 12, .8, k=n+1)
# the medallion: hammered ring, a finer silver one inside, claws at the quarters
ringed(1., .085, RIM); ringed(.90, .026, SILVER); ringed(1.075, .022, SILVER)
for i in range(12):
    a = i*TAU/12 + TAU/24; stud(A(math.cos(a), -.075, math.sin(a)), .024)
for i in range(4):
    a = i*TAU/4; d = A(math.cos(a), 0, math.sin(a)); t = A(-math.sin(a), 0, math.cos(a)); spike(d*.93, d, .30, .070, m=SILVER, n=4, flat=.8)
    for s in (-1, 1): spike(d*1.02 + t*s*.07, d*.55 + t*s, .24, .045, -d*.35, RIM, 5, .8)
shoot('medal', 384, 384, 2.72)
# a long frame for the bars
L, H = 3.6, .20
for s in (-1, 1): limb([(-L, 0, s*H), (0, 0, s*(H+.004)), (L, 0, s*H)], [.034]*3, RIM, 10, .8, k=60); limb([(-L, -.02, s*(H+.045)), (L, -.02, s*(H+.045))], [.010]*2, SILVER, 8, k=40)
for s in (-1, 1):
    for u in (-1, 1): limb([(s*L, 0, u*H), (s*(L+.24), 0, 0)], [.036, .040], RIM, 10, .8)
    spike((s*(L+.20), 0, 0), (s, 0, 0), .20, .055, m=SILVER, n=4, flat=.8); stud(A(s*(L+.22), -.05, 0), .035)
shoot('bar', 1024, 128, 8.4)
# pictures
def shard(p, d, h, w, m):
    d = np.asarray(d, float); d /= np.linalg.norm(d); x = np.cross(d, (0, 1, .2)); x /= np.linalg.norm(x); y = np.cross(d, x); a = np.arange(6)/6*TAU; r = w*rnd.uniform(.75, 1.15, 6); V = [np.asarray(p) + (x*math.cos(t)+y*math.sin(t))*q*k + d*h*z for z, k in ((0, .8), (.68, .85)) for t, q in zip(a, r)] + [np.asarray(p)+d*h]; mesh(V, [(i, (i+1) % 6, 6+(i+1) % 6, 6+i) for i in range(6)] + [(6+i, 6+(i+1) % 6, 12) for i in range(6)], m, smooth=False, bevel=.008)
for n, col, e in (('i_frost', (.22, .58, 1.), 7.), ('i_earth', (1., .52, .12), 6.)):
    M = ice(col, e)
    for i in range(11): t = (i-5)/5*1.15; shard((math.sin(t)*.35, U(-.2, .35), -.85 + .1*abs(t)), (math.sin(t)*1.1, U(-.3, .1), math.cos(t)), U(.8, 1.7)*(1.1-.35*abs(t)), U(.10, .20), M if n == 'i_frost' or i % 3 else ROCK)
    shoot(n, 256, 256, 2.0)
bpy.ops.import_scene.gltf(filepath=STAFF); o = [q for q in bpy.context.selected_objects if q.type == 'MESH'][0]; o.data.materials.clear(); o.data.materials.append(SILVER); o.rotation_mode = 'XYZ'; o.scale = (4.4,)*3; o.rotation_euler = (0, .62, 0); o.location = (-2.35, 0, -3.25); M = ice((.62, .30, 1.), 12.); q = A(math.sin(.62), 0, math.cos(.62)); shard(A(-2.35, 0, -3.25) + q*.80*4.4, q, .75, .24, M); shoot('i_hit', 256, 256, 2.2)
# those that are light rather than matter are painted from the game's own effects
y, x = np.mgrid[0:256, 0:256]/127.5 - 1; r = np.hypot(x, y); a = np.arctan2(y, x)
def blot(im, s): return cv2.GaussianBlur(im.astype(np.float32), (0, 0), s)
def save(n, c): cv2.imwrite(f'{OUT}/{n}.png', np.clip(c[..., ::-1]*255, 0, 255).astype(np.uint8))
tone = lambda c: (1 - np.exp(-c*1.25))
b = cv2.imread(BOOM, -1).astype(np.float32)/255; f = lambda i: cv2.resize(b[(i//8)*128+2:(i//8)*128+126, (i % 8)*128+2:(i % 8)*128+126], (256, 256), interpolation=cv2.INTER_CUBIC); q = f(14); c = q[..., 2::-1]*q[..., 3:]*1.3; k = np.clip(1-np.hypot(x+.05, y-.10)/.42, 0, 1); rk = fbm(x*4, y*4, 2., 5); core = (np.hypot(x+.05, y-.10) < .40 + .04*rk); lava = np.clip(1-np.abs(fbm(x*3.2, y*3.2, 7., 5))*9, 0, 1)**2; c = np.where(core[..., None], np.stack([.09+.05*rk]*3, -1) + lava[..., None]*np.array([2.4, .75, .12]), c*.9)
tail = np.zeros((256, 256), np.float32)
for i in range(26): p0 = (int(118+rnd.normal(0, 26)), int(140+rnd.normal(0, 26))); L_ = rnd.uniform(60, 150); cv2.line(tail, p0, (int(p0[0]+L_*.75), int(p0[1]-L_*.85)), rnd.uniform(.3, 1), int(rnd.integers(1, 5)), cv2.LINE_AA)
tl = blot(tail, 3)[..., None]*(~core[..., None])*np.array([2.2, .8, .18]) + blot(tail, 14)[..., None]*np.array([1., .25, .04]); save('i_fire', tone(c*1.2+tl))
l = np.zeros((256, 256), np.float32)
def bolt(p, q, w, d=0):
    P = [np.array(p, float), np.array(q, float)]; am = np.linalg.norm(P[1]-P[0])*.17
    for _ in range(6): P = [z for i in range(len(P)-1) for z in (P[i], (P[i]+P[i+1])/2 + rnd.normal(0, am/2, 2))] + [P[-1]]; am *= .5
    cv2.polylines(l, [np.int32(np.array(P)*16)], False, 1., w, cv2.LINE_AA, 4)
    if d < 2:
        for i in rnd.integers(8, len(P)-8, 4 if d == 0 else 1): bolt(P[i], P[i] + (P[-1]-P[0])*rnd.uniform(.2, .38) + rnd.normal(0, 26, 2), max(1, w-2), d+1)
bolt((150, 6), (112, 244), 4); save('i_storm', tone((l[..., None]*np.array([2.4, 2.5, 3.]) + blot(l, 4)[..., None]*np.array([.9, 1.2, 3.2]) + blot(l, 20)[..., None]*np.array([.9, .9, 3.]) + np.clip(fbm(x*2, y*2, 3., 5)+.1, 0, 1)[..., None]*np.array([.10, .11, .20]))))
yy = y*2.7 + x*.75; rr = np.hypot(x, yy); an = np.arctan2(yy, x); dk = np.exp(-((rr-.62)/.20)**2)*(.55+.75*np.clip(fbm(np.cos(an+3*rr)*2.2, np.sin(an+3*rr)*2.2, rr*4, 5)+.45, 0, 1.5)); st = (rnd.random((256, 256)) > .9965)*rnd.random((256, 256))*3; hole = r < .24; photon = np.exp(-((r-.27)/.022)**2)*2.4; front = (yy < 0) | ~hole; c = dk[..., None]*front[..., None]*np.stack([1.7*np.ones_like(r), 1.1-.35*rr, .8+.9*rr], -1)*1.3 + photon[..., None]*np.array([1.2, 1., .8]) + blot(st, .8)[..., None]*(~hole)[..., None]*np.array([1.2, 1.1, 1.5]) + np.exp(-r*r*3)[..., None]*np.array([.16, .07, .32])*(~hole)[..., None]; save('i_stars', tone(c))
s = cv2.imread(SMOKE, -1).astype(np.float32)/255; g = lambda i: cv2.resize(s[(i//8)*128+2:(i//8)*128+126, (i % 8)*128+2:(i % 8)*128+126, 3], (256, 256), interpolation=cv2.INTER_CUBIC); m = np.zeros((256, 256), np.float32); 
for i, dx in ((10, -74), (14, -34), (8, 6)): m = np.maximum(m, cv2.warpAffine(g(i), np.float32([[1, .25, dx-30], [0, .8, 26]]), (256, 256))*(.45+.2*(dx+74)/40))
st = np.zeros((256, 256), np.float32)
for i in range(16): yy_ = int(rnd.uniform(60, 200)); x1 = int(rnd.uniform(130, 236)); cv2.line(st, (int(x1-rnd.uniform(50, 160)), yy_), (x1, yy_), rnd.uniform(.3, 1), int(rnd.integers(1, 3)), cv2.LINE_AA)
save('i_step', tone(m[..., None]*np.array([.30, .13, .62])*1.6 + st[..., None]*np.array([.9, .7, 1.6]) + blot(st, 7)[..., None]*np.array([.7, .3, 1.8])))
# his face, out of the painting
im = cv2.imread(ART); h = im[8:8+392, 2*1180-200:2*1180+192]; cv2.imwrite(OUT + '/i_face.png', cv2.resize(h, (256, 256), interpolation=cv2.INTER_AREA))
