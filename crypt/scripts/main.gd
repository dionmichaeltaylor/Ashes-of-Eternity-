extends Node3D
## Chapel Crypt diagnostic arena and the Greyhaven opening campaign.
const PITCH := 0.96
var mode := "menu"
var player: Player
var enemies: Array[Enemy] = []
var fx: Fx
var magic: Magic
var combat_audio: CombatAudio
var shaking := true
var kicked := Vector3.ZERO
var save := {}
var hud: Hud
var menu: Menu
var cam := Camera3D.new()
var room: Dictionary
var stone: Array[ShaderMaterial] = []
var view := Vector3.ZERO
var shake_k := 0.0
var stop_t := 0.0
var clock := 0.0
var kills := 0
var wave := 0
var wait := 1.5
var end_t := 0.0
var quality := 2
var auto := Vector2.ZERO
var pilot := false
var ft := 16.0
var ftn := 0
var res := 1.0
var pool := {}
var dist := 17.0
var veil := ColorRect.new()
var veil_material: ShaderMaterial
var env: Environment
var crypt_env: Environment
var crypt_room: Dictionary
var crypt_root := Node3D.new()
var greyhaven_world: Node3D
var greyhaven_room: Dictionary
var nav_grid := AStarGrid2D.new()
var nav_paths: Dictionary = {}
var nav_step := 1.0
var campaign := false
var siege := GreyhavenSiege.new()
var siege_spawning := false
var hub_contact := ""
var hub_contact_cooldown := 0.0
var hub_points: Dictionary = {}
var residents: Dictionary = {}
var recovery_residents: Dictionary = {}
var save_write_enabled := true
var save_path := "user://save.json"
var character_sheet: Control
var mastery_menu: Control
var controller_menu_release := 0.0
var controller_menu_requires_neutral := false
func _ready() -> void:
	seed(7) if "--shots" in str(OS.get_cmdline_user_args()) else randomize()
	Moves.init()
	room = JSON.parse_string(FileAccess.get_file_as_string("res://art/crypt.json"))
	crypt_room = room
	crypt_root.name = "ChapelCrypt"
	add_child(crypt_root)
	build_room()
	crypt_env = env
	fx = Fx.new()
	add_child(fx)
	fx.make(self)
	fx.gore["rock"] = [rock_mesh(), Basis.IDENTITY]
	magic = Magic.new()
	add_child(magic)
	magic.make(self)
	player = Player.new()
	add_child(player)
	player.make(self)
	combat_audio = CombatAudio.new()
	add_child(combat_audio)
	combat_audio.make(self)
	# Main.advance already has the real (pre-hitstop) frame delta. One clock
	# drives the audio bank in both normal gameplay and diagnostic/pilot tests.
	combat_audio.set_process(false)
	var n := {HuskMan = 9, HuskWoman = 9, HuskOld = 6, Burst = 3, Crusher = 2, AshenHollow = 2}
	for k in n:
		for i in n[k]:
			var e := Enemy.new()
			add_child(e)
			e.make(self, k)
			enemies.append(e)
	cam.fov = 36
	cam.near = 0.5
	cam.far = 70
	add_child(cam)
	cam.make_current()
	var v := CanvasLayer.new()
	v.layer = 1
	add_child(v)
	veil_material = ShaderMaterial.new()
	veil_material.shader = Shader.new()
	veil_material.shader.code = "shader_type canvas_item; uniform float edge_start = 0.16; uniform float edge_end = 0.62; uniform float edge_strength = 0.86; void fragment() { vec2 p = UV - 0.5; COLOR = vec4(0.012, 0.006, 0.012, smoothstep(edge_start, edge_end, dot(p, p) * 1.7) * edge_strength); }"
	veil.material = veil_material
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(veil)
	var c := CanvasLayer.new()
	c.layer = 2
	add_child(c)
	hud = Hud.new()
	c.add_child(hud)
	hud.make(self)
	magic.wake(player)
	load_save()
	quality = load_quality()
	menu = Menu.new()
	menu.make(self)
	c.add_child(menu)
	# Independent non-pausing UI modules are optional in the diagnostic arena.
	if ResourceLoader.exists("res://scripts/character_sheet.gd"):
		character_sheet = load("res://scripts/character_sheet.gd").new()
		character_sheet.call("make", self)
		c.add_child(character_sheet)
	if ResourceLoader.exists("res://scripts/mastery_menu.gd"):
		mastery_menu = load("res://scripts/mastery_menu.gd").new()
		c.add_child(mastery_menu)
		mastery_menu.call("make", self)
	apply_quality()
	reset()
	warm()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			shots(a.get_slice("=", 1))

