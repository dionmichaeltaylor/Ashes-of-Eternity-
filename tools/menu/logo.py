"""The title: cracked black uncial letters with tentacles pushing out of them.
   python3 logo.py OUT WIDTH SAMPLES FONT.ttf"""
import sys, os, math, numpy as np
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'knight.py')).read(); exec(src[:src.index("if PART in ('all', 'knight'):")]); exec(src[src.index("# ================================================================ camera, lights"):src.index('def storm(')]); exec(src[src.index('def cam('):src.index('LIT = {}')])
import cv2, mathutils; FONT = sys.argv[4]; rnd = np.random.default_rng(41)
def flesh():
    M = bpy.data.materials.new('flesh'); M.use_nodes = True; N, L = M.node_tree.nodes, M.node_tree.links; b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord').outputs['Object']; n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9; n.inputs['Detail'].default_value = 8; L.new(tc, n.inputs['Vector']); v = N.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 26; L.new(tc, v.inputs['Vector'])
    r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .32; e[0].color = (.010, .003, .012, 1); e[1].position = .70; e[1].color = (.105, .009, .020, 1); L.new(n.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .24; b.inputs['Coat Weight'].default_value = .8; b.inputs['Coat Roughness'].default_value = .10; b.inputs['Subsurface Weight'].default_value = .15; b.inputs['Subsurface Radius'].default_value = (.05, .01, .01)
    m = N.new('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = .8; L.new(v.outputs[0], m.inputs[0]); L.new(n.outputs[0], m.inputs[2]); B = N.new('ShaderNodeBump'); B.inputs['Strength'].default_value = .8; B.inputs['Distance'].default_value = .02; L.new(m.outputs[0], B.inputs['Height']); L.new(B.outputs[0], b.inputs['Normal']); return M
FLESH = flesh(); BONE = metal('bone', (.165, .158, .168), .33, .42, 1.3, 0.); SUCK = mat('suck', (.17, .050, .055), .30, 0, .5, 60)
font = bpy.data.fonts.load(FONT); letters = []
def text(s, size, x, y, track=1.):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = font; c.size = size; c.extrude = .055; c.bevel_depth = .020; c.bevel_resolution = 2; c.align_x = 'CENTER'; c.space_character = track; c.resolution_u = 10; o = bpy.data.objects.new('t', c); S.collection.objects.link(o); o.rotation_euler = (PI / 2, 0, 0); o.location = (x, 0, y); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q = bpy.data.objects.new('L', me); q.matrix_world = o.matrix_world; S.collection.objects.link(q); bpy.data.objects.remove(o); me.materials.clear(); me.materials.append(BONE)
    r = q.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = .0065 * size; d = q.modifiers.new('d', 'DISPLACE'); t = bpy.data.textures.new('n', 'CLOUDS'); t.noise_scale = .10; t.noise_depth = 4; d.texture = t; d.strength = .024; d.mid_level = .5; d.texture_coords = 'GLOBAL'; sm = q.modifiers.new('s', 'SMOOTH'); sm.iterations = 2; sm.factor = .4; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); letters.append(q); return q
text('Ashes of', .80, 0, 1.02, 1.04); text('ETERNITY', 1.36, 0, 0, 1.0)
# outlines of the letters seen from the front, to grow from
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); K = 200; x0, z0 = -3.4, -1.1; img = np.zeros((int(3.4*K), int(6.8*K)), np.uint8)
for q in letters:
    e = q.evaluated_get(dg); m = e.to_mesh(); v = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ np.array(q.matrix_world)[:3, :3].T + np.array(q.matrix_world)[:3, 3]; p = np.stack([(v[:, 0]-x0)*K, (v[:, 2]-z0)*K], 1).astype(np.int32)
    for f in m.polygons: cv2.fillConvexPoly(img, p[list(f.vertices)], 255)
