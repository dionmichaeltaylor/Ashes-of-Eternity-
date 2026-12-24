"""Shared pieces for outdoor areas: land, timber, thatch, trees, packing, baking and writing. Used by greyhaven.py and chapel.py."""
import sys, os, json, math, time, numpy as np
OUT = sys.argv[1]; SPP = int(sys.argv[2]) if len(sys.argv) > 2 else 48; LM = int(sys.argv[3]) if len(sys.argv) > 3 else 2048
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../crypt/room.py')).read(); _a = _s.index("os.makedirs(OUT"); _b = _s.index("# ---------------------------------------------------------------- floor: uneven rows")
exec(_s[_a:_b]); exec(_s[_s.index("def wall(o, u, L"):_s.index("door = lambda a, z")]); exec(_s[_s.index("def arch(c, u, r"):_s.index("for sx in (-1, 1):\n    for c in NY")]); exec(_s[_s.index("def drum(c, L"):_s.index("drum((7.1, 1.1")])
MATS = ['ground', 'floor', 'wall', 'wood', 'plaster', 'thatch', 'metal', 'cloth', 'bark', 'glass', 'bone', 'flesh', 'wax']; A = lambda *a: np.array(a, float); smooth = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x, float)-a)/(b-a), 0, 1))
marks = {}  # named places the game needs: smoke, flames, trees, posts ...
def mark(k, *v): marks.setdefault(k, []).append([round(float(a), 3) for a in v])
def sheet(mat, P, uvs=1., tint=1., dens=1., flip=False, uvoff=None, size=None):
    P = np.asarray(P, float); nu, nv = P.shape[:2]; du = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); dv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))]); Uu, Vv = np.meshgrid(du, dv, indexing='ij'); o = U(0, 9, 2) if uvoff is None else uvoff
    add(mat, P.reshape(-1, 3), gridF(nu, nv, flip), np.stack([Uu.ravel(), Vv.ravel()], 1)*uvs+o, np.stack([Uu.ravel()/max(du[-1], 1e-6), Vv.ravel()/max(dv[-1], 1e-6)], 1), size or (max(du[-1], .05), max(dv[-1], .05)), tint, dens)
def beam(p, q, w=.16, h=None, mat='wood', tint=1., seg=3, warp=.012, dens=.9, ends=True, roll=0.):
    """A squared timber from p to q, a little crooked, edges worn."""
    h = h or w; p, q = A(*p), A(*q); d = q-p; L = np.linalg.norm(d); d /= L; up = ez if abs(d[2]) < .95 else ex; s = np.cross(d, up); s /= np.linalg.norm(s); u = np.cross(s, d); cr, sr = math.cos(roll), math.sin(roll); s, u = s*cr+u*sr, u*cr-s*sr; b = min(w, h)*.12; ring = [(-w/2, -h/2+b), (-w/2, h/2-b), (-w/2+b, h/2), (w/2-b, h/2), (w/2, h/2-b), (w/2, -h/2+b), (w/2-b, -h/2), (-w/2+b, -h/2), (-w/2, -h/2+b)]; ring = np.array(ring); ph = U(0, 99); T = np.linspace(0, 1, seg+1); V = []
    for t in T: j = np.array([float(vn(ph, t*L*1.3, 0)), float(vn(ph+9, t*L*1.3, 5))])*warp; c = p+d*L*t+s*j[0]+u*j[1]; V.append(c+np.outer(ring[:, 0], s)+np.outer(ring[:, 1], u))
    V = np.stack(V, 0); per = 2*(w+h); add(mat, V.reshape(-1, 3), gridF(seg+1, 9), np.stack([np.tile(np.linspace(0, per, 9), seg+1), np.repeat(T*L, 9)], 1)+U(0, 9, 2), np.stack([np.tile(np.linspace(0, 1, 9), seg+1), np.repeat(T, 9)], 1), (per, L), tint, dens)
    if ends:
        for c, sg in ((p, -1), (q, 1)): P = np.array([[c+s*a*w/2*.92+u*b_*h/2*.92 for b_ in (-1, 1)] for a in (-1, 1)]); sheet(mat, P, 1., tint*1.15, dens, flip=sg < 0)
