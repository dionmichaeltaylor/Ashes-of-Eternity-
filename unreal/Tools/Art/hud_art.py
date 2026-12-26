"""The ironwork of the screen: modelled and lit like everything else, then kept as flat pictures. One unit is one pixel of a 1080-line screen; pictures are twice that.
   python3 hud_art.py [frame|gem|enemy|plate|panel|all]      Writes SourceArt/UI/T_HUD_*.png"""
import bpy, sys, os, math, numpy as np, cv2
OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../SourceArt/UI'))+'/'; os.makedirs(OUT, exist_ok=True); W = '/home/claude/hud/'; PI = math.pi; R = np.random.default_rng(3); A = lambda *v: np.array(v, float)
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True); global S, MATS; S = bpy.context.scene; MATS = {}
def metal(name): # black iron, worn to grey on its edges; old gold; bone; dark glass
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; g = N.new('ShaderNodeNewGeometry'); tc = N.new('ShaderNodeTexCoord')
    def noise(s, d=6, r=.6): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = r; L.new(tc.outputs['Object'], n.inputs['Vector']); return n.outputs[0]
    def ramp(src, a, b_, c0, c1): r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = a; r.color_ramp.elements[1].position = b_; r.color_ramp.elements[0].color = c0; r.color_ramp.elements[1].color = c1; L.new(src, r.inputs[0]); return r.outputs[0]
    lo, hi, rough, met = dict(iron=((.030, .028, .030, 1), (.150, .140, .138, 1), .40, 1.), gold=((.16, .085, .028, 1), (.50, .30, .115, 1), .36, 1.), bone=((.12, .085, .055, 1), (.42, .34, .24, 1), .62, 0.), slate=((.012, .012, .014, 1), (.032, .031, .034, 1), .80, 0.))[name]
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; L.new(ramp(noise(.09), .35, .70, (0, 0, 0, 1), (1, 1, 1, 1)), mix.inputs[0]); mix.inputs[6].default_value = lo; mix.inputs[7].default_value = hi
    edge = ramp(g.outputs['Pointiness'], .51, .60, (0, 0, 0, 1), (1, 1, 1, 1)); worn = N.new('ShaderNodeMix'); worn.data_type = 'RGBA'; L.new(edge, worn.inputs[0]); L.new(mix.outputs[2], worn.inputs[6]); worn.inputs[7].default_value = tuple(min(1, v*2.6) for v in hi[:3])+(1,); L.new(worn.outputs[2], b.inputs['Base Color']); b.inputs['Metallic'].default_value = met
    L.new(ramp(noise(.22), .3, .75, (rough-.14,)*3+(1,), (rough+.22,)*3+(1,)), b.inputs['Roughness']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = 1.3; a2 = N.new('ShaderNodeMath'); a2.operation = 'ADD'; L.new(noise(.16, 8, .65), a2.inputs[0]); L.new(noise(.55, 4), a2.inputs[1]); L.new(a2.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); MATS[name] = m; return m
def mesh(V, F, mat, smooth=True): me = bpy.data.meshes.new('m'); me.from_pydata(np.asarray(V, float).tolist(), [], [tuple(int(i) for i in f) for f in F]); me.materials.append(metal(mat)); me.polygons.foreach_set('use_smooth', [smooth]*len(me.polygons)); me.validate(); o = bpy.data.objects.new('o', me); S.collection.objects.link(o); return o
def sweep(P, rad, mat='iron', n=14, twist=0., square=0., flat=1., rough=.05): # along a path; square gives it corners, twist turns them
    P = np.asarray(P, float); m = len(P); rad = np.broadcast_to(np.asarray(rad, float), m)*(1+rough*np.interp(np.arange(m), np.arange(0, m+6, 6), R.normal(size=len(np.arange(0, m+6, 6))))); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-9; u = np.cross(t, A(0, 0, 1)); u /= np.linalg.norm(u, axis=1, keepdims=True)+1e-9; v = np.cross(u, t); an = np.arange(n)/n*2*PI; V = []
    for i in range(m): a = an; k = 1/(np.maximum(abs(np.cos(a)), abs(np.sin(a))))**square; q = a+twist*i; V.append(P[i]+(np.cos(q)*k*rad[i])[:, None]*u[i]+(np.sin(q)*k*rad[i]*flat)[:, None]*v[i])
    F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(m-1) for j in range(n)]+[tuple(range(n))[::-1], tuple((m-1)*n+j for j in range(n))]; return mesh(np.concatenate(V), F, mat)
