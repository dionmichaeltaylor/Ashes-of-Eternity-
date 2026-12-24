"""The husks and Greyhaven, out of the Godot game and into Unreal: same shapes, centimetres, clean names.
   python3 world.py husk|greyhaven|sounds"""
from convert import *
import subprocess, random
def husk(src='HuskMan', name='SK_Husk'):
    arm, ob = load(src); d = SA+'Characters/Husk/'; os.makedirs(d, exist_ok=True)
    for im in list(bpy.data.images):
        if im.size[0] < 8: continue
        a = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; users = [(m.name, l.to_node.type, l.to_socket.name) for m in bpy.data.materials if m.node_tree for l in m.node_tree.links if l.from_node.type == 'TEX_IMAGE' and l.from_node.image == im]; print(im.name, im.size[:], im.colorspace_settings.name, users[:2])
        k = 'Normal' if any('Normal' in u[1].title() or 'NORMAL' in u[1] for u in users) else 'ORM' if any('SEPARATE' in u[1] for u in users) else 'BaseColor'
        if k == 'Normal': a = a.copy(); a[..., 1] = 1-a[..., 1]
        save(d+f'T_{name[3:]}_{k}.png', a)
    for i, m in enumerate(ob.data.materials): m.name = 'M_'+name[3:] if i == 0 else 'M_'+name[3:]+'Scrap'
    ob.name = name; centimetres(arm, ob); fbx([arm, ob], d+name+'.fbx'); print(name, len(ob.data.polygons), 'triangles', [round(x) for x in ob.dimensions])
