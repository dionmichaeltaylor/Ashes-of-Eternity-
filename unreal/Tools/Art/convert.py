"""Turns the Godot game's characters into Unreal ones: a clean unwrap, painted 4K maps, a skeleton Unreal likes, and the recorded motion.
   python3 convert.py knight|staff|motion [out]      Needs bpy, numpy, opencv, xatlas."""
import bpy, numpy as np, sys, os, math, json, mathutils, cv2, ctypes
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE+'/../../..'); ART = ROOT+'/crypt/art/'; sys.path.insert(0, ROOT+'/tools/enemies'); from forge import *
SA = ROOT+'/unreal/SourceArt/'
def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.environ.get(name.upper()+'_GLB', ART+name+'.glb')); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith('Ico')]
    arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None); ob = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
    if arm: arm.animation_data_clear(); arm.data.pose_position = 'REST'
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    return arm, ob
def arrays(ob):
    me = ob.data; me.calc_loop_triangles(); g = lambda c, n, k, w, t=np.float32: (lambda a: (c.foreach_get(k, a), a.reshape(-1, w) if w > 1 else a)[1])(np.empty(n*w, t)); L_ = g(me.loop_triangles, len(me.loop_triangles), 'loops', 3, np.int32); vi = g(me.loops, len(me.loops), 'vertex_index', 1, np.int32); V = g(me.vertices, len(me.vertices), 'co', 3); CN = g(me.corner_normals, len(me.loops), 'vector', 3)
    uv = [g(u.data, len(me.loops), 'uv', 2) for u in me.uv_layers]; col = g(me.color_attributes[0].data, len(me.color_attributes[0].data), 'color', 4) if me.color_attributes else None
    if col is not None and me.color_attributes[0].domain == 'POINT': col = col[vi]
    return V, vi, L_, CN, uv, col
def forged(P, N, s): # the steel out of the menu painting (steel_from_menu.py), laid on from three sides
    im = np.load(os.environ.get('STEEL', '/home/claude/steel.npy')); h, w = im.shape[:2]; k = np.abs(N)**6; k /= k.sum(1, keepdims=True)+1e-6; r = np.zeros((len(P), 3), np.float32)
    for a, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))): u = ((P[:, i]*s) % 1*w).astype(np.float32); v = ((-P[:, j]*s) % 1*h).astype(np.float32); r += cv2.remap(im, u.reshape(-1, 1)[:, 0][None].reshape(-1, 1024) if 0 else u[None, :] if len(u) < 32000 else None, None, 1) if 0 else im[v.astype(int) % h, u.astype(int) % w]*k[:, a:a+1]
    return r
def unwrap(P, T, scale, size, pad=6):
    import xatlas; at = xatlas.Atlas(); at.add_mesh(f32(P*scale[:, None]), T.astype(np.uint32)); co = xatlas.ChartOptions(); co.max_iterations = 3; co.max_cost = 2.4; po = xatlas.PackOptions(); po.resolution = size; po.padding = pad; po.bilinear = True; at.generate(co, po); assert at.atlas_count == 1, at.atlas_count; m, t, u = at[0]; print('unwrapped: %.0f%% used' % (at.utilization*100)); return m, t.astype(int), u
