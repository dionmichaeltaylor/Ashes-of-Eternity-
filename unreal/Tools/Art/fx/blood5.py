"""Blood as Blender's own liquid (Mantaflow, FLIP): a heavy mass that is flung to the right, is torn into sheets, and the sheets into ropes and drops.
   python3 blood5.py sim SEED RES FRAMES WORK        the movement, kept as meshes
   python3 blood5.py film SEED FRAMES WORK OUT SIZE  sixteen pictures of it: normals and how much light comes through
The first ones (blood4.c) were drawn strand by strand and looked like hair. Here nobody draws anything."""
import bpy, sys, os, math, random, glob
import numpy as np
W, D = 2.4, 1.7  # the box, in metres of its own
WIDE = 2.26  # how much of it the picture shows


def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene


def sim(seed, res, frames, work):
    S = clean(); rnd = random.Random(seed); cache = os.path.join(work, "c%d" % seed); os.makedirs(cache, exist_ok=True)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(W / 2 - .2, 0, 0)); box = bpy.context.object; box.scale = (W, D, 2.0); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m = box.modifiers.new("f", "FLUID"); m.fluid_type = "DOMAIN"; d = m.domain_settings; d.domain_type = "LIQUID"; d.resolution_max = res; d.cache_directory = cache; d.cache_type = "ALL"; d.cache_frame_start = 1; d.cache_frame_end = frames
    d.use_adaptive_timesteps = True; d.timesteps_min = 2; d.timesteps_max = 6; d.cfl_condition = 3; d.time_scale = .66
    for side in ("back", "bottom", "front", "left", "right", "top"): setattr(d, "use_collision_border_" + side, False)
    d.use_mesh = True; d.mesh_scale = 2; d.mesh_particle_radius = 1.6; d.mesh_concave_upper = 3.5; d.mesh_concave_lower = .4; d.mesh_smoothen_pos = 2; d.mesh_smoothen_neg = 2
    d.simulation_method = "FLIP"; d.flip_ratio = .97; d.particle_radius = 1.15; d.particle_number = 2; d.particle_randomness = .25; d.use_fractions = False
    d.use_diffusion = True; d.viscosity_base = 3; d.viscosity_exponent = 4; d.surface_tension = .10
    d.gravity = (0, 0, -1.5)
    S.frame_start, S.frame_end = 1, frames; S.render.fps = 24
    # Two masses strike each other and are pressed out flat between them: a skin with a thick rim, which the unevenness of it all tears into ropes. A few lumps fly free.
    lumps = []
    for i in range(4):
        tilt = rnd.uniform(-.62, .62); v = rnd.uniform(1.7, 4.4); hit = rnd.uniform(1.0, 2.6); at = (rnd.uniform(.0, .17), rnd.uniform(-.10, .10)); r = rnd.uniform(.042, .078); lean = rnd.uniform(-1.1, 1.1)
        for side in (-1, 1): lumps.append(((at[0], side * r * 1.1, at[1] + side * lean * .03), r * rnd.uniform(.8, 1.15), (v * math.cos(tilt) + rnd.uniform(-.7, .7), -side * hit * rnd.uniform(.7, 1.3), v * math.sin(tilt) + .25 - side * lean + rnd.uniform(-.5, .5))))
    for i in range(9):
        a, b, v = rnd.uniform(-1.05, 1.05), rnd.uniform(-.5, .5), rnd.uniform(1.0, 5.6) * (1 if i < 7 else 1.15); lumps.append(((rnd.uniform(-.02, .15), rnd.uniform(-.09, .09), rnd.uniform(-.09, .09)), rnd.uniform(.022, .050), (v * math.cos(a) * math.cos(b), v * math.sin(b), v * math.sin(a) + .25)))
    for at, r, v in lumps:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=at); o = bpy.context.object; o.scale = (rnd.uniform(.8, 1.5), rnd.uniform(.7, 1.1), rnd.uniform(.7, 1.3))
        f = o.modifiers.new("f", "FLUID"); f.fluid_type = "FLOW"; q = f.flow_settings; q.flow_type = "LIQUID"; q.flow_behavior = "GEOMETRY"; q.use_initial_velocity = True; q.velocity_coord = v; q.velocity_factor = 0
    # What goes on running after it for a moment ties the ropes to where they came from.
    for i in range(3):
        a, b, v = (-.42, .06, .5)[i] + rnd.uniform(-.15, .15), rnd.uniform(-.2, .2), rnd.uniform(1.5, 2.8); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rnd.uniform(.022, .034), location=(-.02, rnd.uniform(-.03, .03), rnd.uniform(-.03, .03))); f = bpy.context.object.modifiers.new("f", "FLUID"); f.fluid_type = "FLOW"; q = f.flow_settings; q.flow_type = "LIQUID"; q.flow_behavior = "INFLOW"; q.use_initial_velocity = True; q.velocity_coord = (v * math.cos(a), v * math.sin(b), v * math.sin(a) + .4); q.use_inflow = True; q.keyframe_insert("use_inflow", frame=3 + i * 2); q.use_inflow = False; q.keyframe_insert("use_inflow", frame=4 + i * 2)
    bpy.context.view_layer.update(); bpy.context.view_layer.objects.active = box; box.select_set(True)
    with bpy.context.temp_override(active_object=box, object=box, selected_objects=[box]): print(bpy.ops.fluid.bake_all())
    os.makedirs(os.path.join(work, "m%d" % seed), exist_ok=True)
    for k in range(1, frames + 1):
        S.frame_set(k); g = box.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); v = np.zeros(len(g.vertices) * 3, "f4"); g.vertices.foreach_get("co", v); g.calc_loop_triangles(); t = np.zeros(len(g.loop_triangles) * 3, "i4"); g.loop_triangles.foreach_get("vertices", t); v = v.reshape(-1, 3) + np.array(box.location, "f4"); np.savez(os.path.join(work, "m%d" % seed, "%02d.npz" % k), v=v, t=t.reshape(-1, 3)); print(k, len(v), v.max(0).round(2) if len(v) else "")


