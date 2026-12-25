"""python3 vessel_see.py OUT parts views px spp"""
from vessel_shape import *
OUT, parts, views = sys.argv[1], sys.argv[2].split(','), sys.argv[3].split(','); px, spp = int(sys.argv[4]), int(sys.argv[5]); bpy.ops.wm.read_factory_settings(use_empty=True)
tone = dict(tunic=(.075, .062, .052), trousers=(.034, .031, .033), hood=(.05, .042, .038))
for p in parts:
    z = dict(np.load(OUTD+p+'.npz')); n = len(z['V']); c = z['col'] if 'col' in z else np.tile(np.float32([tone[p]]), (n, 1)); r = z['rough'] if 'rough' in z else np.full(n, .35 if p == 'eyes' else .9, np.float32); put(p, z['V'], z['T'], c, np.stack([r, 0*r, .03+0*r], 1), 'bone' if p in ('body', 'eyes', 'hair', 'boots') else 'cloth')
J = joints(); H = J['head'][1]; S = dict(front=((-.9, -6, 1.2), (0, 0, 1.0), 88, (int(px*.6), px)), side=((-6, -.6, 1.2), (0, 0, 1.0), 88, (int(px*.6), px)), back=((.9, 4.4, 1.3), (0, 0, 1.0), 64, (int(px*.6), px)), head=(tuple(H+A(-.35, -1.3, .12)), tuple(H+A(0, 0, .06)), 95, (px, px)), hand=(tuple(J['hand_l'][1]+A(.5, -.9, .1)), tuple(J['hand_l'][1]+A(0, 0, -.03)), 80, (px, px)), feet=((-.8, -1.4, .55), (0, 0, .15), 60, (px, px)), game=((-4.6, -4.8, 8.4), (0, 0, .95), 105, (px, px)))
studio(OUT, [(v,)+S[v] for v in views], spp=spp); import cv2; I = [cv2.imread(f'{OUT}_{v}.png') for v in views]; cv2.imwrite(OUT+'.jpg', np.hstack([cv2.resize(i, (int(i.shape[1]*px/i.shape[0]), px)) for i in I]), [1, 92])
