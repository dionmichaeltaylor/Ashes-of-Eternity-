class_name Fx extends Node3D
## Fire, blood, sparks, smoke, falling stone and what they leave behind.
var g: Node3D
var noise: Texture2D
var timers: Array = []
var gibs: Array = []
var stains: MultiMeshInstance3D
var stain_n := 0
var stain_d: Array = []
var meteors: Array = []
var grown: Array = []
var lights: Array[OmniLight3D] = []
var mats := {}
var gore := {}
const STAINS := 260
const MAX_SPARE_PER_KEY := 4
const MAX_SPARE_TOTAL := 48
var spare_count := 0
var _gore_last := true
var _melee_tell_mesh: ArrayMesh
var _melee_tell_mat: StandardMaterial3D

func tex(n: String) -> Texture2D:
	return load("res://art/" + n)
func sh(n: String, p := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % n)
	m.set_shader_parameter("noise_tex", noise)
	for k in p:
		m.set_shader_parameter(k, p[k])
	return m
func sheet(n: String, add: bool, energy := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if add else BaseMaterial3D.BLEND_MODE_MIX
	m.albedo_texture = tex(n)
	m.vertex_color_use_as_albedo = true
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.billboard_keep_scale = true
	m.particles_anim_h_frames = 8
	m.particles_anim_v_frames = 8
	m.particles_anim_loop = false
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = Color(energy, energy, energy)
	m.proximity_fade_enabled = false
	m.disable_receive_shadows = true
	return m
func spark_mat(c: Color, e: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.albedo_texture = tex("spark.png")
	m.albedo_color = Color(c.r * e, c.g * e, c.b * e)
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.disable_receive_shadows = true
	return m
func grad(a: Array) -> GradientTexture1D:
	var t := GradientTexture1D.new()
	var q := Gradient.new()
	q.offsets = PackedFloat32Array(a.map(func(e): return e[0]))
	q.colors = PackedColorArray(a.map(func(e): return e[1]))
	t.gradient = q
	t.width = 64
	return t
func curve(a: Array) -> CurveTexture:
	var t := CurveTexture.new()
	var c := Curve.new()
	c.max_value = 4.0
	for e in a:
		c.add_point(Vector2(e[0], e[1]))
	t.curve = c
	t.width = 64
	return t

func make(game: Node3D) -> Fx:
	g = game
	noise = tex("noise.png")
	mats.fire = sheet("explosion.webp", true, 0.46)
	mats.smoke = sheet("smoke.webp", false, 1.0)
	mats.spark = spark_mat(Color(1, 0.55, 0.2), 7.0)
	mats.blood = blood_mat()
	mats.mist = sheet("smoke.webp", false, 1.0)
	mats.molten = sh("molten", {rock_tex = tex("rock.webp")})
	mats.scar = sh("scar")
	mats.shock = sh("shock")
	mats.ball = sh("fire_ball")
	mats.stone = ShaderMaterial.new() # lit by the room, like everything else in it
	mats.stone.shader = load("res://shaders/body.gdshader")
	mats.stone.set_shader_parameter("albedo_tex", tex("rock.webp"))
	mats.stone.set_shader_parameter("normal_tex", tex("rock_n.webp"))
	mats.stone.set_shader_parameter("rough_tex", tex("noise.png"))
	mats.stone.set_shader_parameter("lift", 1.5)
	for k in ["probe_moon", "probe_fire", "probe_dir"]:
		mats.stone.set_shader_parameter(k, tex(k + ".png"))
	mats.mote = spark_mat(Color(1, 1, 1), 5.0)
	mats.star = spark_mat(Color(1.0, 0.92, 0.86), 3.4)
	mats.star.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mats.star.billboard_keep_scale = true
	mats.drop = StandardMaterial3D.new()
	mats.drop.albedo_color = Color(0.10, 0.20, 0.28, 0.75)
	mats.drop.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mats.drop.roughness = 0.04
	mats.drop.rim_enabled = true
	mats.drop.rim = 1.0
	mats.drop.emission_enabled = true
	mats.drop.emission = Color(0.06, 0.13, 0.19)
	# blood on the floor, all in one draw
	stains = MultiMeshInstance3D.new()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var q := PlaneMesh.new()
	q.size = Vector2(2, 2)
	mm.mesh = q
	mm.instance_count = STAINS
	stains.multimesh = mm
	stains.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var sm := sh("stain", {blood_tex = tex("blood.webp")})
	for k in ["probe_moon", "probe_fire", "probe_dir"]:
		sm.set_shader_parameter(k, tex(k + ".png"))
	stains.material_override = sm
	stains.custom_aabb = AABB(Vector3(-14, -1, -12), Vector3(28, 4, 24))
	if g.get("room") is Dictionary and g.room.has("bounds"):
		update_floor_bounds(g.room.bounds)
	add_child(stains)
	stain_d.resize(STAINS)
	for i in STAINS:
		mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0, -5, 0)))
		mm.set_instance_color(i, Color(0, 0, 0, 0))
	for i in 3:
		var l := OmniLight3D.new()
		l.visible = true
		l.light_energy = 0
		l.omni_range = 10
		l.omni_attenuation = 1.2
		add_child(l)
		lights.append(l)
		l.set_meta("t", 9.0)
		l.set_meta("d", 1.0)
		l.set_meta("e", 0.0)
	var gs: Node3D = load("res://art/Gore.glb").instantiate()
	for m: MeshInstance3D in gs.find_children("*", "MeshInstance3D", true, false):
		var n := String(m.name)
		n = n if n.begins_with("SM_") else String(m.get_parent().name)
		gore[n] = [m.mesh, (m.global_transform.basis if m.is_inside_tree() else chain(m).basis)]
	mats.gore = ShaderMaterial.new()
	mats.gore.shader = load("res://shaders/body.gdshader")
	var gm: BaseMaterial3D = gore["SM_Chunk_Meat_A"][0].surface_get_material(0)
	mats.gore.set_shader_parameter("albedo_tex", gm.albedo_texture)
	mats.gore.set_shader_parameter("normal_tex", gm.normal_texture)
	mats.gore.set_shader_parameter("rough_tex", gm.roughness_texture if gm.roughness_texture else gm.metallic_texture)
	for k in ["probe_moon", "probe_fire", "probe_dir"]:
		mats.gore.set_shader_parameter(k, tex(k + ".png"))
	gs.free()
	return self