def planks(o, u, v, L, H, mat='wood', w=.22, tint=1., hole=None, gap=.012, thick=.035, dens=.8, miss=0.):
    """Upright boards along u, each its own tone. hole(a) can shorten or drop a board: returns (from, to) or None."""
    o, u, v = A(*o), A(*u), A(*v); n = np.cross(u, v); a = 0
    while a < L-.02:
        k = min(U(.75, 1.25)*w, L-a); z0, z1 = 0, H*U(.985, 1.01); r = hole(a+k/2) if hole else (0, 0)
        if r is not None and U() > miss:
            for y0, y1 in ([(z0, z1)] if r == (0, 0) else [(z0, r[0]), (r[1], z1)]):
                if y1-y0 < .06: continue
                off = U(-.012, .018); c = o+u*(a+gap)+n*off; m = max(2, int((y1-y0)/.8)+1); t = np.linspace(y0, y1, m); P = np.stack([np.stack([c+u*x+v*q+n*(thick*e+.008*float(vn(a, q*2, x))) for q in t]) for x, e in ((0, 0), (.012, 1), (k-gap*2-.012, 1), (k-gap*2, 0))]); sheet(mat, P, 1., tint*U(.72, 1.18), dens)
        a += k
def place(fn, x, y, yaw=0., z=None):
    """Builds something at the origin, then sets it down on the land, turned."""
    i0, l0, s0 = len(pieces), len(lights), len(solid); m0 = {k: len(v) for k, v in marks.items()}; fn(); zz = land(x, y) if z is None else z; c, s = math.cos(yaw), math.sin(yaw); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); t = A(x, y, zz)
    for p in pieces[i0:]: p['V'] = p['V']@R.T+t
    for i in range(l0, len(lights)): l = lights[i]; lights[i] = (l[0], R@l[1]+t)+tuple(l[2:])
    for q in solid[s0:]:
        a = R@A(q['x'], -q['z'], 0)+t; q['x'], q['z'] = round(float(a[0]), 3), round(float(-a[1]), 3)
        if q['k'] == 'b' and abs(yaw) > .01: q['k'] = 'o'; q['a'] = round(yaw, 4)
    for k, v in marks.items():
        for i in range(m0.get(k, 0), len(v)): a = R@A(*v[i][:3])+t; v[i][:3] = [round(float(b), 3) for b in a]
def terrain(x0, x1, y0, y1, step=.5, chunk=8., dens=.42):
    n = int(round(chunk/step))+1; tl = 0
    for cx in np.arange(x0, x1-.01, chunk):
        for cy in np.arange(y0, y1-.01, chunk):
            gx, gy = np.linspace(cx, cx+chunk, n), np.linspace(cy, cy+chunk, n); X, Y = np.meshgrid(gx, gy, indexing='ij'); Z = land(X, Y); V = np.stack([X, Y, Z], -1).reshape(-1, 3); B, C_ = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing='ij'); add('ground', V, gridF(n, n), V[:, :2], np.stack([B.ravel(), C_.ravel()], 1), (chunk, chunk), .77, dens, True); tl += 1
    return tl
def tree(x, y, h=7., r=.26, lean=(0, 0), leaves=True, dead=False, seed=None, spread=1., twigs=5, z=None):
    """A trunk with limbs; the leaves are put on in the game."""
    g = np.random.default_rng(seed if seed is not None else int(U(0, 1e6))); b = A(x, y, (float(land(x, y)) if z is None else z)-.15); n = 9; t = np.linspace(0, 1, n); w = g.uniform(0, 9); P = b+np.stack([lean[0]*h*t**1.4+.05*h*np.sin(t*4+w)*t, lean[1]*h*t**1.4+.05*h*np.cos(t*3.3+w)*t, h*t], 1); R = r*(1-.82*t)*(1+.9*np.exp(-t*14)); tube(P, R, 'bark', 9, U(.8, 1.1), .7, .30)
    for k in range(4): a = k*TAU/4+w; tube([b+A(math.cos(a)*r*.7, math.sin(a)*r*.7, .42), b+A(math.cos(a)*r*1.9, math.sin(a)*r*1.9, .16), b+A(math.cos(a+.3)*r*3.4, math.sin(a+.3)*r*3.4, .02)], [r*.42, r*.34, r*.08], 'bark', 6, .9, .5, .2)
    m = twigs+(3 if dead else 0)
    for i in range(m):
        k = .38+.58*i/max(m-1, 1); s = P[0]*0+np.array([np.interp(k, t, P[:, j]) for j in range(3)]); a = i*2.4+w; L = h*g.uniform(.26, .42)*(1.15-k*.6)*spread; d = A(math.cos(a), math.sin(a), g.uniform(.25, .85)); u = np.linspace(0, 1, 6); Q = s+np.outer(u, d)*L+np.stack([.10*L*np.sin(u*5+i), .10*L*np.cos(u*4+i), -.12*L*u*u*(0 if dead else 1)], 1); q = r*(1-.8*k)*.55; tube(Q, q*(1-u)**.8+.012, 'bark', 6, U(.8, 1.05), .5, .25)
        for j in range(2 if not dead else 3): e = Q[2+j]; f = A(math.cos(a+(j*2-1)*.9), math.sin(a+(j*2-1)*.9), .5)*L*.42; tube([e, e+f*.6, e+f+A(0, 0, .05*L)], [q*.4, q*.25, .008], 'bark', 4, .95, .4, .1); leaves and mark('leaf', *(e+f), L*.62)
        if leaves: mark('leaf', *Q[-1], L*.80); mark('leaf', *Q[3], L*.6)
    if leaves: mark('leaf', *P[-1], h*.20)
    solid.append(dict(k='c', x=round(x, 3), z=round(-y, 3), r=round(max(r*1.35, .24), 3))); return P