class Sheet:
    """Every texel of a texture, and where on the body it is."""
    def __init__(s, P, N, T, uv, n):
        s.n = n; ID = np.full((n, n), -1, np.int32); BC = np.zeros((n, n, 2), np.float32); L.raster(fp(f32(uv[T].reshape(-1, 6))), len(T), n, ID.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), fp(BC)); s.mask = ID >= 0; s.ys, s.xs = np.where(s.mask); s.t = ID[s.ys, s.xs]; u, v = BC[s.ys, s.xs].T; s.w = np.stack([1-u-v, u, v], 1).astype(np.float32); s.T = T
        s.P = s.at(P); s.N = norm(s.at(N)).astype(np.float32); a, b, c = [P[T[:, i]] for i in range(3)]; fn = np.cross(b-a, c-a); ua, ub, uc = [uv[T[:, i]] for i in range(3)]; d1, d2 = ub-ua, uc-ua; det = d1[:, 0]*d2[:, 1]-d2[:, 0]*d1[:, 1]; s.mpp = np.sqrt(np.linalg.norm(fn, axis=1)/np.maximum(np.abs(det)*n*n, 1e-9))[s.t]; r = 1/np.where(np.abs(det) < 1e-12, 1e-12, det)
        tg = ((b-a)*d2[:, 1:2]-(c-a)*d1[:, 1:2])*r[:, None]; TG = np.zeros_like(P, float); [np.add.at(TG, T[:, i], norm(tg)*np.linalg.norm(fn, axis=1, keepdims=True)) for i in range(3)]; s.TG = TG
    def at(s, A_): return sum(A_[s.T[s.t, i]]*s.w[:, i:i+1] for i in range(3)) if A_.ndim > 1 else sum(A_[s.T[s.t, i]]*s.w[:, i] for i in range(3))
    def im(s, a): z = np.zeros((s.n, s.n)+a.shape[1:], np.float32); z[s.ys, s.xs] = a; return z
    def grow(s, a, it=10):
        m = s.mask.astype(np.uint8); k = np.ones((3, 3), np.uint8); a = a.copy()
        for _ in range(it): g = cv2.dilate(m, k); w = cv2.blur(m.astype(np.float32), (3, 3)); b = cv2.blur(a*(m[..., None] if a.ndim == 3 else m), (3, 3)); f = (g > 0) & (m == 0); a[f] = (b[f].T/np.maximum(w[f], 1e-4)).T; m = g
        a[m == 0] = a[m > 0].mean(0); return a
    def normal(s, h, k=1.): # relief in metres to a tangent-space picture. Unreal reads green downwards
        H_ = s.im(h.astype(np.float32)); e = cv2.erode(s.mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; gx = cv2.Sobel(H_, cv2.CV_32F, 1, 0)/8*e; gy = cv2.Sobel(H_, cv2.CV_32F, 0, 1)/8*e; n = np.stack([-np.clip(gx[s.ys, s.xs]/s.mpp*k, -1.5, 1.5), -np.clip(gy[s.ys, s.xs]/s.mpp*k, -1.5, 1.5), np.ones(len(h), np.float32)], 1); return s.grow(s.im(norm(n)*.5+.5))
def save(p, a): a = (np.clip(a, 0, 1)*255+.5).astype(np.uint8); cv2.imwrite(p, a[..., ::-1] if a.ndim == 3 and a.shape[2] == 3 else a[..., [2, 1, 0, 3]] if a.ndim == 3 else a, [cv2.IMWRITE_PNG_COMPRESSION, 6]); print(os.path.basename(p), a.shape)
def scratches(P, N, n, seed, len_=.05, w=.0004): # real, separate cuts, each with its own direction
    r = np.random.default_rng(seed); from scipy.spatial import cKDTree; k = cKDTree(P); h = np.zeros(len(P), np.float32); c = r.integers(0, len(P), n)
    for i in c:
        d = np.cross(N[i], r.normal(0, 1, 3)); d /= np.linalg.norm(d)+1e-9; l = len_*r.uniform(.2, 1.)**1.5; q = np.array(k.query_ball_point(P[i], l*.5), int)
        if len(q): e = P[q]-P[i]; a = e@d; s_ = np.linalg.norm(e-a[:, None]*d, axis=1); h[q] = np.maximum(h[q], np.clip(1-s_/(w*r.uniform(.6, 1.8)), 0, 1)*(1-(np.abs(a)/(l*.5))**4)*r.uniform(.4, 1.))
    return h
def fbx(objs, path, anim=False):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'ARMATURE', 'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='OFF', use_tspace=True, add_leaf_bones=False, use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X', bake_anim=anim, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0., colors_type='LINEAR', path_mode='STRIP', embed_textures=False, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y')
def centimetres(arm, *obs): # Unreal counts in centimetres; bones that carry a scale of a hundred cause trouble for ever after
    S = bpy.context.scene; S.unit_settings.scale_length = .01
    for o in [q for q in (arm, *obs) if q]: o.parent = None if o is not arm else o.parent; o.matrix_world = mathutils.Matrix.Scale(100., 4)@o.matrix_world
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in (arm, *obs) if o]; bpy.context.view_layer.objects.active = arm or obs[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if arm: arm.name = 'Armature'; [setattr(o, 'parent', arm) for o in obs]
def tidy(o, low=None, high=None): # points no face uses still count towards its size. Pieces wholly under `low` or over `high` are scraps and go too
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); gone = [v for v in b.verts if not v.link_faces]; seen = set(gone)
    for v in b.verts:
        if v in seen: continue
        piece, todo = [], [v]; seen.add(v)
        while todo: q = todo.pop(); piece.append(q); [(seen.add(w), todo.append(w)) for e in q.link_edges for w in e.verts if w not in seen]
        z = [q.co.z for q in piece]
        if (low is not None and max(z) < low) or (high is not None and min(z) > high): gone += piece
    n = len(gone); bmesh.ops.delete(b, geom=gone, context='VERTS'); b.to_mesh(o.data); b.free(); print(o.name, 'stray points taken out:', n)
