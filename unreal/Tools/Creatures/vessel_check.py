"""The finished garments with their painted maps.   python3 vessel_check.py OUT px spp parts views [clip.blend:frame]"""
import bpy, sys, os, math, numpy as np, mathutils, cv2; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from people import WHO, SPEC; NM = SPEC['name']
OUT, px, spp, parts, views = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4].split(','), sys.argv[5].split(','); D = os.environ.get('VESSEL', '/home/claude/'+WHO)+'/'; SA = os.path.dirname(os.path.abspath(__file__))+'/../../SourceArt/Characters/'+NM+'/'
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
for p in parts:
    with bpy.data.libraries.load(D+f'SK_{NM}_{p}.blend') as (a, b): b.objects = [o for o in a.objects if o.startswith('SK_'+NM)]
    for o in b.objects: S.collection.objects.link(o); m_ = o.matrix_world.copy(); o.parent = None; [o.modifiers.remove(x) for x in list(o.modifiers)]; o.matrix_world = bpy.data.objects[o.name].matrix_world
import json
for o in list(S.collection.objects):
    A = np.array(json.load(open(D+'rootm.json'))) if os.path.exists(D+'rootm.json') else np.eye(4); o.matrix_world = mathutils.Matrix(A.tolist())
    for m in o.data.materials:
        part = m.name.split('.')[0].split('_')[-1]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; u = N('ShaderNodeOutputMaterial'); b = N('ShaderNodeBsdfPrincipled')
        def tx(k, cs): t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(SA+f'T_{NM}_{part}_{k}.png'); t.image.colorspace_settings.name = cs; return t
        c, r, n = tx('BaseColor', 'sRGB'), tx('ORM', 'Non-Color'), tx('Normal', 'Non-Color'); sp = N('ShaderNodeSeparateColor'); L(r.outputs[0], sp.inputs[0]); L(c.outputs[0], b.inputs['Base Color']); L(sp.outputs[1], b.inputs['Roughness']); sn, cb, inv = N('ShaderNodeSeparateColor'), N('ShaderNodeCombineColor'), N('ShaderNodeInvert'); L(n.outputs[0], sn.inputs[0]); L(sn.outputs[0], cb.inputs[0]); L(sn.outputs[1], inv.inputs['Color']); L(inv.outputs[0], cb.inputs[1]); L(sn.outputs[2], cb.inputs[2]); nm = N('ShaderNodeNormalMap'); L(cb.outputs[0], nm.inputs['Color']); L(nm.outputs[0], b.inputs['Normal'])
        if part in ('Tunic', 'Trousers', 'Hood', 'Rope'): g = N('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .4; L(sp.outputs[2], g.inputs[0]); L(g.outputs[0], b.inputs['Alpha'])
        L(b.outputs[0], u.inputs[0])
bpy.ops.mesh.primitive_plane_add(size=60); f = bpy.context.object; m = bpy.data.materials.new('f'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.07, .063, .055, 1); f.data.materials.append(m)
def light(p, e, col, size): l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.color = col; l.size = size; q = bpy.data.objects.new('a', l); S.collection.objects.link(q); q.location = p; q.rotation_euler = (mathutils.Vector((0, 0, 1.2))-mathutils.Vector(p)).to_track_quat('-Z', 'Y').to_euler()
light((-4, -4, 5), 620, (1, .86, .72), 2); light((4, 3, 4), 520, (.6, .74, 1), 2); light((3, -4, 2), 130, (.7, .75, 1), 3); w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .06, .08, 1); O = []
for v in views:
    V = dict(front=((-.9, -6, 1.3), 92, (0, 0, .95)), side=((-6, -.8, 1.3), 92, (0, 0, .95)), back=((.9, 6, 1.6), 92, (0, 0, .95)), head=((-.45, -1.5, 1.85), 80, (0, 0, 1.68)), chest=((-.6, -1.9, 1.5), 62, (0, 0, 1.25)), game=((-4.8, -4.8, 8.6), 100, (0, 0, .95)))[v]; cd = bpy.data.cameras.new('c'); cd.lens = V[1]; co = bpy.data.objects.new('c', cd); S.collection.objects.link(co); co.location = V[0]; co.rotation_euler = (mathutils.Vector(V[2])-mathutils.Vector(V[0])).to_track_quat('-Z', 'Y').to_euler(); S.camera = co; S.render.engine = 'CYCLES'; S.cycles.samples = spp; S.cycles.use_denoising = True; S.render.resolution_x = int(px*(1 if v in ('head', 'game', 'chest') else .72)); S.render.resolution_y = px; S.view_settings.view_transform = 'AgX'; S.render.filepath = OUT+'_t.png'; bpy.ops.render.render(write_still=True); O.append(cv2.imread(OUT+'_t.png'))
cv2.imwrite(OUT+'.jpg', np.hstack(O), [1, 92])
