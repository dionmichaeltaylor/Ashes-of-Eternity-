"""The Ashen Hollow's body and the pose he is made and rigged in. Shared by every stage."""
from sculpt import *
M = 'macrodetails/'; X, Y, Z = A(1, 0, 0), A(0, 1, 0), A(0, 0, 1); K = 1.25; OUTD = os.environ.get('HOLLOW', '/home/claude/hollow')+'/'; os.makedirs(OUTD, exist_ok=True)
def man():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    h = Human({M+'caucasian-male-old': 1, M+'universal-male-old-minmuscle-minweight': .55, M+'universal-male-old-averagemuscle-minweight': .55, 'torso/torso-vshape-incr': .7, 'torso/measure-shoulder-dist-incr': 1., 'torso/torso-scale-vert-incr': .5, 'neck/neck-scale-vert-incr': .8, 'head/head-fat-decr': 1., 'head/head-scale-vert-decr': .5, 'head/head-scale-horiz-decr': .9, 'head/head-scale-depth-decr': .5, 'stomach/stomach-tone-incr': .6}).subdivide(2)
    h.V *= K; h.rest = h.V.copy(); [d.__setitem__(k, v*K) for d in (h.joint, h.tail, h.eye) for k, v in list(d.items())]
    fg = {}
    for f, a in (('index', 8), ('middle', 12), ('ring', 16), ('pinky', 20)): fg |= {f'{f}_0{i}_{s}': [(Y, g_*a*(.8, 1.9, 1.4)[i-1]), (X, -5 if i == 1 else 0)] for s, g_ in (('r', 1), ('l', -1)) for i in (1, 2, 3)}
    long_ = {f'{f}_0{i}_{s}': 1.30 for f in ('index', 'middle', 'ring', 'pinky', 'thumb') for i in (1, 2, 3) for s in 'lr'}
    # bent over from the hips up, the left shoulder carried higher, arms too long for him
    h.pose({'spine_01': [(X, 7), (Y, -2)], 'spine_02': [(X, 9), (Y, -2)], 'spine_03': [(X, 12)], 'neck_01': [(X, 14), (Y, 3)], 'head': [(X, -25), (Y, 3)], 'clavicle_l': [(Y, -9), (X, 6)], 'clavicle_r': [(Y, 2), (X, 5)], 'upperarm_l': [(Y, 32), (X, -4)], 'upperarm_r': [(Y, -30), (X, -6)], 'lowerarm_l': [(Y, 6), (X, -13)], 'lowerarm_r': [(Y, -6), (X, -10)], 'thigh_l': [(Y, -6), (X, -14), (Z, 12)], 'thigh_r': [(Y, 6), (X, -14), (Z, -12)], 'calf_l': [(X, 24), (Y, 3)], 'calf_r': [(X, 24), (Y, -3)], 'foot_l': [(X, -11)], 'foot_r': [(X, -11)], **fg},
        stretch={'upperarm_l': 1.24, 'upperarm_r': 1.22, 'lowerarm_l': 1.42, 'lowerarm_r': 1.38, **long_}, thick={'hand_l': 1.16, 'hand_r': 1.14, 'foot_l': 1.06, 'foot_r': 1.06, 'lowerarm_l': 1.08, 'lowerarm_r': 1.06, 'neck_01': .92})
    dz = h.V[:, 2].min(); h.V[:, 2] -= dz; [d.__setitem__(k, v-[0, 0, dz]) for d in (h.J, h.Tl, h.eyeP) for k, v in list(d.items())]; m = h.M; h.M = {k: (v[0], (lambda x, f=v[1]: f(x)-[0, 0, dz]), v[2]) for k, v in m.items()}
    h.hr = h.R['head']; h.hp = lambda p: h.at('head', np.asarray(p, float)*K); h.hl = lambda P: ((P-h.J['head'])@h.hr)/K+h.joint['head']/K; h.hd = lambda v: np.asarray(v, float)@h.hr.T
    return h
if __name__ == '__main__':
    h = man(); print('tall', h.V[:, 2].max()); print({k: v.round(3) for k, v in h.J.items() if '_0' not in k or 'spine' in k}); print('eye', {k: (v/K).round(4) for k, v in h.eye.items()}); H = h.hl(h.V); m = h.W[:, h.names.index('head')] > .9; print('head box', H[m].min(0).round(3), H[m].max(0).round(3)); print('hands lowest', h.V[h.W[:, h.names.index('middle_03_l')] > .5].min(0), 'knee', h.J['calf_l'])
    for z in np.arange(1.46, 1.78, .02): s = m & (abs(H[:, 2]-z) < .008); print(round(z, 2), H[s].min(0).round(3)[:2] if s.any() else '', H[s].max(0).round(3)[:2] if s.any() else '')
