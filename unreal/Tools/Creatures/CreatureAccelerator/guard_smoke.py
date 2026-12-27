"""A skinned fork with two independent offset arms. Synthetic regression only."""
import sys
from pathlib import Path
import tempfile
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import topology, measure, export_copy, duplicate
from prepare import extend

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.object.armature_add()
rig = bpy.context.object
rig.data.bones[0].name = 'Hub'
extend(rig, [dict(name=name, parent='Hub', head=[x,0,.2], tail=[x,0,1],
                  rollRadians=0, connected=False, deform=True)
             for name,x in [('A',-1),('B',1)]])


def fixture(name, faces, points):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    uv = mesh.uv_layers.new()
    for face in mesh.polygons:
        x = .25*face.index
        for i, pos in zip(face.loop_indices, [(x,.1),(x+.2,.1),(x,.7)]):
            uv.data[i].uv = pos
    obj.modifiers.new('Skin', 'ARMATURE').object = rig
    for bone in ('Hub','A','B'):
        obj.vertex_groups.new(name=bone)
    for v in mesh.vertices:
        obj.vertex_groups['Hub' if v.co.x == 0 else ('A' if v.co.x<0 else 'B')].add(
            [v.index], 1, 'REPLACE')
    return obj


points = [(0,0,0),(-1,0,2.3),(-1,0,1),(1,0,1),(1,0,2.3)]
fork = fixture('Fork', [(0,1,2),(0,2,3),(0,3,4)], points)
pinch = fixture('Pinch', [(0,1,2),(0,3,4)], points)
triple = fixture('Triple', [(0,1,2),(1,0,3),(0,1,4)], points)
failures = []


def reject(label, fn):
    try:
        fn()
    except ValueError:
        return
    failures.append(label)


def inspect(obj=fork, opened=True):
    bpy.context.view_layer.update()
    return topology(obj, rig, 4, opened)


assert inspect()['weighted_bones'] == ['A','B','Hub']
reject('closed requirement', lambda: inspect(opened=False))
reject('string boolean', lambda: inspect(opened='false'))
reject('disconnected fans', lambda: inspect(pinch))
reject('triple edge', lambda: inspect(triple))
for scale in [(-1,1,1), (0,1,1), (1,2,1)]:
    fork.scale = scale
    reject(str(scale), inspect)
fork.scale = (1,1,1)
fork.vertex_groups['Hub'].remove([0])
reject('missing weights', inspect)
fork.vertex_groups['Hub'].add([0], 1, 'REPLACE')
config = dict(parts=[{'low':'Fork'}], scaleCheck=dict(bodyScale=.913,targetCm=210,toleranceCm=1))
assert abs(measure(config)['gameplayCm']-209.99) < .001
fork.scale.z = .913
bpy.context.view_layer.update()
reject('double scale', lambda: measure(config))
config['scaleCheck']['toleranceCm'] = float('inf')
reject('unbounded tolerance', lambda: measure(config))
fork.scale.z = 1
bpy.context.view_layer.update()
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp)/'fork.fbx'
    export_copy(duplicate(fork,'Export'), rig, dest)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(dest))
    mesh, = [obj for obj in bpy.context.scene.objects if obj.type=='MESH']
    imported = mesh.find_armature()
    for name in ('A','B'):
        branch = imported.data.bones[name]
        assert branch.parent.name == 'Hub' and not branch.use_connect
        assert mesh.vertex_groups.get(name)
    assert imported.data.bones['A'].head_local.x < imported.data.bones['B'].head_local.x
if failures:
    raise AssertionError('invalid inputs accepted: '+repr(failures))
print('PASS offset fork round trip and malformed mesh rejection')
