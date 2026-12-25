"""Adds joints to the knight without touching his shape: a strand of cape down each side, so it can ripple
   across its width, and a joint at the ball of each foot, so the sole stays flat while the heel lifts.
   python3 rig_extra.py in.fbx out.fbx        Needs bpy and numpy."""
import bpy, numpy as np, sys
from mathutils import Matrix, Vector
src, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=src, colors_type='LINEAR')
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); ob = next(o for o in bpy.data.objects if o.type == 'MESH'); me = ob.data
W = np.array(ob.matrix_world); co = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', co); V = co.reshape(-1, 3)@W[:3, :3].T+W[:3, 3]
g = {x.name: x.index for x in ob.vertex_groups}
def weights(name):
    w = np.zeros(len(V), np.float32); i = g[name]
    for v in me.vertices:
        for q in v.groups:
            if q.group == i: w[v.index] = q.weight
    return w
old = {n: weights(n) for n in ('cape_1', 'cape_2', 'cape_3', 'foot_l', 'foot_r')}
# joints, in the armature's own space
bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); E = arm.data.edit_bones; I = arm.matrix_world.inverted()
def joint(name, like, at, parent):
    b = E.new(name); o = E[like]; d = (I@Vector(at))-o.head; b.head = o.head+d; b.tail = o.tail+d; b.roll = o.roll; b.parent = E[parent]; b.use_connect = False
for s, side in ((1, 'l'), (-1, 'r')):
    for k, x in ((1, .20), (2, .25), (3, .28)):
        p = arm.matrix_world@E['cape_%d' % k].head; joint('cape_%s%d' % (side, k), 'cape_%d' % k, (s*x, p.y-.02*(k > 1), p.z), 'spine_03' if k == 1 else 'cape_%s%d' % (side, k-1))
    p = arm.matrix_world@E['foot_'+side].head; joint('ball_'+side, 'foot_'+side, (p.x, p.y-.13, .025), 'foot_'+side)
bpy.ops.object.mode_set(mode='OBJECT')
def put(name, w):
    h = ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name); h.remove(list(range(len(V)))); q = np.round(w, 3)
    for v in np.unique(q[q > .003]): h.add(np.where(q == v)[0].tolist(), float(v), 'REPLACE')
def step(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
for k, x in ((1, .20), (2, .25), (3, .28)):
    w = old['cape_%d' % k]; l = step(V[:, 0], .03, x); r = step(-V[:, 0], .03, x); put('cape_%d' % k, w*(1-l-r)); put('cape_l%d' % k, w*l); put('cape_r%d' % k, w*r)
for side in 'lr': w = old['foot_'+side]; y = V[:, 1]; f = 1-step(y, -.125, -.075); put('foot_'+side, w*(1-f)); put('ball_'+side, w*f); print('toe', side, int((w*f > .5).sum()), 'points; foot from', V[w > .5][:, 1].min().round(3), 'to', V[w > .5][:, 1].max().round(3))
# back to centimetres, as the first export was
S = bpy.context.scene; S.unit_settings.scale_length = .01
ob.parent = None
for o in (arm, ob): o.matrix_world = Matrix.Scale(100., 4)@(o.matrix_world if o is arm else Matrix(W.tolist()))
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in (arm, ob)]; bpy.context.view_layer.objects.active = arm; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); arm.name = 'Armature'; ob.parent = arm
if not any(m.type == 'ARMATURE' for m in ob.modifiers): ob.modifiers.new('Armature', 'ARMATURE')
next(m for m in ob.modifiers if m.type == 'ARMATURE').object = arm
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'ARMATURE', 'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='OFF', use_tspace=True, add_leaf_bones=False, use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X', bake_anim=False, colors_type='LINEAR', path_mode='STRIP', embed_textures=False, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y')
