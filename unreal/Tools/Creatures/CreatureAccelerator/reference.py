"""Build a private artist work file from calibrated image planes and an existing rig."""
import json
from math import isfinite, pi
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quality import read_job

import bpy
from mathutils import Matrix, Vector

ANGLES = {'front': 0, 'side': pi/2, 'rear': pi, 'threeQuarter': pi/4}
PARTS = ('Body', 'SkeletalGrowth', 'ChestFibres', 'Eyes', 'Hands',
         'HoodGarments', 'Bindings')
KEYS = ('head', 'shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle')


def collection(name):
    group = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(group)
    return group


def build(path, directory):
    data = read_job(path)
    if not data['approvalRecord'].strip() or not data['rightsRecord'].strip():
        raise ValueError('supply private reference approval and rights records')
    height = float(data['heightCm'])
    if not isfinite(height) or height <= 0:
        raise ValueError('invalid reference height')
    scene = bpy.context.scene
    source_cm = float(data.get('sourceHeightCm', height))
    if not isfinite(source_cm) or source_cm <= 0:
        raise ValueError('invalid source height')
    units = source_cm / (100 * scene.unit_settings.scale_length)
    ref = collection('ApprovedViews')
    ref.hide_render = True
    for name in data.get('collections', PARTS):
        collection('Sculpt_' + name)
    results = {}
    for view, angle in ANGLES.items():
        entry = data['views'][view]
        source = (path.parent / entry['file']).resolve(strict=True)
        image = bpy.data.images.load(str(source), check_existing=False)
        width, rows = image.size
        top, floor, axis = entry['topY'], entry['floorY'], entry['axisX']
        if not (0 <= top < floor <= rows and 0 <= axis <= width):
            raise ValueError(f'invalid calibration for {view}')
        scale = units / (floor-top)
        plane = bpy.data.objects.new('Guide_' + view, None)
        ref.objects.link(plane)
        plane.empty_display_type = 'IMAGE'
        plane.data = image
        plane.empty_display_size = max(width, rows) * scale
        plane.empty_image_offset = (-axis / width, floor / rows - 1)
        plane.color[3] = .48
        plane.use_empty_image_alpha = True
        plane.empty_image_depth = 'BACK'
        plane.show_empty_image_perspective = False
        plane.show_empty_image_only_axis_aligned = view != 'threeQuarter'
        plane.rotation_euler = (pi/2, 0, angle)
        plane.hide_select = True
        # Measurements are planar projections. No depth is inferred.
        results[view] = {}
        for key in data.get('landmarks', KEYS):
            point = entry['points'][key]
            if point is None:
                results[view][key] = None
                continue
            x, y = point
            if not (0 <= x <= width and top <= y <= floor):
                raise ValueError('invalid point ' + key)
            fraction = (floor-y)/(floor-top)
            results[view][key] = dict(heightFraction=fraction,
                                      heightCm=height*fraction,
                                      lateralCm=height*(x-axis)/(floor-top))
            guide = bpy.data.objects.new(view + '_' + key, None)
            ref.objects.link(guide)
            guide.location = Matrix.Rotation(angle, 3, 'Z') @ Vector(
                ((x-axis)*scale, 0, fraction*units))
            guide.empty_display_size = units * .012
            guide.hide_select = True
            guide.hide_viewport = True
    directory.mkdir(parents=True, exist_ok=False)
    (directory / 'landmarks.json').write_text(json.dumps(results, indent=2))
    # Save a copy only. Preserve the input .blend and all source datablocks.
    status = bpy.ops.wm.save_as_mainfile(filepath=str(directory / 'artist.blend'),
                                         copy=True, relative_remap=True)
    if 'FINISHED' not in status:
        raise RuntimeError('save failed')


if __name__ == '__main__':
    manifest, output = sys.argv[sys.argv.index('--')+1:]
    build(Path(manifest).resolve(), Path(output).resolve())
