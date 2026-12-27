"""Blender background worker. Run only in a disposable process on a local copy."""
import json
import math
from pathlib import Path
import re
import sys
import shutil
import tempfile

import bpy
import bmesh
from mathutils.kdtree import KDTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
from quality import bind_contract, check_uv


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def active(obj, *others):
    bpy.ops.object.select_all(action='DESELECT')
    for item in (obj, *others):
        item.select_set(True)
    bpy.context.view_layer.objects.active = obj


def duplicate(obj, name):
    copy = obj.copy()
    copy.data = obj.data.copy()
    copy.name = name
    bpy.context.scene.collection.objects.link(copy)
    return copy


def check_transform(obj):
    axes = obj.matrix_world.to_3x3()
    require(all(math.isfinite(v) for row in obj.matrix_world for v in row)
            and axes.determinant() > 0 and axes.is_orthogonal
            and all(abs(axis.length-1) < 1.e-5 for axis in axes.col),
            f'{obj.name}: apply scale and resolve reflection or shear on the export copy')


def topology(obj, rig, limit, allow_open):
    require(type(allow_open) is bool, 'allow_open must be boolean')
    require(type(limit) is int and limit > 0, 'expected positive influence limit')
    check_transform(obj)
    check_transform(rig)
    mesh = obj.data
    mesh.calc_loop_triangles()
    require(len(mesh.loop_triangles) > 0, 'empty mesh')
    require(all(math.isfinite(x) for v in mesh.vertices for x in v.co), 'invalid coordinates')
    require(all(t.area > 1e-12 for t in mesh.loop_triangles), 'degenerate triangles')
    bm = bmesh.new()
    bm.from_mesh(mesh)
    boundary = sum(e.is_boundary for e in bm.edges)
    invalid = sum(not e.is_boundary and (not e.is_manifold or not e.is_contiguous)
                  for e in bm.edges)
    loose = sum(not v.link_faces or not v.is_manifold for v in bm.verts)
    bm.free()
    require(not invalid and not loose, 'nonmanifold, flipped adjacency or loose geometry')
    require(allow_open or not boundary, 'unexpected open seams')
    require(len(mesh.uv_layers) == 1, 'expected one authored atlas UV set')
    uv = mesh.uv_layers.active.data
    require(all(0 <= c <= 1 for loop in uv for c in loop.uv), 'UV outside [0,1]')
    for tri in mesh.loop_triangles:
        a, b, c = [uv[i].uv for i in tri.loops]
        require(abs((b-a).cross(c-a)) > 1e-12, 'collapsed UV triangle')
    coverage = check_uv([[tuple(uv[i].uv) for i in tri.loops] for tri in mesh.loop_triangles])
    modifiers = [m for m in obj.modifiers if m.type == 'ARMATURE']
    require(len(modifiers) == 1 and modifiers[0].object == rig and modifiers[0].show_viewport
            and modifiers[0].use_vertex_groups and not modifiers[0].use_bone_envelopes,
            'expected one enabled vertex-group armature with envelopes disabled')
    deform = {bone.name for bone in rig.data.bones if bone.use_deform}
    groups = {group.index: group.name for group in obj.vertex_groups if group.name in deform}
    used = set()
    max_count = 0
    for vertex in mesh.vertices:
        weights = [g for g in vertex.groups if g.group in groups and g.weight > 0]
        require(abs(sum(g.weight for g in weights) - 1) < .001,
                f'unnormalized or missing deform weights at vertex {vertex.index}')
        require(len(weights) <= limit, f'influence limit at vertex {vertex.index}')
        used.update(groups[g.group] for g in weights)
        max_count = max(max_count, len(weights))
    return dict(uv_coverage=coverage, triangles=len(mesh.loop_triangles), vertices=len(mesh.vertices),
                boundary_edges=boundary, weighted_bones=sorted(used),
                sections=len(set(p.material_index for p in mesh.polygons)),
                max_influences=max_count)