func chain(n: Node) -> Transform3D:
	var t := Transform3D.IDENTITY
	while n is Node3D:
		t = n.transform * t
		n = n.get_parent()
	return t
func blood_mat() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.20, 0.004, 0.008)
	m.roughness = 0.12
	# Dark wet droplets must be lit by the scene, not self-illuminating red neon.
	m.emission_enabled = false
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

## One burst of particles. Finished ones are kept and used again, so a busy fight never has to build new ones.
var spare := {}
func burst(kind: String, at: Vector3, n: int, o := {}) -> GPUParticles3D:
	n = maxi(1, n) if n < 8 else ceili(n / 8.0) * 8
	var once: bool = o.get("once", true)
	var d: Vector3 = o.get("dir", Vector3.UP)
	var key := kind + str(n)
	for k in o:
		if k != "dir":
			key += k + str(o[k])
	var p: GPUParticles3D
	if once and spare.has(key) and not spare[key].is_empty():
		p = spare[key].pop_back()
		spare_count -= 1
		if spare[key].is_empty():
			spare.erase(key)
	else:
		p = brew(kind, n, o)
		add_child(p)
	d = d.normalized() if d.length() > 0.001 else Vector3.UP
	var guide := Vector3(0.12, 0.31, 0.94).normalized()
	if absf(d.dot(guide)) > 0.98:
		guide = Vector3.RIGHT
	var x := d.cross(guide).normalized()
	p.global_transform = Transform3D(Basis(x, d, x.cross(d)), at)
	p.visible = true
	p.restart()
	p.emitting = true
	if once:
		timers.append([p.lifetime * 1.6 + 0.2, rest.bind(p, key)])
	return p
func rest(p: GPUParticles3D, key: String) -> void:
	p.emitting = false
	p.visible = false
	# A new particle variation may have its own key; cap retained emitters
	# globally AND per key. Busy outdoor fights cannot accumulate infinite
	# dormant GPU particle nodes while retaining reuse for common bursts.
	if spare_count >= MAX_SPARE_TOTAL or (spare.has(key) and spare[key].size() >= MAX_SPARE_PER_KEY):
		p.queue_free()
		return
	if not spare.has(key):
		spare[key] = []
	spare[key].append(p)
	spare_count += 1