def barrel(x, y, h=.86, r=.32, z=0.): lathe((x, y, z), [(r*.82, 0), (r*.95, h*.2), (r, h*.5), (r*.95, h*.8), (r*.82, h), (r*.76, h), (r*.74, h-.05), (0, h-.05)], 'wood', 14, rough=.004, tint=U(.8, 1.1)); [lathe((x, y, z+h*k), [(r*q, 0), (r*q+.012, .01), (r*q+.012, .04), (r*q, .05)], 'metal', 14, rough=0, dens=.5) for k, q in ((.16, .94), (.74, .96))]; circle(x, y, r+.06)
def crate(x, y, w=.6, z=0., yaw=0.):
    ca, sa = math.cos(yaw), math.sin(yaw); u, v = A(ca, sa, 0), A(-sa, ca, 0); c = A(x, y, z)
    for n, a in ((u, v), (-u, -v), (v, -u), (-v, u)): planks(c+n*w/2-a*w/2, a, ez, w, w, w=w/3.2, dens=.7)
    planks(c+ez*w-u*w/2-v*w/2, u, v, w, w, w=w/3.2, dens=.7); solid.append(dict(k='c', x=x, z=-y, r=w*.62))
def rail(P, h=1.12, step=2.2, rails=2, r=.05):
    P = [A(*p) for p in P]
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b-a); m = max(1, int(round(L/step))); q = [a+(b-a)*i/m for i in range(m+1)]; q = [A(k[0], k[1], land(k[0], k[1])) for k in q]
        for k in q: beam(k-ez*.2, k+ez*h*U(.92, 1.08)+A(U(-.05, .05), U(-.05, .05), 0), .17, .15, tint=U(.6, .95), seg=2, warp=.03)
        for i in range(m):
            for j in range(rails):
                if U() < .06: continue
                z = h*(.45+.42*j); d = (q[i+1]-q[i]); d /= np.linalg.norm(d); beam(q[i]-d*.10+ez*(z+U(-.04, .04)), q[i+1]+d*.10+ez*(z+U(-.04, .04)), .085, .15, tint=U(.65, 1.05), seg=3, warp=.045, dens=.7)
        c = (a+b)/2; solid.append(dict(k='o', x=round(float(c[0]), 3), z=round(float(-c[1]), 3), w=round(float(L), 3), d=.22, a=round(math.atan2(b[1]-a[1], b[0]-a[0]), 4), low=1))