def seam_points(obj, group, deform):
    index = obj.vertex_groups[group].index
    lookup = {g.index:g.name for g in obj.vertex_groups if g.name in deform}
    points = []
    for v in obj.data.vertices:
        if any(g.group == index and g.weight >= .5 for g in v.groups):
            weights = {lookup[g.group]:g.weight for g in v.groups if g.group in lookup}
            points.append((obj.matrix_world @ v.co, weights))
    require(points, f'empty seam {group}')
    return points


def match_seams(a, b, rule):
    require(len(a) == len(b), 'unmatched seam counts')
    tree = KDTree(len(b))
    for i, (point, _) in enumerate(b):
        tree.insert(point, i)
    tree.balance()
    used = set()
    max_gap = max_weight = 0.
    for point, weights in a:
        _, index, distance = tree.find(point)
        require(index not in used, 'ambiguous seam mapping')
        used.add(index)
        other = b[index][1]
        max_gap = max(max_gap, distance * bpy.context.scene.unit_settings.scale_length * 100)
        for key in weights.keys() | other.keys():
            max_weight = max(max_weight, abs(weights.get(key, 0)-other.get(key, 0)))
    require(max_gap <= rule['gapCm'], 'seam gap')
    require(max_weight <= rule['weightDelta'], 'attachment weight discontinuity')
    return dict(vertices=len(used), maxGapCm=max_gap, maxWeightDelta=max_weight)


def snapshot_joins(store, rules, obj, rig, name, level):
    deform = {bone.name for bone in rig.data.bones if bone.use_deform}
    for i, rule in enumerate(rules):
        for side in ('left', 'right'):
            if rule[side] == name:
                store.setdefault((i, level), {})[side] = seam_points(obj, rule[side+'Group'], deform)


def verify_joins(store, rules):
    results = []
    for i, rule in enumerate(rules):
        require(rule['left'] != rule['right'] and (i, 0) in store, 'invalid seam parts')
    for (i, level), pair in sorted(store.items()):
        require(set(pair) == {'left','right'}, 'seam missing a matching LOD')
        results.append(dict(rule=i, level=level, **match_seams(pair['left'], pair['right'], rules[i])))
    return results


def prepare_lod(base, rig, level):
    if 'authored' in level:
        require(level['ratio'] == 1, 'do not automatically reduce an authored LOD')
        candidate = bpy.data.objects[level['authored']]
        require(not candidate.data.shape_keys and len(candidate.modifiers) == 1 and
                [s.material for s in candidate.material_slots] == [s.material for s in base.material_slots],
                'authored LOD requires matching slots and only an armature')
        base = candidate
    obj = duplicate(base, 'CandidateLOD')
    active(obj)
    if level['ratio'] < 1:
        modifier = obj.modifiers.new('Reduce', 'DECIMATE')
        modifier.ratio = level['ratio']
        modifier.use_collapse_triangulate = True
        if level.get('protect'):
            require(level['protect'] in obj.vertex_groups, 'missing protection group')
            modifier.vertex_group = level['protect']
            modifier.invert_vertex_group = True
        bpy.ops.object.modifier_move_to_index(modifier=modifier.name, index=0)
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    # Collapse only explicitly approved leaf influences. Keep the shared skeleton.
    for old, new in level.get('fold', {}).items():
        bone = rig.data.bones[old]
        require(not bone.children and bone.parent and bone.parent.name == new
                and bone.parent.use_deform, 'only leaf to deform parent allowed')
        src = obj.vertex_groups[old]
        dst = obj.vertex_groups.get(new) or obj.vertex_groups.new(name=new)
        for v in obj.data.vertices:
            for g in v.groups:
                if g.group == src.index:
                    dst.add([v.index], g.weight, 'ADD')
                    break
        obj.vertex_groups.remove(src)
    # Normalize only deform groups after collapse. Do not silently prune influences.
    if level['ratio'] < 1:
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='BONE_DEFORM',
                                                  lock_active=False)
    return obj