def greyhaven():
    out = SA+'World/Greyhaven/'; os.makedirs(out+'Textures', exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=ART+'greyhaven.glb'); obs = sorted([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: o.name)
    for m in list(bpy.data.materials): m.name = 'M_GH_'+m.name.split('.')[0].title()
    J = json.load(open(ART+'greyhaven.json')); H = np.fromfile(ART+'greyhaven.bin', np.float32).reshape(J['height'][4], J['height'][3])
    def ground(x, z): u = np.clip((x-J['height'][0])/J['height'][2], 0, J['height'][3]-1.01); v = np.clip((z-J['height'][1])/J['height'][2], 0, J['height'][4]-1.01); i, j = int(u), int(v); a, b = u-i, v-j; return float((H[j, i]*(1-a)+H[j, i+1]*a)*(1-b)+(H[j+1, i]*(1-a)+H[j+1, i+1]*a)*b)
    def solid(x, z, r=0.):
        for s in J['solid']:
            dx, dz = x-s['x'], z-s['z']
            if s['k'] == 'c':
                if dx*dx+dz*dz < (s['r']+r)**2: return True
            else:
                a = s.get('a', 0); c, n = math.cos(a), math.sin(a); u, v = dx*c-dz*n, dx*n+dz*c
                if abs(u) < s['w']/2+r and abs(v) < s['d']/2+r: return True
        return False
    names = []
    def out_(o, n): o.name = n; o.data.name = n; bpy.ops.object.select_all(action='DESELECT'); centimetres(None, o); fbx([o], out+n+'.fbx'); names.append(n)
    # grass, wheat and twigs become cards, gathered in patches so a whole patch is one draw
    R = random.Random(5); mask = cv2.imread(ART+'greyhaven_mask.png')[..., ::-1]/255.; patch = {}
    def quad(kind, key, P, uv, col): q = patch.setdefault((kind,)+key, [[], [], []]); q[0] += P; q[1] += uv; q[2] += [col]*4
    x0, z0, x1, z1 = J['bounds']; Q, L_ = J['field'], J['plow']; z = z0-6
    while z < z1+6:
        x = x0-6
        while x < x1+6:
            px, pz = x+R.uniform(-.25, .25), z+R.uniform(-.25, .25); x += .46; m = mask[min(511, max(0, int((pz-J['mask'][1])/J['mask'][3]*512))), min(639, max(0, int((px-J['mask'][0])/J['mask'][2]*640)))]; field = Q[0] < px < Q[2] and Q[1] < pz < Q[3]
            if (L_[0] < px < L_[2] and L_[1] < pz < L_[3] and R.random() < .93) or (m[0] > .35 and not field) or R.random() < m[0]*1.6 or solid(px, pz): continue
            n = float(noise(np.array([[px, 0, pz]]), .09, 2, 3)[0]); kind = 2 if field else (3 if n < -.10 and R.random() < .6 else 1 if n > .10 and R.random() < .5 else 0); s = R.uniform(1., 1.35) if field else R.uniform(.45, .85)*(1.2 if kind == 1 else 1); y = ground(px, pz)-.05; a0 = R.uniform(0, PI)
            for c in range(3 if field else 2):
                a = a0+c*PI/(3 if field else 2); ex, ez = math.cos(a)*.52*s, math.sin(a)*.52*s; lean = R.uniform(-.12, .12); u, v = kind % 2*.5, kind//2*.5; quad('Tuft', (int(px//16), int(pz//16)), [(px-ex, y, pz-ez), (px+ex, y, pz+ez), (px+ex+lean, y+.86*s, pz+ez+lean), (px-ex+lean, y+.86*s, pz-ez+lean)], [(u, 1-v-.5), (u+.5, 1-v-.5), (u+.5, 1-v), (u, 1-v)], (R.random(), R.random(), 1, 1))
        z += .46
    for l in J['leaf']:
        for i in range(3):
            s = l[3]; d = np.array([R.gauss(0, 1), R.gauss(0, 1)*.7, R.gauss(0, 1)])*s*.34; w = norm(np.array([R.gauss(0, 1), R.gauss(0, .5), R.gauss(0, 1)])); t = norm(np.cross(w, [R.random(), 1, R.random()])); c = np.array(l[:3])+d; h = s*R.uniform(.5, .75); quad('Leaf', (int(l[0]//24), int(l[2]//24)), [tuple(c-w*h-t*h), tuple(c+w*h-t*h), tuple(c+w*h+t*h), tuple(c-w*h+t*h)], [(0, 0), (1, 0), (1, 1), (0, 1)], (R.random(), R.random(), 0, 1))
    print('cards', sum(len(q[0])//4 for q in patch.values()), 'in', len(patch), 'patches')
    for i, o in enumerate(obs): out_(o, 'SM_GH_Block%02d' % i)
    mt = {k: bpy.data.materials.new('M_GH_'+k) for k in ('Tuft', 'Leaf')}; cnt = {'Tuft': 0, 'Leaf': 0}
    for (k, *_), (P, uv, col) in sorted(patch.items()):
        me = bpy.data.meshes.new('c'); V = [(p[0], -p[2], p[1]) for p in P]; me.from_pydata(V, [], [tuple(range(i, i+4)) for i in range(0, len(V), 4)]); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(uv, np.float32).ravel()); me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.array(col, np.float32).ravel()); me.materials.append(mt[k])
        me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.normals_split_custom_set([(0, 0, 1)]*len(me.loops)); o = bpy.data.objects.new('c', me); bpy.context.scene.collection.objects.link(o); out_(o, 'SM_GH_%s%02d' % (k, cnt[k])); cnt[k] += 1
    for t in ('grass', 'dirt', 'moss', 'rock', 'wood', 'plaster', 'thatch', 'cloth', 'bark'):
        for s in ('', '_n'):
            a = cv2.imread(ART+t+s+'.webp', cv2.IMREAD_COLOR)
            if a is None: print('no', t+s); continue
            if s: a[..., 1] = 255-a[..., 1]
            cv2.imwrite(out+f'Textures/T_GH_{t.title()}_{"Normal" if s else "BaseColor"}.png', a)
    for a, b in (('tufts.png', 'Tufts'), ('branch.webp', 'Branch'), ('smoke.webp', 'Smoke'), ('noise.png', 'Noise'), ('greyhaven_mask.png', 'Mask'), ('sky_dusk.webp', 'SkyDusk')): cv2.imwrite(out+f'Textures/T_GH_{b}.png', cv2.imread(ART+a, cv2.IMREAD_UNCHANGED))
    U = lambda p: [round(p[0]*100, 1), round(p[2]*100, 1), round(p[1]*100, 1)]; G = lambda x, z: U((x, ground(x, z), z)); json.dump(dict(meshes=names, start=G(*J['home'][0][::2]), lights=[U(l)+[l[3], l[4]] for l in J['lights']], lamps=[U(l) for l in J['lamp']], smoke=[U(l) for l in J['smoke']], bounds=[b*100 for b in J['bounds']], husks=[G(8, 15.5), G(-2, 19.5), G(-1, 17), G(1.5, 20.5), G(21, -12), G(24, -9)]), open(out+'layout.json', 'w'), indent=1); print(names, open(out+'layout.json').read()[:300])
def sounds():
    out = SA+'Audio/'; os.makedirs(out, exist_ok=True); src = ROOT+'/crypt/audio/'
    for n in 'fire staff hit hurt gore blast mud0 mud1 mud2 moan0 moan1 moan2 wind greyhaven dusk'.split(): st = '2' if n in ('wind', 'greyhaven', 'dusk') else '1'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src+n+'.ogg', '-ac', st, '-ar', '44100', '-c:a', 'pcm_s16le', out+n+'.wav'], check=True)
    sr = 44100; r = np.random.default_rng(3) # plate shifting on plate: a dull knock, a short ring, leather under it
    for k in (0, 1):
        t = np.arange(int(sr*.26))/sr; y = np.zeros(len(t))
        for f in r.uniform(700, 5200, 14): y += np.sin(TAU*f*t+r.uniform(0, 6))*np.exp(-t*r.uniform(28, 80))*r.uniform(.2, 1)/14
        nz = np.convolve(r.normal(0, 1, len(t)), np.ones(9)/9, 'same')*np.exp(-t*45)*.5; y = (y+nz)*np.minimum(1, t*700); e = int(sr*.045); y[e:] += y[:-e]*.45; y /= np.abs(y).max()*1.6
        import wave; w = wave.open(out+f'armour{k}.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y*32000).astype('<i2').tobytes()); w.close()
    print(sorted(os.listdir(out)))
if __name__ == '__main__': globals()[sys.argv[1]](*sys.argv[2:])
