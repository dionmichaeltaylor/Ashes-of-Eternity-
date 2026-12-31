"""
fastkit: detailed Blender models from code, quickly.

Why it is fast
  1. Shapes are plain NumPy arrays. A million points move in one line; there is
     no Python loop over points and no bpy.ops call per object.
  2. Sculpt a FEW variants of a piece, then place them thousands of times with
     different turns, stretches and shades. The eye does not see the repeats.
  3. All pieces of one material are joined into a single Blender mesh, written in
     one go with foreach_set. 20,000 stones become one object.
  4. One layered material reads the shape itself (edges, cracks, top faces), so
     nothing has to be unwrapped or painted by hand.

Run:  python fastkit.py            builds a demo wall, renders fastkit_demo.png
      python fastkit.py --blend    also saves fastkit_demo.blend to open in Blender
Units are metres, Z is up.
"""
import math, os, random, sys, time
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(7)


# ------------------------------------------------------------------ noise
def _hash(i, j, k, seed):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 974711) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 15)) & 0xFFFFFF) / 0xFFFFFF


def noise(p, seed=0):
    """Smooth 3D noise, -1..1, for an (N, 3) array."""
    cell = np.floor(p)
    i = cell.astype(np.int64)
    u = p - cell
    u = u * u * u * (u * (u * 6 - 15) + 10)
    total = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                wx = u[:, 0] if a else 1 - u[:, 0]
                wy = u[:, 1] if b else 1 - u[:, 1]
                wz = u[:, 2] if c else 1 - u[:, 2]
                total = total + wx * wy * wz * _hash(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, seed)
    return total * 2 - 1


def fractal(p, octaves=4, seed=0):
    """Big soft bumps with smaller and smaller ones stacked on top."""
    p, total, size = np.array(p, float), 0, 1.0
    for k in range(octaves):
        total = total + size * noise(p, seed + k)
        size *= 0.5
        p = p * 2.03 + 17.1
    return total


# ------------------------------------------------------------------ shapes
# every shape function returns (points, quads)
def grid_cube(n):
    """A cube from -1 to 1 whose faces are n x n quads, with shared edges."""
    points, quads, start = [], [], 0
    line = np.linspace(-1, 1, n + 1)
    for axis in range(3):
        for side in (-1, 1):
            a, b = np.meshgrid(line, line, indexing="ij")
            v = np.zeros((a.size, 3))
            v[:, axis] = side
            v[:, (axis + 1) % 3] = a.ravel()
            v[:, (axis + 2) % 3] = b.ravel()
            i = np.arange(n * (n + 1)).reshape(n, n + 1)[:, :-1].ravel()
            f = np.stack([i, i + n + 1, i + n + 2, i + 1], 1)
            points.append(v)
            quads.append((f if side > 0 else f[:, ::-1]) + start)
            start += len(v)
    v, f = np.concatenate(points), np.concatenate(quads)
    _, first, back = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True)
    return v[first], back.reshape(-1)[f]


def stone(size=(0.6, 0.36, 0.36), detail=7, corner=0.04, chips=6, rough=0.018, seed=0):
    """Rounded block, then flat chips struck off it, then fine grain."""
    r = np.random.default_rng(seed)
    v, f = grid_cube(detail)
    half = np.array(size) / 2
    p = np.sign(v) * np.abs(v) ** 0.8 * half
    inner = np.clip(p, corner - half, half - corner)            # rounded edges
    out = p - inner
    p = inner + out / (np.linalg.norm(out, axis=1, keepdims=True) + 1e-9) * corner
    for _ in range(chips):                                      # chisel facets
        d = r.normal(size=3)
        d /= np.linalg.norm(d)
        depth = (np.abs(d) * half).sum() * r.uniform(0.68, 0.93)
        p -= np.maximum(0, p @ d - depth)[:, None] * d
    direction = p / (np.linalg.norm(p, axis=1, keepdims=True) + 1e-9)
    return p + fractal(p * 5 + seed * 7.3, 3, seed)[:, None] * rough * direction, f


def beam(seed=0, wobble=0.018):
    """One-metre timber along X with worn corners and long grain."""
    v, f = grid_cube(8)
    p = v * np.array([0.5, 0.12, 0.12])
    grain = np.stack([p[:, 0] * 0.9 + seed * 3.1, p[:, 1] * 9, p[:, 2] * 9], 1)
    p[:, 1:] *= 1 - 0.10 * (np.abs(v[:, 1]) * np.abs(v[:, 2]))[:, None]
    p[:, 1] += fractal(grain, 3, seed) * wobble
    p[:, 2] += fractal(grain + 9, 3, seed) * wobble
    return p, f