func brew(kind: String, n: int, o: Dictionary) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = n
	p.one_shot = o.get("once", true)
	p.explosiveness = o.get("explode", 0.92)
	p.lifetime = o.get("life", 1.0)
	p.randomness = 0.5
	p.fixed_fps = 0
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_aabb = AABB(Vector3(-9, -9, -9), Vector3(18, 18, 18))
	p.local_coords = false
	var m := ParticleProcessMaterial.new()
	m.direction = Vector3.UP
	m.spread = o.get("spread", 180.0)
	var v: float = o.get("speed", 3.0)
	m.initial_velocity_min = v * o.get("slow", 0.25)
	m.initial_velocity_max = v
	m.gravity = Vector3(0, o.get("gravity", 0.0), 0)
	m.damping_min = o.get("damp", 1.0)
	m.damping_max = o.get("damp", 1.0) * 1.4
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = o.get("rad", 0.1)
	var s: float = o.get("size", 1.0)
	m.scale_min = s * 0.6
	m.scale_max = s * 1.25
	m.scale_curve = curve(o.get("grow", [[0.0, 0.5], [0.15, 1.0], [1.0, 0.2]] if kind == "star" else [[0.0, 0.5], [1.0, 1.0]]))
	m.color_ramp = grad(o.get("color", [[0.0, Color.WHITE], [1.0, Color(1, 1, 1, 0)]]))
	m.lifetime_randomness = 0.45
	if kind in ["fire", "smoke", "mist"]:
		m.angle_min = -180
		m.angle_max = 180
		m.anim_speed_min = 0.9
		m.anim_speed_max = 1.0
		m.anim_offset_max = o.get("offset", 0.05)
		m.angular_velocity_min = -40
		m.angular_velocity_max = 40
	if kind in ["spark", "mote", "blood", "drop"]:
		m.particle_flag_align_y = true
	if o.has("swirl"):
		m.turbulence_enabled = true
		m.turbulence_noise_strength = o.swirl
		m.turbulence_noise_scale = 2.5
	p.process_material = m
	if not quads.has(kind):
		var q: Mesh
		if kind == "blood" or kind == "drop":
			var c := SphereMesh.new()
			c.radius = 0.5
			c.height = 2.6 if kind == "blood" else 1.7
			c.radial_segments = 6 if kind == "blood" else 8
			c.rings = 3 if kind == "blood" else 5
			q = c
		else:
			var c := QuadMesh.new()
			c.size = Vector2(0.45, 3.4) if kind in ["spark", "mote"] else Vector2(2, 2)
			q = c
		q.surface_set_material(0, mats[kind])
		quads[kind] = q
	p.draw_pass_1 = quads[kind]
	return p
var quads := {}
var _drop: SphereMesh
func drop_mesh() -> Mesh:
	if not _drop:
		_drop = SphereMesh.new()
		_drop.radius = 0.6
		_drop.height = 1.2
		_drop.radial_segments = 14
		_drop.rings = 8
	return _drop
## A rough six-sided crystal, one high and about one wide, standing on its base.
var _cry: ArrayMesh
func crystal_mesh() -> ArrayMesh:
	if _cry:
		return _cry
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var R := [0.42, 0.55, 0.38, 0.50, 0.40, 0.58]
	var T := [0.70, 0.62, 0.74, 0.58, 0.68, 0.64]
	var P := func(i: int, y: float, k: float) -> Vector3:
		var a := (i % 6) * TAU / 6 + 0.17 * sin(i % 6 * 2.7)
		return Vector3(cos(a) * R[i % 6] * k, y, sin(a) * R[i % 6] * k)
	var top := Vector3(0.06, 1.0, -0.04)
	for i in 6:
		var a0: Vector3 = P.call(i, -0.05, 0.86)
		var b0: Vector3 = P.call(i + 1, -0.05, 0.86)
		var a1: Vector3 = P.call(i, T[i], 0.80)
		var b1: Vector3 = P.call(i + 1, T[(i + 1) % 6], 0.80)
		for t in [[a0, a1, b0], [b0, a1, b1], [a1, top, b1]]:
			var n: Vector3 = (t[2] - t[0]).cross(t[1] - t[0]).normalized()
			if n.dot((t[0] + t[1] + t[2]) / 3.0 - Vector3(0, 0.4, 0)) < 0:
				n = -n
				t = [t[0], t[2], t[1]]
			for v in t:
				st.set_normal(n)
				st.set_uv(Vector2(i * 0.37 + v.x * 0.6 + v.z * 0.6, v.y * 1.1))
				st.add_vertex(v)
	_cry = st.commit()
	return _cry
func flash(at: Vector3, c: Color, e: float, r: float, d: float) -> void:
	# Reduce rapid high-energy light changes without altering spell geometry,
	# attack telegraphs, damage, timing, or gore settings.
	if g.has_method("reduced_flash_enabled") and g.call("reduced_flash_enabled"):
		e = minf(e * 0.35, 4.0)
		d = maxf(d, 0.24)
	var b := lights[0]
	for l in lights:
		if l.get_meta("t") / l.get_meta("d") > b.get_meta("t") / b.get_meta("d"):
			b = l
	b.global_position = at
	b.light_color = c
	b.omni_range = r
	b.set_meta("t", 0.0)
	b.set_meta("d", d)
	b.set_meta("e", e)
