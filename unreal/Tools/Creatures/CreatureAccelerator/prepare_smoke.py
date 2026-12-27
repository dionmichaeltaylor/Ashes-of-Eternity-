"""Independent synthetic two-panel join on offset and connected FK chains."""
from pathlib import Path
import sys
import tempfile
import json
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare import prepare, check_seam
from stage import snapshot_joins, verify_joins, prepare_lod

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.object.armature_add()
original = bpy.context.object
original.data.bones[0].name = 'Root'
parts = []
for name, x in [('Left',-1),('Right',1)]:
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=6, y_subdivisions=6, location=(x,0,0))
    panel = bpy.context.object
    panel.name = name
    panel.vertex_groups.new(name='Anchor').add(list(range(len(panel.data.vertices))), 1, 'REPLACE')
    panel.vertex_groups.new(name='Join').add(
        [v.index for v in panel.data.vertices if abs(v.co.x+x) < .01], 1, 'REPLACE')
    for edge in panel.data.edges:
        edge.use_seam = all(abs(panel.data.vertices[i].co.y)<.01 for i in edge.vertices)
    parts.append(dict(source=name, output='Export'+name, groups={'Anchor':'Root'},
                      padding=.02, allowOpen=True))
extensions = []
for i in (-1, 1):
    name = 'Offset'+str(i)
    extensions.extend([
        dict(name=name, parent='Root', head=[i,0,.5], tail=[i,0,1],
             connected=False, rollRadians=.1, deform=True),
        dict(name='Child'+str(i), parent=name, head=[i,0,1], tail=[i,.1,1.2],
             connected=True, rollRadians=0, deform=True)])
join = dict(left='ExportLeft',right='ExportRight',leftGroup='Join',rightGroup='Join',
            gapCm=.01,weightDelta=.001)
job = dict(rig=original.name, exportRig='ExportRig', parts=parts,
           maxInfluences=4, extensions=extensions, joins=[join])
with tempfile.TemporaryDirectory() as temp:
    out = Path(temp)/'new'
    prepare(job, out)
    assert len(original.data.bones) == 1
    assert json.loads((out/'preflight.json').read_text())['joins'][0]['vertices'] == 7
    bpy.ops.wm.open_mainfile(filepath=str(out/'prepared.blend'))
    rig = bpy.data.objects['ExportRig']
    assert len(rig.data.bones) == 5
    assert rig.data.bones['Child1'].use_connect
    assert not rig.data.bones['Offset1'].use_connect
    left, right = bpy.data.objects['ExportLeft'], bpy.data.objects['ExportRight']
    check_seam(left, right, rig, join)
    store = {}
    for level in (0, 1):
        snapshot_joins(store, [join], left, rig, left.name, level)
        if level == 1:
            try:
                verify_joins(store, [join])
            except ValueError as failure:
                assert 'matching LOD' in str(failure)
            else:
                raise AssertionError('accepted missing level')
        snapshot_joins(store, [join], right, rig, right.name, level)
    assert len(verify_joins(store, [join])) == 2
    authored = prepare_lod(left, rig, {'ratio':1,'authored':left.name})
    assert authored != left and authored.data != left.data
    right.vertex_groups['Root'].add(list(range(len(right.data.vertices))), .6, 'REPLACE')
    try:
        check_seam(left, right, rig, join)
    except ValueError as error:
        assert 'weight discontinuity' in str(error)
    else:
        raise AssertionError('accepted seam drift')
    print('PASS artist seams, UV repack, attachment weights, connected and offset chains')