# ---------------------------------------------------------------- the room
func build_room() -> void:
	var imported: Node3D = load("res://art/crypt.glb").instantiate()
	var m: MeshInstance3D = imported.find_children("*", "MeshInstance3D", true, false)[0]
	m.get_parent().remove_child(m)
	m.owner = null
	imported.free()
	crypt_root.add_child(m)
	m.lod_bias = 128.0
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.transform = Transform3D.IDENTITY
	var noise: Texture2D = load("res://art/noise.png")
	var L := func(n): return load("res://art/" + n)
	var S := {floor = {albedo_tex = "crack.webp", normal_tex = "crack_n.webp", scale = 0.42, bump = 1.5, gloss = 0.34, puddles = 1.0, tint = Color(0.40, 0.385, 0.38)}, wall = {albedo_tex = "rock.webp", normal_tex = "rock_n.webp", scale = 0.50, bump = 1.35, gloss = 0.16, tint = Color(0.42, 0.39, 0.36)}, flesh = {albedo_tex = "flesh.webp", normal_tex = "flesh_n.webp", scale = 1.6, bump = 1.3, gloss = 0.92, tint = Color(0.30, 0.31, 0.31), glow_through = 0.2}, cloth = {albedo_tex = "cloth.webp", normal_tex = "cloth_n.webp", scale = 1.0, bump = 0.8, gloss = 0.03, torn = 0.38, tint = Color(0.42, 0.42, 0.42)},
		metal = {albedo_tex = "rock.webp", normal_tex = "rock_n.webp", scale = 1.3, bump = 0.7, gloss = 0.60, tint = Color(0.11, 0.09, 0.08)}, wax = {albedo_tex = "rock.webp", normal_tex = "rock_n.webp", scale = 2.0, bump = 0.2, gloss = 0.5, tint = Color(0.80, 0.66, 0.46), tex_mix = 0.15, glow_through = 1.3}, bone = {albedo_tex = "rock.webp", normal_tex = "rock_n.webp", scale = 3.0, bump = 0.6, gloss = 0.28, tint = Color(0.62, 0.53, 0.40), tex_mix = 0.55}}
	for i in m.mesh.get_surface_count():
		var nm: String = m.mesh.surface_get_material(i).resource_name
		var sm := ShaderMaterial.new()
		sm.shader = load("res://shaders/stone.gdshader")
		sm.set_shader_parameter("noise_tex", noise)
		sm.set_shader_parameter("moon_map", load("res://art/lm_moon.png"))
		sm.set_shader_parameter("fire_map", load("res://art/lm_fire.png"))
		var d: Dictionary = S[nm]
		for k in d:
			var x = d[k]
			sm.set_shader_parameter(k, L.call(x) if x is String else Vector3(x.r, x.g, x.b) if x is Color else x)
		m.set_surface_override_material(i, sm)
		stone.append(sm)
	var fm := ShaderMaterial.new()
	fm.shader = load("res://shaders/flame.gdshader")
	fm.set_shader_parameter("noise_tex", noise)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = QuadMesh.new()
	var F: Array = room.flames
	var B: Array = room.braziers
	mm.instance_count = F.size() + B.size() * 6
	var n := 0
	for f in F:
		mm.set_instance_transform(n, Transform3D(Basis.from_scale(Vector3(0.115, 0.21 * f[3], 1)), Vector3(f[0], f[1], f[2])))
		n += 1
	for b in B:
		for i in 6:
			var a := i * 1.05
			var r := 0.0 if i == 0 else 0.17
			mm.set_instance_transform(n, Transform3D(Basis.from_scale(Vector3(0.62 if i == 0 else 0.44, 1.35 if i == 0 else 0.85, 1)), Vector3(b[0] + cos(a) * r, b[1], b[2] + sin(a) * r)))
			n += 1
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = fm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-13, -1, -11), Vector3(26, 7, 21))
	crypt_root.add_child(mi)
	# moonlight you can see in the air
	var sh := ShaderMaterial.new()
	sh.shader = load("res://shaders/shaft.gdshader")
	sh.set_shader_parameter("noise_tex", noise)
	var dir := Vector3(0.418, 0.837, -0.351).normalized()
	for s in [[Vector3(2.6, 0, -2.0), 2.6, 1.0], [Vector3(3.4, 0, -3.2), 2.2, 0.8], [Vector3(1.6, 0, -1.2), 1.7, 0.7], [Vector3(-8.4, 0, 4.2), 1.1, 0.7], [Vector3(-2.6, 0, 7.0), 0.9, 0.6]]:
		for k in 2:
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			var side := dir.cross(Vector3(0, 0, 1) if k == 0 else Vector3(1, 0, 0.4)).normalized()
			for q in [[-1, 0], [1, 0], [1, 1], [-1, 0], [1, 1], [-1, 1]]:
				st.set_uv(Vector2(q[0] * 0.5 + 0.5, q[1]))
				st.add_vertex(s[0] + side * q[0] * s[1] * (1.15 - 0.15 * q[1]) + dir * q[1] * 6.6)
			var x := MeshInstance3D.new()
			x.mesh = st.commit()
			var sm: ShaderMaterial = sh.duplicate()
			sm.set_shader_parameter("strength", 0.085 * s[2])
			x.material_override = sm
			x.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			crypt_root.add_child(x)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(0.62, 0.74, 1.0)
	sun.light_energy = 0.95
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 40
	sun.shadow_bias = 0.04
	sun.shadow_normal_bias = 1.2
	sun.light_angular_distance = 0.0
	sun.shadow_blur = 1.4
	crypt_root.add_child(sun)
	sun.look_at_from_position(dir * 10, Vector3.ZERO)
	var we := WorldEnvironment.new()
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.004, 0.004, 0.007)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_energy = 0
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.35
	env.tonemap_white = 6.0
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_strength = 1.0
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.15
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	for i in 7:
		env.set_glow_level(i, [0.0, 0.6, 0.9, 1.0, 0.7, 0.3, 0.0][i])
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.10
	env.adjustment_saturation = 1.08
	we.environment = env
	crypt_root.add_child(we)
	# dust hanging in the light, and embers over the braziers
	for q in [[Vector3(0, 2.4, 0), Vector3(11, 2.2, 9), 150, Color(0.42, 0.50, 0.66), 0.013, 9.0, 0.02], [Vector3(B[0][0], 1.4, B[0][2]), Vector3(0.25, 0.1, 0.25), 16, Color(1.0, 0.42, 0.10) * 5.0, 0.016, 2.6, 0.9], [Vector3(B[1][0], 1.4, B[1][2]), Vector3(0.25, 0.1, 0.25), 16, Color(1.0, 0.42, 0.10) * 5.0, 0.016, 2.6, 0.9], [Vector3(B[2][0], 1.4, B[2][2]), Vector3(0.25, 0.1, 0.25), 16, Color(1.0, 0.42, 0.10) * 5.0, 0.016, 2.6, 0.9], [Vector3(B[3][0], 1.4, B[3][2]), Vector3(0.25, 0.1, 0.25), 16, Color(1.0, 0.42, 0.10) * 5.0, 0.016, 2.6, 0.9]]:
		var p := GPUParticles3D.new()
		p.amount = q[2]
		p.lifetime = q[5]
		p.preprocess = q[5]
		var pm := ParticleProcessMaterial.new()
		pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
		pm.emission_box_extents = q[1]
		pm.gravity = Vector3.ZERO
		pm.direction = Vector3.UP
		pm.spread = 30
		pm.initial_velocity_min = q[6] * 0.5
		pm.initial_velocity_max = q[6]
		pm.turbulence_enabled = true
		pm.turbulence_noise_strength = 0.35
		pm.turbulence_noise_scale = 2.0
		pm.scale_min = q[4] * 0.5
		pm.scale_max = q[4]
		p.process_material = pm
		var ms := QuadMesh.new()
		ms.size = Vector2(2, 2)
		var pmt := StandardMaterial3D.new()
		pmt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		pmt.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		pmt.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		pmt.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		pmt.billboard_keep_scale = true
		pmt.albedo_texture = load("res://art/spark.png")
		pmt.albedo_color = q[3]
		ms.material = pmt
		p.draw_pass_1 = ms
		p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		crypt_root.add_child(p)
		p.position = q[0]
func rock_mesh() -> ArrayMesh:
	var s := SphereMesh.new()
	s.radius = 0.09
	s.height = 0.18
	s.radial_segments = 14
	s.rings = 8
	var a := s.get_mesh_arrays()
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var pl := []
	for i in 12:
		pl.append(Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized())
	for i in v.size():
		var d := v[i].normalized()
		var m := 0.55
		for p: Vector3 in pl:
			m = maxf(m, d.dot(p))
		v[i] = d * 0.088 / m
	a[Mesh.ARRAY_VERTEX] = v
	var st := SurfaceTool.new()
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	st.create_from(am, 0)
	st.generate_normals()
	return st.commit()
func terrain_relief_enabled()->bool:
	return campaign and is_instance_valid(greyhaven_world) and bool(greyhaven_world.get("surface_relief_active"))

func ground(x: float, z: float) -> float:
	if campaign:
		return greyhaven_world.ground_height(x,z) if is_instance_valid(greyhaven_world) else 0.0
	var y := 0.0
	var i := 1
	for s in [[4.1, 2.0], [3.4, 1.6], [2.7, 1.2]]:
		if absf(x) < s[0] and absf(z + 7.0) < s[1]:
			y = 0.17 * i
		i += 1
	return y
func keep_in(b: Node3D, r: float) -> void:
	var p := b.position
	var B: Array = room.bounds
	p.x = clampf(p.x, B[0] + 0.5 + r, B[2] - 0.5 - r)
	p.z = clampf(p.z, B[1] + 0.5 + r, B[3] - 0.3 - r)
	for s in room.solid:
		if s.k == "c":
			var d := Vector2(p.x - s.x, p.z - s.z)
			var l := d.length()
			var m: float = s.r + r
			if l < m:
				d = d * (m / l) if l > 0.001 else Vector2(m, 0)
				p.x = s.x + d.x
				p.z = s.z + d.y
		else:
			var dx: float = p.x - s.x
			var dz: float = p.z - s.z
			var ox: float = s.w / 2 + r - absf(dx)
			var oz: float = s.d / 2 + r - absf(dz)
			if ox > 0 and oz > 0:
				if ox < oz:
					p.x += ox * (1.0 if dx >= 0 else -1.0)
				else:
					p.z += oz * (1.0 if dz >= 0 else -1.0)
	p.x = clampf(p.x, B[0] + 0.5 + r, B[2] - 0.5 - r)
	p.z = clampf(p.z, B[1] + 0.5 + r, B[3] - 0.3 - r)
	b.position = p
func crowd(e: Enemy) -> void:
	for o in enemies:
		if o == e or not o.alive or o.state == "air" or o.state == "rise":
			continue
		var x := e.position.x - o.position.x
		var z := e.position.z - o.position.z
		var m := e.rad() + o.rad() + 0.08
		var q := x * x + z * z
		if q < m * m and q > 0.0001:
			var l := sqrt(q)
			var k := (m - l) * 0.28
			e.position.x += x / l * k
			e.position.z += z / l * k


