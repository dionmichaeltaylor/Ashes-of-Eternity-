"""Fixed framing evidence. Run in a fresh background Blender process."""
import json
from math import radians
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quality import read_job

import bpy
from mathutils import Vector


def capture(spec, out):
    scene = bpy.context.scene
    if not spec['views'] or any(not view['frames'] for view in spec['views']):
        raise ValueError('empty capture schedule')
    out.mkdir(parents=True, exist_ok=False)
    subject = [bpy.data.objects[n] for n in spec['objects']]
    if not subject or not all(o.type == 'MESH' for o in subject):
        raise ValueError('explicit visible meshes required')
    for obj in scene.objects:
        if obj.type in {'MESH', 'CURVE', 'SURFACE', 'META', 'FONT', 'VOLUME', 'LIGHT'}:
            obj.hide_render = obj not in subject
    scene.use_nodes = False
    scene.render.use_sequencer = False
    scene.render.engine = 'CYCLES'
    scene.cycles.use_denoising = False
    scene.cycles.device = 'CPU'
    scene.cycles.samples = spec.get('samples', 4)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = True
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.use_border = False
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new('Studio')
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    camera = bpy.data.objects.new('Matched', bpy.data.cameras.new('Orthographic'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = 'ORTHO'
    camera.data.clip_start = .001
    camera.data.clip_end = 100000
    clay = bpy.data.materials.new('Clay')
    clay.use_nodes = True
    clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.45,)*3 + (1,)
    sun = bpy.data.objects.new('Key', bpy.data.lights.new('Key', 'SUN'))
    scene.collection.objects.link(sun)
    lighting = spec.get('lighting', [dict(id='key', world=[.35]*3, color=[1]*3,
                                          energy=2, rotation=[45, -30, -45])])
    if not lighting:
        raise ValueError('empty lighting list')
    for view in spec['views']:
        direction = Vector(view['from'])
        if direction.length == 0:
            raise ValueError('empty camera direction')
        for frame in view['frames']:
            scene.frame_set(frame)
            center = Vector(view['center'])
            camera.location = center + direction.normalized() * view['span'] * 3
            camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
            camera.data.ortho_scale = view['span']
            scene.render.resolution_x, scene.render.resolution_y = view['size']
            for style in ('clay', 'surface'):
                for layer in scene.view_layers:
                    layer.material_override = clay if style == 'clay' else None
                name = view['id']
                if not name.isidentifier():
                    raise ValueError('bad view name')
                for light in lighting:
                    if not light['id'].isidentifier():
                        raise ValueError('invalid lighting id')
                    sun.data.color = light['color']
                    sun.data.energy = light['energy']
                    sun.rotation_euler = [radians(x) for x in light['rotation']]
                    scene.world.color = light['world']
                    file = out / f"{name}_{frame}_{style}_{light['id']}.png"
                    if file.exists():
                        raise ValueError('duplicate capture')
                    scene.render.filepath = str(file)
                    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
                        raise RuntimeError('render failed')
    (out / 'capture.json').write_text(json.dumps(spec, indent=2))


if __name__ == '__main__':
    job, output = sys.argv[sys.argv.index('--')+1:]
    capture(read_job(job), Path(output).resolve())
