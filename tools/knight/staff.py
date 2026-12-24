"""The staff: a long iron shaft with a broken crown that holds the stone.  python3 staff.py OUT.glb   (grip at the origin, along +Z here, +Y in the game)"""
import sys, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'model.py')).read(); exec(src[:src.index('spine = lambda p:')])
z = np.linspace(-1.02, .74, 40); tube(np.stack([.006*np.sin(z*9), .006*np.cos(z*7), z], 1), .0155 + .0022*np.sin(z*23), 's', IRON, 10, col=(.35, 1, 0), up=(0,1,.01))
for a, b in ((-.16, .20),): # leather grip, wound
    t = np.linspace(0, 1, 90); tube(np.stack([np.cos(t*TAU*11)*.0165, np.sin(t*TAU*11)*.0165, a+(b-a)*t], 1), [.0065]*90, 's', CLOTH, 5, up=(0,0,1))
for h, r in ((-.60,.024),(-.19,.026),(.225,.026),(.47,.023),(.66,.029),(.715,.036)): tube([(0,0,h-.014),(0,0,h-.006),(0,0,h+.006),(0,0,h+.014)], [r*.7,r,r,r*.7], 's', TRIM, 12, col=(.9,1,0), up=(0,1,.01))
tube([(0,0,-1.0),(0,0,-1.03),(0,0,-1.16)], [.022,.026,.002], 's', TRIM, 6, col=(.9,1,0), up=(0,1,.01))
t = np.linspace(0, 1, 18)
for i, (L, w) in enumerate(((1., 1.), (.86, .92), (.55, .80), (1.06, 1.04), (.70, .85))): # the crown: five claws, one snapped short
    a = i*TAU/5 + .3; e = t*L; r = (.022 + .118*np.sin(np.clip(e, 0, 1)*PI*.80)**.9*w); q = a + .35*e; P = np.stack([np.cos(q)*r, np.sin(q)*r, .70 + .43*e], 1); tube(P, .0215*(1-t)**.65 + .0015, 's', IRON, 6, .55, np.stack([np.repeat(.35+.6*t, 6), np.ones(108), np.repeat(.5*np.clip(t-.25,0,1)*(1-t), 6)], 1), up=(math.sin(a), -math.cos(a), .01)); k = 8; spike(P[k], (math.cos(q[k])*1., math.sin(q[k]), -.35), .075, .013, 's', (0,0,.6), TRIM, 4, .5)
V = np.concatenate(VV); C = np.concatenate(CC); print('staff', len(V)); me = bpy.data.meshes.new('Staff'); me.from_pydata(V.tolist(), [], FF); me.update(); ob = bpy.data.objects.new('Staff', me); S.collection.objects.link(ob); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li); lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt); pi_ = np.repeat(np.arange(len(lt)), lt); P = V[li]; l1 = me.uv_layers.new(name='uv'); l1.data.foreach_set('uv', np.stack([np.arctan2(P[:, 1], P[:, 0])*.08, P[:, 2]], 1).ravel()); l2 = me.uv_layers.new(name='id'); l2.data.foreach_set('uv', np.stack([np.array(MM)[pi_]/8 + .0625, np.zeros(len(pi_))], 1).ravel())
q = np.ones((len(V), 4)); q[:, 0] = np.clip(C[:, 0], 0, 1); q[:, 1] = C[:, 1]; q[:, 2] = np.sqrt(np.clip(C[:, 2], 0, 9)/9); at = me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT'); at.data.foreach_set('color', q.ravel()); me.color_attributes.active_color = at; es = ob.modifiers.new('e', 'EDGE_SPLIT'); es.split_angle = .8; me.materials.append(bpy.data.materials.new('armour'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE')