# Outdoor pursuit on the exact same collision data as movement. Routes are
# amortized per enemy, and a clear direct path takes precedence.
func build_navigation() -> void:
	# Clear previously occupied cells, not just set newly occupied cells.
	# Liberation opens both physical shortcut colliders and actual routes.
	nav_grid.clear()
	var bounds: Array = room.bounds
	var origin := Vector2i(floori(bounds[0]), floori(bounds[1]))
	var extent := Vector2i(ceili(bounds[2] - bounds[0]) + 1, ceili(bounds[3] - bounds[1]) + 1)
	nav_grid.region = Rect2i(origin, extent)
	nav_grid.cell_size = Vector2.ONE * nav_step
	nav_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	nav_grid.update()
	for x in range(origin.x, origin.x + extent.x):
		for z in range(origin.y, origin.y + extent.y):
			if x <= bounds[0] or x >= bounds[2] or z <= bounds[1] or z >= bounds[3] or blocked(Vector3(x, 0, z)):
				nav_grid.set_point_solid(Vector2i(x, z))

func clear_attack_line(from: Vector3, target: Vector3, margin := 0.12) -> bool:
	if not campaign:
		return true
	var a := Vector2(from.x, from.z)
	var b := Vector2(target.x, target.z)
	var delta := b - a
	var length_sq := delta.length_squared()
	var low := a.min(b)
	var high := a.max(b)
	# Exact segment/circle and slab/box tests, not per-metre samples. This
	# prevents thin-wall tunnelling and bounds cost to one pass over solids.
	for solid in room.solid:
		var center := Vector2(solid.x, solid.z)
		var extent := Vector2.ONE * (float(solid.r) + margin) if solid.k == "c" else Vector2(float(solid.w), float(solid.d)) * 0.5 + Vector2.ONE * margin
		var lo := center - extent
		var hi := center + extent
		if high.x < lo.x or low.x > hi.x or high.y < lo.y or low.y > hi.y:
			continue
		if solid.k == "c":
			var t := clampf((center - a).dot(delta) / length_sq, 0, 1) if length_sq > 0.00001 else 0.0
			if (a + delta * t).distance_squared_to(center) <= extent.x * extent.x:
				return false
		elif segment_hits_box(a, delta, lo, hi):
			return false
	return true

func segment_hits_box(a: Vector2, delta: Vector2, lo: Vector2, hi: Vector2) -> bool:
	var start := 0.0
	var end := 1.0
	for axis in 2:
		if absf(delta[axis]) < 0.00001:
			if a[axis] < lo[axis] or a[axis] > hi[axis]:
				return false
		else:
			var t1 := (lo[axis] - a[axis]) / delta[axis]
			var t2 := (hi[axis] - a[axis]) / delta[axis]
			start = maxf(start, minf(t1, t2))
			end = minf(end, maxf(t1, t2))
			if start > end:
				return false
	return true

func open_nav_cell(pos: Vector3) -> Vector2i:
	var base := Vector2i(roundi(pos.x / nav_step), roundi(pos.z / nav_step))
	if nav_grid.is_in_boundsv(base) and not nav_grid.is_point_solid(base):
		return base
	for radius in range(1, 5):
		for x in range(-radius, radius + 1):
			for y in range(-radius, radius + 1):
				if maxi(absi(x), absi(y)) != radius:
					continue
				var cell := base + Vector2i(x, y)
				if nav_grid.is_in_boundsv(cell) and not nav_grid.is_point_solid(cell):
					return cell
	return base

func pursuit_direction(enemy: Enemy, target: Vector3) -> Vector3:
	var direct := target - enemy.position
	direct.y = 0.0
	if not campaign or direct.length() < 0.01 or clear_attack_line(enemy.position, target, 0.5):
		return direct.normalized()
	var id := enemy.get_instance_id()
	var goal := open_nav_cell(target)
	var start := open_nav_cell(enemy.position)
	if not nav_grid.is_in_boundsv(start) or not nav_grid.is_in_boundsv(goal):
		return direct.normalized()
	var rec: Dictionary = nav_paths.get(id, {})
	if rec.is_empty() or float(rec.get("expires", 0.0)) <= clock or rec.get("goal", goal) != goal:
		var path := nav_grid.get_point_path(start, goal, true)
		rec = {points = path, next = 1, expires = clock + 0.40, goal = goal}
		nav_paths[id] = rec
	var points: PackedVector2Array = rec.points
	var i: int = rec.next
	var flat := Vector2(enemy.position.x, enemy.position.z)
	while i < points.size() and flat.distance_to(points[i]) < 0.8:
		i += 1
	rec.next = i
	if i >= points.size():
		return direct.normalized() if clear_attack_line(enemy.position, target, 0.5) else Vector3.ZERO
	var step: Vector2 = points[i] - flat
	return Vector3(step.x, 0, step.y).normalized()

# ---------------------------------------------------------------- the fight
# Optional presentation-only audio wrappers, safe for the standalone fixtures.
func sfx(kind: String, at: Vector3, strength := 1.0, source_id := 0) -> void:
	if is_instance_valid(combat_audio):
		combat_audio.event(kind, at, strength, source_id)
func sfx_cast(school: int, at: Vector3, strength := 1.0, source_id := 0) -> void:
	if is_instance_valid(combat_audio):
		combat_audio.cast_release(school, at, strength, source_id)
func sfx_step(source_id: int, at: Vector3, cycle: float, accepted_speed: float, hostile: bool, grounded := true) -> void:
	if is_instance_valid(combat_audio):
		combat_audio.footstep(source_id, at, cycle, accepted_speed, hostile, grounded)
func reset() -> void:
	if is_instance_valid(combat_audio):
		combat_audio.reset()
	for e in enemies:
		e.on = false
		e.visible = false
	player.position = Vector3(0, 0, 7.2)
	player.yaw = PI
	player.hp = player.max_hp
	player.mana = 100
	player.dead = false
	player.fall = 0
	player.tilt.rotation = Vector3.ZERO
	player.tilt.position = Vector3.ZERO
	player.vel = Vector3.ZERO
	stop_t = 0.0
	shake_k = 0.0
	kicked = Vector3.ZERO
	end_t = 0.0
	if is_instance_valid(hud):
		hud.reset_inputs()
	# Combat reset hook is provided by the combat pass; keep this guard for isolated tests.
	if player.has_method("reset_combat"):
		player.call("reset_combat")
	else:
		player.move = ""
		player.next = 0.0
		player.dash = 0.0
		player.dash_cd = 0.0
		player.meteor_cd = 0.0
		player.charging = false
		player.charge = 0.0
		player.safe = 0.0
	player.pose.last = [] as Array[Quaternion]
	view = player.position
	kills = 0
	wave = 0
	wait = 2.2
func begin(at := 0) -> void:
	# Menu Continue passes stage+1; zero is an explicitly fresh campaign.
	begin_campaign(maxi(0, at - 1) if at > 0 else 0, at == 0)

func show_greyhaven() -> void:
	if crypt_root.get_parent() == self:
		remove_child(crypt_root)
	if not is_instance_valid(greyhaven_world):
		# Runtime load lets the independent environment team supply this script
		# without preventing the pre-existing crypt diagnostic from importing.
		var world_script: Script = load("res://scripts/greyhaven_world.gd")
		assert(world_script != null, "Greyhaven environment script missing")
		greyhaven_world = world_script.new()
		greyhaven_world.name = "Greyhaven"
		add_child(greyhaven_world)
		greyhaven_room = greyhaven_world.call("build", self)
		room = greyhaven_room
		build_navigation()
		hub_points = greyhaven_world.get("hub_points")
	elif greyhaven_world.get_parent() != self:
		add_child(greyhaven_world)
		room = greyhaven_room
	# The environment supplies its own directional light and world environment.
	env = greyhaven_world.get("env")
	cam.far = 160.0
	dist = 18.0
	if greyhaven_world.has_method("set_quality"):
		greyhaven_world.call("set_quality", quality)
	update_world_rendering(true)

func show_crypt() -> void:
	# Explicitly stop decorative residents before detaching the outdoor root.
	# A detached Node3D can retain its local visible flag; neither that flag
	# nor active locomotion should survive a move to the chapel crypt.
	sync_recovery_residents(false)
	if is_instance_valid(greyhaven_world) and greyhaven_world.get_parent() == self:
		remove_child(greyhaven_world)
	if crypt_root.get_parent() != self:
		add_child(crypt_root)
	room = crypt_room
	env = crypt_env
	cam.far = 70.0
	dist = 17.0
	update_world_rendering(false)

func is_outdoor() -> bool:
	return campaign

