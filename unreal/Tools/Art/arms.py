"""The three things that lie in the field for him to find, less his staff: a notched sword, a hunting bow and its arrows. Plain, old and used.
   python3 arms.py [see OUT.jpg]      Written in centimetres as Unreal sees them: x to his left, y ahead, z up the weapon. The hand is at the origin (the arrow: its middle)."""
import sys, os, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE+'/../Creatures'); ARG = sys.argv[1:]
from gamekit import *; A = lambda *v: np.array(v, float); O = cv_.SA+'Weapons/'; os.makedirs(O, exist_ok=True); TAU = 2*math.pi; g = np.random.default_rng(11)
def loft(R, caps=True): # rings of the same number of points, one after another
    R = np.asarray(R, float); n, m, _ = R.shape; V = R.reshape(-1, 3); T = [[i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m] for i in range(n-1) for j in range(m)]+[[i*m+j, (i+1)*m+(j+1) % m, (i+1)*m+j] for i in range(n-1) for j in range(m)]
    if caps: V = np.r_[V, R[0].mean(0)[None], R[-1].mean(0)[None]]; T += [[n*m, (j+1) % m, j] for j in range(m)]+[[n*m+1, (n-1)*m+j, (n-1)*m+(j+1) % m] for j in range(m)]
    T = np.array(T); c = V[T]; vol = (np.cross(c[:, 0], c[:, 1])*c[:, 2]).sum(); return V.astype(np.float32), (T if vol > 0 else T[:, ::-1]).astype(np.int32)
ring = lambda m: np.linspace(0, TAU, m, endpoint=False)
nz = lambda p, f, o=3, s=0: noise(np.asarray(p, np.float32)*.01, f*1., o, s) # noise() counts in metres
def sword():
    P = []; z = np.r_[np.linspace(6.4, 66, 86), np.linspace(67, 78.4, 22)]; B = []
    chips = [(g.uniform(14, 70), g.choice([-1, 1]), g.uniform(.25, .75), g.uniform(.12, .42)) for _ in range(17)] # where it has met something harder
    for v in z:
        w = 2.95-.95*(v-6.4)/60; w = w if v < 66 else (2.007*max(0, 1-((v-66)/12.6))**.72); t = .36-.13*(v-6.4)/72; e = [w, w]
        for a, s, r, d in chips: k = 0 if s > 0 else 1; e[k] = max(.05, e[k]-d*math.exp(-((v-a)/r)**2))
        f = .52*float(sm(60-v, 0, 14))*float(sm(v-6, 0, 2)); bend = .22*math.sin(v*.045) # a shallow groove down the middle, and it is no longer quite straight
        pr = [(e[0], 0), (e[0]*.90, t*.34), (e[0]*.48, t*.92), (.42, t*(1-f)), (0, t*(1-f*1.1)), (-.42, t*(1-f)), (-e[1]*.48, t*.92), (-e[1]*.90, t*.34), (-e[1], 0)]; B.append([(x, y+bend, v) for x, y in pr]+[(x, -y+bend, v) for x, y in pr[1:-1]][::-1])
    P.append((*loft(B), 0))
    X = np.linspace(-9.2, 9.2, 30); G = [] # the guard: one bar, drawn out at the ends, knocked a little out of true
    for x in X: r = 1.05+.35*abs(x/9.2)**3-.25*math.exp(-(x/2)**2)*0; a = ring(12); G.append(np.stack([0*a+x, np.sign(np.cos(a))*np.abs(np.cos(a))**.6*r*.62, 5.4+.9*(x/9.2)**2+.25*(x/9.2)+np.sign(np.sin(a))*np.abs(np.sin(a))**.6*r*.72], 1))
    P.append((*loft(G), 1))
    H = [] # the grip: leather wound over wood, worn thin where the fingers go
    for v in np.linspace(-9.4, 4.8, 90): a = ring(20); w = .13*np.abs(np.sin((v*1.35+a/TAU*2.6)*math.pi/2.6)); r = 1.28+.16*math.sin((v+9.4)/14.2*math.pi); H.append(np.stack([np.cos(a)*(r*1.16+w), np.sin(a)*(r*.84+w), 0*a+v], 1))
    P.append((*loft(H), 2)); L = [] # the pommel: a thick iron wheel
    for u in np.linspace(-1, 1, 22): a = ring(26); r = 2.45*(1-abs(u)**4.5)**.42+.02; d = .16*nz(np.stack([np.cos(a)*3, np.sin(a)*3, 0*a+u*3], 1), 40); L.append(np.stack([np.cos(a)*(r+d), 0*a+u*1.05, np.sin(a)*(r+d)*.95-11.4], 1))
    P.append((*loft(L), 1)); return P