def look(seed, frames, work, n, fine=2):
    """What the game's sheet needs of it: light that comes through (red), what the skin mirrors (green), how far it faces up (blue), how much it covers."""
    import ctypes, cv2
    here = os.path.dirname(os.path.abspath(__file__)); lib = os.path.join(work, "blood5.so"); os.system("gcc -O3 -march=native -ffast-math -shared -fPIC -o %s %s -lm" % (lib, os.path.join(here, "blood5.c"))); L = ctypes.CDLL(lib); fp, ip = ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_int); N = n * fine; out = []
    for k in frames:
        M = np.load(os.path.join(work, "m%d" % seed, "%02d.npz" % k)); v, t = M["v"].astype("f4"), M["t"].astype("i4"); f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); nr = np.zeros_like(v); [np.add.at(nr, t[:, i], f) for i in range(3)]; nr = (nr / np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-12)).astype("f4"); th, fr, o = np.zeros((N, N), "f4"), np.zeros((N, N), "f4"), np.zeros((N, N, 3), "f4")
        L.look(N, len(t), v.ctypes.data_as(fp), nr.ctypes.data_as(fp), t.ctypes.data_as(ip), ctypes.c_float(-.16), ctypes.c_float(1.06), ctypes.c_float(N / WIDE), th.ctypes.data_as(fp), fr.ctypes.data_as(fp), o.ctypes.data_as(fp)); cover = (fr < 1e8).astype("f4"); rag = cv2.resize(np.random.default_rng(seed).random((9, 48)).astype("f4"), (N, N), interpolation=cv2.INTER_CUBIC); foot = (np.arange(N)[:, None] * WIDE / N - 1.06 - .62) / .36; cover *= (foot + rag * .55 < .62)  # below, the box of the simulation ends: it tears away there instead of being cut off straight
        th = np.abs(th); o /= np.maximum(np.linalg.norm(o, axis=2, keepdims=True), 1e-6); o[..., 1] = np.where(o[..., 1] > 0, -o[..., 1], o[..., 1])
        x, y, z = o[..., 0], o[..., 1], o[..., 2]; th = cv2.GaussianBlur(th, (0, 0), 1.6); through = np.exp(-th * 34.0); bent = np.clip(-y, 0, 1); fres = .04 + .96 * (1 - bent) ** 5
        # What it mirrors: a pale strip of sky above, a lantern low at one side, the wet ground under it. The eye looks along +y.
        rx, ry, rz = -2 * (-bent) * x * -1, 1 - 2 * bent * bent, 2 * bent * z; sky = np.clip(rz * 1.4 - .15, 0, 1) ** 1.5 * .9; key = np.exp(-((rx + .55) ** 2 + (rz - .62) ** 2) / .030) * 9 + np.exp(-((rx - .70) ** 2 + (rz - .18) ** 2) / .020) * 4; mirror = np.clip(fres * (.35 + sky * 3.0) + .30 * key, 0, 3)
        q = np.dstack([through, mirror, np.clip(z * .5 + .5, 0, 1), cover]); q[..., :3] *= cover[..., None]; q = cv2.resize(q, (n, n), interpolation=cv2.INTER_AREA); q[..., :3] /= np.maximum(q[..., 3:], 1e-3); out.append(q)
    return np.stack(out)