def bez(p, n=40): p = np.asarray(p, float); t = np.linspace(0, 1, n)[:, None]; k = len(p)-1; return sum(math.comb(k, i)*(1-t)**(k-i)*t**i*p[i] for i in range(k+1))
def thorn(at, to, r, bend=(0, 0, 0), mat='iron', n=22): at, to = A(*at), A(*to); P = bez([at, (at+to)/2+A(*bend), to], n); return sweep(P, r*(1-np.linspace(0, 1, n)**1.4*.97), mat, 12, rough=.02)
def curl(at, ang, size, turns, r, mat='iron', side=1, n=110): # a rooty hook that rolls up on itself, like the arms round his title
    s = np.linspace(0, 1, n); th = ang+side*turns*2*PI*s**1.7; step = size*(1-s*.80); d = np.c_[np.cos(th), np.sin(th), np.zeros(n)]*step[:, None]/n*3.2; P = A(*at)+np.cumsum(d, 0); P[:, 2] += 3*np.sin(s*PI); sweep(P, r*(1-s*.86), mat, 14, rough=.03); return P
def ring(c, r, w, mat='iron', n=120, square=.5, flat=.8, wob=.012): a = np.linspace(0, 2*PI, n+1); return sweep(np.c_[c[0]+np.cos(a)*r*(1+wob*np.sin(a*5+1)), c[1]+np.sin(a)*r*(1+wob*np.sin(a*3)), np.full(n+1, c[2])], w, mat, 12, square=square, flat=flat, rough=.03)
def band(x, y0, y1, z, w, mat='gold'): # wire wound round two rails
    t = np.linspace(0, 1, 60)
    for k in range(4): a = t*2*PI; sweep(np.c_[np.full(60, x+(k-1.5)*w)+np.sin(a)*w*.3, (y0+y1)/2+np.cos(a)*((y1-y0)/2+4.2), z+np.sin(a)*8], w*.56, mat, 8, rough=.02)
def shoot(name, w, h, spp=96, res=2, shadow=True, dirs=1.): # straight on from the front, on nothing
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = max(w, h); cam.clip_end = 2000; c = bpy.data.objects.new('c', cam); c.location = (0, 0, 500); S.collection.objects.link(c); S.camera = c
    def area(at, size, e, col): l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.energy = e; l.color = col; o = bpy.data.objects.new('l', l); o.location = at; from mathutils import Vector; o.rotation_euler = (-Vector(at)).to_track_quat('-Z', 'Y').to_euler(); S.collection.objects.link(o)
    k = (w/800)**2; area((-w*.35, h*1.6+160, 260), 260, 2.6e6*max(k, .2)*dirs, (.80, .88, 1.)); area((w*.30, -h*1.2-140, 160), 200, 1.0e6*max(k, .2)*dirs, (1., .55, .26)); area((w*.1, h*.2, 520), 420, .8e6*max(k, .2)*dirs, (1., .95, .9)); S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; bg = S.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (.5, .55, .65, 1); bg.inputs[1].default_value = .22
    S.render.engine = 'CYCLES'; S.cycles.samples = spp; S.cycles.use_denoising = True; S.cycles.max_bounces = 6; S.render.film_transparent = True; S.render.resolution_x, S.render.resolution_y = int(w*res), int(h*res); S.view_settings.view_transform = 'Standard'; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'; S.render.filepath = W+name+'.png'; bpy.ops.render.render(write_still=True); im = cv2.imread(W+name+'.png', -1)
    if shadow: # its own soft shade under it, so it holds on snow and on mud
        a = im[..., 3].astype(np.float32)/255; sh = np.clip(cv2.GaussianBlur(a, (0, 0), 5*res)*1.15, 0, 1)*.62; sh = np.roll(sh, 2*res, 0); al = a+sh*(1-a); rgb = im[..., :3]*(a/np.maximum(al, 1e-4))[..., None]; im = np.dstack([rgb, al*255]).clip(0, 255).astype(np.uint8)
    tw, th = 2**math.ceil(math.log2(im.shape[1])), 2**math.ceil(math.log2(im.shape[0])); big = np.zeros((th, tw, 4), np.uint8); y0, x0 = (th-im.shape[0])//2, (tw-im.shape[1])//2; big[y0:y0+im.shape[0], x0:x0+im.shape[1]] = im; im = big if name != 'Gem' else im # room round it to a size Unreal can make smaller copies of
    cv2.imwrite(OUT+f'T_HUD_{name}.png', im); print(name, im.shape)
