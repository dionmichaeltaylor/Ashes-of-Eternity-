"""Look at the stages together.   python3 hollow_see.py OUT parts(bone,body,cloth..) views(front,head,side,back,game) [px] [spp]"""
from hollow_pose import *
OUT, parts, views = sys.argv[1], sys.argv[2].split(','), sys.argv[3].split(','); px = int(sys.argv[4]) if len(sys.argv) > 4 else 700; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 16
h = man(); [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
for p in parts:
    if p == 'man': put('man', h.V, h.T, np.tile([[.2, .18, .17]], (len(h.V), 1)), np.tile([[.7, 0, 0]], (len(h.V), 1)), 'bone'); continue
    z = dict(np.load(OUTD+p+'.npz')); n = len(z['V'])
    if 'alpha' in z: # torn for the look only: the game does this in the picture, much finer
        z['T'] = z['T'][z['alpha'][z['T']].min(1) > 0]; f = noise(np.stack([z['uv'][:, 0]*z['size'][0], z['uv'][:, 1]*z['size'][1], z['uv'][:, 0]*0], 1).astype(np.float32), 11, 4, 3); z['col'] = np.clip(z['col']*(1+1.1*f)[:, None], .003, 1)
    put(p, z['V'], z['T'], z['col'], np.stack([z['rough'], 0*z['rough'], .03+0*z['rough']], 1), dict(bone='bone', body='flesh', head='flesh', wrap='cloth', claw='bone').get(p, 'cloth'), z['fib'] if 'fib' in z else (np.zeros(n) if p in ('body', 'head') else None))
for k in 'lr':
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=.0048*K, location=tuple(h.eyeP[k]+h.hd((0, -.002, 0)))); e = bpy.context.object; m = bpy.data.materials.new('void'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = (.36, .13, 1, 1); b.inputs['Emission Strength'].default_value = 6; e.data.materials.append(m)
H = h.J['head']; S = {'front': ((-.9, -6.1, 1.25), (0, -.05, 1.08), 78, (int(px*.75), px)), 'head': (tuple(H+A(-.45, -1.45, .12)), tuple(H+A(0, -.02, .07)), 66, (px, px)), 'headback': (tuple(H+A(.9, 1.5, .35)), tuple(H+A(0, .12, -.05)), 60, (px, px)), 'side': ((-6.0, .5, 1.25), (0, -.05, 1.08), 78, (int(px*.75), px)), 'back': ((.8, 4.6, 1.5), (0, -.05, 1.08), 60, (int(px*.75), px)), 'face': (tuple(H+A(.05, -1.30, .02)), tuple(H+A(0, -.02, -.02)), 95, (px, px)), 'faceside': (tuple(H+A(-1.05, -.75, .02)), tuple(H+A(0, -.02, -.02)), 95, (px, px)), 'game': ((-4.6, -6.2, 8.2), (0, -.05, 1.0), 80, (px, px))}
studio(OUT, [(v,)+S[v] for v in views], spp=spp)
import cv2; I = [cv2.imread(f'{OUT}_{v}.png') for v in views]; cv2.imwrite(OUT+'.jpg', np.hstack([cv2.resize(i, (int(i.shape[1]*px/i.shape[0]), px)) for i in I]), [1, 92])
