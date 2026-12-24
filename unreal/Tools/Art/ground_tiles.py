"""Ground for the isometric view, made the way studios make it: thousands of real little objects are laid on
   real mud, looked at from straight above, and what the camera sees becomes a surface that repeats every 4 m.
   python3 ground_tiles.py mud|litter|cobble|moss [size]"""
import bpy, sys, math, os, numpy as np, cv2, OpenEXR
SCAN, OUT = '/home/claude/scan/', '/home/claude/lane/tex/'; T = 4.0; kind = sys.argv[1]; SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 2048
R = np.random.default_rng({'mud': 1, 'litter': 2, 'cobble': 3, 'moss': 4}[kind])
def noise(n, lo, hi, p=1.6, seed=0):  # repeats at the edges
    r = np.random.default_rng(seed); f = np.fft.fft2(r.normal(size=(n, n))); k = np.hypot(np.fft.fftfreq(n)[:, None]*n, np.fft.fftfreq(n)[None]*n); w = np.where((k >= lo) & (k <= hi), 1/np.maximum(k, 1)**p, 0); a = np.fft.ifft2(f*w).real; return a/a.std()
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
def image(name, srgb=True): i = bpy.data.images.load(SCAN+name, check_existing=True); i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return i
def material(name, picture, scale, tint, spread, alpha=False, grey=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .9
    uv = N.new('ShaderNodeUVMap'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, 1); t = N.new('ShaderNodeTexImage'); t.image = image(picture); L.new(uv.outputs[0], mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0])
    h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = grey; L.new(t.outputs[0], h.inputs['Color']); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; L.new(h.outputs[0], x.inputs[6])
    a = N.new('ShaderNodeAttribute'); a.attribute_name = 'Tint'; L.new(a.outputs[0], x.inputs[7]); L.new(x.outputs[2], b.inputs['Base Color'])
    if alpha: L.new(t.outputs[1], b.inputs['Alpha'])
    return m
class Pile:  # many small meshes, joined
    def __init__(s): s.V, s.F, s.U, s.C, s.n = [], [], [], [], 0
    def add(s, V, F, U, col):
        V = np.asarray(V, float); lo, hi = V[:, :2].min(0), V[:, :2].max(0)
        for ox in ((0,) if lo[0] > 0 and hi[0] < T else (0, T, -T)):
            for oy in ((0,) if lo[1] > 0 and hi[1] < T else (0, T, -T)):
                if hi[0]+ox < 0 or lo[0]+ox > T or hi[1]+oy < 0 or lo[1]+oy > T: continue
                s.V.append(V+[ox, oy, 0]); s.F.append(np.asarray(F)+s.n); s.U.append(U); s.C.append(np.broadcast_to(np.append(col, 1), (len(V), 4))); s.n += len(V)
    def done(s, name, mat):
        if not s.V: return
        V, F, U, C = map(np.concatenate, (s.V, s.F, s.U, s.C)); me = bpy.data.meshes.new(name); me.from_pydata(V, [], F.tolist()); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', U[F.ravel()].astype(np.float32).ravel()); me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', C.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.materials.append(mat); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
def sheet(nx, ny): F = [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]; g = np.stack(np.meshgrid(np.linspace(0, 1, nx+1), np.linspace(0, 1, ny+1)), -1).reshape(-1, 2); return g, F
def ball(sub):
    import bmesh; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); V = np.array([v.co[:] for v in b.verts]); F = np.array([[v.index for v in f.verts] for f in b.faces]); b.free(); return V, F
def turn(a, tilt=0., roll=0.): c, s = math.cos(a), math.sin(a); Z = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); c, s = math.cos(tilt), math.sin(tilt); X = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); c, s = math.cos(roll), math.sin(roll); Y = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); return Z@X@Y
# ---- mud
N = 900; q = N; big, mid, fine = noise(q, 1, 5, 1.2, 11), noise(q, 5, 40, 1.4, 12), noise(q, 40, 300, 1.0, 13); H = .016*big+.007*mid+.0022*fine
if kind == 'moss': cushions = noise(q, 8, 34, 1.0, 15); H += .011*np.maximum(cushions, -.35)
if kind == 'mud':
    for i in range(46):  # boots and hooves
        cx, cy, a = R.uniform(0, N), R.uniform(0, N), R.uniform(0, 6.28); y, x = np.mgrid[0:N, 0:N]; dx = (x-cx+N/2) % N-N/2; dy = (y-cy+N/2) % N-N/2; u, v = dx*math.cos(a)+dy*math.sin(a), -dx*math.sin(a)+dy*math.cos(a); r = np.sqrt((u/(N*.034))**2+(v/(N*.015*(1+.25*np.sign(u))))**2); H += -.016*np.exp(-r**4)+.007*np.exp(-((r-1.25)/.22)**2)
