"""Shared by the stages that turn a sculpt into something the game can use: fewer triangles, painted relief, shade."""
import sys, os
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__))+'/../Art')
from sculpt import *; import cv2, mathutils; from mathutils.bvhtree import BVHTree
import convert as cv_; from convert import Sheet, unwrap, save, rebuild, groups, centimetres, tidy
C3 = lambda *c: np.float32([c]); mix = lambda a, b_, t: a*(1-t[:, None])+b_*t[:, None]; SURF = os.environ.get('SURF', '/home/claude/surf')+'/'; TX = {k: np.load(SURF+k+'.npy') for k in ('skin', 'cloth')}
def fewer(V, T, n):
    if n >= len(T): return V.astype(np.float32), T
    me = bpy.data.meshes.new('x'); me.from_pydata(V.tolist(), [], T.tolist()); o = bpy.data.objects.new('x', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = n/len(T); m.use_collapse_triangulate = True; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); v = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get('co', v); t = np.empty(len(e.loop_triangles)*3, np.int32); e.loop_triangles.foreach_get('vertices', t); bpy.data.objects.remove(o); return v.reshape(-1, 3), t.reshape(-1, 3)
def only(V, T, keep): T = T[keep]; us = np.unique(T); re = np.full(len(V), -1); re[us] = np.arange(len(us)); return us, re[T]
class Shade: # how much sky each point can see past everything else
    def __init__(s, parts): off = np.cumsum([0]+[len(p[0]) for p in parts]); s.b = BVHTree.FromPolygons(np.concatenate([p[0] for p in parts]).tolist(), np.concatenate([p[1]+o for p, o in zip(parts, off)]).tolist()); s.D = norm(np.random.default_rng(1).normal(0, 1, (400, 3)))
    def __call__(s, V, N, rays=20, far=.45):
        o = np.zeros(len(V), np.float32)
        for i in range(len(V)):
            d = norm(s.D[(i*7+np.arange(rays)) % 400]+N[i]*1.02); p = V[i]+N[i]*.005; k = 0.
            for q in d: r = s.b.ray_cast(p, q, far); k += 1 if r[0] is None else min(1, r[3]/far)**.7
            o[i] = k/rays
        return o
def grads(P, T, uv):
    a, b, c = [P[T[:, i]] for i in range(3)]; ua, ub, uc = [uv[T[:, i]] for i in range(3)]; d1, d2 = ub-ua, uc-ua; det = d1[:, 0]*d2[:, 1]-d2[:, 0]*d1[:, 1]; r = 1/np.where(np.abs(det) < 1e-12, 1e-12, det); fa = np.linalg.norm(np.cross(b-a, c-a), axis=1, keepdims=True); tu = ((b-a)*d2[:, 1:2]-(c-a)*d1[:, 1:2])*r[:, None]; tv = ((c-a)*d1[:, 0:1]-(b-a)*d2[:, 0:1])*r[:, None]; U, V_ = np.zeros_like(P, float), np.zeros_like(P, float)
    for i in range(3): np.add.at(U, T[:, i], norm(tu)*fa); np.add.at(V_, T[:, i], norm(tv)*fa)
    return norm(U).astype(np.float32), norm(V_).astype(np.float32)
def lay(n, P, N, s):
    im = TX[n]; hh = im.shape[0]; k = np.abs(N)**5; k /= k.sum(1, keepdims=True)+1e-6; r = np.zeros(len(P), np.float32)
    for a, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))): r += im[(-P[:, j]*s*hh).astype(int) % hh, (P[:, i]*s*hh).astype(int) % hh].mean(1)*k[:, a]
    return r
def from_high(V, N, p, n, fields):
    kd = cKDTree(V); d, i = kd.query(p.astype(np.float32), k=4, workers=-1); w = 1/(d+3e-4)**2; w = w*np.maximum((N[i]*n[:, None]).sum(2), .02); w /= w.sum(1, keepdims=True); f = lambda a: (a[i]*(w[..., None] if a.ndim == 2 else w)).sum(1).astype(np.float32); return [norm(f(N)).astype(np.float32)]+[f(np.asarray(a, np.float32)) for a in fields]
def relief(s, Nh, hgt, U, V_, most=1.2):
    n = s.N; u = s.at(U); v = s.at(V_); u = norm(u-n*(u*n).sum(1, keepdims=True)); v = norm(v-n*(v*n).sum(1, keepdims=True)); H_ = s.im(hgt.astype(np.float32)); e = cv2.erode(s.mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; gx = cv2.Sobel(H_, cv2.CV_32F, 1, 0)/8*e; gy = cv2.Sobel(H_, cv2.CV_32F, 0, 1)/8*e; z = np.maximum((Nh*n).sum(1), .25); a = (Nh*u).sum(1)/z-np.clip(gx[s.ys, s.xs]/s.mpp, -most, most); b = (Nh*v).sum(1)/z-np.clip(gy[s.ys, s.xs]/s.mpp, -most, most); return s.grow(s.im(norm(np.stack([a, b, np.ones(len(a))], 1)).astype(np.float32)*.5+.5))
def write(stem, s, col, ao, rough, blue, nrm): save(stem+'_BaseColor.png', s.grow(s.im(np.clip(col, 0, 1).astype(np.float32)**(1/2.2)))); save(stem+'_ORM.png', s.grow(s.im(np.stack([ao, rough, blue], 1).astype(np.float32)))); save(stem+'_Normal.png', nrm)