# ---- pieces. The middle of the frame is 0,0. Two glass arms for health, a cracked stone between them for mana, a thin line under each arm for stamina.
ARM0, ARM1, TALL = 66, 366, 11 # where the glass starts and ends, half its height
def frame():
    reset()
    for s in (-1, 1):
        n = 220; x = np.linspace(ARM0-10, ARM1+10, n); u = (x-ARM0)/(ARM1-ARM0)
        for y, r_ in ((TALL+4.2, 4.6), (-TALL-4.2, 4.6)): sweep(np.c_[s*x, y+np.sign(y)*1.6*np.sin(u*PI), np.full(n, 4)], r_*(1.05-.25*np.clip(u, 0, 1)), 'iron', 12, twist=.155*np.sign(y), square=1., rough=.02)
        for a, b, y in ((ARM0+4, ARM0+128, TALL+11.5), (ARM0+150, ARM1-6, TALL+10.5)): P = bez([(s*a, y-5, 2), (s*(a+20), y+5, 6), (s*(b-20), y+5, 6), (s*b, y-5, 2)], 60); sweep(P, 2.1*np.sin(np.linspace(.12, PI-.12, 60)), 'gold', 10, rough=.03)
        sweep(np.c_[s*np.linspace(ARM0+2, ARM1-60, 60), np.full(60, -TALL-17.8), np.full(60, 2.)], 2.3, 'iron', 10, square=.5); 
        for x_ in (ARM0+4, (ARM0+ARM1)/2-6, ARM1-3): band(s*x_, -TALL-4, TALL+4, 4, 2.5)
        # the far end: a claw closing on the glass, a long thorn, and a curl under it
        ex = ARM1+4; ring((s*ex, 0, 4), TALL+6, 3.4, 'iron', 70, wob=.02); ring((s*ex, 0, 7), TALL+1.5, 1.7, 'gold', 60); thorn((s*(ex+10), 0, 5), (s*(ex+74), 3, 0), 8.2, (0, 5, 5)); thorn((s*(ex+6), 9, 5), (s*(ex+40), 25, 0), 5., (0, 8, 3)); thorn((s*(ex+6), -9, 5), (s*(ex+34), -22, 0), 4.6, (0, -7, 3)); curl((s*(ex-2), -TALL-8, 3), PI/2-s*PI*.5-s*.9 if s > 0 else PI/2+PI*.5+.9, 34, .95, 4.6, side=-s)
        for x_, l in ((ARM0+66, 15), (ARM0+92, 9), (ARM1-74, 13), (ARM1-52, 8)): thorn((s*x_, TALL+5, 5), (s*(x_+7), TALL+7+l, 1), 3.5, (0, 3, 2))
        for k in range(5): x_ = ARM0+30+k*52+R.normal()*6; thorn((s*x_, -TALL-6, 5), (s*(x_+5), -TALL-11-R.uniform(2, 6), 1), 2.7)
    ring((0, 0, 6), 50, 7.4, 'iron', 160, wob=.010); ring((0, 0, 12), 43.5, 2.3, 'gold', 140, wob=.004); ring((0, 0, 3), 57, 2.6, 'iron', 150, wob=.012)
    for k in range(12):
        a = k/12*2*PI+PI/12; d, q = A(math.cos(a), math.sin(a), 0), A(-math.sin(a), math.cos(a), 0)
        if abs(d[1]) < .35: continue
        L_ = 25 if k in (2, 3, 8, 9) else 15; thorn(d*50+A(0, 0, 6), d*(56+L_)+q*R.normal()*3, 6.4, q*R.normal()*2+A(0, 0, 3)); thorn(d*47+A(0, 0, 12), d*(27+R.uniform(-3, 4))+A(0, 0, 11)+q*R.normal()*3, 4.2, A(0, 0, 9))
    for s in (-1, 1): curl((s*24, 52, 7), PI/2+s*.7 if s > 0 else PI/2-.7, 30, 1.35, 5.2, side=-s); curl((s*22, -53, 7), -PI/2-s*.6, 24, 1.25, 4.8, side=s)
    thorn((0, 52, 10), (0, 98, 2), 7.5, (0, 0, 6)); thorn((0, -52, 10), (0, -86, 2), 6.6, (0, 0, 6)); [thorn((s*3, 58, 8), (s*13, 80, 2), 3.8, (s*4, 2, 3)) for s in (-1, 1)]
    shoot('Frame', 960, 220, 128)
