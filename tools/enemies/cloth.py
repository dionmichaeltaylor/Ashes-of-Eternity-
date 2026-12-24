"""Real folds: garments pinned to a body and left to fall, then torn."""
import bpy, numpy as np
from forge import *
def drape(V, T, pin, solid, frames=36, stiff=6., mass=.25, thick=.007, gap=.005, wind=None, shrink=0., bendy=.6):
    """V, T the garment as it is put on; pin how firmly each point is held; solid [(V, T)...] what it lies on."""
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.frame_start, S.frame_end = 1, frames
    for i, (v, t) in enumerate(solid):
        if len(t) > 9000: v, t = fast_simplification.simplify(f32(v), np.asarray(t, np.int32), target_reduction=1-9000/len(t))
        m = bpy.data.meshes.new('s'); m.from_pydata(np.asarray(v).tolist(), [], np.asarray(t).tolist()); o = bpy.data.objects.new('s', m); S.collection.objects.link(o); c = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = thick; o.collision.cloth_friction = 12
    m = bpy.data.meshes.new('g'); m.from_pydata(np.asarray(V).tolist(), [], np.asarray(T).tolist()); o = bpy.data.objects.new('g', m); S.collection.objects.link(o); g = o.vertex_groups.new(name='pin'); [g.add([i], float(w), 'REPLACE') for i, w in enumerate(pin) if w > .01]
    c = o.modifiers.new('cl', 'CLOTH'); q = c.settings; q.quality = 7; q.mass = mass; q.tension_stiffness = q.compression_stiffness = stiff*2.5; q.shear_stiffness = stiff; q.bending_stiffness = bendy; q.vertex_group_mass = 'pin'; q.shrink_min = shrink; q.air_damping = 2.; q.pin_stiffness = 2.; c.collision_settings.distance_min = gap; c.collision_settings.collision_quality = 4; c.collision_settings.use_self_collision = True; c.collision_settings.self_distance_min = gap*.8; c.point_cache.frame_end = frames
    if wind is not None: w = bpy.data.objects.new('w', None); S.collection.objects.link(w); w.field.type = 'WIND'; w.field.strength = np.linalg.norm(wind)*60; w.field.noise = 4; w.field.flow = 0; import mathutils; w.rotation_euler = mathutils.Vector(wind).to_track_quat('Z', 'Y').to_euler()
    for f_ in range(1, frames+1): S.frame_set(f_)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); r = np.empty(len(e.vertices)*3); e.vertices.foreach_get('co', r); return r.reshape(-1, 3)
def tube(rings, n=72, open_=0., step=.014):
    """A garment as rings of (x, y, z, half width, half depth), closed or open at the front. Gives points, faces, and where each is round and down."""
    R = np.asarray(rings, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R[:, [2, 3]], axis=0), axis=1))]); m = max(3, int(s[-1]/step)); u = np.linspace(0, s[-1], m); R = np.stack([np.interp(u, s, R[:, i]) for i in range(5)], 1); cl = open_ <= 0; t = np.linspace(open_, TAU-open_, n, endpoint=not cl); V = np.stack([R[:, None, 0]+np.sin(t)*R[:, None, 3], R[:, None, 1]-np.cos(t)*R[:, None, 4], np.repeat(R[:, None, 2], n, 1)], 2).reshape(-1, 3); T = []
    for i in range(m-1):
        for j in range(n if cl else n-1): a, b, c, d = i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j; T += [(a, d, b), (b, d, c)] if (i+j) % 2 else [(a, d, c), (a, c, b)]
    return V, np.array(T), np.tile(t, m), np.repeat(u/s[-1], n)
def panel(c, x, y, w, h, nx, ny, flare=0.): # a hanging piece: middle of its top edge, across, down
    u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, ny), indexing='ij'); V = np.asarray(c)+np.asarray(x)*((u*w*(1+flare*v))[..., None])+np.asarray(y)*((v*h)[..., None]); T = []
    for i in range(nx-1):
        for j in range(ny-1): a, b, c_, d = i*ny+j, (i+1)*ny+j, (i+1)*ny+j+1, i*ny+j+1; T += [(a, d, b), (b, d, c_)] if (i+j) % 2 else [(a, d, c_), (a, c_, b)]
    return V.reshape(-1, 3), np.array(T), u.ravel(), v.ravel()
def tear(V, T, u, v, hem=.35, seed=0, holes=.12, up=9., strips=1.):
    """Eats the hem into strips and rags and leaves holes. u is round, v is down (0 to 1)."""
    q = np.stack([u*2.2, u*0+seed, v*.35], 1); e = noise(q, up, 3, seed)*1.5*strips+noise(q*[1, 1, .2], up*3.1, 2, seed+4)*.8; edge = v-(1-hem*(.45+.8*e)); hol = noise(np.stack([u*1.6, v*3.2, u*0+seed*3.1], 1), 2.6, 4, seed+9)-(.52-holes*(.6+.8*v)); k = (edge < 0) & (hol < 0); return T[k[T].sum(1) >= 2]