func greyhaven_r2_readability() -> float:
	if not campaign or not is_instance_valid(greyhaven_world):return 0.0
	if bool(greyhaven_world.get("lighting_r3_active")):return 1.7
	return 1.0 if bool(greyhaven_world.get("lighting_r2_active")) else 0.0

func reduced_flash_enabled() -> bool:
	return bool(save.get("reduced_flash", false))

func update_world_rendering(outside: bool) -> void:
	# The crypt's tight vignette was hiding the actual outer village and
	# landmark geometry. Preserve it indoors; outdoors use a softer edge.
	if is_instance_valid(veil_material):
		veil_material.set_shader_parameter("edge_start", 0.30 if outside else 0.16)
		veil_material.set_shader_parameter("edge_end", 0.88 if outside else 0.62)
		veil_material.set_shader_parameter("edge_strength", 0.32 if outside else 0.86)
	if not is_instance_valid(player):
		return
	var read_fill := greyhaven_r2_readability() if outside else 0.0
	for e in enemies:
		if e.mesh.material_override is ShaderMaterial:
			e.mesh.set_instance_shader_parameter("outdoor", outside)
			if e.mesh.material_override.shader.resource_path == "res://shaders/body.gdshader":
				e.mesh.set_instance_shader_parameter("greyhaven_readability", read_fill)
	if player.mesh.material_override is ShaderMaterial:
		player.mesh.set_instance_shader_parameter("outdoor", outside)
		if player.mesh.material_override.shader.resource_path == "res://shaders/body.gdshader":
			player.mesh.set_instance_shader_parameter("greyhaven_readability", read_fill)
	if player.steel.material_override is ShaderMaterial:
		player.steel.set_instance_shader_parameter("outdoor", outside)
	if fx.has_method("update_floor_bounds"):
		fx.call("update_floor_bounds", room.bounds)
	if magic.has_method("update_floor_bounds"):
		magic.call("update_floor_bounds", room.bounds)

func apply_greyhaven_state(value: bool) -> void:
	var changed := bool(greyhaven_world.get("is_liberated")) != value
	greyhaven_world.call("set_liberated", value)
	sync_residents(value)
	if changed:
		nav_paths.clear()
		build_navigation()

func sync_residents(value: bool) -> void:
	# Actual civilian meshes are optional only until their separate asset gate.
	# Do not draw enemy models, armoured clones or fake name-only people.
	if value and residents.is_empty():
		var roles := {
			innkeeper = {model="GreyhavenInnkeeper",offset=Vector3(-1.0,0,-.35),yaw=0.0},
			blacksmith = {model="GreyhavenBlacksmith",offset=Vector3(-.3,0,.4),yaw=PI/2.0},
			merchant = {model="GreyhavenMerchant",offset=Vector3(-.6,0,.55),yaw=PI/2.0},
		}
		for id in roles:
			var spec: Dictionary = roles[id]
			if not ResourceLoader.exists("res://art/%s.glb" % spec.model):
				continue
			var npc := GreyhavenResident.new()
			npc.name = String(id).capitalize()
			greyhaven_world.add_child(npc)
			npc.make(self,String(id),String(spec.model),hub_points[id],spec.offset,spec.yaw)
			residents[id] = npc
	for npc in residents.values():
		npc.set_active(value)
	sync_recovery_residents(value)

func sync_recovery_residents(value: bool) -> void:
	# Independent presentation registry. No hub service or quest identity.
	if value and recovery_residents.is_empty():
		var manifest: Dictionary = greyhaven_world.recovery_specs
		for spec in manifest.get("people", []):
			var actor := GreyhavenRecoveryResident.new()
			actor.name = String(spec.id)
			greyhaven_world.add_child(actor)
			if actor.make(self,spec):
				recovery_residents[spec.id] = actor
			else:
				actor.queue_free()
	for actor in recovery_residents.values():
		actor.set_active(value)

func resident_label_position(id: String) -> Vector3:
	var npc: Variant = residents.get(id)
	if is_instance_valid(npc) and npc.visible:
		return npc.global_position + Vector3.UP * 1.95
	return hub_points[id] + Vector3.UP * 1.5

func begin_campaign(checkpoint := 0, fresh := false) -> void:
	campaign = true
	show_greyhaven()
	fx.clear()
	magic.clear()
	reset()
	siege.start(checkpoint)
	nav_paths.clear()
	apply_greyhaven_state(siege.phase == "liberated")
	kills = siege.total_defeated
	player.position = siege.checkpoint_location()
	player.position.y = ground(player.position.x, player.position.z)
	player.yaw = PI
	keep_in(player, 0.4)
	player.position.y = ground(player.position.x,player.position.z)
	view = player.position
	hub_contact = ""
	hub_contact_cooldown = 0.0
	mode = "play"
	if fresh:
		save.erase("greyhaven_contacts")
		save.erase("greyhaven")
	if siege.phase == "liberated":
		hud.say("Greyhaven", "A place to rest, recover, and begin again.", 3.0)
	elif siege.stage == 0:
		hud.say("The Forsaken Valley", "You awaken in a field. Smoke rises over Greyhaven.", 4.0)
	else:
		hud.say(siege.title(), siege.objective(), 3.0)
	checkpoint_campaign()

func checkpoint_campaign() -> void:
	if not campaign or not save_write_enabled or pilot:
		return
	save.greyhaven = siege.checkpoint_data()
	write_save()

func begin_crypt(at := 0) -> void:
	campaign = false
	show_crypt()
	fx.clear()
	magic.clear()
	reset()
	wave = maxi(0, at - 1)
	mode = "play"
	hud.say("The Chapel Crypt", "Something under the altar has been feeding")
func fallen() -> void:
	end_t = 3.4
	hud.say("You have fallen", "Return to the last secured sector" if campaign else "The crypt keeps what it kills", 3.2, "danger")
func killed(e: Enemy) -> void:
	if not campaign:
		kills += 1
		return
	if player.dead:
		return
	var outcome := siege.defeat(e.get_instance_id())
	if outcome == "":
		return
	kills = siege.total_defeated
	match outcome:
		"reinforcing":
			hud.say("More attackers", siege.objective(), 2.4)
		"checkpoint":
			player.hp = minf(player.max_hp, player.hp + 40)
			player.mana = minf(100.0, player.mana + 25)
			checkpoint_campaign()
			hud.say("Sector secured", siege.objective(), 2.8)
		"liberated":
			player.hp = player.max_hp
			player.mana = 100
			apply_greyhaven_state(true)
			checkpoint_campaign()
			hud.say("Greyhaven liberated", "The survivors can return. The tavern is safe.", 5.0)

func siege_tick(dt: float) -> void:
	if siege.phase == "liberated":
		for npc in residents.values():
			if npc.visible and npc.position.distance_to(player.position)<42.0:
				npc.tick_resident(dt)
		for actor in recovery_residents.values():
			if actor.visible and actor.position.distance_to(player.position)<GreyhavenRecoveryResident.POSE_DISTANCE:
				actor.tick_recovery(dt)
		hub_contact_cooldown = maxf(0.0, hub_contact_cooldown - dt)
		hub_contact = near_hub_contact()
		return
	if siege.at_trigger(player.position) or siege.reinforcement_ready(dt, player.position):
		spawn_siege_group()

func spawn_siege_group() -> void:
	if siege_spawning:
		return
	var kinds: Array = siege.prepare_group()
	if kinds.is_empty():
		return
	siege_spawning = true
	var selected: Array[Enemy] = []
	# Select all pool members before changing world state; no partial group or
	# silent count loss if the asset pool changes during later development.
	for kind in kinds:
		var choice: Enemy = null
		for e in enemies:
			if e.kind == kind and not e.on and not selected.has(e):
				choice = e
				break
		if choice == null:
			for e in enemies:
				if e.kind == kind and e.state.begins_with("dead") and not selected.has(e):
					choice = e
					break
		if choice == null:
			push_error("Greyhaven: exhausted enemy pool for " + str(kind))
			siege.cancel_pending()
			siege_spawning = false
			return
		selected.append(choice)
	var ids: Array = []
	var positions: Array[Vector3] = []
	var center: Vector3 = siege.location()
	for i in selected.size():
		var at := siege_spawn_point(center, i, selected.size(), positions)
		positions.append(at)
		ids.append(selected[i].get_instance_id())
	if not siege.register_group(ids):
		push_error("Greyhaven: duplicate ids or incomplete registration")
		siege.cancel_pending()
		siege_spawning = false
		return
	for i in selected.size():
		# Visual arrival starts after the existing stagger. Walking creatures
		# approach along a collision-validated alley/road; Hollow claws up from
		# the actual ground point. Attack clocks begin only once fully active.
		var mode := "hollow" if selected[i].kind == "AshenHollow" else "walk"
		var origin := positions[i] if mode == "hollow" else siege_entrance_origin(positions[i],center)
		selected[i].spawn(positions[i],0.10+0.24*i,{mode=mode,origin=origin})
	siege_spawning = false
	hud.say(siege.title(), siege.objective(), 2.4)