def bow():
    P = []; a = ring(14); L = [] # one stave, thick at the grip and thinner to the ends, with the knots the tree had
    for v in np.linspace(-65.5, 65.5, 170):
        u = abs(v)/65.5; w = 1.42+.62*float(sm(u, .08, .22))-1.42*u**1.6; t = 1.55-.42*float(sm(u, .06, .2))-.62*u**1.3; y = -15.6*u**2.1+(.9*float(sm(u, .9, 1.))); x = .55*math.sin(v*.07+1)*u; k = sum(s*math.exp(-((v-c)/1.3)**2) for c, s in ((-41, .28), (23, .32), (49, .2), (-19, .22)))
        q = np.stack([np.cos(a)*(w+k)+x, np.sign(np.sin(a))*np.abs(np.sin(a))**.8*(t+k*.7)+y, 0*a+v], 1); q[:, :2] += (nz(q, 26, 3, 3)*.16)[:, None]*np.stack([np.cos(a), np.sin(a)], 1); L.append(q)
    P.append((*loft(L), 3))
    def wrap(z0, z1, pitch, out, mat): # cord or leather wound round the stave
        Q = []
        for v in np.arange(z0, z1, .16):
            i = int(np.clip((v+65.5)/131*169, 0, 169)); c = L[i].mean(0); e = min(1, (v-z0)/.5, (z1-v)/.5); b = a+0; d = L[i]-c; Q.append(np.c_[c[None, :2]+d[:, :2]*(1+(out+.10*np.abs(np.sin((v/pitch+b/TAU)*math.pi)))*max(e, .02)/np.linalg.norm(d[:, :2], axis=1))[:, None], 0*a+v])
        P.append((*loft(Q), mat))
    wrap(-6.4, 6.0, 1.15, .22, 2); [wrap(s*c-.0, s*c+w, .34, .13, 4) for s, c, w in ((1, 59.5, 3.6), (-1, 63.0, 3.6), (1, 34, 2.2), (-1, 28, 2.6))]; return P
def arrow():
    P = []; a = ring(8); P.append((*loft([np.stack([np.cos(a)*.40+.12*math.sin(v*.05), np.sin(a)*.40, 0*a+v], 1) for v in np.linspace(-39, 34.6, 40)]), 3)); H = []
    for v, w, t in ((33.0, .56, .56), (35.0, .58, .54), (35.4, 1.15, .30), (36.4, 1.02, .28), (38.4, .55, .20), (39.6, .06, .05)): H.append(np.stack([np.cos(a)*w, np.sin(a)*t, 0*a+v], 1))
    P.append((*loft(H), 1)); P.append((*loft([np.stack([np.cos(a)*(.46+.05*math.sin(v*14)), np.sin(a)*(.46+.05*math.sin(v*14)), 0*a+v], 1) for v in np.linspace(30.8, 33.4, 18)]), 4))
    for k in range(3): # goose, cut by eye, the worse for wet
        d = A(math.cos(k*TAU/3+.5), math.sin(k*TAU/3+.5), 0); e = A(-d[1], d[0], 0); s = np.linspace(0, 1, 14); h = 1.55*np.minimum(1, s*4)**.7*(1-.55*s)*(1+.10*np.sin(s*31+k)); rows = [[d*.36+e*.07*q+A(0, 0, -36.5+11*u), d*(.36+max(hh, .03))+e*(.03*q+.10*math.sin(u*9))+A(0, 0, -36.5+11*u-.9*hh*.5)] for q in (1, -1) for u, hh in zip(s, h)]; n = len(s); r = [[rows[i][0], rows[i][1], rows[i+n][1], rows[i+n][0]] for i in range(n)]; P.append((*loft(r), 5))
    return P