def gem(): # the stone: grey here, coloured and lit in the game. Red is how light it is, green how close to a crack, blue its height
    reset(); q = np.random.default_rng(11); n = 26; a = np.sort(q.uniform(0, 2*PI, n)); pts = [A(math.cos(t)*42, math.sin(t)*42, 0) for t in np.linspace(0, 2*PI, 22, endpoint=False)]+[A(math.cos(t)*r, math.sin(t)*r, 30-r*.62+q.normal()*4.) for t, r in zip(q.uniform(0, 2*PI, 26), q.uniform(4, 36, 26))]; import bmesh; bm = bmesh.new(); [bm.verts.new(p) for p in pts]; bmesh.ops.convex_hull(bm, input=bm.verts); me = bpy.data.meshes.new('g'); bm.to_mesh(me); o = bpy.data.objects.new('g', me); S.collection.objects.link(o); m = bpy.data.materials.new('g'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.30, .30, .30, 1); b.inputs['Roughness'].default_value = .16; b.inputs['Coat Weight'].default_value = .5; me.materials.append(m); shoot('Gem', 96, 96, 128, res=3, shadow=False, dirs=1.6)
    im = cv2.imread(OUT+'T_HUD_Gem.png', -1); g = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2GRAY); N_ = g.shape[0]; crack = np.zeros((N_, N_), np.uint8) # cracks run in from the rim and fork
    def fork(p, d, l, w):
        for _ in range(int(l/7)): p2 = p+d*7; cv2.line(crack, tuple(int(v) for v in p), tuple(int(v) for v in p2), 255, max(1, int(w)), cv2.LINE_AA); p = p2; t = q.normal()*.42; d = A(d[0]*math.cos(t)-d[1]*math.sin(t), d[0]*math.sin(t)+d[1]*math.cos(t)); w *= .96; q.random() < .10 and l > 40 and fork(p, A(d[1], -d[0])*q.choice([-1, 1])*.7+d*.7, l*.45, w*.7)
    for t in q.uniform(0, 2*PI, 7): fork(A(N_/2+math.cos(t)*N_*.44, N_/2+math.sin(t)*N_*.44), -A(math.cos(t+.3), math.sin(t+.3)), N_*q.uniform(.35, .62), 4)
    c = np.maximum(crack.astype(np.float32), cv2.GaussianBlur(crack, (0, 0), 5).astype(np.float32)*1.5).clip(0, 255); y = np.repeat(np.linspace(255, 0, N_)[:, None], N_, 1); cv2.imwrite(OUT+'T_HUD_Gem.png', np.dstack([y, c, g, im[..., 3]]).astype(np.uint8)); cv2.imwrite(OUT+'T_HUD_Gem.png', cv2.resize(cv2.imread(OUT+'T_HUD_Gem.png', -1), (256, 256), interpolation=cv2.INTER_AREA))