func after(t: float, f: Callable) -> void:
	timers.append([t, f])

func gore_enabled() -> bool:
	var settings = g.get("save")
	return bool(settings.get("gore", true)) if settings is Dictionary else true
func update_floor_bounds(bounds: Array) -> void:
	if not is_instance_valid(stains) or bounds.size() != 4:
		return
	# Dynamic outdoor room bounds; avoid culling stains simply because the
	# village is larger than the old crypt. Leave space for nearby ground slopes.
	stains.custom_aabb = AABB(Vector3(float(bounds[0]) - 3.0, -10.0, float(bounds[1]) - 3.0), Vector3(float(bounds[2]) - float(bounds[0]) + 6.0, 24.0, float(bounds[3]) - float(bounds[1]) + 6.0))
## Sparse heavy attack edge and endpoints: world-space footprint matches the
## existing 1 rad half-angle and reaches only to the existing maximum radius.
## Geometry is shared across all warning instances; no particles or lights.
func melee_tell() -> MeshInstance3D:
	if not _melee_tell_mesh:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var point := func(angle: float, radius: float) -> Vector3:
			return Vector3(sin(angle) * radius, 0.0, cos(angle) * radius)
		for i in 24:
			var a := lerpf(-Enemy.ATTACK_HALF_ANGLE, Enemy.ATTACK_HALF_ANGLE, i / 24.0)
			var b := lerpf(-Enemy.ATTACK_HALF_ANGLE, Enemy.ATTACK_HALF_ANGLE, (i + 1) / 24.0)
			for v in [point.call(a, 0.965), point.call(a, 1.0), point.call(b, 1.0), point.call(a, 0.965), point.call(b, 1.0), point.call(b, 0.965)]:
				st.add_vertex(v)
		for edge in [-1.0, 1.0]:
			var outer: float = Enemy.ATTACK_HALF_ANGLE * edge
			var inner: float = outer - 0.035 * edge
			for v in [point.call(outer, 0.76), point.call(outer, 1.0), point.call(inner, 1.0), point.call(outer, 0.76), point.call(inner, 1.0), point.call(inner, 0.76)]:
				st.add_vertex(v)
		_melee_tell_mesh = st.commit()
		_melee_tell_mat = StandardMaterial3D.new()
		_melee_tell_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_melee_tell_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_melee_tell_mat.albedo_color = Color(0.86, 0.58, 0.33, 0.82)
		_melee_tell_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_melee_tell_mat.disable_receive_shadows = true
	var result := MeshInstance3D.new()
	result.mesh = _melee_tell_mesh
	result.material_override = _melee_tell_mat
	result.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	result.visible = false
	return result
func blood(at: Vector3, d: Vector3, n: int, sp: float) -> void:
	if not gore_enabled():
		return
	burst("blood", at, n, {dir = d, spread = 38.0, speed = sp, gravity = -9.8, damp = 0.1, size = 0.030, life = 0.75, rad = 0.06, grow = [[0.0, 1.0], [1.0, 0.7]], color = [[0.0, Color.WHITE], [1.0, Color.WHITE]]})
	burst("mist", at, 3, {dir = d, spread = 40.0, speed = sp * 0.25, damp = 2.0, size = 0.26, life = 0.45, color = [[0.0, Color(0.16, 0.006, 0.008, 0.34)], [1.0, Color(0.10, 0.003, 0.005, 0.0)]]})
	for i in mini(4, n / 6 + 1):
		var q := at + d * randf_range(0.3, 1.0) * sp * 0.33 + Vector3(randf_range(-0.6, 0.6), 0, randf_range(-0.6, 0.6))
		after(randf_range(0.25, 0.5), stain.bind(q, randf_range(0.10, 0.34)))
func stain(at: Vector3, r: float) -> void:
	if not gore_enabled():
		return
	if r > 0.35: # a pool on top of a pool only spreads it
		for s in stain_d:
			if s and s[1] > 0.35 and Vector2(s[0].x - at.x, s[0].z - at.z).length() < 0.75:
				s[1] = minf(1.25, s[1] + r * 0.12)
				s[3] = minf(s[3], 0.9)
				return
	var i := stain_n % STAINS
	stain_n += 1
	var a := randf() * TAU
	stain_d[i] = [Vector3(at.x, g.ground(at.x, at.z) + 0.02, at.z), r, a, 0.0, randf()]
	stain_put(i)
func stain_put(i: int) -> void:
	var d: Array = stain_d[i]
	var s: float = d[1] * (1.0 - pow(1.0 - minf(1.0, d[3]), 2.0))
	stains.multimesh.set_instance_transform(i, Transform3D(Basis(Vector3.UP, d[2]).scaled(Vector3(s, 1, s) + Vector3.ONE * 0.001), d[0]))
	stains.multimesh.set_instance_color(i, Color(d[4], 0, 0, 1))