func siege_spawn_point(center: Vector3, index: int, count: int, existing: Array[Vector3]) -> Vector3:
	var base := TAU * float(index) / maxf(1.0, float(count))
	var bounds: Array = room.bounds
	for offset in 18:
		var a := base + 0.34 * offset
		var radius := (3.5 if count <= 4 else 4.8) + floorf(float(offset) / 6.0) * 0.8
		var p := center + Vector3(cos(a), 0, sin(a)) * radius
		if p.x < bounds[0] + 1 or p.x > bounds[2] - 1 or p.z < bounds[1] + 1 or p.z > bounds[3] - 1:
			continue
		if blocked(p) or p.distance_to(player.position) < 2.3:
			continue
		if existing.any(func(other): return other.distance_to(p) < 1.1):
			continue
		return p
	# A valid environment keeps every encounter center clear. Test coverage
	# checks all deterministic locations; this fallback is a last resort.
	return center + Vector3(cos(base), 0, sin(base)) * 1.5

func siege_entrance_origin(target: Vector3, center: Vector3) -> Vector3:
	var outward := (target-center).normalized()
	if outward.length_squared()<.01:
		outward = Vector3.BACK
	# Prefer approaching from beyond the encounter ring, toward the open
	# street. Never invent a doorway inside an actual building/collision.
	for length in [2.6,1.9,1.25]:
		for offset in [0.0,.42,-.42,.85,-.85,1.35,-1.35,PI]:
			var p: Vector3 = target + outward.rotated(Vector3.UP,float(offset))*float(length)
			if p.distance_to(player.position)<2.5 or point_blocked(p,.55):
				continue
			if clear_attack_line(p,target,.55):
				return p
	return target

func near_hub_contact() -> String:
	if not campaign or siege.phase != "liberated" or player.dead:
		return ""
	var nearest := ""
	var distance := 3.2
	for id in hub_points:
		var point: Vector3 = hub_points[id]
		var npc: Variant = residents.get(id)
		if is_instance_valid(npc) and npc.visible:
			point = npc.global_position
		var d := point.distance_to(player.position)
		if d < distance:
			nearest = str(id)
			distance = d
	return nearest

func interact_contact() -> void:
	var id := near_hub_contact()
	if id == "" or hub_contact_cooldown > 0:
		return
	hub_contact_cooldown = 1.5
	# Provisional dialogue for existing approved village services. Trading and
	# equipment progression are not simulated before an inventory exists.
	var contacts: Dictionary = save.get("greyhaven_contacts", {})
	contacts[id] = true
	save.greyhaven_contacts = contacts
	match id:
		"innkeeper":
			player.hp = player.max_hp
			player.mana = 100
			hud.say("Innkeeper", "Rest here. You're safe for now.", 3.5, "dialogue")
		"blacksmith":
			hud.say("Blacksmith", "The forge will burn again. Our tools need recovering.", 3.5, "dialogue")
		"merchant":
			hud.say("Merchant", "We survived. When supplies arrive, I'll set up again.", 3.5, "dialogue")
		"well":
			hud.say("Greyhaven Well", "The smoke is lifting. A quiet place to catch your breath.", 3.5, "dialogue")
	checkpoint_campaign()

func call_up(k: String, delay: float, at = null) -> void:
	for e in enemies:
		if not e.on and e.kind == k:
			var p: Vector3 = at if at != null else spot()
			e.spawn(p, delay)
			return
func spot() -> Vector3:
	for i in 30:
		var a := randf() * TAU
		var p := player.position + Vector3(cos(a), 0, sin(a)) * randf_range(5, 10)
		if absf(p.x) < 10.5 and p.z > -8.6 and p.z < 7.6 and not blocked(p):
			return p
	return Vector3(randf_range(-4, 4), 0, randf_range(-3, 4))
func blocked(p: Vector3) -> bool:
	return point_blocked(p, 0.5)

func point_blocked(p: Vector3, margin: float) -> bool:
	for s in room.solid:
		if s.k == "c" and Vector2(p.x - s.x, p.z - s.z).length() < s.r + margin or s.k == "b" and absf(p.x - s.x) < s.w / 2 + margin and absf(p.z - s.z) < s.d / 2 + margin:
			return true
	return false
func waves(dt: float) -> void:
	if enemies.any(func(e): return e.on and e.state != "dead"):
		return
	wait -= dt
	if wait > 0:
		return
	wave += 1
	wait = 2.0
	if not pilot:
		save.wave = wave
		save.best = maxi(int(save.get("best", 0)), wave)
		write_save()
	if wave > 1:
		player.hp = minf(player.max_hp, player.hp + 45)
		hud.say(["", "They heard that", "Something heavier", "All of them"][mini(wave - 1, 3)], "", 1.8)
	for i in mini(6 + wave * 4, 22):
		call_up(["HuskMan", "HuskWoman", "HuskOld"].pick_random(), i * 0.12)
	if wave > 1:
		for i in mini(wave - 1, 3):
			call_up("Burst", 0.6 + i * 0.5)
	if wave > 2:
		call_up("Crusher", 1.4)
		if wave > 4:
			call_up("Crusher", 2.4)
## Controller input belongs to menus without pausing game simulation.
## After close, do not convert an already held Select/Back or stick into combat.
func controller_ui_captures() -> bool:
	return mode != "play" or (is_instance_valid(character_sheet) and character_sheet.opened) or (is_instance_valid(mastery_menu) and mastery_menu.opened) or controller_menu_release > 0.0 or controller_menu_requires_neutral

func controller_menu_changed(opened: bool) -> void:
	if is_instance_valid(hud) and hud.has_method("cancel_controller_for_menu"):
		hud.call("cancel_controller_for_menu")
	if not opened:
		controller_menu_release = 0.18
		controller_menu_requires_neutral = true

func controller_menu_tick(dt: float) -> void:
	controller_menu_release = maxf(0.0, controller_menu_release - dt)
	if not controller_menu_requires_neutral or controller_menu_release > 0.0:
		return
	for device in Input.get_connected_joypads():
		for button in [JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_X, JOY_BUTTON_Y, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_LEFT_SHOULDER, JOY_BUTTON_RIGHT_SHOULDER]:
			if Input.is_joy_button_pressed(device, button):
				return
		if absf(Input.get_joy_axis(device, JOY_AXIS_LEFT_X)) > 0.18 or absf(Input.get_joy_axis(device, JOY_AXIS_LEFT_Y)) > 0.18 or Input.get_joy_axis(device, JOY_AXIS_TRIGGER_RIGHT) > 0.4:
			return
	controller_menu_requires_neutral = false

func ui_blocks_attack() -> bool:
	for panel in [character_sheet, mastery_menu]:
		if is_instance_valid(panel) and panel.has_method("blocks_mouse_attack") and panel.call("blocks_mouse_attack"):
			return true
	return false

func ui_blocks_touch(at: Vector2) -> bool:
	for panel in [character_sheet, mastery_menu]:
		if is_instance_valid(panel) and panel.has_method("blocks_touch") and panel.call("blocks_touch", at):
			return true
	return false

func move() -> Vector2:
	return auto if pilot else hud.move()
