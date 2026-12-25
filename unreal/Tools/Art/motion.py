"""The recorded movement, fitted to a skeleton and written out as Unreal animations, one file each.
   python3 motion.py knight|husk|hollow          Recordings: mocap.cs.cmu.edu, created with funding from NSF EIA-0196217."""
from convert import *
SETS = dict(knight=dict(src='Knight', out='Characters/VoidKnight/Anims/', pre='A_VK_', clips=dict(idleB='Idle', walk='Walk', jog='Jog', run='Run', sprint='Sprint', lunge='CastThrust', cut='CastSweep', throw='CastWheel', punch='CastJab', fallBack='FallBack', fallFwd='FallForward', getup='GetUp')),
    hollow=dict(src='AshenHollow', out='Characters/AshenHollow/Anims/', pre='A_Hollow_', clips=dict(idleA='Idle', walkHunch='Walk', walkDrunk='Stagger', run='Run', claw='AttackClaw', lunge='AttackLunge', hack='AttackHack', fallBack='FallBack', fallFwd='FallForward', getup='GetUp')),
    husk=dict(src='HuskMan', out='Characters/Husk/Anims/', pre='A_Husk_', clips=dict(idleA='Idle', walkHunch='Walk', walkDrunk='Stagger', run='Run', claw='AttackClaw', lunge='AttackLunge', hack='AttackHack', fallBack='FallBack', fallFwd='FallForward', getup='GetUp')))
Y2Z = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float) # the recordings have y up; Blender has z up
def qm(q): x, y, z, w = [q[..., i] for i in range(4)]; return np.stack([1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)], -1).reshape(q.shape[:-1]+(3, 3))
def between(a, b): a, b = norm(a), norm(b); v = np.cross(a, b); c = a@b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3)+K+K@K/(1+c+1e-9)
def body(src): # the Hollow never was in the Godot game: his skeleton comes from hollow_game.py
    if src != 'AshenHollow': return load(src)
    bpy.ops.wm.open_mainfile(filepath=os.environ.get('HOLLOW', '/home/claude/hollow')+'/game.blend'); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); arm.data.pose_position = 'REST'; return arm, None
def X_(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def main(which):
    K = SETS[which]; J = json.load(open(ART+'moves.json')); raw = np.fromfile(ART+'moves.bin', '<i2'); names = J['bones']; nb = len(names); wd = nb*4+3; NEXT = dict(upperarm_l='lowerarm_l', lowerarm_l='hand_l', upperarm_r='lowerarm_r', lowerarm_r='hand_r', thigh_l='calf_l', calf_l='foot_l', thigh_r='calf_r', calf_r='foot_r')
    for c in J['clips']:
        if c['name'] not in K['clips']: continue
        arm, ob = body(K['src']); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o is not arm]; centimetres(arm); B = arm.data.bones; rest = {b.name: np.array(b.matrix_local) for b in B}; pos = {k: m[:3, 3] for k, m in rest.items()}; hip = pos['pelvis'][2]
        fit = {n: (between(Y2Z.T@(pos[NEXT[n]]-pos[n]), np.array(J['dirs'][n])) if n in NEXT else np.eye(3)) for n in names if n in rest}
        legs = hip
        if which == 'hollow': # he is bent already, and the men who were recorded bent over too: give some of it back, and stand him on his own long legs
            legs = sum(np.linalg.norm(pos[b]-pos[a]) for a, b in (('thigh_l', 'calf_l'), ('calf_l', 'foot_l')))+pos['foot_l'][2]+(hip-pos['thigh_l'][2]); back = dict(spine_01=5, spine_02=11, spine_03=18, neck_01=20, head=2) if K['clips'][c['name']] not in ('Idle', 'Run') else dict(spine_01=2, spine_02=4, spine_03=7, neck_01=8, head=0)
            for b, deg in back.items(): fit[b] = Y2Z.T@X_(-deg)@Y2Z
        d = raw[c['off']:c['off']+c['n']*wd].reshape(c['n'], wd)/32000.; Q = d[:, :nb*4].reshape(-1, nb, 4); P = d[:, nb*4:]*4.; n = c['n']; loop = 'loop' in c; F = list(range(n))+([0] if loop else []); R = qm(Q/np.linalg.norm(Q, axis=-1, keepdims=True))
        S = bpy.context.scene; S.render.fps = J['fps']; S.frame_start, S.frame_end = 0, len(F)-1; arm.data.pose_position = 'POSE'; nm = K['pre']+K['clips'][c['name']]; act = bpy.data.actions.new(nm); arm.animation_data_create(); arm.animation_data.action = act; order = []; [order.append(b.name) for b in B if b.parent is None or True]; order.sort(key=lambda b: len(B[b].parent_recursive)); prev = {}
        for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        for fi, f in enumerate(F):
            G = {}
            for b in order:
                r0 = rest[b][:3, :3]; p = B[b].parent; rel = (rest[p.name][:3, :3].T@r0) if p else r0; Gp = G[p.name] if p else np.eye(3); g = (Y2Z@R[f, names.index(b)]@fit[b]@Y2Z.T)@r0 if b in fit else Gp@rel; G[b] = g; pb = arm.pose.bones[b]
                if b not in fit: continue
                q = mathutils.Matrix(((Gp@rel).T@g).tolist()).to_quaternion(); q = -q if b in prev and prev[b].dot(q) < 0 else q; prev[b] = q; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=fi)
            o = Y2Z@np.array([P[f][0], P[f][1], P[f][2]])*legs-np.array([0, 0, hip]); arm.pose.bones['pelvis'].location = mathutils.Vector((rest['pelvis'][:3, :3].T@o).tolist()); arm.pose.bones['pelvis'].keyframe_insert('location', frame=fi)
        if os.environ.get('SEE'): bpy.ops.wm.save_as_mainfile(filepath=f'/tmp/en/{nm}.blend')
        fbx([arm], SA+K['out']+nm+'.fbx', True); print(nm, n, 'frames', 'loop' if loop else 'once', 'strides %.2f m' % (c.get('dist', 0)*legs/100), 'hit', c.get('hit'))
if __name__ == '__main__': main(sys.argv[1])