func pool(at: Vector3, r: float) -> void:
	if not gore_enabled():
		return
	after(0.45, stain.bind(at + Vector3(randf_range(-0.3, 0.3), 0, randf_range(-0.3, 0.3)), r * 0.85))
func gib(n: String, at: Vector3, v: Vector3, s := 1.0, mt: Material = null) -> void:
	if not gore.has(n) or gibs.size() >= 90 or (mt == null and not gore_enabled()):
		return
	var m := MeshInstance3D.new()
	m.mesh = gore[n][0]
	m.material_override = mt if mt else mats.gore
	add_child(m)
	m.global_position = at
	m.basis = Basis(Vector3(randf(), randf(), randf()).normalized(), randf() * TAU).scaled(Vector3.ONE * s)
	gibs.append({m = m, v = v, w = Vector3(randf_range(-9, 9), randf_range(-9, 9), randf_range(-9, 9)), t = 0.0, r = 0.07 * s, rest = false, wet = mt == null})
func limb(_e: Enemy, b: String, at: Vector3, d: Vector3, burst_: bool) -> void:
	if not gore_enabled():
		return
	blood(at, (d + Vector3(0, 0.6, 0)).normalized(), 30 if burst_ else 20, 6.5 if burst_ else 4.6)
	var set_ := ["SM_Chunk_Meat_A", "SM_Chunk_Meat_B", "SM_Chunk_Meat_C", "SM_Chunk_Meat_D", "SM_Bone_Shard_A", "SM_Bone_Shard_B"]
	if b == "head":
		set_.append("SM_Chunk_Ribs")
	for i in (6 if burst_ else 4):
		gib(set_.pick_random(), at + Vector3(randf_range(-0.1, 0.1), randf_range(-0.1, 0.1), randf_range(-0.1, 0.1)), d * randf_range(1.5, 5) + Vector3(randf_range(-2, 2), randf_range(1.5, 5), randf_range(-2, 2)), randf_range(0.8, 1.25))
	pool(at, randf_range(0.4, 0.8))
func stump(sk: Skeleton3D, b: String, _s: float) -> void:
	if not gore_enabled():
		return
	var n: String = {head = "SM_Stump_Neck", upperarm_l = "SM_Stump_Shoulder", upperarm_r = "SM_Stump_Shoulder", lowerarm_l = "SM_Stump_Elbow", lowerarm_r = "SM_Stump_Elbow", calf_l = "SM_Stump_Knee", calf_r = "SM_Stump_Knee"}[b]
	if not gore.has(n):
		return
	var i := sk.find_bone(b)
	var a := BoneAttachment3D.new()
	a.bone_name = sk.get_bone_name(sk.get_bone_parent(i))
	sk.add_child(a)
	var m := MeshInstance3D.new()
	m.mesh = gore[n][0]
	m.material_override = mats.gore
	m.position = sk.get_bone_rest(i).origin
	m.scale = Vector3.ONE * 0.92
	a.add_child(m)
	var p := burst("blood", Vector3.ZERO, 26, {spread = 22.0, speed = 2.6, gravity = -9.8, damp = 0.1, size = 0.024, life = 0.6, rad = 0.02, once = false, explode = 0.35, grow = [[0.0, 1.0], [1.0, 0.7]], color = [[0.0, Color.WHITE], [1.0, Color.WHITE]]})
	p.reparent(m, false)
	p.transform = Transform3D.IDENTITY
	after(1.7, quiet.bind(weakref(p)))
func dust(at: Vector3, n: int, s := 1.0) -> void:
	burst("smoke", at + Vector3(0, 0.15, 0), n, {speed = 1.8 * s, damp = 2.2, size = 0.42 * s, life = 1.5, rad = 0.35 * s, spread = 85.0, grow = [[0.0, 0.4], [1.0, 1.4]], offset = 0.25, color = [[0.0, Color(0.15, 0.125, 0.105, 0.0)], [0.12, Color(0.15, 0.125, 0.105, 0.42)], [1.0, Color(0.10, 0.085, 0.075, 0.0)]]})
func smoke_puff(at: Vector3, n: int) -> void:
	burst("smoke", at, n, {speed = 2.2, damp = 3.0, size = 0.55, life = 0.8, rad = 0.3, grow = [[0.0, 0.5], [1.0, 1.5]], color = [[0.0, Color(0.02, 0.012, 0.02, 0.8)], [1.0, Color(0.02, 0.012, 0.02, 0.0)]]})
	burst("spark", at, 16, {speed = 5.0, damp = 2.0, size = 0.045, life = 0.5, color = [[0.0, Color(1, 0.6, 0.3)], [1.0, Color(1, 0.1, 0.0, 0)]]})