## Towards the nearest enemy in reach, or the way you are walking.
func aim(r: float) -> Vector3:
	var m := move()
	var f := Vector3(m.x, 0, m.y).normalized() if m.length() > 0.2 else Vector3(sin(player.yaw), 0, cos(player.yaw))
	var best := -9.0
	var out := f
	for e in enemies:
		if not e.alive or (e.state == "rise" and e.time < 0) or (campaign and not clear_attack_line(player.position, e.position)):
			continue
		var d := e.position - player.position
		d.y = 0
		var l := d.length()
		if l > r or l < 0.01:
			continue
		var s := d.normalized().dot(f) * 0.9 - l / r
		if s > best:
			best = s
			out = d.normalized()
	return out
func target(a: Vector3, r: float) -> Vector3:
	var best := 0.0
	var out := player.position + a * r
	for e in enemies:
		if not e.alive or (e.state == "rise" and e.time < 0) or (campaign and not clear_attack_line(player.position, e.position)):
			continue
		var d := e.position - player.position
		if d.length() > 12:
			continue
		var n := 0.0
		for o in enemies:
			if o.alive and o.position.distance_to(e.position) < 3.2:
				n += 1.0
		n -= d.length() * 0.05
		if n > best:
			best = n
			out = e.position + e.vel * 0.3
	return out
func write_save() -> void:
	if not save_write_enabled or pilot:
		return
	save.element = player.el
	save.vessel_appearance = player.appearance_id if not player.is_armoured() else Player.STARTING_APPEARANCE
	# Never truncate the working save before the new payload was written.
	var temporary := save_path + ".tmp"
	var f := FileAccess.open(temporary, FileAccess.WRITE)
	if not f:
		push_warning("Could not create Greyhaven checkpoint file")
		return
	f.store_string(JSON.stringify(save))
	f.flush()
	f.close()
	var result := DirAccess.rename_absolute(
		ProjectSettings.globalize_path(temporary),
		ProjectSettings.globalize_path(save_path)
	)
	if result != OK:
		push_warning("Checkpoint replacement failed: " + error_string(result))

func load_save() -> void:
	if FileAccess.file_exists(save_path):
		var j = JSON.parse_string(FileAccess.get_file_as_string(save_path))
		if j is Dictionary:
			save = j
	shaking = save.get("shake", true)
	player.apply_starting_appearance(save.get("vessel_appearance", Player.STARTING_APPEARANCE))
	player.choose(int(save.get("element", 0)))
## A small push of the view in the direction of a blow.
func kick(d: Vector3, k: float) -> void:
	if shaking:
		kicked += d * k
func shake(k: float) -> void:
	if not shaking:
		return
	shake_k = minf(1.3, shake_k + k)
func stop(t: float) -> void:
	stop_t = t
func _process(dt: float) -> void:
	if not pilot:
		advance(minf(dt, 0.05), dt)
func advance(dt: float, real: float) -> void:
	controller_menu_tick(real)
	if is_instance_valid(combat_audio):
		combat_audio.sync_game()
		combat_audio.tick(real)
	clock += dt
	if mode == "play":
		tune(real)
	if stop_t > 0:
		stop_t -= dt
		dt *= 0.06
	if mode == "play":
		if hud.holding() and not pilot:
			player.attack()
		if not player.dead:
			if campaign:
				siege_tick(dt)
			else:
				waves(dt)
		if player.dead:
			end_t -= dt
			if end_t < 0:
				if campaign:
					begin_campaign(siege.stage)
				else:
					begin_crypt(int(save.get("wave", 0)))
	player.tick(dt)
	for e in enemies:
		if e.on:
			e.tick(dt)
	magic.tick(dt)
	fx.tick(dt)
	camera(dt)
func camera(dt: float) -> void:
	var p := player.position + Vector3(player.vel.x, 0, player.vel.z) * 0.22
	if campaign:
		var bounds: Array = room.bounds
		p.x = clampf(p.x, bounds[0] + 4, bounds[2] - 4)
		p.z = clampf(p.z, bounds[1] + 5, bounds[3] - 5)
	else:
		p.x = clampf(p.x, -6.5, 6.5)
		p.z = clampf(p.z, -5.2, 5.6)
	view = view.lerp(p, 1.0 - exp(-dt * 6.0))
	shake_k = maxf(0, shake_k - dt * 2.4)
	var s := shake_k * shake_k * 0.34
	kicked *= exp(-dt * 12.0)
	var o := Vector3(sin(clock * 61) * s, sin(clock * 47 + 1) * s, 0) + kicked
	var asp := get_viewport().get_visible_rect().size
	var d := dist * (1.0 if asp.x / asp.y < 1.6 else 0.90)
	cam.position = view + Vector3(0, 0.9, 0) + Vector3(0, sin(PITCH), cos(PITCH)) * d + o
	cam.rotation = Vector3(-PITCH, 0, sin(clock * 39) * s * 0.05)
	var c := cam.global_transform.affine_inverse() * (player.position + Vector3(0, 1.0, 0))
	for m in stone:
		m.set_shader_parameter("cut", Vector4(c.x, c.y, c.z, 2.4))
	if campaign and is_instance_valid(greyhaven_world) and greyhaven_world.has_method("update_camera_occlusion"):
		greyhaven_world.call("update_camera_occlusion",cam.global_position,player.position,dt)

# ---------------------------------------------------------------- keeping it smooth
func quality_name() -> String:
	return "Detail: " + ["Low", "Medium", "High"][quality]
func next_quality() -> void:
	quality = (quality + 1) % 3
	apply_quality()
	var f := FileAccess.open("user://quality", FileAccess.WRITE)
	f.store_string(str(quality))
func load_quality() -> int:
	return clampi(int(FileAccess.get_file_as_string("user://quality")), 0, 2) if FileAccess.file_exists("user://quality") else 2
func apply_quality() -> void:
	res = [0.60, 0.77, 1.0][quality]
	get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	get_viewport().scaling_3d_scale = res
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED if quality == 0 else Viewport.MSAA_2X
	if is_instance_valid(greyhaven_world) and greyhaven_world.has_method("set_quality"):
		greyhaven_world.call("set_quality", quality)
func tune(real: float) -> void:
	ft += (minf(real, 0.08) * 1000 - ft) * 0.05
	ftn += 1
	if ftn < 60:
		return
	ftn = 0
	var top: float = [0.60, 0.77, 1.0][quality]
	if ft > 18.6:
		res = maxf(res * 0.92, 0.5)
	elif ft < 16.9 and res < top:
		res = minf(top, res * 1.03)
	get_viewport().scaling_3d_scale = res
## Shows every effect once behind the menu, so nothing has to be prepared in the middle of a fight.
func warm() -> void:
	var at := Vector3(0, 0, 3)
	fx.burst("fire", at, 2)
	fx.burst("smoke", at, 2)
	fx.burst("spark", at, 2)
	fx.blood(at + Vector3.UP, Vector3.UP, 4, 1.0)
	fx.gib("rock", at, Vector3.UP, 1.0, fx.mats.molten)
	fx.gib("rock", at, Vector3.UP, 1.0, fx.mats.stone)
	fx.gib("SM_Chunk_Meat_A", at, Vector3.UP)
	for i in 5:
		player.choose(i)
		magic.basic(player, Vector3.FORWARD, "sweep")
		magic.basic(player, Vector3.FORWARD, "thrust")
		magic.special(player, at, Vector3.FORWARD, 0.0)
	magic.grow(at, 1.0, 0.2, Vector3.ZERO, Color.WHITE, 1.0)
	player.choose(int(save.get("element", 0)))
	for k in ["HuskMan", "HuskWoman", "HuskOld", "Burst", "Crusher", "AshenHollow"]:
		call_up(k, 0.0, at + Vector3(randf_range(-3, 3), 0, randf_range(-3, 0)))

# ---------------------------------------------------------------- pictures for checking, taken on GitHub
func snap(path: String) -> void:
	RenderingServer.render_loop_enabled = true
	await get_tree().process_frame
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_jpg(path + ".jpg", 0.93)
	print("picture ", path.get_file())
	RenderingServer.render_loop_enabled = false
func go(t: float) -> void:
	for i in int(t * 60):
		advance(1.0 / 60, 0.016)