hz = lambda x, y: H[(np.asarray(y)/T*N).astype(int) % N, (np.asarray(x)/T*N).astype(int) % N]
g, F = sheet(N, N); V = np.c_[g*T, H[(g[:, 1]*N).astype(int) % N, (g[:, 0]*N).astype(int) % N]]; me = bpy.data.meshes.new('mud'); me.from_pydata(V, [], F); me.uv_layers.new(name='UVMap').data.foreach_set('uv', g[np.array(F).ravel()].astype(np.float32).ravel()); wet = np.clip(.5-H/.03, 0, 1); col = np.array([.105, .073, .050])*(1-.45*wet[..., None])*(1+.28*np.clip(noise(N, 2, 30, 1.1, 21), -2, 2)[..., None]*.5)*(1+.22*np.clip(fine, -2, 2)[..., None]); 
C = np.ones((len(V), 4), np.float32); C[:, :3] = 1.9*col[(g[:, 1]*N).astype(int) % N, (g[:, 0]*N).astype(int) % N]; me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', C.ravel()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.materials.append(material('mud', 'T_PolishedConcrete01_BC.png', 2, None, 0, grey=.2)); S.collection.objects.link(bpy.data.objects.new('mud', me))
B3, F3 = ball(3); B2, F2 = ball(2)
def stone(P, x, y, r, flat, sink, col, sub=False, sq=0.):
    V, F_ = (B2, F2) if sub else (B3, F3); V = V.copy(); k = 0
    if sq: V = np.sign(V)*np.abs(V)**(1-sq); 
    for f, a in ((1.3, .16), (2.9, .07), (6, .03)): p, w = R.uniform(0, 6.28, 3), R.normal(size=(3, 3))*f; V = V*(1+a*np.sin(V@w.T+p).mean(1, keepdims=True)*1.7)
    s = np.array([R.uniform(.8, 1.25), R.uniform(.75, 1.1), flat])*r; top = V[:, 2] > .55; V[top, 2] = .55+(V[top, 2]-.55)*.35; V = V*s@turn(R.uniform(0, 6.28), R.normal()*.10, R.normal()*.10).T; P.add(V+[x, y, float(hz(x, y))+r*flat*(.55-sink)], F_, V[:, :2]*.6+V[:, 2:]*.3+R.uniform(0, 9, 2), col)
st = Pile(); grey = lambda: np.array([.52, .49, .45])*R.uniform(.45, 1.0)*(1+R.normal(size=3)*.05)
if kind == 'cobble':  # settle circles until they fit, then turn each into a worn stone
    P = R.uniform(0, T, (430, 2)); r = R.uniform(.055, .15, 430)
    for it in range(260):
        d = (P[:, None]-P[None]+T/2) % T-T/2; L = np.hypot(d[..., 0], d[..., 1])+1e-9; o = np.clip((r[:, None]+r[None])*.98-L, 0, None); np.fill_diagonal(o, 0); P = (P+(d/L[..., None]*o[..., None]).sum(1)*.32) % T
    for p, a in zip(P, r): R.random() < .93 and stone(st, *p, a*1.06, .55, .35, grey()*1.05, sq=.28)