def rebuild(arm, name, V, T, uv, N, W, mats, matof, col=None):
    """One clean mesh: one set of coordinates, its own normals, and a material for each part."""
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], T.tolist()); l = me.uv_layers.new(name='UVMap'); fuv = uv[T.ravel()].copy(); fuv[:, 1] = 1-fuv[:, 1]; l.data.foreach_set('uv', fuv.astype(np.float32).ravel()); [me.materials.append(bpy.data.materials.new(m)) for m in mats]; me.polygons.foreach_set('material_index', matof.astype(np.int32)); me.polygons.foreach_set('use_smooth', [True]*len(T))
    if col is not None: c = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', col.astype(np.float32).ravel())
    me.normals_split_custom_set(N[T.ravel()].tolist()); me.validate(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if arm: [ob.vertex_groups.new(name=k).add([int(i)], float(w), 'REPLACE') for k, (ids, ws) in {}.items()]; ob.modifiers.new('Armature', 'ARMATURE').object = arm
    return ob
def groups(ob, names, idx, w): # idx, w: four bones for each point
    g = [ob.vertex_groups.new(name=n) for n in names]; order = {}
    for j in range(idx.shape[1]):
        for b in np.unique(idx[:, j]):
            m = np.where((idx[:, j] == b) & (w[:, j] > .004))[0]; q = np.round(w[m, j], 3)
            for v in np.unique(q): g[b].add(m[q == v].tolist(), float(v), 'ADD')
def knight(size=4096):
    arm, ob = load('Knight'); V, vi, LT, CN, uv, col = arrays(ob); idc = np.floor(uv[1][:, 0]*8+1e-4).astype(int); names = [g.name for g in ob.vertex_groups]; me = ob.data
    bi = np.zeros((len(V), 4), int); bw = np.zeros((len(V), 4), np.float32)
    for v in me.vertices:
        q = sorted(((g.weight, g.group) for g in v.groups), reverse=True)[:4]
        for j, (w, g) in enumerate(q): bi[v.index, j] = g; bw[v.index, j] = w
    bw /= np.maximum(bw.sum(1, keepdims=True), 1e-6); key = np.column_stack([vi, np.round(CN*50).astype(int), idc, np.round(col*60).astype(int)[:, :3]]); _, f, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); P, N, C, I, src = V[vi[f]], CN[f], col[f], idc[f], vi[f]; T = inv[LT]; tid = I[T[:, 0]]
    ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, tid = T[ok], tid[ok]; sc = np.where((I == 0) | (I == 1) | (I == 4), 1.15, .85)*np.where(P[:, 2] > 1.25, 1.35, 1.); sc = np.where(I == 3, .35, sc)
    m, T2, u = unwrap(P, T, sc, size); assert len(T2) == len(T); P, N, C, I, src = P[m], N[m], C[m], I[m], src[m]; T = T2; tid = I[T[:, 0]]; s = Sheet(P, N, T, u, size); p, n = s.P, s.N; wear, ao, gl = [s.at(C[:, i]) for i in range(3)]; ids = tid[s.t]; print(len(p), 'texels')
    n1, n2, n3 = noise(p, 6, 4, 3), noise(p, 23, 4, 8), noise(p, 90, 3, 5); rk = tri('rock', p, n, 2.6).mean(1); rk2 = tri('rock', p, n, 7.).mean(1); cr = tri('crack', p, n, 3.2).mean(1); up_ = np.clip(n[:, 2], 0, 1); edge = ids == 6; steel = (ids == 0) | (ids == 4) | (ids == 1) | edge
    sc1 = np.zeros(len(p), np.float32); i = np.where(steel)[0]; q = i[::3]; h_ = scratches(p[q], n[q], 5200, 5, .075, .00042); sc1[i] = np.repeat(h_, 3)[:len(i)]
    dent = np.clip(cells(p, 26., 4)-.10, 0, .5); hammer = np.clip(cells(p, 74., 9), 0, .6); w = np.clip(sm(wear+edge*.35+(rk-1)*.42+n2*.60+n1*.25, .50, 1.05), 0, 1); grime = sm(1-ao+n1*.45+n2*.3, .30, .85); low = sm(.75-p[:, 2]+n1*.35, .0, .75); rust = sm(n2*.9+n1*.8+grime*.55+low*.25, .70, 1.15)*(ids != 1)*.55; patina = sm(n1*1.1+n2*.8+(rk-1)*.5, -.35, .45)
    c = np.zeros((len(p), 3), np.float32); ro = np.full(len(p), .85, np.float32); mt = np.zeros(len(p), np.float32); h = np.zeros(len(p), np.float32); st_ = steel.astype(np.float32)
    fg = forged(p, n, 3.6)*.62+forged(p, n, 1.7)*.38; fl_ = fg.mean(1); beat = 1-np.clip(cells(p, 19., 21), 0, .75)/.75; pit = sm(n3+n2*.6, .28, .62)
    fl = noise(p, 17, 2, 31)*2.2+n1*.8; ln = np.abs((fl*3.4) % 1-.5)*2; etch = (1-sm(ln, .06, .22))*sm(noise(p, 7, 2, 40), -.02, .22)*np.clip(1-wear*1.7, 0, 1)*(ids == 0) # lines cut by an engraver, half worn away
    # blackened steel: forge scale over iron, rubbed to bare metal where it is handled, bitten by rust in the joints
    b0 = np.where((ids == 1)[:, None], np.float32([.200, .152, .098]), np.where((ids == 4)[:, None], np.float32([.046, .044, .046]), np.float32([.062, .059, .066])*(1-.55*patina[:, None])))*(.45+.60*rk[:, None])*(1+.35*n1[:, None]); bare = np.where((ids == 1)[:, None], np.float32([.34, .26, .16]), np.float32([.40, .385, .385])); b0 = b0*np.clip(fg, .25, 2.2)**1.25; w = np.clip(w+sm(fl_, 1.35, 2.1)*.55, 0, 1); c1 = b0*(1-w[:, None])+bare*w[:, None]*(.75+.3*rk2[:, None]); c1 = c1*(1-sc1*.75)[:, None]+bare*(sc1*.75*.8)[:, None]; ru = np.stack([.105+.05*n3, .046+.02*n3, .022+.01*n3], 1); c1 = c1*(1-rust*.62)[:, None]+ru*(rust*.62)[:, None]; c1 = c1*(1-.55*etch)[:, None]; dust = up_*sm(n1+.4*n2, -.1, .5)*.075; c1 = c1*(1-dust)[:, None]+np.float32([.090, .078, .066])*dust[:, None]
    r1 = np.clip(.50-.16*w-(fl_-1)*.16+pit*.12+(rk-1)*.22+n2*.12+rust*.38+grime*.14+dust*.7+patina*.10-sc1*.10, .20, .96); m1 = np.clip(1-rust*.80-dust*1.6-grime*.12, 0, 1); h1 = -.0011*np.clip(.28-dent, 0, 1)*sm(n1, .02, .35)+.00022*hammer+.00030*(rk-1)-.00055*sc1+.00040*rust*n3+.0024*beat*(.5+.5*sm(n1, -.3, .4))+.00055*(fl_-1)-.00050*pit+.0010*n2-.0011*etch
    # cloth and mail
    U = tri('cloth', p, n, 2.2).mean(1); a_, b_ = np.arctan2(p[:, 0], -p[:, 1])*.22, p[:, 2]; wv = np.sin((a_+p[:, 0]*.6)*TAU/.0052)*np.sin(b_*TAU/.0052); fold = tri('cloth', p, n, .9).mean(1); mr = (ids == 5); c2 = np.where(mr[:, None], np.float32([.060, .0085, .0100]), np.float32([.021, .019, .021]))*(.60+.40*U[:, None])*(1+.42*n1+.28*n2)[:, None]*(1+.16*wv)[:, None]; fade = sm(p[:, 2]+.2*n1, .75, 1.5); c2 = c2*(1+.35*fade*mr)[:, None]; dirt = sm(.62-p[:, 2]+.38*n1+.15*n2, .0, .55); c2 = c2*(1-dirt*.72)[:, None]+np.float32([.052, .041, .031])*(1+.5*n2)[:, None]*(dirt*.72)[:, None]; r2 = np.clip(.90-.06*wv+dirt*.05, .7, 1); h2 = .00026*wv+.0011*(fold-1)*.5+.0009*n2
    c = c1*st_[:, None]+c2*(1-st_)[:, None]; ro = r1*st_+r2*(1-st_); mt = m1*st_; h = h1*st_+h2*(1-st_); e = np.clip(gl*gl*9., 0, 9)*(ids != 3); em = np.clip(e/3., 0, 1); c = c*(1-.6*em)[:, None]
    d = SA+'Characters/VoidKnight/'; save(d+'T_VoidKnight_BaseColor.png', s.grow(s.im(np.clip(c*(.55+.45*ao)[:, None], 0, 1)**(1/2.2)))); save(d+'T_VoidKnight_Normal.png', s.normal(h, 1.)); save(d+'T_VoidKnight_ORM.png', s.grow(s.im(np.stack([ao, ro, mt], 1).astype(np.float32)))); save(d+'T_VoidKnight_Glow.png', cv2.resize(s.grow(s.im(em.astype(np.float32))), (size//2, size//2), interpolation=cv2.INTER_AREA))
    matof = np.where(tid == 3, 1, 0); vcol = np.ones((len(P), 4), np.float32); vcol[:, 0] = np.clip(C[:, 2]*C[:, 2]*9/9, 0, 1); vcol[:, 1] = C[:, 1]; bpy.data.objects.remove(ob); o2 = rebuild(arm, 'SK_VoidKnight', P, T, u, N, None, ['M_VoidKnight', 'M_VoidCore'], matof, vcol); groups(o2, names, bi[src], bw[src]); centimetres(arm, o2); fbx([arm, o2], d+'SK_VoidKnight.fbx'); print(len(T), 'triangles', len(P), 'points'); bpy.ops.wm.save_as_mainfile(filepath='/tmp/en/knight.blend')
def staff():
    arm, ob = load('Staff'); V, vi, LT, CN, uv, col = arrays(ob); P = V[vi]; N = CN; T = LT; mw = np.array(ob.matrix_world); P = P@mw[:3, :3].T+mw[:3, 3]; key = np.unique(np.round(np.column_stack([P*2e4, N*50])).astype(int), axis=0, return_index=True, return_inverse=True); f = key[1]; T = key[2].ravel()[T]; P, N = P[f], N[f]; col = (col if col is not None else np.ones((len(vi), 4), np.float32))[f]; idc = (np.floor(uv[1][:, 0]*8+1e-4).astype(int) if len(uv) > 1 else np.zeros(len(vi), int))[f]; print('ids', np.unique(idc, return_counts=True), P.min(0), P.max(0))
    ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T = T[ok]; m, T, u = unwrap(P, T, np.ones(len(P)), 2048); P, N, col, idc = P[m], N[m], col[m], idc[m]; s = Sheet(P, N, T, u, 2048); p, n = s.P, s.N; wear, ao, gl = [s.at(col[:, i]) for i in range(3)]; ids = idc[T[:, 0]][s.t]; n1, n2, n3 = noise(p, 14, 4, 3), noise(p, 40, 4, 8), noise(p, 120, 3, 5); rk = tri('rock', p, n, 5.).mean(1); wd = tri('bark', p*[1, 1, .35], n, 3.).mean(1); sc1 = scratches(p, n, 900, 5, .05, .0003); w = sm(wear+(rk-1)*.3+n2*.4, .55, 1.); g = sm(1-ao+n1*.4, .3, .8); black = np.float32([.040, .038, .042]); c = black*(.6+.5*rk[:, None])*(1+.4*n1[:, None]); bare = np.where((ids == 1)[:, None], np.float32([.44, .35, .23]), np.float32([.36, .355, .36])); c = np.where((ids == 1)[:, None], np.float32([.19, .145, .09]), c); c = c*(1-w)[:, None]+bare*w[:, None]; c = c*(1-sc1*.6)[:, None]+bare*(sc1*.5)[:, None]; ro = np.clip(.46-.12*w+(rk-1)*.2+n2*.1+g*.25, .22, .95); em = np.clip(gl*gl*3, 0, 1); d = SA+'Weapons/'
    save(d+'T_Staff_BaseColor.png', s.grow(s.im(np.clip(c*(.5+.5*ao)[:, None], 0, 1)**(1/2.2)))); save(d+'T_Staff_Normal.png', s.normal(.0003*(rk-1)-.0004*sc1+.0002*(wd-1)+.0003*n2, 1.)); save(d+'T_Staff_ORM.png', s.grow(s.im(np.stack([ao, ro, np.clip(1-g*.3, 0, 1)], 1).astype(np.float32)))); save(d+'T_Staff_Glow.png', s.grow(s.im(em.astype(np.float32)))); bpy.data.objects.remove(ob); o = rebuild(None, 'SM_Staff', P, T, u, N, None, ['M_Staff'], np.zeros(len(T), int)); centimetres(None, o); fbx([o], d+'SM_Staff.fbx'); print(len(T), 'triangles')
if __name__ == '__main__': {k: globals()[k] for k in ('knight', 'staff')}[sys.argv[1]]()