def collision(obj, rig, names):
    # Coarse bone-local bounds from the rest mesh, never gameplay hitboxes.
    bounds = {}
    for name in names:
        bone = rig.data.bones[name]
        transform = bone.matrix_local.inverted() @ rig.matrix_world.inverted() @ obj.matrix_world
        index = obj.vertex_groups[name].index
        points = [transform @ v.co for v in obj.data.vertices
                  if any(g.group == index and g.weight >= .5 for g in v.groups)]
        require(points, f'no dominant vertices for {name}')
        bounds[name] = {'min': list(map(min, zip(*points))),
                        'max': list(map(max, zip(*points)))}
    return bounds


def bake(high, low, part, out):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    size = part['atlas']
    require(type(size) is int and 32 <= size <= 4096, 'unsupported atlas size')
    require(type(part['cage']) in (int,float) and math.isfinite(part['cage'])
            and part['cage'] > 0 and type(part['samples']) is int
            and 0 < part['samples'] <= 256, 'invalid bake settings')
    scene.cycles.samples = part['samples']
    require(all(s.material and s.material.use_nodes for s in high.material_slots)
            and len(high.material_slots), 'author high materials first')
    target = duplicate(low, 'BakeTarget')
    target.data.materials.clear()
    material = bpy.data.materials.new('BakeReceiver')
    material.use_nodes = True
    target.data.materials.append(material)
    nodes = material.node_tree.nodes
    node = nodes.new('ShaderNodeTexImage')
    nodes.active = node
    active(target, high)
    result = []
    for mode, suffix, space in [('NORMAL', 'Normal', 'Non-Color'),
                                ('DIFFUSE', 'Diffuse', 'sRGB'),
                                ('ROUGHNESS', 'Roughness', 'Non-Color')]:
        name = part['id'] + '_' + suffix
        image = bpy.data.images.new(name, width=size, height=size, alpha=False)
        image.colorspace_settings.name = space
        node.image = image
        kwargs = dict(type=mode, use_selected_to_active=True, use_clear=True,
                      cage_extrusion=part['cage'], max_ray_distance=2*part['cage'],
                      margin=min(16, size//16), normal_space='TANGENT')
        if mode == 'DIFFUSE':
            kwargs['pass_filter'] = {'COLOR'}
        require('FINISHED' in bpy.ops.object.bake(**kwargs), 'bake failed')
        image.file_format = 'PNG'
        image.filepath_raw = str(out / (name + '.png'))
        image.save()
        result.append(name + '.png')
        node.image = None
        bpy.data.images.remove(image)
    bpy.data.objects.remove(target, do_unlink=True)
    return result


def export_copy(obj, rig, path):
    # Follow Tools/Art/convert.py centimetres + fbx without changing the source rig.
    scene = bpy.context.scene
    original = scene.unit_settings.scale_length
    require(not rig.parent and not rig.constraints and not obj.constraints,
            'bake object transforms to an unconstrained export rig first')
    clone = duplicate(rig, 'ExportRig')
    clone.animation_data_clear()
    obj.animation_data_clear()
    old_name = rig.name
    backup = bpy.data.objects.get('Armature')
    if backup and backup != rig:
        backup.name = 'ReservedSource'
        require(backup.name != 'Armature', 'rename linked Armature backup before export')
    rig.name = 'SourceRig'
    clone.name = 'Armature'
    for modifier in obj.modifiers:
        if modifier.type == 'ARMATURE':
            modifier.object = clone
    from mathutils import Matrix
    scale = Matrix.Scale(original * 100, 4)
    matrix = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = scale @ matrix
    clone.matrix_world = scale @ rig.matrix_world
    scene.unit_settings.scale_length = .01
    active(clone, obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.parent = clone
    bpy.context.view_layer.update()
    require('FINISHED' in bpy.ops.export_scene.fbx(
        filepath=str(path), use_selection=True, object_types={'ARMATURE', 'MESH'},
        add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=False,
        path_mode='STRIP', mesh_smooth_type='OFF', use_triangles=True,
        use_tspace=True, colors_type='LINEAR', primary_bone_axis='Y',
        secondary_bone_axis='X', apply_scale_options='FBX_SCALE_NONE',
        axis_forward='-Z', axis_up='Y'), 'FBX export failed')
    scene.unit_settings.scale_length = original
    bpy.data.objects.remove(clone, do_unlink=True)
    rig.name = old_name
    if backup and backup != rig:
        backup.name = 'Armature'


def measure(config):
    scale = bpy.context.scene.unit_settings.scale_length * 100
    extents = []
    for part in config['parts']:
        obj = bpy.data.objects[part['low']]
        extents.extend((obj.matrix_world @ v.co).z for v in obj.data.vertices)
    source = (max(extents)-min(extents))*scale
    result = {'sourceCm': source}
    if 'scaleCheck' in config:
        check = config['scaleCheck']
        for key in ('bodyScale','targetCm','toleranceCm'):
            value = check[key]
            require(type(value) in (int,float) and math.isfinite(value)
                    and (value >= 0 if key == 'toleranceCm' else value > 0),
                    f'invalid scaleCheck.{key}')
        require(check['toleranceCm'] < check['targetCm'], 'tolerance covers zero height')
        actual = source * check['bodyScale']
        require(abs(actual-check['targetCm']) <= check['toleranceCm'],
                f'gameplay height mismatch: {actual:.3f} cm')
        result['gameplayCm'] = actual
    return result


def measure_motion(obj, rig, clips):
    """Measure deformed edge lengths at authored checkpoints without editing actions."""
    if not clips:
        return []
    animation = rig.animation_data_create()
    require(not animation.nla_tracks and not animation.drivers,
            'supply isolated baked actions without NLA layering or drivers')
    old_action = animation.action
    scene = bpy.context.scene
    origin = scene.frame_current
    rows = []
    vertices = obj.data.vertices
    edges = [(a, b, (vertices[a].co-vertices[b].co).length)
             for a, b in (edge.vertices for edge in obj.data.edges)]
    rig.data.pose_position = 'POSE'
    # Work on exports prepared in their rest transforms, without constraint solvers.
    require(not any(b.constraints for b in rig.pose.bones), 'bake rig constraints first')
    transforms = [b.matrix_basis.copy() for b in rig.pose.bones]
    try:
        for clip in clips:
            action = bpy.data.actions[clip['action']]
            animation.action = None
            for bone in rig.pose.bones:
                bone.matrix_basis.identity()
            animation.action = action
            samples = set(clip['events'].values()) | set(clip.get('samples', []))
            for frame in sorted(samples):
                require(type(frame) is int and action.frame_range[0] <= frame <= action.frame_range[1],
                        'bad sample frame')
                scene.frame_set(frame)
                ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
                pts = [v.co.copy() for v in ev.data.vertices]
                require(len(pts) == len(vertices), 'unexpected topology change')
                ratios = [(pts[a]-pts[b]).length / length for a, b, length in edges]
                require(all(math.isfinite(x) and x > 1e-6 for x in ratios), 'collapsed edge')
                rows.append(dict(action=action.name, frame=frame, minRatio=min(ratios),
                                 maxRatio=max(ratios), worstEdge=ratios.index(max(ratios))))
    finally:
        animation.action = old_action
        for bone, matrix in zip(rig.pose.bones, transforms):
            bone.matrix_basis = matrix
        rig.data.pose_position = 'REST'
        scene.frame_set(origin)
    return rows


def stage(config, out):
    require(not out.exists() and not out.is_symlink(), 'output already exists')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as work:
        draft = Path(work) / 'draft'
        build(config, draft)
        # Reserve only after the complete stage passes. Publish evidence last.
        out.mkdir()
        for path in sorted(draft.iterdir(), key=lambda p: p.name == 'stage.json'):
            with path.open('rb') as src, (out / path.name).open('xb') as dst:
                shutil.copyfileobj(src, dst)


def build(config, out):
    rig = bpy.data.objects[config['rig']]
    require(rig.type == 'ARMATURE', 'missing armature')
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    bones = rig.data.bones
    require(len([b for b in bones if not b.parent]) == 1, 'single root required')
    bind = {b.name: dict(parent=b.parent.name if b.parent else None, deform=b.use_deform,
                         connected=b.use_connect, length=b.length,
                         rest=[x for row in b.matrix_local for x in row]) for b in bones}
    if 'referenceBind' in config:
        bind_contract(config['referenceBind'], bind, config.get('extensions', {}))
    for child, parent in config['parents'].items():
        bone = bones[child]
        require((bone.parent.name if bone.parent else None) == parent,
                f'parent mismatch on {child}')
    for chain in config['chains']:
        require(chain and all(n in bones for n in chain), 'missing chain member')
        for a, b in zip(chain, chain[1:]):
            require(bones[b].parent == bones[a], f'broken chain {a} -> {b}')
    dependencies = set()
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            image_path = Path(bpy.path.abspath(image.filepath, library=image.library)).resolve()
            require(image_path.is_file(), f'missing image {image.name}')
            dependencies.add(str(image_path))
        elif image.source in {'TILED', 'SEQUENCE', 'MOVIE'}:
            raise ValueError('freeze movie, sequence and tiled images before staging')
    for lib in bpy.data.libraries:
        library = Path(bpy.path.abspath(lib.filepath, library=lib.parent)).resolve()
        require(library.is_file(), 'missing linked library')
        dependencies.add(str(library))
    for clip in config['clips']:
        action = bpy.data.actions[clip['action']]
        start, end = action.frame_range
        require(end > start, 'empty action')
        for marker, frame in clip['events'].items():
            require(start <= frame <= end and action.pose_markers[marker].frame == frame,
                    f'event drift {marker}')
    out.mkdir(parents=True)
    report = dict(dependencies=sorted(dependencies), bind=bind, height=measure(config),
                  rig=rig.name, skeleton={b.name: b.parent.name if b.parent else None
                                        for b in bones}, clips=config['clips'], parts={})
    joins = config.get('joins', [])
    snapshots = {}
    for part in config['parts']:
        name = part['id']
        require(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,39}', name)
                and name.lower() not in {k.lower() for k in report['parts']}, 'bad part id')
        low = bpy.data.objects[part['low']]
        high = bpy.data.objects[part['high']]
        require(low != high and low.type == high.type == 'MESH', 'expected high/low pair')
        check_transform(high)
        require(not low.data.shape_keys and all(m.type == 'ARMATURE' for m in low.modifiers),
                'supply applied export copy without shape keys or live modeling modifiers')
        require([s.material.name for s in low.material_slots] == part['materials']
                and part['materials'], 'material order mismatch')
        require(all(p.material_index < len(part['materials']) for p in low.data.polygons),
                'unbound material')
        source = topology(low, rig, config['max_influences'], part['allow_open'])
        row = dict(source=source, lods=[], collision=collision(low, rig, part['collision']),
                   materials=part['materials'])
        report['parts'][name] = row
        row['maps'] = bake(high, low, part, out)
        previous = source['triangles'] + 1
        require(part['levels'] and part['levels'][0] == {'ratio': 1}, 'preserve LOD0')
        for i, level in enumerate(part['levels']):
            require(0 < level['ratio'] <= 1, 'bad LOD ratio')
            obj = prepare_lod(low, rig, level)
            stats = topology(obj, rig, config['max_influences'], part['allow_open'])
            require(stats['triangles'] < previous, 'LOD failed to reduce')
            previous = stats['triangles']
            stats['motion'] = measure_motion(obj, rig, config['clips'])
            snapshot_joins(snapshots, joins, obj, rig, name, i)
            active(obj, rig)
            path = out / f'{name}_LOD{i}.fbx'
            export_copy(obj, rig, path)
            row['lods'].append(dict(stats, file=path.name))
            bpy.data.objects.remove(obj, do_unlink=True)
    require(report['parts'], 'empty build')
    report['joins'] = verify_joins(snapshots, joins)
    (out / 'stage.json').write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    manifest, output = sys.argv[sys.argv.index('--')+1:]
    stage(json.loads(Path(manifest).read_text(encoding='utf-8')), Path(output).resolve())