img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); cs, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); dist = cv2.distanceTransform(img, cv2.DIST_L2, 5); tips = []
for c in cs:
    c = c[:, 0].astype(float); n = len(c)
    if n < 60: continue
    g = np.stack([cv2.GaussianBlur(np.tile(c[:, i], 3).reshape(-1, 1), (1, 0+31), 6)[n:2*n, 0] for i in (0, 1)], 1); k = 14; a, b = np.roll(g, k, 0) - g, np.roll(g, -k, 0) - g; cosv = (a*b).sum(1) / (np.linalg.norm(a, axis=1)*np.linalg.norm(b, axis=1)+1e-6); out = -norm_(a+b) if False else -(a+b) / (np.linalg.norm(a+b, axis=1, keepdims=True)+1e-6); used = np.zeros(n, bool)
    for i in np.argsort(-cosv):
        if cosv[i] < -.45: break
        q = (g[i] + out[i]*6).astype(int)
        if used[i] or not (0 <= q[1] < img.shape[0] and 0 <= q[0] < img.shape[1]) or img[q[1], q[0]]: continue
        for j in range(-26, 27): used[(i+j) % n] = True
        tips.append((g[i][0]/K + x0, g[i][1]/K + z0, out[i][0], out[i][1], cosv[i]))
print('roots', len(tips)); WT = []
weight = bpy.data.materials.new('w'); weight.use_nodes = True
def tentacle(P, r0, suckers=True, shut=0.):
    P = np.asarray(P, float); n = 14; k = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)+1e-9; s = np.cross(T, (0, 1, 0)); s /= np.linalg.norm(s, axis=1, keepdims=True)+1e-9; u = np.cross(s, T); t = np.linspace(0, 1, k); R = r0 * ((1-t)**.85*.96+.04) * (1 + .10*fbm(t*9+P[0, 0]*7, 3., 1., 3)) * (1 + .35*np.exp(-t*16)); R = R * (np.clip(t/shut, .02, 1)**.6 if shut else 1); a = np.arange(n)/n*TAU; V = P[:, None] + (s[:, None]*np.cos(a)[None, :, None] + u[:, None]*np.sin(a)[None, :, None]) * R[:, None, None]
    o = mesh(V.reshape(-1, 3), [(i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n) for i in range(k-1) for j in range(n)], FLESH, sub=1); at = o.data.color_attributes.new('w', 'FLOAT_COLOR', 'POINT'); w = np.repeat(np.clip(t*1.15, 0, 1)**1.3, n); at.data.foreach_set('color', np.stack([w, w, w, w*0+1], 1).ravel()); WT.append(o)
    if suckers and r0 > .028:
        side = 1 if rnd.random() < .5 else -1; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); d = .10
        while d < L[-1]*.86:
            i = int(np.interp(d, L, np.arange(k))); rr = R[i]*.40; q = P[i] + (s[i]*side*.80 - A(0, 1, 0)*.60)*R[i]*.95; nn = s[i]*side*.8 - A(0, 1, 0)*.6; nn /= np.linalg.norm(nn); e1 = T[i]; e2 = np.cross(nn, e1); b = np.linspace(0, TAU, 13)[:-1]; V = []
            for rad, h in ((1., -.1), (1.05, .25), (.80, .42), (.55, .22), (.30, .05)): V += [q + (e1*math.cos(x)+e2*math.sin(x))*rr*rad + nn*rr*h for x in b]
            m = mesh(V, [(i_*12+j, (i_+1)*12+j, (i_+1)*12+(j+1) % 12, i_*12+(j+1) % 12) for i_ in range(4) for j in range(12)] + [tuple(48+j for j in range(12))], SUCK); at = m.data.color_attributes.new('w', 'FLOAT_COLOR', 'POINT'); z = float(np.clip(t[i]*1.15, 0, 1)**1.3); at.data.foreach_set('color', np.tile((z, z, z, 1.), (len(V), 1)).ravel()); WT.append(m); d += rr*2.5
def grow(x, z, dx, dz, L, r, curl, sway=0., y0=-.01, dy=0.):
    k = 64; a = math.atan2(dz, dx); st = L/k; p = A(x-dx*.05, y0, z-dz*.05); P = []; w = U(0, 9)
    for i in range(k): t = i/k; a += (curl*(t**1.7)*9.5 + sway*math.sin(t*7+w)*1.6)/k*3.0; P.append(p.copy()); p = p + A(math.cos(a), dy*math.cos(t*4+w)*.8 - .10*t, math.sin(a))*st*(1-.35*t)
    return P