for i in range({'mud': 420, 'litter': 90, 'cobble': 260, 'moss': 120}[kind]): stone(st, *R.uniform(0, T, 2), R.uniform(.006, .02)*(2.6 if R.random() < .06 else 1), .7, .4, grey()*R.uniform(.7, 1.2), True)
st.done('stones', material('stone', 'T_PolishedConcrete01_BC.png', 1, None, 0, grey=0))
# ---- leaves, cut out of the photograph one by one
im = cv2.imread(SCAN+'T_LeafTree_01_Foliage_CA.png', -1); n, lab, st_, _ = cv2.connectedComponentsWithStats((im[..., 3] > 100).astype(np.uint8)); boxes = [s[:4]/4096 for s in st_[1:] if s[4] > 60000 and s[2] > s[3]*1.2]; print('leaves', len(boxes)); lv = Pile(); g6, f6 = sheet(6, 3)
brown = [(.55, .27, .10), (.42, .20, .09), (.68, .42, .18), (.30, .17, .10), (.48, .33, .20)]
for i in range({'mud': 60, 'litter': 2300, 'cobble': 90, 'moss': 420}[kind]):
    x0, y0, w, h = boxes[R.integers(len(boxes))]; L = R.uniform(.045, .105); u = g6-.5; bend, curl = R.uniform(-.5, .7), R.uniform(0, .9); V = np.c_[u[:, 0]*L, u[:, 1]*L*h/w, L*(bend*u[:, 0]**2+curl*(u[:, 1]*h/w)**2*2)]@turn(R.uniform(0, 6.28), R.normal()*.35, R.normal()*.35).T; p = R.uniform(0, T, 2)
    lv.add(V+[*p, float(hz(*p))+.010+R.uniform(0, .02)], f6, np.c_[x0+g6[:, 0]*w, 1-(y0+(1-g6[:, 1])*h)], np.array(brown[R.integers(5)])*R.uniform(1.6, 3.6))
lv.done('leaves', material('leaf', 'T_LeafTree_01_Foliage_CA.png', 1, None, 0, True, .12))
# ---- dead grass pressed flat, twigs
gr = Pile(); tw = Pile()
for i in range({'mud': 260, 'litter': 9000, 'cobble': 420, 'moss': 700}[kind]):
    L = R.uniform(.06, .22); w = R.uniform(.0012, .0028); a, b = R.uniform(0, 6.28), R.normal()*1.1; t = np.linspace(0, 1, 7); th = a+b*(t-.5); c = np.c_[np.cumsum(np.cos(th)), np.cumsum(np.sin(th))]*L/7; p = R.uniform(0, T, 2); m = np.c_[-np.sin(th), np.cos(th)]*w*(1-t[:, None]*.8); z = hz(c[:, 0]+p[0], c[:, 1]+p[1])+.006+R.uniform(0, .022)*np.sin(t*3.1); V = np.r_[np.c_[c+p-m, z], np.c_[c+p+m, z+w*.6]]
    gr.add(V, [(k, k+1, k+8, k+7) for k in range(6)], np.r_[np.c_[t, t*0], np.c_[t, t*0+1]]*.1+R.uniform(0, 1, 2), np.array([(.62, .50, .30), (.45, .37, .22), (.33, .29, .17), (.70, .60, .42)][R.integers(4)])*R.uniform(.5, 1.25))
for i in range({'mud': 26, 'litter': 170, 'cobble': 22, 'moss': 60}[kind]):
    L = R.uniform(.08, .5); w = L*R.uniform(.010, .02); t = np.linspace(0, 1, 9); a = R.uniform(0, 6.28); th = a+np.cumsum(R.normal(size=9)*.13); c = np.c_[np.cumsum(np.cos(th)), np.cumsum(np.sin(th))]*L/9; p = R.uniform(0, T, 2); z = float(hz(*p))+.012+w; ang = np.arange(6)*math.pi/3; V = np.concatenate([np.c_[c[k, 0]+p[0]-math.sin(th[k])*np.cos(ang)*w*(1-.5*t[k]), c[k, 1]+p[1]+math.cos(th[k])*np.cos(ang)*w*(1-.5*t[k]), z+np.sin(ang)*w*(1-.5*t[k])] for k in range(9)])
    tw.add(V, [(k*6+j, k*6+(j+1) % 6, k*6+6+(j+1) % 6, k*6+6+j) for k in range(8) for j in range(6)], np.concatenate([np.c_[np.arange(6)/12, np.full(6, t[k]*L*2)] for k in range(9)])+R.uniform(0, 1, 2), np.array([1, .95, .9])*R.uniform(.5, 1.3))
