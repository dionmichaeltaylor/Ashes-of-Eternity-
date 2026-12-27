"""Synthetic deformation swatch. No creature geometry or project assets."""
from pathlib import Path
import json
import math
import sys
import tempfile

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import stage, topology, duplicate
from motion import preview

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.object.armature_add(enter_editmode=True)
rig = bpy.context.object
rig.name = 'FixtureRig'
backup = bpy.data.objects.new('Armature', None)
bpy.context.scene.collection.objects.link(backup)
root = rig.data.edit_bones[0]
root.name = 'Root'
tip = rig.data.edit_bones.new('Tip')
tip.head, tip.tail, tip.parent = root.tail, (0, 0, 2), root
bpy.ops.object.mode_set(mode='OBJECT')
rig.animation_data_create()
action = bpy.data.actions.new('Bend')
rig.animation_data.action = action
bone = rig.pose.bones['Tip']
for frame, angle in [(1, 0), (8, .2), (16, 0)]:
    bone.rotation_mode = 'XYZ'
    bone.rotation_euler.x = angle
    bone.keyframe_insert('rotation_euler', frame=frame)
action.pose_markers.new('Contact').frame = 8

material = bpy.data.materials.new('Swatch')
material.use_nodes = True
material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.4, .12, .07, 1)
for name, count in [('High', 64), ('Low', 12)]:
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=count, y_subdivisions=count)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    if name == 'High':
        for v in obj.data.vertices:
            v.co.z = .025 * math.cos(10*v.co.x) * math.cos(10*v.co.y)
        obj.data.update()
low = obj
low.modifiers.new('Rig', 'ARMATURE').object = rig
for name in ('Root', 'Tip'):
    group = low.vertex_groups.new(name=name)
    for v in low.data.vertices:
        w = (v.co.x + 1)/2
        group.add([v.index], w if name == 'Tip' else 1-w, 'REPLACE')

config = dict(rig=rig.name, parents={'Root': None, 'Tip': 'Root'},
              chains=[['Root', 'Tip']], max_influences=4,
              clips=[dict(action='Bend', events={'Contact': 8})],
              parts=[dict(id='Swatch', low='Low', high='High', allow_open=True,
                          materials=['Swatch'], collision=['Root', 'Tip'],
                          atlas=64, samples=1, cage=.08,
                          levels=[dict(ratio=1), dict(ratio=.45, fold={'Tip': 'Root'})])])
if '--' in sys.argv:
    fixture = Path(sys.argv[sys.argv.index('--')+1]).resolve()
    fixture.mkdir(parents=True, exist_ok=False)
    (fixture/'config.json').write_text(json.dumps(config))
    bpy.ops.wm.save_as_mainfile(filepath=str(fixture/'fixture.blend'))

with tempfile.TemporaryDirectory() as folder:
    output = Path(folder) / 'test'
    for limit, opened in [(1, True), (4, False)]:
        try:
            topology(low, rig, limit, opened)
        except ValueError:
            pass
        else:
            raise AssertionError('failed to reject bad mesh')
    config['clips'][0]['events']['Contact'] = 9
    try:
        stage(config, output)
    except ValueError as e:
        assert 'event drift' in str(e)
    else:
        raise AssertionError('accepted drift')
    config['clips'][0]['events']['Contact'] = 8
    config['scaleCheck'] = dict(bodyScale=.913, targetCm=210, toleranceCm=1)
    try:
        stage(config, Path(folder)/'wrong')
    except ValueError as e:
        assert 'gameplay height' in str(e)
    else:
        raise AssertionError('accepted wrong scale')
    del config['scaleCheck']
    target = duplicate(rig, 'Target')
    target.animation_data_clear()
    target.data.bones['Tip'].name = 'Mapped'
    mapping = dict(source=rig.name, target=target.name, action='Bend',
                   name='Preview', mapping={'Root':'Root','Mapped':'Tip'}, fps=24)
    result = preview(mapping)
    assert result.pose_markers['Contact'].frame == 8
    bpy.context.scene.frame_set(8)
    assert abs(target.pose.bones['Mapped'].rotation_quaternion.angle-.2) < .0001
    bpy.data.objects.remove(target, do_unlink=True)
    stage(config, output)
    original = (output/'stage.json').read_bytes()
    try:
        stage(config, output)
    except ValueError as e:
        assert 'already exists' in str(e)
    else:
        raise AssertionError('accepted existing output')
    assert (output/'stage.json').read_bytes() == original
    # Simulate a late seam contract error after the exporter has emitted FBX files.
    partial = Path(folder)/'rejected'
    bad_join = dict(left='Swatch', right='Absent', leftGroup='Root', rightGroup='Root',
                    gapCm=.01, weightDelta=.001)
    try:
        stage(dict(config, joins=[bad_join]), partial)
    except ValueError as e:
        assert 'matching LOD' in str(e)
    else:
        raise AssertionError('accepted invalid seam')
    assert not partial.exists(), 'failed build left a partial destination'
    assert backup.name == 'Armature'
    row = json.loads((output / 'stage.json').read_text())['parts']['Swatch']
    assert row['lods'][0]['motion'][0]['maxRatio'] > 1.001
    print(json.dumps(row))
    assert row['lods'][1]['weighted_bones'] == ['Root']
    for name in row['maps']:
        image = bpy.data.images.load(str(output / name))
        assert tuple(image.size) == (64, 64)
        red = list(image.pixels)[::4]
        assert max(red) > .1
        if 'Normal' in name:
            assert max(red) - min(red) > .05
    for lod in row['lods']:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(output / lod['file']))
        mesh, = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        assert mesh.find_armature() is not None
        x = [(mesh.matrix_world @ v.co).x for v in mesh.data.vertices]
        assert abs((max(x)-min(x))*bpy.context.scene.unit_settings.scale_length - 2) < .02
        assert {b.name for b in mesh.find_armature().data.bones} == {'Root', 'Tip'}
        assert len(mesh.data.polygons) == lod['triangles']
    print('PASS Blender bake, weights, marker, LOD and skeletal FBX round trip')