def enemy():
    reset(); 
    for s in (-1, 1): x = np.linspace(-2, 52, 60); [sweep(np.c_[s*x, np.full(60, y), np.full(60, 2.)], 1.7, 'iron', 8, twist=.3, square=.5) for y in (5.2, -5.2)]; thorn((s*50, 0, 3), (s*76, 0, 0), 6.4, (0, 2, 2)); thorn((s*50, 4, 3), (s*61, 12, 0), 3.2); thorn((s*50, -4, 3), (s*61, -12, 0), 3.2)
    thorn((0, 5, 4), (0, 17, 0), 3.6); [thorn((s*3, 5, 3), (s*9, 12, 0), 2.4) for s in (-1, 1)]; shoot('Enemy', 160, 40, 96, res=3)
def plate(): # what a key or button is written on
    reset(); import bmesh; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(34, 34, 12), verts=bm.verts); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=4, segments=4, affect='EDGES'); me = bpy.data.meshes.new('p'); bm.to_mesh(me); me.materials.append(metal('slate')); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); o = bpy.data.objects.new('p', me); S.collection.objects.link(o); c = 19; sweep([(-c, -c, 5), (c, -c, 5), (c, c, 5), (-c, c, 5), (-c, -c, 5)], 1.6, 'gold', 8, rough=0) if 0 else None
    for sx in (-1, 1):
        for sy in (-1, 1): thorn((sx*13, sy*13, 7), (sx*24, sy*24, 0), 4.6, (0, 0, 2))
    for s in (-1, 1): sweep(np.c_[np.linspace(-15, 15, 30), np.full(30, s*17.5), np.full(30, 4.)], 1.7, 'gold', 8); sweep(np.c_[np.full(30, s*17.5), np.linspace(-15, 15, 30), np.full(30, 4.)], 1.7, 'gold', 8)
    shoot('Key', 56, 56, 96, res=3)
def panel(): # a corner for the character screen, a line to go under headings, and a small mark for the chosen row
    reset(); sweep(np.c_[np.linspace(-66, 78, 90), np.full(90, 66), np.zeros(90)], 3.6, 'iron', 10, twist=.2, square=.55); sweep(np.c_[np.full(90, -66), np.linspace(66, -78, 90), np.zeros(90)], 3.6, 'iron', 10, twist=.2, square=.55); thorn((-60, 60, 4), (-78, 78, 0), 9, (0, 0, 4)); curl((-52, 60, 3), -.35, 34, 1.4, 4.6, side=-1); curl((-60, 52, 3), -PI/2+.35, 34, 1.4, 4.6, side=1); sweep(np.c_[np.linspace(-54, 78, 60), np.full(60, 57), np.zeros(60)], 1.3, 'gold', 8); sweep(np.c_[np.full(60, -57), np.linspace(54, -78, 60), np.zeros(60)], 1.3, 'gold', 8); shoot('Corner', 160, 160, 96, res=2)
    reset(); x = np.linspace(-1, 1, 160); [sweep(np.c_[x*300, np.full(160, y), np.zeros(160)], w*(1.02-np.abs(x)**2.2), 'iron' if y == 0 else 'gold', 10, twist=.2 if y == 0 else 0, square=.4) for y, w in ((0, 3.4), (5.5, 1.1), (-5.5, 1.1))]; ring((0, 0, 4), 13, 3., 'iron', 60); thorn((0, 12, 4), (0, 27, 0), 4.6); thorn((0, -12, 4), (0, -27, 0), 4.6); [curl((s*16, 0, 4), PI/2-s*PI/2+s*.5, 26, 1.3, 4., side=-s) for s in (-1, 1)]; shoot('Rule', 640, 64, 96, res=2)
def title(): # the owner's own lettering, from the first menu
    im = cv2.imread(os.path.dirname(OUT[:-1])+'/../../crypt/art/logo.png', -1); big = np.zeros((1024, 2048, 4), np.uint8); big[:, 164:164+1720] = im[4:1028]; big[..., :3][big[..., 3] == 0] = 0; cv2.imwrite(OUT+'T_HUD_Title.png', big); import shutil; shutil.copy(os.path.dirname(OUT[:-1])+'/World/Lane/Textures/T_L_Noise.png', OUT+'T_HUD_Noise.png')
if __name__ == '__main__':
    for k in (sys.argv[1:] or ['all']): [f() for n, f in (('frame', frame), ('gem', gem), ('enemy', enemy), ('plate', plate), ('panel', panel), ('title', title)) if k in (n, 'all')]