func lick(at: Vector3) -> void:
	burst("fire", at, 4, {dir = Vector3.UP, spread = 25.0, speed = 1.3, size = 0.26, life = 0.55, rad = 0.28, offset = 0.3, grow = [[0.0, 0.7], [1.0, 1.0]]})
func slam(at: Vector3) -> void:
	at.y = g.ground(at.x, at.z)
	dust(at, 22, 1.4)
	rocks(at, 9, 4.0, false)
func rocks(at: Vector3, n: int, v: float, hot: bool, big := 1.0) -> void:
	for i in n:
		var a := randf() * TAU
		gib("rock", at, Vector3(cos(a) * randf_range(0.3, 1) * v, randf_range(0.6, 1.5) * v, sin(a) * randf_range(0.3, 1) * v), pow(randf(), 2.0) * 1.1 * big + 0.28, mats.molten if hot and i % 3 == 0 else mats.stone)
## The meteor: molten stone, a skin of fire, a tail, and the light it throws on everything.
func meteor(at: Vector3, power := 1.0) -> void:
	at.y = g.ground(at.x, at.z)
	var from := at + Vector3(-5.5, 13.0, -3.6)
	var N := Node3D.new()
	add_child(N)
	N.global_position = from
	var core := MeshInstance3D.new()
	core.mesh = gore["rock"][0]
	core.material_override = mats.molten
	core.scale = Vector3.ONE * 10.5
	N.add_child(core)
	var skin := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = 1.02
	s.height = 2.04
	s.radial_segments = 40
	s.rings = 24
	skin.mesh = s
	var bm: ShaderMaterial = mats.ball.duplicate()
	bm.set_shader_parameter("back", (from - at).normalized())
	skin.material_override = bm
	skin.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	N.add_child(skin)
	var skin2 := skin.duplicate()
	skin2.scale = Vector3.ONE * 1.22
	N.add_child(skin2)
	var l := OmniLight3D.new()
	l.light_color = Color(1, 0.40, 0.11)
	l.light_energy = 7.0
	l.omni_range = 14
	l.omni_attenuation = 1.1
	l.shadow_enabled = true
	N.add_child(l)
	var b := (from - at).normalized()
	var f := burst("fire", from, 60, {once = false, explode = 0.0, life = 0.55, dir = b, spread = 14.0, speed = 5.0, damp = 2.0, size = 0.85, rad = 0.45, offset = 0.15, color = [[0.0, Color(1, 0.8, 0.6, 0.9)], [1.0, Color(1, 0.35, 0.15, 0)]]})
	var sm := burst("smoke", from, 40, {once = false, explode = 0.0, life = 1.7, dir = b, spread = 20.0, speed = 2.0, damp = 1.0, size = 0.9, rad = 0.4, grow = [[0.0, 0.5], [1.0, 1.8]], color = [[0.0, Color(0.10, 0.05, 0.03, 0.0)], [0.15, Color(0.06, 0.045, 0.04, 0.5)], [1.0, Color(0.03, 0.028, 0.028, 0.0)]]})
	var sp := burst("spark", from, 90, {once = false, explode = 0.0, life = 0.9, dir = b, spread = 30.0, speed = 7.0, gravity = -4.0, size = 0.05, rad = 0.6, swirl = 1.5, color = [[0.0, Color(1, 0.8, 0.5)], [1.0, Color(1, 0.1, 0.0, 0)]]})
	meteors.append({n = N, core = core, t = 0.0, from = from, at = at, parts = [f, sm, sp], k = power})
	var warn := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(5.6, 5.6)
	warn.mesh = q
	warn.material_override = mats.scar
	warn.set_instance_shader_parameter("age", 1.6)
	warn.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	warn.visible = false
	add_child(warn)
	warn.global_position = at + Vector3(0, 0.02, 0)
	warn.set_instance_shader_parameter("seed", randf() * 9.0)
	grown.append({m = warn, t = -0.62, kind = "scar"})