gr.done('grass', material('straw', 'T_PolishedConcrete01_BC.png', 1, None, 0, grey=.2)); tw.done('twigs', material('twig', 'T_Bark_01_C.png', 1, None, 0, grey=.7))
if kind == 'moss':  # tufts of tiny pointed leaves, thick on the cushions and thin in the hollows
    ms = Pile(); hue = [(.17, .19, .045), (.12, .145, .035), (.24, .22, .07), (.09, .105, .035)]
    for i in range(52000):
        p = R.uniform(0, T, 2); k = cushions[int(p[1]/T*N) % N, int(p[0]/T*N) % N]
        if R.random() > .30+.55*k: continue
        L = R.uniform(.010, .021); m = 5; a = R.uniform(0, 6.28)+np.arange(m)*6.28/m+R.normal(size=m)*.3; d = np.c_[np.cos(a), np.sin(a)]; z = float(hz(*p)); up = R.uniform(.35, 1.1); V = np.concatenate([np.array([[p[0]-d[j, 1]*L*.13, p[1]+d[j, 0]*L*.13, z+.002], [p[0]+d[j, 1]*L*.13, p[1]-d[j, 0]*L*.13, z+.002], [p[0]+d[j, 0]*L+d[j, 1]*L*.09, p[1]+d[j, 1]*L-d[j, 0]*L*.09, z+L*up], [p[0]+d[j, 0]*L-d[j, 1]*L*.09, p[1]+d[j, 1]*L+d[j, 0]*L*.09, z+L*up]]) for j in range(m)]); ms.add(V, [(j*4, j*4+1, j*4+2, j*4+3) for j in range(m)], np.tile([[0, 0], [.02, 0], [.02, .1], [0, .1]], (m, 1))+R.uniform(0, 1, 2), np.array(hue[R.integers(4)])*R.uniform(1.5, 3.4))
    ms.done('moss', material('moss', 'T_PolishedConcrete01_BC.png', 1, None, 0, grey=.2))
# ---- look straight down
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = T; o = bpy.data.objects.new('c', c); o.location = (T/2, T/2, 5); S.collection.objects.link(o); S.camera = o; S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = False; S.render.resolution_x = S.render.resolution_y = SIZE; S.render.filter_size = 1.2
w = bpy.data.worlds.new('w'); S.world = w; v = S.view_layers[0]; v.use_pass_z = v.use_pass_normal = v.use_pass_diffuse_color = v.use_pass_ambient_occlusion = True; w.light_settings.distance = .12
s = S.render.image_settings
try: s.media_type = 'MULTI_LAYER_IMAGE'
except Exception as e: print(e)
s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '32'; S.render.filepath = f'/tmp/{kind}.exr'; bpy.ops.render.render(write_still=True)
ch = {n: c.pixels.astype(np.float32) for p in OpenEXR.File(f'/tmp/{kind}.exr', separate_channels=True).parts for n, c in p.channels.items()}
def G(*names): return next(np.nan_to_num(ch[n]) for n in ch for k in names if n.endswith(k))
A = np.stack([G('DiffCol.'+x, 'Diffuse Color.'+x) for x in 'RGB'], -1); Nn = np.stack([G('Normal.'+x) for x in 'XYZ'], -1); Nn /= np.linalg.norm(Nn, axis=-1, keepdims=True)+1e-6; ao = G('AO.R', 'Ambient Occlusion.R'); z = 5-G('Depth.Z', 'Depth.V', 'Z.V', 'Depth.X'); lo, hi = np.percentile(z, (1, 99.5)); z = np.clip((z-lo)/(hi-lo), 0, 1); print('height span cm', (hi-lo)*100, 'mean colour', A.mean((0, 1)))
srgb = lambda a: np.where(a <= .0031308, a*12.92, 1.055*np.maximum(a, 1e-6)**(1/2.4)-.055); u8 = lambda a: np.clip(a*255+.5, 0, 255).astype(np.uint8)
cv2.imwrite(OUT+f'T_L_{kind}_BaseColor.png', u8(srgb(A))[..., ::-1]); nn = Nn*.5+.5; nn[..., 1] = 1-nn[..., 1]; cv2.imwrite(OUT+f'T_L_{kind}_Normal.png', u8(nn)[..., ::-1]); cv2.imwrite(OUT+f'T_L_{kind}_AOH.png', u8(np.stack([z*0, z, np.clip(ao, 0, 1)], -1)))