#        steel(rust, wiped)      iron              leather           wood            sinew/cord         feather
MAT = [((.20, .195, .185), .40, 1.), ((.085, .078, .072), .58, .9), ((.050, .030, .019), .78, 0), ((.105, .062, .033), .72, 0), ((.150, .115, .074), .85, 0), ((.27, .255, .225), .92, 0)]
def build(name, parts, S_, reach):
    off = 0; V, T, M = [], [], []
    for v, t, m in parts: V.append(v); T.append(t+off); M.append(np.full(len(v), m)); off += len(v)
    V, T, M = np.concatenate(V), np.concatenate(T), np.concatenate(M); N = normals(V, T).astype(np.float32); Pm = V*.01; pos = np.zeros(len(V)); [pos.__setitem__(M == k, 1.) for k in ()]
    ao = Shade([(Pm, T)])(Pm, N, 24, .10); m, T2, uv = unwrap(Pm, T, np.where(M == 0, 1.5, 1.).astype(float), S_); P, N, M, ao = Pm[m], N[m], M[m], ao[m]; s = Sheet(P, N, T2, uv, S_); p = s.P*100; mt = np.round(s.at(M.astype(np.float32))).astype(int); a = np.clip(s.at(ao)*1.1, 0, 1); n1, n2, n3, n4 = nz(p, 14, 4, 1), nz(p, 60, 4, 2), nz(p, 240, 3, 3), nz(p*A(1, 1, .06), 420, 3, 4); base = np.array([q[0] for q in MAT], np.float32)[mt]; rough = np.array([q[1] for q in MAT], np.float32)[mt]; metal = np.array([q[2] for q in MAT], np.float32)[mt]; hg = np.zeros(len(p)); on = lambda *k: np.isin(mt, k)*1.
    # steel: rust that began in the groove and at the guard, scratches along it, a bright line where it has been put to a stone
    st = on(0); edge = np.clip(np.abs(p[:, 0])/np.maximum(2.95-.95*(p[:, 2]-6.4)/60, .3), 0, 1.2); rust = sm(n1*.75+n2*.5+.45*(1-edge)-.10+.5*sm(12-p[:, 2], 0, 5), -.05, .55)*st; pit = sm(n3+.6*n2, .25, .6)*rust; c = base*(1+.20*n4*(st+on(1))+.12*n1)[:, None]; c = mix(c, C3(.115, .046, .020)*(1+.5*n3)[:, None], rust*.92); c = mix(c, C3(.024, .016, .013), pit*.6); honed = st*sm(edge+.10*n2, .90, .99)*(1-.6*rust); c = mix(c, C3(.40, .39, .37), honed*.75); rough = rough+.42*rust-.10*honed+.10*n4*st; metal = metal*(1-.92*rust); hg += -.00014*pit*st+.00004*n4*(st+on(1))-.00006*rust*n3
    ir = on(1); r2 = sm(n1+.6*n2, .15, .7)*ir; c = mix(c, C3(.085, .036, .018)*(1+.4*n3)[:, None], r2*.75); metal *= 1-.8*r2; rough += .25*r2; hg += ir*(.00016*n2+.00008*n3) # hammered, never filed smooth
    le = on(2); c = c*(1+le*(.35*n2+.2*n3))[:, None]; worn = le*sm(a+.25*n2, .72, .98); c = mix(c, C3(.105, .066, .042), worn*.5); rough -= .22*worn; hg += le*(.00010*n3+.00008*n2)
    wo = on(3); gr = nz(p*A(1, 1, .045), 190, 4, 8)*1.7+.7*n4; c = c*(1+wo*(.30*gr+.20*n1))[:, None]; hand = wo*sm(14-np.abs(p[:, 2]), 0, 9); c = mix(c, c*.55, hand*.7); rough -= .16*hand; hg += wo*.00012*gr
    co = on(4); c = c*(1+co*(.35*n3+.2*n2))[:, None]; fe = on(5); barb = np.sin((p[:, 2]*1.2+np.hypot(p[:, 0], p[:, 1])*1.5)*9); c = c*(1+fe*(.22*barb+.25*n1-.35*sm(np.sin(p[:, 2]*2.1+1), .6, .9)))[:, None]; hg += fe*.00006*barb
    grime = sm(n1*.7+n2*.5+(1-a)*1.6+.12, .18, .85)*(1-.6*honed); c = mix(c, C3(.022, .017, .013), grime*.74); rough = np.clip(rough+.12*grime, .22, .97)
    write(O+f'T_{name}', s, c*(.55+.45*a)[:, None], a, rough, np.clip(metal*(1-.5*grime), 0, 1), relief(s, s.N, hg, *grads(P, T2, uv)))
    bpy.ops.wm.read_factory_settings(use_empty=True); f = A(1, -1, 1); q = (P*f).astype(np.float32); me = bpy.data.meshes.new('SM_'+name); t = T2[:, ::-1]; me.from_pydata(q.tolist(), [], t.tolist()); o = bpy.data.objects.new('SM_'+name, me); bpy.context.scene.collection.objects.link(o); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', (uv*[1, -1]+[0, 1])[t.ravel()].astype(np.float32).ravel()); me.materials.append(bpy.data.materials.new('M_'+name)); me.polygons.foreach_set('use_smooth', [True]*len(t)); me.normals_split_custom_set_from_vertices((N*f).tolist()); cv_.fbx([o], O+f'SM_{name}.fbx'); print(name, len(t), 'triangles', V.min(0).round(1), V.max(0).round(1), flush=True); bpy.ops.wm.save_as_mainfile(filepath=f'/tmp/h1/SM_{name}.blend')