func impact(at: Vector3, power := 1.0) -> void:
	if g.has_method("sfx"):
		g.sfx("heavy_impact", at, clampf(power, 0.75, 1.35), 0)
	g.shake(minf(1.0, power))
	g.stop(0.055)
	flash(at + Vector3(0, 1.6, 0), Color(1, 0.42, 0.13), 24.0, 19.0, 0.75)
	flash(at + Vector3(0, 0.6, 0), Color(1, 0.30, 0.06), 6.0, 9.0, 2.8)
	burst("fire", at + Vector3(0, 0.7, 0), 34, {speed = 9.0, damp = 9.0, size = 1.25, life = 0.85, rad = 0.7, spread = 90.0, offset = 0.05, grow = [[0.0, 0.5], [0.3, 1.0], [1.0, 1.35]]})
	burst("fire", at + Vector3(0, 1.0, 0), 12, {dir = Vector3.UP, spread = 22.0, speed = 9.0, damp = 7.0, size = 1.5, life = 1.05, rad = 0.4, grow = [[0.0, 0.5], [1.0, 1.4]]})
	burst("spark", at + Vector3(0, 0.4, 0), 170, {spread = 80.0, speed = 17.0, gravity = -13.0, damp = 1.2, size = 0.062, life = 1.25, rad = 0.4, swirl = 0.8, color = [[0.0, Color(1, 0.92, 0.75)], [0.3, Color(1, 0.55, 0.18)], [1.0, Color(0.9, 0.08, 0.0, 0.0)]]})
	burst("spark", at + Vector3(0, 0.6, 0), 60, {spread = 60.0, speed = 3.5, gravity = 0.9, damp = 0.6, size = 0.026, life = 3.4, rad = 1.6, swirl = 2.4, explode = 0.6, color = [[0.0, Color(1, 0.6, 0.25)], [0.7, Color(1, 0.25, 0.05)], [1.0, Color(0.6, 0.04, 0.0, 0.0)]]})
	burst("smoke", at + Vector3(0, 0.6, 0), 30, {speed = 5.0, gravity = 1.2, damp = 3.4, size = 1.5, life = 2.7, rad = 0.9, spread = 90.0, offset = 0.2, grow = [[0.0, 0.5], [1.0, 1.7]], color = [[0.0, Color(0.9, 0.28, 0.07, 0.0)], [0.10, Color(0.22, 0.085, 0.040, 0.62)], [0.35, Color(0.060, 0.050, 0.047, 0.50)], [1.0, Color(0.035, 0.032, 0.033, 0.0)]]})
	dust(at, 26, 2.3)
	rocks(at + Vector3(0, 0.3, 0), 24, 6.5, true)
	ring(at, 0.55, 13.0)
	for e: Enemy in g.enemies:
		if not e.alive or (e.state == "rise" and e.time < 0):
			continue
		if g.has_method("clear_attack_line") and not g.call("clear_attack_line", at, e.position):
			continue
		var d := e.position - at
		d.y = 0
		var l := d.length()
		if l < 4.3 + e.rad():
			var f := 1.0 - 0.6 * l / 4.7
			var v := (d.normalized() if l > 0.1 else Vector3.RIGHT) + Vector3(0, 0.35, 0)
			e.burn = 4.0
			e.hurt(95.0 * f * power, v.normalized(), {push = 10.0 * f, lift = 6.5 * f, burst = true, limb = 1.8})
			if not e.alive and l < 2.1:
				e.shatter(v)

## A ripple in the air.
func ring(at: Vector3, last: float, size: float) -> void:
	var r := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(size, size)
	r.mesh = q
	r.material_override = mats.shock
	r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(r)
	r.global_position = at + Vector3(0, 0.5, 0)
	grown.append({m = r, t = 0.0, kind = "shock", last = last})
func scorch(at: Vector3, size: float, c: Color) -> void:
	var m := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(size, size)
	m.mesh = q
	m.material_override = mats.scar
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	m.global_position = at + Vector3(0, 0.02, 0)
	m.set_instance_shader_parameter("seed", randf() * 9.0)
	m.set_instance_shader_parameter("hue", Color(c, 1))
	grown.append({m = m, t = 0.7, kind = "scar"})
