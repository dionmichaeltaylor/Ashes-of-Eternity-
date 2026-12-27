"""Artist-directed export copy. Explicit seams, deform mappings and joint coordinates."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import active, duplicate, require, topology


def extend(rig, definitions):
    active(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        bones = rig.data.edit_bones
        for row in definitions:
            name = row['name']
            require(name and name not in bones, 'duplicate extension bone')
            parent = bones[row['parent']]
            bone = bones.new(name)
            require(bone.name == name, 'unrepresentable bone name')
            bone.parent = parent
            bone.head = Vector(row['head'])
            bone.tail = Vector(row['tail'])
            bone.roll = row['rollRadians']
            if row['connected']:
                require((bone.head-parent.tail).length <= 1.e-6, 'bad connected origin')
                bone.use_connect = True
            bone.use_deform = row['deform']
            require(bone.length > 1.e-6, 'zero-length extension')
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')


def unwrap(obj, margin):
    """Repack on the duplicate only. Preserve the artist's seam decisions."""
    require(0 < margin < .25 and any(e.use_seam for e in obj.data.edges),
            'mark seams and provide a fractional padding target')
    active(obj)
    for layer in list(obj.data.uv_layers):
        obj.data.uv_layers.remove(layer)
    obj.data.uv_layers.new(name='Atlas')
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        require('FINISHED' in bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=margin),
                'unwrap failed')
        bpy.ops.uv.select_all(action='SELECT')
        require('FINISHED' in bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION',
                                                      margin=margin), 'packing failed')
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')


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


def check_seam(left, right, rig, rule):
    """One-to-one boundary evidence only. Do not automatically weld or transfer."""
    deform = {b.name for b in rig.data.bones if b.use_deform}
    a = seam_points(left, rule['leftGroup'], deform)
    b = seam_points(right, rule['rightGroup'], deform)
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


def prepare(spec, out):
    require(not out.exists(), 'choose a fresh directory')
    source = bpy.data.objects[spec['rig']]
    require(source.type == 'ARMATURE', 'expected armature')
    rig = duplicate(source, spec['exportRig'])
    require(rig.name == spec['exportRig'], 'export rig name collision')
    rig.animation_data_clear()
    rig.data.pose_position = 'REST'
    extend(rig, spec['extensions'])
    stats = {}
    for part in spec['parts']:
        obj = duplicate(bpy.data.objects[part['source']], part['output'])
        require(obj.name == part['output'], 'part name collision')
        matrix = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = matrix
        require(all(m.type == 'ARMATURE' for m in obj.modifiers),
                'apply modeling modifiers on source copy first')
        for modifier in list(obj.modifiers):
            obj.modifiers.remove(modifier)
        obj.modifiers.new('Deform', 'ARMATURE').object = rig
        for group, name in part['groups'].items():
            require(name in rig.data.bones and name not in obj.vertex_groups,
                    'bad group rename')
            obj.vertex_groups[group].name = name
        if 'padding' in part:
            unwrap(obj, part['padding'])
        stats[obj.name] = topology(obj, rig, spec['maxInfluences'], part['allowOpen'])
    bpy.context.view_layer.update()
    seams = []
    for pair in spec['joins']:
        require(pair['left'] in stats and pair['right'] in stats, 'join requires two exports')
        seams.append(check_seam(bpy.data.objects[pair['left']], bpy.data.objects[pair['right']],
                                rig, pair))
    out.mkdir(parents=True)
    (out/'preflight.json').write_text(json.dumps(dict(meshes=stats, joins=seams), indent=2))
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(out/'prepared.blend'),
            copy=True, relative_remap=True), 'save failed')


if __name__ == '__main__':
    job, output = sys.argv[sys.argv.index('--')+1:]
    prepare(json.loads(Path(job).read_text(encoding='utf-8')), Path(output).resolve())