if ARG[:1] != ['see']:
    want = ARG or ['Sword', 'Bow', 'Arrow']; [build(n, f(), s, 1) for n, f, s in (('Sword', sword, 1024), ('Bow', bow, 1024), ('Arrow', arrow, 512)) if n in want]
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
    for i, n in enumerate(('Sword', 'Bow', 'Arrow')):
        with bpy.data.libraries.load(f'/tmp/h1/SM_{n}.blend') as (a, b): b.objects = list(a.objects)
        o = b.objects[0]; S.collection.objects.link(o); o.rotation_euler = (0, math.radians(90), math.radians(90)) if n != 'Bow' else (0, math.radians(90), math.radians(0)); o.location = (-.30 if n == 'Sword' else 0, .30-.27*i, .02); m = o.data.materials[0]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); Nn = nt.nodes.new; K = nt.links.new; u = Nn('ShaderNodeOutputMaterial'); bs = Nn('ShaderNodeBsdfPrincipled')
        def tx(k, cs): t = Nn('ShaderNodeTexImage'); t.image = bpy.data.images.load(O+f'T_{n}_{k}.png'); t.image.colorspace_settings.name = cs; return t
        c, r, nn = tx('BaseColor', 'sRGB'), tx('ORM', 'Non-Color'), tx('Normal', 'Non-Color'); sp = Nn('ShaderNodeSeparateColor'); K(r.outputs[0], sp.inputs[0]); K(c.outputs[0], bs.inputs['Base Color']); K(sp.outputs[1], bs.inputs['Roughness']); K(sp.outputs[2], bs.inputs['Metallic']); sn, cb, inv = Nn('ShaderNodeSeparateColor'), Nn('ShaderNodeCombineColor'), Nn('ShaderNodeInvert'); K(nn.outputs[0], sn.inputs[0]); K(sn.outputs[0], cb.inputs[0]); K(sn.outputs[1], inv.inputs['Color']); K(inv.outputs[0], cb.inputs[1]); K(sn.outputs[2], cb.inputs[2]); nm = Nn('ShaderNodeNormalMap'); K(cb.outputs[0], nm.inputs['Color']); K(nm.outputs[0], bs.inputs['Normal']); K(bs.outputs[0], u.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=9); f = bpy.context.object; m = bpy.data.materials.new('f'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.045, .042, .038, 1); f.data.materials.append(m)
    def light(p, e, col, size): l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.color = col; l.size = size; q = bpy.data.objects.new('a', l); S.collection.objects.link(q); q.location = p; q.rotation_euler = (-mathutils.Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    light((-1.4, 1.2, 1.3), 34, (.75, .85, 1), .7); light((1.5, -.6, .9), 22, (1, .75, .5), .5); light((0, -1.6, 1.8), 14, (1, 1, 1), 1.5); w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.10, .12, .15, 1)
    cd = bpy.data.cameras.new('c'); cd.lens = 62; co = bpy.data.objects.new('c', cd); S.collection.objects.link(co); co.location = (.06, -.95, 2.1); co.rotation_euler = (mathutils.Vector((0, -.09, 0))-co.location).to_track_quat('-Z', 'Y').to_euler(); S.camera = co; S.render.engine = 'CYCLES'; S.cycles.samples = 48; S.cycles.use_denoising = True; S.render.resolution_x, S.render.resolution_y = 1500, 900; S.view_settings.view_transform = 'AgX'; S.render.image_settings.file_format = 'JPEG'; S.render.filepath = ARG[1]; bpy.ops.render.render(write_still=True)