# ================================================================ pack, bake, write
def finish(name, sun_dir, sun, sky, bounds, fires=190., glow=6.5, chunk=16., spp=None, extra=None):
    global pieces
    spp = spp or SPP
    def pack(D):
        R = sorted(range(len(pieces)), key=lambda i: -min(pieces[i]['size'][1]*pieces[i]['dens'], 12)); x = y = row = 0; out = {}
        for i in R:
            p = pieces[i]; w, h = [max(4, int(math.ceil(s*D*p['dens'])))+3 for s in p['size']]; rot = h > w and h > 100; w, h = (h, w) if rot else (w, h)
            if w > LM: return None
            if x+w > LM: x = 0; y += row; row = 0
            if y+h > LM: return None
            out[i] = (x, y, w, h, rot); x += w; row = max(row, h)
        return out
    D = 60.*LM/2048
    while (pk := pack(D)) is None: D *= .97
    nv = sum(len(p['V']) for p in pieces); V = np.zeros((nv, 3), np.float32); T = np.zeros((nv, 2), np.float32); L = np.zeros((nv, 2), np.float32); C = np.ones((nv, 4), np.float32); F = []; FM = []; o = 0; fl = []
    for i, p in enumerate(pieces):
        n = len(p['V']); x, y, w, h, rot = pk[i]; l = p['luv'][:, ::-1] if rot else p['luv']; V[o:o+n] = p['V']; T[o:o+n] = p['uv']; L[o:o+n] = (np.array([x, y])+1.5+l*np.array([w-3, h-3]))/LM; C[o:o+n, 0] = p['tint']; F.append(p['F']+o); FM.append(np.full(len(p['F']), MATS.index(p['mat'])))
        if p['floor']: fl.append((o, n))
        o += n
    F = np.concatenate(F); FM = np.concatenate(FM); dr = np.zeros((nv, 3))
    for l in lights: d = np.asarray(l[1])-V; r2 = (d**2).sum(1)+.05; dr += d/r2[:, None]**1.9*(l[2] if len(l) > 2 else 9.)
    dr /= np.linalg.norm(dr, axis=1)[:, None]+1e-9; C[:, 0] = np.clip(C[:, 0]/1.3, 0, 1); C[:, 1] = dr[:, 0]*.5+.5; C[:, 2] = dr[:, 2]*.5+.5; C[:, 3] = -dr[:, 1]*.5+.5
    print(name, 'pieces', len(pieces), 'texels/m', round(D, 1), 'verts', nv, 'tris', len(F)*2, 'lights', len(lights), flush=True); X0, X1, Y0, Y1 = bounds; g = lambda a: [round(float(b), 3) for b in a]
    J = dict(bounds=[X0, -Y1, X1, -Y0], solid=solid, lights=[g((l[1][0], l[1][2], -l[1][1], l[2] if len(l) > 2 else 9.))+[l[0]] for l in lights], sun=g((-sun_dir[0], -sun_dir[2], sun_dir[1])), lm=LM); J.update({k: [g([v[0], v[2], -v[1]]+v[3:]) for v in vs] for k, vs in marks.items()}); extra and J.update(extra)
    st = .5; gx, gy = np.arange(X0-4, X1+4.01, st), np.arange(Y0-4, Y1+4.01, st); GX, GY = np.meshgrid(gx, gy); H = walk(GX, GY).astype(np.float32)[::-1]; H.tofile(f'{OUT}/{name}.bin'); J['height'] = [X0-4, -float(gy[-1]), st, len(gx), len(gy)]; json.dump(J, open(f'{OUT}/{name}.json', 'w'))
    import bpy; from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.polygons.foreach_set('material_index', FM.astype(np.int32)); li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); uv = me.uv_layers.new(name='Light'); uv.data.foreach_set('uv', L[li].ravel()); ob = bpy.data.objects.new(name, me); S.collection.objects.link(ob)
    BASE = dict(ground=(.17, .14, .085), floor=(.20, .19, .18), wall=(.24, .22, .20), wood=(.20, .14, .09), plaster=(.46, .41, .33), thatch=(.30, .23, .13), metal=(.06, .05, .045), cloth=(.25, .06, .04), bark=(.13, .10, .075), glass=(.05, .04, .03), bone=(.42, .36, .27), flesh=(.30, .05, .045), wax=(.6, .5, .36)); img = {k: bpy.data.images.new(k, LM, LM, alpha=False, float_buffer=True) for k in ('moon', 'glow', 'fire')}; nodes = []
    for m in MATS: M = bpy.data.materials.new(m); M.use_nodes = True; b = M.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*BASE[m], 1); b.inputs['Roughness'].default_value = 1.; me.materials.append(M); t = M.node_tree.nodes.new('ShaderNodeTexImage'); M.node_tree.nodes.active = t; nodes.append(t)
    if '--mesh' not in sys.argv:
        S.render.engine = 'CYCLES'; S.cycles.samples = spp; S.cycles.diffuse_bounces = 3; S.cycles.max_bounces = 4; S.cycles.use_adaptive_sampling = False; S.cycles.sample_clamp_indirect = 6; S.render.bake.margin = 3; S.render.bake.margin_type = 'EXTEND'
        if marks.get('leaf'): # leaves throw soft, broken shade
            rl = np.random.default_rng(3); q = []
            for lx, ly, lz, ls in marks['leaf']:
                for _ in range(9): c = A(lx, ly, lz)+rl.normal(0, 1, 3)*ls*.5; a, b = rl.normal(0, 1, 3), rl.normal(0, 1, 3); a /= np.linalg.norm(a); b -= a*(a@b); b /= np.linalg.norm(b); k = ls*.30; q += [c-a*k-b*k, c+a*k-b*k, c+a*k+b*k, c-a*k+b*k]
            lm_ = bpy.data.meshes.new('leaf'); lm_.from_pydata([tuple(v) for v in q], [], [(i, i+1, i+2, i+3) for i in range(0, len(q), 4)]); S.collection.objects.link(bpy.data.objects.new('leaf', lm_))
        def light(kind, loc, col, e, **k): d = bpy.data.lights.new('l', kind); d.color = col; d.energy = e; q = bpy.data.objects.new('l', d); q.location = loc; S.collection.objects.link(q); [setattr(d, a, b) for a, b in k.items()]; return q
        W = bpy.data.worlds.new('W'); S.world = W; W.use_nodes = True; bg = W.node_tree.nodes['Background']
        def bake(key):
            for t in nodes: t.image = img[key]
            bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; t0 = time.time(); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}); print(name, key, 'baked in', round(time.time()-t0), 's', flush=True); a = np.zeros(LM*LM*4, np.float32); img[key].pixels.foreach_get(a); a = a.reshape(LM, LM, 4)[::-1, :, :3]; np.save(f'{OUT}/{name}_{key}.npy', a)
        m = light('SUN', (0, 0, 30), sun[0], sun[1], angle=sun[2]); m.rotation_euler = Vector(sun_dir).to_track_quat('-Z', 'Y').to_euler(); bg.inputs[0].default_value = (*sky[0], 1); bg.inputs[1].default_value = sky[1]; bake('moon'); m.data.energy = 0; bg.inputs[1].default_value = 0
        for kinds, key in ((('g',), 'glow'), (('b', 'v'), 'fire')): # small lamps in one picture; what burns, or the shrine, in the other
            q = [light('POINT', l[1], (1., 1., 1.), (l[2] if len(l) > 2 else 9.)*glow if l[0] == 'g' else fires*(l[2] if len(l) > 2 else 1.), shadow_soft_size=.10 if l[0] == 'g' else .5) for l in lights if l[0] in kinds]
            if q: bake(key)
            else: np.save(f'{OUT}/{name}_{key}.npy', np.zeros((LM, LM, 3), np.float32))
            [bpy.data.objects.remove(o_) for o_ in q]
    # write it in blocks of land, so what is far away is not drawn
    bpy.data.objects.remove(ob); cen = V[F].mean(1); key = np.floor(cen[:, 0]/chunk).astype(int)*1000+np.floor(cen[:, 1]/chunk).astype(int); ms = [bpy.data.materials.get(m) for m in MATS]; bpy.ops.object.select_all(action='DESELECT')
    for k in np.unique(key):
        f = np.where(key == k)[0]; vi, inv = np.unique(F[f].ravel(), return_inverse=True); me = bpy.data.meshes.new(f'B{k}'); me.from_pydata(V[vi].tolist(), [], inv.reshape(-1, 4).tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); us = np.unique(FM[f]); me.polygons.foreach_set('material_index', np.searchsorted(us, FM[f]).astype(np.int32)); li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
        for i in us: me.materials.append(ms[i])
        for nme, D_ in (('UVMap', T), ('Light', L)): q = me.uv_layers.new(name=nme); q.data.foreach_set('uv', D_[vi][li].ravel())
        ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); ca.data.foreach_set('color', C[vi][li].ravel()); me.color_attributes.active_color = ca; me.color_attributes.render_color_index = 0; me.uv_layers.active = me.uv_layers['UVMap']; q = bpy.data.objects.new(f'B{k}', me); S.collection.objects.link(q); q.select_set(True); bpy.context.view_layer.objects.active = q
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb', use_selection=True, export_yup=True, export_animations=False, export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
    fp = [];  # what light a body on each patch of ground gets
    for o_, n_ in fl:
        k = np.arange(o_, o_+n_, max(1, n_//140)); fp.append(np.concatenate([V[k][:, :2], L[k]*LM, np.full((len(k), 1), 3)], 1))
    np.save(f'{OUT}/{name}_floor.npy', np.concatenate(fp)); print('written', name, os.path.getsize(f'{OUT}/{name}.glb')//1024, 'KB', flush=True)
