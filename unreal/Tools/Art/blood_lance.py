"""Blood Lance: a spear of blood in the moment it hardens. Three cords wound into one, drawn out to a point, with splinters where it has torn itself loose and a frayed tail that is still wet.
   python3 blood_lance.py [see OUT.jpg]      Centimetres, point up the z axis, middle at the origin. Corner colours: red is the shade in the folds, green how thin it is."""
import sys, os, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE+'/../Creatures'); ARG = sys.argv[1:]
from gamekit import *; import mathutils; O = os.path.abspath(HERE+'/../../SourceArt/FX')+'/'; TAU = 2*math.pi; g = np.random.default_rng(66); nz = lambda p, f, o=3, s=0: noise(np.asarray(p, np.float32)*.01, f*1., o, s)
def loft(R):
    R = np.asarray(R, float); n, m, _ = R.shape; V = np.r_[R.reshape(-1, 3), R[0].mean(0)[None], R[-1].mean(0)[None]]; T = [[i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m] for i in range(n-1) for j in range(m)]+[[i*m+j, (i+1)*m+(j+1) % m, (i+1)*m+j] for i in range(n-1) for j in range(m)]+[[n*m, (j+1) % m, j] for j in range(m)]+[[n*m+1, (n-1)*m+j, (n-1)*m+(j+1) % m] for j in range(m)]
    T = np.array(T); c = V[T]; vol = (np.cross(c[:, 0], c[:, 1])*c[:, 2]).sum(); return V.astype(np.float32), (T if vol > 0 else T[:, ::-1]).astype(np.int32)
def cord(pts, rad, m=10): # a tube along a line, with a frame that does not twist
    pts = np.asarray(pts, float); d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; u = np.cross(d[0], [1., .3, 0]); u /= np.linalg.norm(u); R = []; a = np.linspace(0, TAU, m, endpoint=False)
    for p, t, r in zip(pts, d, rad): u = u-t*(u@t); u /= np.linalg.norm(u); v = np.cross(t, u); R.append(p+np.outer(np.cos(a)*r, u)+np.outer(np.sin(a)*r, v))
    R = np.array(R); q = R.reshape(-1, 3); c = np.repeat(pts, m, 0); o = q-c; R = (c+o*(1+.30*nz(q, 24, 3, 5)+.12*nz(q, 70, 2, 6))[:, None]).reshape(R.shape); return loft(R)
sm = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1)); P = []
for k in range(3): # the three cords, tight at the head, loose at the tail
    z = np.linspace(-46-6*k, 51-3.2*k, 74); s = (z+52)/104; tw = k*TAU/3+s*7.5+.8*s*s; out = 3.0*(1-sm(s, .55, .97))+4.2*(1-sm(s, 0, .30))*(.8+.4*g.random()); r = (3.9 if k == 0 else 3.1)*np.minimum(sm(s, -.03, .40)*.94+.06, 1)*(1-sm(s, .52, 1.0)**1.6)+.05; P.append(cord(np.c_[np.cos(tw)*out, np.sin(tw)*out, z], r, 12))
z = np.linspace(-30, 53, 60); s = (z+52)/105; P.append(cord(np.c_[.15*np.sin(z*.1), .15*np.cos(z*.13), z], 3.9*sm(s, .12, .50)*(1-sm(s, .50, 1.)**1.5)+.03, 12)) # what they are wound round
for i in range(17): # splinters, swept back
    z0 = g.uniform(-26, 36); a = g.uniform(0, TAU); L = g.uniform(11, 26)*(1-.45*sm(z0, 5, 40)); t = np.linspace(0, 1, 12); d = np.array([math.cos(a), math.sin(a), 0]); w = 3.6*(1-.5*sm(z0, 10, 45)); pts = np.array([d*(w*.5+L*(.50*q-.12*q*q))+[0, 0, z0-L*(.55*q+.38*q*q)] for q in t]); pts += np.outer(np.sin(t*4), [-d[1], d[0], 0])*.9; P.append(cord(pts, 1.75*(1-t)**.8*(.7+.5*g.random())+.03, 7))
for i in range(5): # drops not yet let go
    z0 = g.uniform(-52, -30); a = g.uniform(0, TAU); r = g.uniform(1.0, 1.9); R = [[np.array([math.cos(b)*r*math.sin(c), math.sin(b)*r*math.sin(c), -math.cos(c)*r*1.5])+[math.cos(a)*6.4, math.sin(a)*6.4, z0] for b in np.linspace(0, TAU, 8, endpoint=False)] for c in np.linspace(.12, math.pi-.12, 7)]; P.append(loft(R))
off = 0; V, T = [], []
for v, t in P: V.append(v); T.append(t+off); off += len(v)
V, T = np.concatenate(V), np.concatenate(T); N = normals(V, T).astype(np.float32); ao = np.clip(Shade([(V*.01, T)])(V*.01, N, 32, .06), 0, 1); rr = np.hypot(V[:, 0], V[:, 1]); thin = np.clip(sm(np.abs(V[:, 2]), 34, 52)*.7+sm(rr, 6.0, 13.)*.8, 0, 1)
bpy.ops.wm.read_factory_settings(use_empty=True); f = np.array([1, -1, 1.]); me = bpy.data.meshes.new('SM_BloodLance'); t = T[:, ::-1]; me.from_pydata((V*f).tolist(), [], t.tolist()); o = bpy.data.objects.new('SM_BloodLance', me); S = bpy.context.scene; S.collection.objects.link(o); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.c_[np.arctan2(V[:, 1], V[:, 0])/TAU+.5, V[:, 2]/104+.5][t.ravel()].astype(np.float32).ravel()); c = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.c_[ao, thin, thin*0, thin*0+1].astype(np.float32).ravel()); me.color_attributes.active_color = c; me.materials.append(bpy.data.materials.new('M_BloodLance')); me.polygons.foreach_set('use_smooth', [True]*len(t)); me.normals_split_custom_set_from_vertices((N*f).tolist())
print('lance', len(t), 'triangles', V.min(0).round(1), V.max(0).round(1)); bpy.ops.wm.save_as_mainfile(filepath='/tmp/h1/SM_BloodLance.blend')
if ARG[:1] != ['see']: os.makedirs(O, exist_ok=True); me.transform(mathutils.Matrix.Scale(.01, 4)); cv_.fbx([o], O+'SM_BloodLance.fbx'); print('written', os.path.getsize(O+'SM_BloodLance.fbx')//1000, 'KB')