func tick(dt: float) -> void:
	var gore_now := gore_enabled()
	if _gore_last and not gore_now:
		for i in STAINS:
			stain_d[i] = null
			stains.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0, -5, 0)))
		for i in range(gibs.size() - 1, -1, -1):
			if gibs[i].wet:
				gibs[i].m.queue_free()
				gibs.remove_at(i)
	_gore_last = gore_now
	for i in range(timers.size() - 1, -1, -1):
		var t: Array = timers[i]
		t[0] -= dt
		if t[0] <= 0:
			timers.remove_at(i)
			if t[1].is_valid():
				t[1].call()
	for l in lights:
		var t: float = l.get_meta("t") + dt
		l.set_meta("t", t)
		var d: float = l.get_meta("d")
		l.light_energy = l.get_meta("e") * pow(maxf(0.0, 1.0 - t / d), 1.6)
	for i in STAINS:
		var s = stain_d[i]
		if s and s[3] < 1.0:
			s[3] += dt * 1.6
			stain_put(i)
	for i in range(grown.size() - 1, -1, -1):
		var e: Dictionary = grown[i]
		e.t += dt
		if e.kind == "scar":
			if e.t >= 0:
				e.m.visible = true
				e.m.set_instance_shader_parameter("age", e.t)
			if e.t > 28:
				e.m.queue_free()
				grown.remove_at(i)
		elif e.kind == "shock":
			e.m.set_instance_shader_parameter("k", e.t / e.last)
			if e.t > e.last:
				e.m.queue_free()
				grown.remove_at(i)
		elif e.kind == "sigil":
			e.m.set_instance_shader_parameter("open", 0.2 + 0.8 * (1.0 - pow(1.0 - minf(1.0, e.t / 0.35), 3.0)))
			e.m.set_instance_shader_parameter("tint", Color(e.c, clampf((e.last - e.t) * 2.5, 0.0, 1.0)))
			if e.t > e.last:
				e.m.queue_free()
				grown.remove_at(i)
		elif e.t >= 0: # crystals burst up, stand, and crumble
			var up := minf(1.0, e.t / 0.13)
			up = 1.0 + 1.6 * pow(up - 1.0, 3.0) + 0.6 * pow(up - 1.0, 2.0)
			var out := clampf((e.last - e.t) / 0.35, 0.0, 1.0)
			e.m.visible = true
			e.m.basis = e.b.scaled_local(Vector3(e.s.x * (0.5 + 0.5 * up), e.s.y * maxf(up, 0.02), e.s.z * (0.5 + 0.5 * up)) * maxf(out, 0.02))
			if e.t > e.last:
				burst("smoke", e.at + Vector3(0, 0.2, 0), 2, {speed = 0.8, damp = 1.5, size = 0.35, life = 0.8, offset = 0.3, color = [[0.0, Color(0.16, 0.16, 0.17, 0.22)], [1.0, Color(0.1, 0.1, 0.1, 0.0)]]})
				e.m.queue_free()
				grown.remove_at(i)
	for i in range(meteors.size() - 1, -1, -1):
		var m: Dictionary = meteors[i]
		m.t += dt
		var t: float = minf(1.0, m.t / 0.62)
		var p: Vector3 = m.from.lerp(m.at + Vector3(0, 0.5, 0), t * t * 0.5 + t * 0.5)
		m.n.global_position = p
		m.core.rotate(Vector3(0.6, 0.3, 0.7).normalized(), dt * 7)
		for q: GPUParticles3D in m.parts:
			q.global_position = p
		if t >= 1:
			for q: GPUParticles3D in m.parts:
				q.emitting = false
				after(q.lifetime + 0.3, q.queue_free)
			m.n.queue_free()
			meteors.remove_at(i)
			impact(m.at, m.k)
	for i in range(gibs.size() - 1, -1, -1):
		var b: Dictionary = gibs[i]
		b.t += dt
		var m: MeshInstance3D = b.m
		if b.t > 14:
			m.queue_free()
			gibs.remove_at(i)
			continue
		if b.rest:
			if b.t > 12:
				m.position.y -= dt * 0.12
			continue
		b.v.y -= 9.8 * dt
		m.position += b.v * dt
		var w: float = b.w.length()
		if w > 0.05:
			m.global_rotate(b.w / w, w * dt)
		var y: float = g.ground(m.position.x, m.position.z) + b.r * 0.6
		if m.position.y < y:
			m.position.y = y
			if b.wet and b.v.y < -1.4:
				stain(m.position, randf_range(0.10, 0.26))
			b.v.y = -b.v.y * 0.28 if b.v.y < -1 else 0.0
			b.v.x *= 0.6
			b.v.z *= 0.6
			b.w *= 0.5
			if b.v.length() < 0.25:
				b.rest = true

## Takes away everything lying about, and whatever was still to come.
func clear() -> void:
	timers = timers.filter(func(t): return t[1].is_valid() and String(t[1].get_method()) in ["rest", "queue_free", "quiet"])
	for m in meteors:
		m.n.queue_free()
		for q in m.parts:
			q.queue_free()
	meteors.clear()
	for b in gibs:
		b.m.queue_free()
	gibs.clear()
	for e in grown:
		e.m.queue_free()
	grown.clear()
	for i in STAINS:
		stain_d[i] = null
		stains.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0, -5, 0)))
func quiet(p_ref: WeakRef) -> void:
	# A previous enemy's bone attachment can be freed before its scheduled
	# emission-stop callback. WeakRef resolves null rather than passing a
	# previously freed typed Object into Callable before this guard runs.
	var p := p_ref.get_ref() as GPUParticles3D
	if is_instance_valid(p):
		p.emitting = false