# ------------------------------------------------------------------ the batch: where the speed comes from
class Batch:
    """Collects thousands of placed pieces, then writes ONE Blender mesh."""

    def __init__(self, name, material):
        self.name, self.material = name, material
        self.points, self.quads, self.shade, self.count = [], [], [], 0

    def add(self, shape, matrix=None, scale=(1, 1, 1)):
        v, f = shape
        v = v * np.array(scale)
        if matrix is not None:
            m = np.array(matrix)
            v = v @ m[:3, :3].T + m[:3, 3]
        self.points.append(v)
        self.quads.append(f + self.count)
        self.shade.append(np.full(len(v), rng.random(), np.float32))   # one random shade per piece
        self.count += len(v)

    def build(self):
        v = np.concatenate(self.points).astype(np.float32)
        f = np.concatenate(self.quads).astype(np.int32)
        me = bpy.data.meshes.new(self.name)
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", v.ravel())
        me.loops.add(f.size)
        me.loops.foreach_set("vertex_index", f.ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        me.attributes.new("shade", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(self.shade))
        me.materials.append(self.material)
        me.update(calc_edges=True)
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return len(f)


def at(x=0, y=0, z=0, yaw=0, pitch=0, roll=0):
    return (Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z")
            @ Matrix.Rotation(pitch, 4, "Y") @ Matrix.Rotation(roll, 4, "X"))


def between(a, b):
    """Matrix and length that lay an X-long piece from a to b."""
    a, b = Vector(a), Vector(b)
    turn = (b - a).to_track_quat("X", "Z").to_matrix().to_4x4()
    return Matrix.Translation((a + b) / 2) @ turn, (b - a).length


# ------------------------------------------------------------------ the layered material
def worn(name, dark, light, rough=0.8, scale=2.6, grain=40, bump=0.55, wet=0.6, edge=0.55):
    """Blotches + grain, a shade per piece, pale edges, black cracks, rain on top faces."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    link, bsdf = tree.links.new, tree.nodes["Principled BSDF"]

    def plug(value, socket):
        if hasattr(value, "links"):
            link(value, socket)
        else:
            socket.default_value = value

    def math_(op, a, b, c=None, clamp=False):
        n = tree.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for k, value in enumerate((a, b, c)):
            if value is not None:
                plug(value, n.inputs[k])
        return n.outputs[0]

    def mix(amount, a, b, mode="MIX"):
        n = tree.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", mode
        for value, k in ((amount, 0), (a, 6), (b, 7)):
            plug((*value, 1) if isinstance(value, tuple) else value, n.inputs[k])
        return n.outputs[2]

    geo = tree.nodes.new("ShaderNodeNewGeometry")
    shade = tree.nodes.new("ShaderNodeAttribute")
    shade.attribute_name = "shade"
    shift = tree.nodes.new("ShaderNodeVectorMath")              # a different patch of pattern per piece
    shift.operation = "MULTIPLY_ADD"
    link(shade.outputs["Color"], shift.inputs[0])
    shift.inputs[1].default_value = (31, 17, 23)
    link(geo.outputs["Position"], shift.inputs[2])

    def pattern(size, detail):
        n = tree.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = size, detail
        link(shift.outputs[0], n.inputs["Vector"])
        return n.outputs[0]

    blotch, fine = pattern(scale, 8), pattern(grain, 5)
    colour = mix(math_("MULTIPLY_ADD", math_("SUBTRACT", blotch, 0.5), 2.2, 0.5, True), dark, light)
    hsv = tree.nodes.new("ShaderNodeHueSaturation")
    link(colour, hsv.inputs["Color"])
    link(math_("MULTIPLY_ADD", shade.outputs["Fac"], 0.75, 0.6), hsv.inputs["Value"])
    colour = hsv.outputs[0]
    point = geo.outputs["Pointiness"]                           # >0.5 sticks out, <0.5 is a crack
    raised = math_("MULTIPLY", math_("SUBTRACT", point, 0.51), 9.0, None, True)
    crack = math_("MULTIPLY", math_("SUBTRACT", 0.495, point), 12.0, None, True)
    colour = mix(math_("MULTIPLY", raised, edge), colour, mix(1.0, colour, (2.1, 2.0, 1.85), "MULTIPLY"))
    colour = mix(math_("MULTIPLY", crack, 0.7), colour, (0.004, 0.004, 0.004))
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    link(geo.outputs["Normal"], split.inputs[0])
    top = math_("MULTIPLY_ADD", split.outputs[2], 1.4, -0.35, True)
    water = math_("MULTIPLY", math_("MULTIPLY_ADD", top, 0.75, 0.25), wet, None, True)
    colour = mix(math_("MULTIPLY", water, 0.5), colour, mix(1.0, colour, (0.45, 0.45, 0.47), "MULTIPLY"))
    link(colour, bsdf.inputs["Base Color"])
    link(math_("MULTIPLY_ADD", water, 0.14 - rough, rough, True), bsdf.inputs["Roughness"])
    b = tree.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.02
    link(math_("MULTIPLY_ADD", blotch, 1.5, fine), b.inputs["Height"])
    link(b.outputs[0], bsdf.inputs["Normal"])
    return m


# ------------------------------------------------------------------ a builder made from the pieces
def lay_wall(batch, variants, width, height, course=0.34, frame=None, opening=None):
    """Uneven courses of stone. opening(x, z) returns True where there is a hole."""
    frame, z = frame or Matrix(), 0.0
    while z < height - 0.08:
        row = min(course * rng.uniform(0.82, 1.2), height - z)
        x = -rng.uniform(0, 0.3)
        while x < width:
            end = min(x + rng.uniform(0.38, 0.85), width)
            begin = max(x, 0)
            middle = (begin + end) / 2
            hole = opening and any(opening(q, z + row / 2) for q in (begin, middle, end))
            if end - begin > 0.1 and not hole:
                turn = at(middle, rng.uniform(-0.035, 0.03), z + row / 2,
                          rng.uniform(-0.02, 0.02), 0, rng.choice((0, math.pi)))
                batch.add(rng.choice(variants), frame @ turn, ((end - begin) / 0.6 * 0.97, 1, row / 0.36 * 0.96))
            x = end
        z += row


def demo():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    began = time.time()
    stones = [stone(seed=i) for i in range(14)]
    beams = [beam(seed=i) for i in range(6)]
    wall = Batch("wall", worn("stone", (0.075, 0.072, 0.068), (0.16, 0.15, 0.135)))
    wood = Batch("wood", worn("wood", (0.030, 0.019, 0.012), (0.085, 0.056, 0.034), scale=3))
    floor = Batch("floor", worn("cobble", (0.021, 0.020, 0.019), (0.066, 0.061, 0.055), wet=0.95))

    def doorway(x, z):
        return abs(x - 3) < 0.72 and z < 2.3

    lay_wall(wall, stones, 6, 3.4, opening=doorway)
    # dark mortar behind the stones and mud under the cobbles, so no gap shows through
    mortar = Batch("mortar", worn("mortar", (0.012, 0.011, 0.010), (0.030, 0.027, 0.023), wet=0.3))
    for centre, size in (((1.0, .12, 1.7), (2.1, .2, 3.4)), ((4.98, .12, 1.7), (2.1, .2, 3.4)),
                         ((3.0, .12, 2.95), (2.4, .2, .9)), ((3.0, -1.4, -.14), (9, 6.4, .1)), ((3.0, 1.2, 1.2), (3, .1, 3))):
        v, f = grid_cube(6)
        mortar.add((v / 2, f), at(*centre), size)
    for a, b in (((2.15, -.15, 0), (2.15, -.15, 2.45)), ((3.85, -.15, 0), (3.85, -.15, 2.45)),
                 ((1.9, -.17, 2.5), (4.1, -.17, 2.5))):
        m, length = between(a, b)
        wood.add(rng.choice(beams), m, (length, 1.1, 1.1))
    for i in range(26):
        for j in range(16):
            floor.add(rng.choice(stones), at(-0.6 + i * 0.29 + (j % 2) * 0.14 + rng.uniform(-.03, .03),
                      -0.35 - j * 0.25 + rng.uniform(-.03, .03), -0.07 + rng.uniform(-.012, .012),
                      rng.uniform(-.4, .4)), (rng.uniform(.42, .52), .72, .42))
    faces = sum(b.build() for b in (wall, wood, floor, mortar))
    print(f"{faces:,} faces built in {time.time() - began:.1f} s")

    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new("dusk")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.075, 0.11, 1)

    def lamp(kind, where, power, colour, size):
        data = bpy.data.lights.new("lamp", kind)
        data.energy, data.color = power, colour
        if kind == "AREA":
            data.size = size
        else:
            data.shadow_soft_size = size
        ob = bpy.data.objects.new("lamp", data)
        ob.location = where
        ob.rotation_euler = (Vector((3, 0, 1)) - Vector(where)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(ob)

    lamp("POINT", (1.3, -0.9, 1.9), 150, (1, 0.42, 0.13), 0.12)
    lamp("AREA", (8, -3, 6), 420, (0.55, 0.7, 1), 3)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.location = (3.2, -8.2, 4.6)
    cam.rotation_euler = (Vector((3, -0.7, 1.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 750
    if "--blend" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "fastkit_demo.blend"))
    scene.render.filepath = os.path.join(HERE, "fastkit_demo.png")
    bpy.ops.render.render(write_still=True)
    print("saved fastkit_demo.png")


if __name__ == "__main__":
    demo()
