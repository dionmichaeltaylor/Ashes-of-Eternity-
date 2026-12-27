"""People at work, in their finished clothes, posed by a movement.   WHO=smith python3 people_check.py OUT px spp parts view:/tmp/en/A_Res_Hammer.blend:24 ..."""
import bpy, sys, os, math, numpy as np, mathutils, cv2; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from people import WHO, SPEC; NM = SPEC['name']
OUT, px, spp, parts, views = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4].split(','), sys.argv[5:]; D = os.environ.get('VESSEL', '/home/claude/'+WHO)+'/'; SA = os.path.dirname(os.path.abspath(__file__))+'/../../SourceArt/Characters/'+NM+'/'
O = []
for job in views:
    v, clip, fr = job.split(':'); bpy.ops.wm.open_mainfile(filepath=clip); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); bpy.context.scene.frame_set(int(fr)); pose = {b.name: (tuple(b.rotation_quaternion), tuple(b.location)) for b in arm.pose.bones}
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; arm = None; ok = []
    for p in parts:
        with bpy.data.libraries.load(D+f'SK_{NM}_{p}.blend') as (a, b): b.objects = list(a.objects)
        arms = [o for o in b.objects if o.type == 'ARMATURE']; [S.collection.objects.link(o) for o in b.objects if o.type == 'MESH' or not arm]
        arm = arm or arms[0]
        for o in b.objects:
            if o.type == 'MESH': ok.append(o); o.parent = arm; [setattr(m, 'object', arm) for m in o.modifiers if m.type == 'ARMATURE']
    arm.data.pose_position = 'POSE'; bpy.context.view_layer.update()
    k = .01 if max(np.array(b.head_local)@np.array(b.head_local) for b in arm.data.bones) < 9 else 1.
    for n, (q, l) in pose.items():
        if n in arm.pose.bones: b = arm.pose.bones[n]; b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = q; b.location = mathutils.Vector(l)*k
    for o in ok:
        for m in o.data.materials:
            part = m.name.split('.')[0].split('_')[-1]
            if part in ('Wood', 'Steel', 'Hot', 'Straw', 'Clay', 'Ale'): m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = dict(Wood=(.10, .06, .035, 1), Steel=(.10, .10, .105, 1), Hot=(.05, .02, .01, 1), Straw=(.15, .105, .055, 1), Clay=(.15, .078, .045, 1), Ale=(.06, .028, .008, 1))[part]; b.inputs['Metallic'].default_value = 1. if part == 'Steel' else 0; b.inputs['Roughness'].default_value = .45; b.inputs['Emission Color'].default_value = (1, .2, .03, 1); b.inputs['Emission Strength'].default_value = 6 if part == 'Hot' else 0; continue
            part = m.name.split('.')[0].split('_')[-1]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; u = N('ShaderNodeOutputMaterial'); b = N('ShaderNodeBsdfPrincipled')
            def tx(k, cs): t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(SA+f'T_{NM}_{part}_{k}.png'); t.image.colorspace_settings.name = cs; return t
            c, r, n = tx('BaseColor', 'sRGB'), tx('ORM', 'Non-Color'), tx('Normal', 'Non-Color'); sp = N('ShaderNodeSeparateColor'); L(r.outputs[0], sp.inputs[0]); L(c.outputs[0], b.inputs['Base Color']); L(sp.outputs[1], b.inputs['Roughness']); sn, cb, inv = N('ShaderNodeSeparateColor'), N('ShaderNodeCombineColor'), N('ShaderNodeInvert'); L(n.outputs[0], sn.inputs[0]); L(sn.outputs[0], cb.inputs[0]); L(sn.outputs[1], inv.inputs['Color']); L(inv.outputs[0], cb.inputs[1]); L(sn.outputs[2], cb.inputs[2]); nm = N('ShaderNodeNormalMap'); L(cb.outputs[0], nm.inputs['Color']); L(nm.outputs[0], b.inputs['Normal'])
            if part in ('Tunic', 'Trousers', 'Hood', 'Rope'): g = N('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .4; L(sp.outputs[2], g.inputs[0]); L(g.outputs[0], b.inputs['Alpha'])
            L(b.outputs[0], u.inputs[0])
    if os.environ.get('ARMS'): # what he holds, from Tools/Art/arms_see.py
        import json; WP = os.path.dirname(os.path.abspath(__file__))+'/../../SourceArt/Weapons/'
        for thing in json.load(open(os.environ['ARMS']))[fr]:
            if thing[0] == 'string':
                a_, b_ = [mathutils.Vector(q) for q in thing[1:]]; bpy.ops.mesh.primitive_cylinder_add(radius=.0025, depth=(b_-a_).length, location=(a_+b_)/2); bpy.context.object.rotation_euler = (b_-a_).to_track_quat('Z', 'Y').to_euler(); continue
            with bpy.data.libraries.load(f'/tmp/h1/{thing[0]}.blend') as (a, b): b.objects = list(a.objects)
            o = b.objects[0]; S.collection.objects.link(o); o.matrix_world = mathutils.Matrix.Translation(thing[2])@mathutils.Matrix(thing[1]).to_4x4(); m = o.data.materials[0]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; u = N('ShaderNodeOutputMaterial'); b = N('ShaderNodeBsdfPrincipled'); k_ = thing[0][3:]
            def tw(k, cs): t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(WP+f'T_{k_}_{k}.png'); t.image.colorspace_settings.name = cs; return t
            c, r = tw('BaseColor', 'sRGB'), tw('ORM', 'Non-Color'); sp = N('ShaderNodeSeparateColor'); L(r.outputs[0], sp.inputs[0]); L(c.outputs[0], b.inputs['Base Color']); L(sp.outputs[1], b.inputs['Roughness']); L(sp.outputs[2], b.inputs['Metallic']); L(b.outputs[0], u.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=60); f = bpy.context.object; m = bpy.data.materials.new('f'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.07, .063, .055, 1); f.data.materials.append(m)
    def light(p, e, col, size): l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.color = col; l.size = size; q = bpy.data.objects.new('a', l); S.collection.objects.link(q); q.location = p; q.rotation_euler = (mathutils.Vector((0, 0, 1.2))-mathutils.Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    light((-4, -4, 5), 620, (1, .86, .72), 2); light((4, 3, 4), 520, (.6, .74, 1), 2); light((3, -4, 2), 130, (.7, .75, 1), 3); w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .06, .08, 1);
    if WHO == 'smith':
        for c, z_ in (((0, -.52, .27), (.34, .34, .54)), ((0, -.52, .745), (.46, .155, .115)), ((0, -.52, .62), (.19, .13, .16))): bpy.ops.mesh.primitive_cube_add(size=1, location=c); bpy.context.object.scale = z_
    elif not os.environ.get('BARE'): bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.52, .47)); bpy.context.object.scale = (2.4, .60, .96)
    V = dict(front=((-.9, -6, 1.3), 92, (0, 0, .95)), side=((-6, -.8, 1.3), 92, (0, 0, .95)), back=((.9, 6, 1.6), 92, (0, 0, .95)), head=((-.45, -1.5, 1.85), 80, (0, 0, 1.68)), chest=((-.6, -1.9, 1.5), 62, (0, 0, 1.25)), game=((-4.8, -4.8, 8.6), 100, (0, 0, .95)))[v]; cd = bpy.data.cameras.new('c'); cd.lens = V[1]; co = bpy.data.objects.new('c', cd); S.collection.objects.link(co); co.location = V[0]; co.rotation_euler = (mathutils.Vector(V[2])-mathutils.Vector(V[0])).to_track_quat('-Z', 'Y').to_euler(); S.camera = co; S.render.engine = 'CYCLES'; S.cycles.samples = spp; S.cycles.use_denoising = True; S.render.resolution_x = int(px*(1 if v in ('head', 'game', 'chest') else .72)); S.render.resolution_y = px; S.view_settings.view_transform = 'AgX'; S.render.filepath = OUT+'_t.png'; bpy.ops.render.render(write_still=True); O.append(cv2.imread(OUT+'_t.png'))
cv2.imwrite(OUT+'.jpg', np.hstack(O), [1, 92])