## The same, but drawn, so particles move too.
func roll(t: float) -> void:
	RenderingServer.render_loop_enabled = true
	get_viewport().scaling_3d_scale = 0.25 # nobody looks at the frames in between
	for i in int(t * 60):
		advance(1.0 / 60, 0.016)
		await get_tree().process_frame
	get_viewport().scaling_3d_scale = 1.0
	RenderingServer.render_loop_enabled = false
func finger(i: int, at: Vector2, kind: int) -> void:
	var e: InputEvent
	if kind == 2:
		e = InputEventScreenDrag.new()
	else:
		e = InputEventScreenTouch.new()
		e.pressed = kind == 1
	e.index = i
	e.position = at
	hud._input(e)
func thumbs() -> void:
	pilot = false
	set_process(false)
	var p0 := player.position
	var b := hud.buttons()
	finger(0, hud.home(), 1)
	finger(0, hud.home() + Vector2(0, -70), 2)
	go(0.6)
	var moved := p0.z - player.position.z
	finger(1, b[0][1], 1)
	go(0.9)
	var swings := player.blow
	finger(1, b[0][1], 0)
	player.mana = 100
	player.meteor_cd = 0
	finger(2, b[1][1], 1)
	go(0.5)
	var held_ := player.charge
	finger(2, b[1][1], 0)
	var cast := player.meteor_cd > 0
	var el0 := player.el
	finger(4, b[3][1], 1)
	finger(4, b[3][1], 0)
	var swapped := player.el != el0
	finger(3, b[2][1], 1)
	var stepped := player.dash_cd > 0
	finger(3, b[2][1], 0)
	finger(0, hud.home(), 0)
	go(0.4)
	print("touch: walked %.1f m, swings %d, charge %.2f, cast %s, element changed %s, step %s, stopped %s, screen %s" % [moved, swings, held_, cast, swapped, stepped, hud.move() == Vector2.ZERO, hud.size])
	pilot = true
func shots(dir: String) -> void:
	var part := "room"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--part="):
			part = a.get_slice("=", 1)
	if part == "greyhaven":
		RenderingServer.render_loop_enabled = false
		await get_tree().create_timer(1.5).timeout
		menu.sound_settings()
		for _frame in 8:
			await get_tree().process_frame
		await snap(dir + "/greyhaven_00_sound_settings")
	if part == "room":
		await get_tree().create_timer(2.6).timeout
		await snap(dir + "/1_menu")
		menu.settings(true)
		await get_tree().create_timer(0.7).timeout
		await snap(dir + "/2_settings")
	pilot = true
	menu.visible = false
	menu.set_process(false)
	if part == "greyhaven":
		await greyhaven_shots(dir)
		get_tree().quit()
		return
	begin_crypt()
	hud.say_t = 0
	player.god = true
	go(1.2)
	if part == "room":
		await room_shots(dir)
	elif part == "moves":
		await move_shots(dir)
	else:
		await element_shots(dir, int(part))
	print("nodes ", get_tree().get_node_count(), " ribbons ", magic.ribbons.size(), " shots ", magic.shots.size(), " pool ", fx.spare.size())
	get_tree().quit()
func room_shots(dir: String) -> void:
	await snap(dir + "/3_crypt")
	player.position = Vector3(0, 0, -2.0)
	go(1.0)
	await snap(dir + "/4_altar")
	player.position = Vector3(-6.8, 0, -1.0)
	go(1.0)
	await snap(dir + "/5_tombs")
	player.position = Vector3(0.6, 0, 1.6)
	wave = 2
	wait = 0
	go(3.4)
	await snap(dir + "/6_mob")
	thumbs()
	var t0 := Time.get_ticks_usec()
	go(2.0)
	print("one step of the whole fight: %.2f ms with %d enemies" % [(Time.get_ticks_usec() - t0) / 120000.0, enemies.filter(func(e): return e.on).size()])
	dist = 6.0
	player.charging = false
	player.move = ""
	player.yaw = 0
	player.position = Vector3(0, 0, -3.6)
	go(0.6)
	await snap(dir + "/12_close")
	dist = 17.0
	var lo := 1.0
	player.god = false
	for i in 60 * 60:  # a minute of fighting by itself
		if player.dead:
			break
		var a := aim(20)
		auto = Vector2(a.x, a.z) if not enemies.any(func(e): return e.alive and e.position.distance_to(player.position) < 3.0) else Vector2(-a.z, a.x)
		player.attack()
		if i % 130 == 0:
			player.hold()
		if i % 130 == 40:
			player.release()
		if i % 400 == 390:
			player.choose(player.el + 1)
		if i % 260 == 200:
			player.step()
		advance(1.0 / 60, 0.016)
		lo = minf(lo, player.hp / player.max_hp)
	print("auto play: wave %d, %d slain, lowest health %.2f, dead %s" % [wave, kills, lo, player.dead])
	await snap(dir + "/13_later")
## The ordinary attack, the gathering, and the great one.
func element_shots(dir: String, n: int) -> void:
	for x in 1: # one element: the ordinary attack, and the great one
		player.choose(n)
		player.next = 0
		player.move = ""
		player.position = Vector3(0.6, 0, 1.6)
		for e in enemies: # a fresh crowd in front of him
			e.on = false
			e.visible = false
		for q in 13:
			call_up(["HuskMan", "HuskWoman", "HuskOld", "HuskMan", "Burst", "Crusher"][q % 6], 0.0, Vector3(0.6 + (q % 5 - 2) * 1.15, 0, -2.6 - int(q / 5.0) * 1.2))
		go(1.5)
		dist = 11.0
		player.blow = n
		player.attack()
		await roll(Staff.MOVES[player.move].hit + 0.13)
		await snap(dir + "/7_%s_basic" % Magic.NAMES[n])
		await roll(0.35)
		player.mana = 100
		player.meteor_cd = 0
		player.hold()
		await roll(0.75)
		await snap(dir + "/7_%s_charge" % Magic.NAMES[n])
		player.release()
		dist = 15.0
		await roll([1.12, 1.22, 0.78, 1.05, 1.55][n])
		await snap(dir + "/7_%s_great" % Magic.NAMES[n])
		await roll([0.12, 0.7, 0.5, 0.35, 0.55][n])
		await snap(dir + "/7_%s_great2" % Magic.NAMES[n])
		await roll(1.2)
## The staff's movement, step by step.
func move_shots(dir: String) -> void:
	player.choose(4)
	player.position = Vector3(0, 0, 3)
	go(0.5)
	for m in ["thrust", "wheel", "sweep"]: # the staff's movement, step by step
		dist = 5.5
		player.next = 0
		player.blow = ["thrust", "wheel", "sweep"].find(m) + 2
		player.attack()
		for q in 6:
			await roll(0.075)
			await snap(dir + "/8_%s_%d" % [m, q])
		go(0.6)
	dist = 17.0

## Accelerated deterministic QA capture: identical simulation ticks, only the
## last six are rendered at quarter resolution to settle actual GPU particles,
## lights and camera. snap() then draws the requested full-resolution frame.
## This changes no player-facing gameplay loop or camera.
func review_settle(seconds: float) -> void:
	var frames := maxi(1, roundi(seconds * 60.0))
	var rendered := mini(frames, 6)
	RenderingServer.render_loop_enabled = false
	for _frame in frames - rendered:
		advance(1.0 / 60.0, 0.016)
	RenderingServer.render_loop_enabled = true
	get_viewport().scaling_3d_scale = 0.25
	for _frame in rendered:
		advance(1.0 / 60.0, 0.016)
		await get_tree().process_frame
	get_viewport().scaling_3d_scale = 1.0
	RenderingServer.render_loop_enabled = false

func review_at(point: Vector3) -> void:
	player.position = point
	keep_in(player, 0.4)
	if campaign:player.position.y=ground(player.position.x,player.position.z)
	view = player.position
	hud.say_t = 0
	dist = 18.0
	await review_settle(0.45)