for x, z, dx, dz, c in tips:
    low = z < .12; big = low or abs(x) > 2.1 or rnd.random() < .22; between = .95 < z < 1.12 and not big
    if between and rnd.random() < .5: continue
    if low: dx, dz = dx*.55, dz*.5-.75
    L = U(.75, 1.5) if big else U(.20, .42); r = U(.046, .074) if big else U(.018, .030); cu = (1 if rnd.random() < .5 else -1)*U(.55, 1.15); tentacle(grow(x, z, dx, dz, L, r, cu, U(-1, 1), dy=U(-.5, .5)), r)
# a few that climb over the letters and round the back of them
for x, z, a, L, r in ((-2.35, .05, 1.05, 2.1, .062), (-.62, -.05, 1.75, 1.9, .052), (.95, .02, 1.25, 1.8, .056), (2.05, -.12, 1.9, 2.0, .060), (-1.55, 1.02, .35, 1.5, .036), (1.15, 1.75, -2.2, 1.5, .036)):
    k = 110; p = A(x, 0, z); P = []; w = U(0, 9)
    for i in range(k): t = i/k; a += (math.sin(t*8+w)*2.4 + t**3*9)/k; P.append(A(p[0], -.02 - .165*math.cos(t*11+w)*(1-t*.3), p[2])); p = p + A(math.cos(a), 0, math.sin(a))*L/k
    tentacle(P, r, True, .10)
# veins spreading under the surface of the letters
ys, xs = np.where(dist > 5)
for _ in range(30):
    i = rnd.integers(len(ys)); p = A(xs[i], ys[i]); a = U(0, TAU); P = []
    for s_ in range(int(U(14, 40))):
        a += U(-.55, .55); q = p + A(math.cos(a), math.sin(a))*6
        if not (0 <= int(q[1]) < img.shape[0] and 0 <= int(q[0]) < img.shape[1]) or dist[int(q[1]), int(q[0])] < 4: a += 2.; continue
        p = q; P.append((p[0]/K+x0, -.076 - .012*min(1, dist[int(p[1]), int(p[0])]/14), p[1]/K+z0))
    if len(P) > 6: limb(P, list(np.linspace(.0125, .003, len(P))), FLESH, 6)
cam((0, -14, .40), (0, 0, .40), .47, 0, 0); S.camera.data.type = 'ORTHO'; S.camera.data.ortho_scale = 6.3; S.render.resolution_x = WID; S.render.resolution_y = int(WID*.60); S.view_settings.view_transform = 'Standard'
def area(p, e, col, z, look=(0, 0, .5)): l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.color = col; l.size = z; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(look)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
BG.inputs[0].default_value = (.055, .055, .075, 1); BG.inputs[1].default_value = 1.; area((-3.5, -5, 6), 900, (1., .93, .88), 1.6); area((4.5, -3, 3.5), 380, (1., .42, .20), 1.); area((0, -4, -4.5), 200, (.9, .22, .14), 2.); area((0, 3, 3), 500, (.50, .30, 1.), 3.)
S.cycles.max_bounces = 5; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_depth = '8'; S.render.filepath = OUT + '/logo.png'; bpy.ops.render.render(write_still=True)
# how far each part may move: 0 in the letters, 1 at the ends of the tentacles
N_, L_ = weight.node_tree.nodes, weight.node_tree.links; e = N_.new('ShaderNodeEmission'); v = N_.new('ShaderNodeVertexColor'); v.layer_name = 'w'; L_.new(v.outputs[0], e.inputs[0]); L_.new(e.outputs[0], N_['Material Output'].inputs[0]); BLK = glow('blk', (0, 0, 0), 0.)
for o in bpy.data.objects:
    if o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(weight if 'w' in o.data.color_attributes else BLK)
for l in [o for o in bpy.data.objects if o.type == 'LIGHT']: bpy.data.objects.remove(l)
BG.inputs[1].default_value = 0; S.cycles.samples = 8; S.cycles.use_denoising = False; S.view_settings.view_transform = 'Raw'; S.render.filepath = OUT + '/logo_w.png'; bpy.ops.render.render(write_still=True)