def seen(q, tint=(.105, .006, .006), light=(1.5, 1.25, 1.0), back=(.045, .042, .040)):
    """As the game's material shows it (setup_project.py, wet), for looking at here."""
    r, m, u, a = [q[..., i:i + 1] for i in range(4)]; T = np.array(tint); col = (T * .26 * (1 - r * r) + T * np.array([2.5, 1.5, 1.3]) * r * r) * (.45 + .85 * u); c = col * np.array(light) + col * .10 + np.array([.80, .76, .78]) * m * .115; return np.clip(c * a + np.array(back) * (1 - a), 0, 1) ** (1 / 2.2)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--"):] if "--" in sys.argv else sys.argv
    if a[1] == "sim": sim(int(a[2]), int(a[3]), int(a[4]), a[5])
    elif a[1] == "show":
        import cv2
        q = look(int(a[2]), [int(v) for v in a[5].split(",")], a[3], int(a[4])); i = (seen(q) * 255).astype("u1")[..., ::-1]; cv2.imwrite(a[6], np.vstack([np.hstack(i[k:k + 5]) for k in range(0, len(i), 5)]))
    elif a[1] == "sheet":  # blood5.py sheet SEED,SEED,SEED,SEED WORK OUT
        import cv2
        n = 512; o = []
        for seed in a[2].split(","):
            for f in look(int(seed), range(1, 17), a[3], n):
                k = f[..., 3]; m = np.dstack([f[..., 0], np.sqrt(np.clip(f[..., 1] / 3, 0, 1)), f[..., 2]]).astype("f4"); sure = (k > .4).astype("f4"); c = m * sure[..., None]; full = sure.copy()
                for s_ in (2, 6, 18, 60):  # colours run on into what is not covered, or a dark line is drawn round every drop when the picture is made smaller
                    b, bk = cv2.GaussianBlur(m * sure[..., None], (0, 0), s_), cv2.GaussianBlur(sure, (0, 0), s_); new = (full < .5) & (bk > 1e-3); c[new] = (b / np.maximum(bk, 1e-6)[..., None])[new]; full[new] = 1
                e = np.minimum(np.arange(n), np.arange(n)[::-1]) / (n * .035); k = k * np.clip(np.minimum(e[None], e[:, None]), 0, 1); o.append(np.dstack([c[..., 2], c[..., 1], c[..., 0], k]))
        o = np.stack(o).reshape(8, 8, n, n, 4).transpose(0, 2, 1, 3, 4).reshape(8 * n, 8 * n, 4); cv2.imwrite(os.path.join(a[4], "T_Fx_Splash.png"), np.rint(np.clip(o, 0, 1) * 255).astype("u1")); print("T_Fx_Splash", o.shape)
