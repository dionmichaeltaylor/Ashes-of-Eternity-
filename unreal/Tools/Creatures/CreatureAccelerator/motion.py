"""Preview a mapped FK action on a custom export skeleton in a private scene copy."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from quality import read_job

import bpy
from mathutils import Quaternion


def check(ok, message):
    if not ok:
        raise ValueError(message)


def ordered(rig):
    return sorted(rig.pose.bones, key=lambda b: len(b.parent_recursive))


def preview(spec):
    scene = bpy.context.scene
    source, target = (bpy.data.objects[spec[k]] for k in ('source', 'target'))
    action = bpy.data.actions[spec['action']]
    mapping = spec['mapping']  # target -> source
    check(source != target and source.data != target.data, 'independent armatures required')
    check(spec['name'] not in bpy.data.actions, 'choose a fresh action name')
    check(mapping and len(mapping) == len(set(mapping.values())), 'expected one-to-one map')
    check(abs(scene.render.fps / scene.render.fps_base - spec['fps']) < .0001,
          'scene frame rate differs from approved recording')
    for rig in (source, target):
        check(rig.type == 'ARMATURE' and not rig.parent and not rig.constraints,
              'standalone armatures required')
        check(rig.matrix_world.to_3x3().is_identity, 'apply rotation and scale first')
        animation = rig.animation_data_create()
        check(not animation.nla_tracks and not animation.drivers, 'use isolated baked clips')
        animation.action = None
        rig.data.pose_position = 'POSE'
        for bone in rig.pose.bones:
            check(not bone.constraints and bone.bone.use_inherit_rotation,
                  'export FK chains with inherited rotations')
            bone.matrix_basis.identity()
    for name, src in mapping.items():
        parent = target.pose.bones[name].parent
        other = source.pose.bones[src].parent
        check((not parent and not other) or
              (parent and other and mapping.get(parent.name) == other.name),
              f'incompatible mapping at {name}')
    for curve in action.fcurves:
        check(curve.data_path.startswith('pose.bones['), 'pose-only action required')
        source.path_resolve(curve.data_path)
    start, end = action.frame_range
    check(start.is_integer() and end.is_integer() and end > start, 'expected whole frames')
    source.animation_data.action = action
    action.use_fake_user = True
    result = bpy.data.actions.new(spec['name'])
    target.animation_data.action = result
    previous = {}
    bones = ordered(target)
    for frame in range(int(start), int(end)+1):
        scene.frame_set(frame)
        deltas = {}
        for dst in bones:
            name = dst.name
            if name not in mapping:
                continue
            src = source.pose.bones[mapping[name]]
            check(all(abs(s-1) < .0001 for s in src.scale), 'scale animation unsupported')
            check(not src.parent or src.location.length < .0001, 'non-root translation unsupported')
            rest = dst.bone.matrix_local.to_quaternion()
            origin = src.bone.matrix_local.to_quaternion()
            delta = src.matrix.to_quaternion() @ origin.inverted()
            parent = deltas[dst.parent.name] if dst.parent else Quaternion()
            local = rest.inverted() @ parent.inverted() @ delta @ rest
            if name in previous and previous[name].dot(local) < 0:
                local.negate()
            previous[name] = local.copy()
            deltas[name] = delta
            dst.rotation_mode = 'QUATERNION'
            dst.rotation_quaternion = local
            dst.keyframe_insert('rotation_quaternion', frame=frame, group=name)
            if not dst.parent:
                dst.location = rest.inverted() @ (origin @ src.location)
                dst.keyframe_insert('location', frame=frame, group=name)
    for marker in action.pose_markers:
        result.pose_markers.new(marker.name).frame = marker.frame
    for curve in result.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    scene.frame_set(int(start))
    return result


if __name__ == '__main__':
    job, output = sys.argv[sys.argv.index('--')+1:]
    dest = Path(output).resolve()
    check(not dest.exists() and dest.suffix == '.blend', 'new .blend path required')
    preview(read_job(job))
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), copy=True, relative_remap=True)