func review_world_points() -> Dictionary:
	var points: Dictionary = {}
	if is_instance_valid(greyhaven_world):
		var authored: Variant = greyhaven_world.get("review_points")
		if authored is Dictionary:
			for key in authored:
				var value: Variant = authored[key]
				if value is Vector3 and not blocked(value):
					points[key] = value
				elif value is Array and value.size() >= 3:
					var v := Vector3(value[0], value[1], value[2])
					if not blocked(v):
						points[key] = v
	# The exact service point is the normal gameplay approach to the tavern.
	if not points.has("tavern") and hub_points.has("innkeeper"):
		points.tavern = hub_points.innkeeper
	return points

## Actual touch attack/charge input and pose-driven native VFX, sampled at
## release/impact with the ordinary camera. Blood core remains visible with
## optional injury gore disabled; no hand-painted or offline effect overlay.
func review_spell_shot(school: int, dir: String, capture := true) -> bool:
	begin_campaign(4)
	player.god = true
	player.position = siege.location() + Vector3(0, 0, 4.0)
	view = player.position
	dist = 18.0
	await review_settle(0.75)
	player.choose(school)
	hud.say_t = 0.0
	var gore_before: bool = bool(save.get("gore", true))
	var hp_before := player.hp
	var controls := hud.buttons()
	if school == 0:
		# The held attack button uses exactly the normal touch input route.
		finger(21, controls[0][1], 1)
		finger(21, controls[0][1], 0)
	else:
		save.gore = false
		finger(22, controls[1][1], 1)
		await review_settle(0.80)
		finger(22, controls[1][1], 0)
	if player.pending_action.is_empty():
		push_error("Spell screenshot could not queue actual accepted native action")
		save.gore = gore_before
		return false
	var hit_delay: float = player.pending_action.hit
	await review_settle(hit_delay + (0.13 if school == 0 else 0.09))
	if not player.pending_action.is_empty():
		await review_settle(0.12)
	if not player.pending_action.is_empty():
		push_error("Spell screenshot did not reach pose-driven cast release")
		save.gore = gore_before
		return false
	var fire_effect: bool = magic.shots.any(func(q): return q.k == "fire") or magic.ribbons.any(func(r): return r.k == 0)
	var blood_effect: bool = magic.ribbons.any(func(r): return r.k == 1) and player.hp < hp_before - 1.0 and not save.get("gore", true)
	var accepted: bool = fire_effect if school == 0 else blood_effect
	if not accepted:
		push_error("Spell screenshot has no genuine native effect: " + Magic.NAMES[school])
		save.gore = gore_before
		return false
	hud.say_t = 0.0
	print("Actual spell review: ", Magic.NAMES[school], " shots=", magic.shots.size(), " ribbons=", magic.ribbons.size(), " gore=", save.get("gore", true), " hp=", player.hp)
	if capture:
		await snap(dir + ("/greyhaven_spell_fire_release" if school == 0 else "/greyhaven_spell_blood_gore_off_impact"))
	save.gore = gore_before
	return true

## Diagnostic scene capture only; actual quest play uses normal controls.
func greyhaven_shots(dir: String) -> void:
	begin_campaign(0, true)
	player.god = true
	await review_settle(0.6)
	await snap(dir + "/greyhaven_01_awaken")
	# Diagnostic only: close review of the actual equipped starting garment,
	# then a real simulated locomotion pose. Keep ordinary gameplay zoom fixed.
	player.yaw = 0.0
	hud.say_t = 0.0
	dist = 7.0
	await review_settle(0.45)
	await snap(dir + "/greyhaven_vessel_close")
	var start := player.position
	auto = Vector2(1.0, 0.0)
	await review_settle(0.60)
	if player.position.distance_to(start) < 0.5 or player.gait < 0.4:
		push_error("Vessel diagnostic locomotion did not move the actual model")
	await snap(dir + "/greyhaven_vessel_stride")
	auto = Vector2.ZERO
	for i in GreyhavenSiege.STAGES.size():
		begin_campaign(i)
		player.god = true
		player.position = siege.location() + Vector3(0, 0, 4.0)
		view = player.position
		await review_settle(1.8)
		await snap(dir + "/greyhaven_%02d_%s" % [i + 2, GreyhavenSiege.STAGES[i].id])
		if i == GreyhavenSiege.STAGES.size() - 1:
			for e in enemies:
				if e.kind == "AshenHollow" and e.alive and e.visible:
					dist = 9.5
					player.position = e.position + Vector3(0,0,3.0)
					keep_in(player,.4)
					view = player.position
					hud.say_t = 0
					await review_settle(.15)
					if e.state == "rise" and is_instance_valid(e.entrance_fx) and e.entrance_fx.visible:
						print("Actual Hollow world emergence: phase=",e.entrance_fx.progress," ground=",e.position.y," body_offset=",e.tilt.position.y)
						await snap(dir + "/greyhaven_hollow_emergence")
					else:
						push_error("Hollow actual staged emergence not visible at diagnostic sample")
					await review_settle(.95)
					player.position = e.position + Vector3(0,0,3.0)
					keep_in(player,.4)
					view = player.position
					await review_settle(.1)
					await snap(dir + "/greyhaven_08_hollow_review")
					break
	# Sample actual authored, collision-validated landmarks at the normal
	# gameplay camera. Occupied and liberated tavern use exactly the same
	# player/camera location to show a persistent world change, not a fake set.
	begin_campaign(0, true)
	player.god = true
	var points := review_world_points()
	for key in ["awakening", "gate", "west", "east", "tavern", "main_street", "west_lane", "east_lane", "north_lane", "blocked_west", "blocked_east", "outer_west_wall", "outer_east_wall", "north_postern"]:
		if not points.has(key):
			continue
		# Each diagnostic landmark is a fresh occupied state. Do not let
		# enemies from the prior review position follow the virtual camera.
		begin_campaign(0, true)
		player.god = true
		await review_at(points[key])
		await snap(dir + "/greyhaven_landmark_%s" % key)
	await review_spell_shot(0, dir)
	await review_spell_shot(1, dir)
	begin_campaign(GreyhavenSiege.STAGES.size())
	player.god = true
	if points.has("tavern"):
		await review_at(points.tavern)
	else:
		hud.say_t = 0
		await review_settle(0.5)
	await snap(dir + "/greyhaven_09_liberated")
	if is_instance_valid(character_sheet) and character_sheet.has_method("open_sheet"):
		character_sheet.call("open_sheet", true)
		for _frame in 8:
			await get_tree().process_frame
		await snap(dir + "/greyhaven_10_character")
		character_sheet.call("open_sheet", false)
	if is_instance_valid(mastery_menu) and mastery_menu.has_method("toggle"):
		mastery_menu.call("toggle")
		for _frame in 8:
			await get_tree().process_frame
		await snap(dir + "/greyhaven_11_mastery")
		if mastery_menu.has_method("close"):
			mastery_menu.call("close")
	# Same normal camera and physical walking points after liberation: real
	# reopened occupied shortcuts, populated hub and cohesive settlement.
	for key in ["main_street","west_lane","east_lane","north_lane","blocked_west","blocked_east","outer_west_wall","north_postern"]:
		if points.has(key):
			await review_at(points[key])
			await snap(dir + "/greyhaven_liberated_%s" % key)
	for id in ["innkeeper","blacksmith","merchant"]:
		if not residents.has(id):
			push_error("Missing real liberated resident for native QA: " + id)
			continue
		var npc: GreyhavenResident = residents[id]
		var point: Vector3 = hub_points[id] + Vector3(-2.4,0,3.2)
		if blocked(point):
			point = hub_points[id]
		await review_at(point)
		await review_settle(.75)
		print("Actual liberated resident: ",id," model=",npc.sk.get_bone_count()," bones at ",npc.position)
		await snap(dir + "/greyhaven_resident_%s" % id)
	if is_instance_valid(combat_audio):
		mode = "menu"
		combat_audio.sync_game()
		await get_tree().create_timer(0.25).timeout
		combat_audio.shutdown()
		await get_tree().create_timer(0.20).timeout

func _exit_tree() -> void:
	# Detached scene roots are deliberately retained for quick diagnostics; free
	# those that are not owned by the scene tree when the application exits.
	if is_instance_valid(crypt_root) and crypt_root.get_parent() == null:
		crypt_root.free()
	if is_instance_valid(greyhaven_world) and greyhaven_world.get_parent() == null:
		greyhaven_world.free()
