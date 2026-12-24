extends Node3D
## The game: which place you are in, who else is there, and what the camera sees.
const PITCH := 0.96
const TITLES := {greyhaven = ["Greyhaven", "Valtheria, the last week of harvest"], chapel = ["The Forsaken Chapel", "Nobody has rung this bell in three hundred years"], crypt = ["The Chapel Crypt", "“You have slept long enough.”"]}
var mode := "menu"
var player: Player
var enemies: Array[Enemy] = []
var fx: Fx
var magic: Magic
var shaking := true
var kicked := Vector3.ZERO
var save := {}
var hud: Hud
var menu: Menu
var cam := Camera3D.new()
var room: Dictionary
var world: Node3D
var land: Place            # the open country you are in, or nothing when you are in the crypt
var area := ""
var walls: Array = []      # stone raised by the staff, for as long as it stands
var sun := DirectionalLight3D.new()
var sfx: Sfx
var story: Story
var practice := false      # the crypt from the menu, with every spell
var pitch := PITCH
var eye := 1               # 0 high above, 1 closer, 2 behind his shoulder
const EYES := ["High", "Close", "Over the Shoulder"]
var turn_ := 0.0           # which way the camera faces when it follows behind him
var let_go := 9.0          # since a thumb last turned it
var near_ := 0.0           # how close something behind the camera has pushed it
var black := ColorRect.new()
var dark := 0.0
var dark_to := 0.0
var going := []
var hole := 2.4          # how wide a gap opens in whatever stands before him
var film := {}             # a camera move that has the screen for a moment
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
var env: Environment
func _ready() -> void:
	seed(7) if "--shots" in str(OS.get_cmdline_user_args()) else randomize()
	Moves.init()
	light_up()
	sfx = Sfx.new()
	add_child(sfx)
	sfx.make(self)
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
	enter("crypt")
	need({HuskMan = 9, HuskWoman = 9, HuskOld = 6, Burst = 3, Crusher = 2})
	cam.fov = 36
	cam.near = 0.5
	cam.far = 260
	add_child(cam)
	cam.make_current()
	var v := CanvasLayer.new()
	v.layer = 1
	add_child(v)
	var vm := ShaderMaterial.new()
	vm.shader = Shader.new()
	vm.shader.code = "shader_type canvas_item; void fragment() { vec2 p = UV - 0.5; COLOR = vec4(0.012, 0.006, 0.012, smoothstep(0.16, 0.62, dot(p, p) * 1.7) * 0.72); }"
	veil.material = vm
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(veil)
	var c := CanvasLayer.new()
	c.layer = 2
	add_child(c)
	hud = Hud.new()
	c.add_child(hud)
	hud.make(self)
	story = Story.new()
	add_child(story)
	story.make(self)
	var top := CanvasLayer.new()
	top.layer = 3
	add_child(top)
	black.color = Color(0.008, 0.005, 0.008, 0)
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(black)
	magic.wake(player)
	load_save()
	quality = load_quality()
	menu = Menu.new()
	menu.make(self)
	c.add_child(menu)
	apply_quality()
	reset()
	warm()
	sfx.tune("menu", -6.0)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			shots(a.get_slice("=", 1))

# ---------------------------------------------------------------- the room
func build_room() -> void:
	var m: MeshInstance3D = load("res://art/crypt.glb").instantiate().find_children("*", "MeshInstance3D", true, false)[0]
	m.get_parent().remove_child(m)
	m.owner = null
	world.add_child(m)
	m.lod_bias = 128.0
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.transform = Transform3D.IDENTITY
	var noise: Texture2D = load("res://art/noise.png")
	var L := func(n): return load("res://art/" + n)
	var S := {floor = {albedo_tex = "crack.webp", normal_tex = "crack_n.webp", scale = 0.42, bump = 1.5, gloss = 0.34, puddles = 1.0, tint = Color(0.40, 0.385, 0.38)}, wall = {albedo_tex = "rock.webp", normal_tex = "rock_n.webp", scale = 0.50, bump = 1.35, gloss = 0.16, tint = Color(0.42, 0.39, 0.36)}, flesh = {albedo_tex = "flesh.webp", normal_tex = "flesh_n.webp", scale = 1.6, bump = 1.3, gloss = 0.92, tint = Color(0.30, 0.31, 0.31), glow_through = 0.2}, cloth = {albedo_tex = "cloth.webp", normal_tex = "cloth_n.webp", scale = 1.0, bump = 0.8, gloss = 0.03, torn = 0.38, tint = Color(0.20, 0.27, 0.27)},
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
	world.add_child(mi)
	for q in [[Vector3(2.6, 0, -2.0), 2.6, 1.0], [Vector3(3.4, 0, -3.2), 2.2, 0.8], [Vector3(1.6, 0, -1.2), 1.7, 0.7], [Vector3(-8.4, 0, 4.2), 1.1, 0.7], [Vector3(-2.6, 0, 7.0), 0.9, 0.6]]:
		shaft(world, q[0], q[1], Vector3(0.418, 0.837, -0.351).normalized(), 0.085 * q[2])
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
		world.add_child(p)
		p.position = q[0]
## Light you can see in the air: two crossed sheets leaning the way the light comes.
func shaft(to: Node3D, at: Vector3, wide: float, dir: Vector3, k: float) -> void:
	for i in 2:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var side := dir.cross(Vector3(0, 0, 1) if i == 0 else Vector3(1, 0, 0.4)).normalized()
		for q in [[-1, 0], [1, 0], [1, 1], [-1, 0], [1, 1], [-1, 1]]:
			st.set_uv(Vector2(q[0] * 0.5 + 0.5, q[1]))
			st.add_vertex(at + side * q[0] * wide * (1.15 - 0.15 * q[1]) + dir * q[1] * 6.6)
		var x := MeshInstance3D.new()
		x.mesh = st.commit()
		var sm := ShaderMaterial.new()
		sm.shader = load("res://shaders/shaft.gdshader")
		sm.set_shader_parameter("noise_tex", load("res://art/noise.png"))
		sm.set_shader_parameter("strength", k)
		x.material_override = sm
		x.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		to.add_child(x)
func light_up() -> void:
	sun.light_color = Color(0.62, 0.74, 1.0)
	sun.light_energy = 0.95
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 40
	sun.shadow_bias = 0.04
	sun.shadow_normal_bias = 1.2
	sun.light_angular_distance = 0.0
	sun.shadow_blur = 1.4
	add_child(sun)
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
	env.adjustment_contrast = 1.06
	env.adjustment_saturation = 1.0
	env.adjustment_color_correction = grade()
	we.environment = env
	add_child(we)
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_light_energy = 1.0
	env.fog_sun_scatter = 0.0
	env.fog_sky_affect = 0.0
## The colour of the whole picture, the way film is graded: pure colours are pulled back, and the more so the purer they are;
## shadows lean cold, light leans to bone. Nothing on the screen can be the red of a toy any more.
func grade() -> ImageTexture3D:
	var N := 24
	var L: Array[Image] = []
	for b in N:
		var im := Image.create(N, N, false, Image.FORMAT_RGB8)
		for gr in N:
			for r in N:
				var c := Vector3(r, gr, b) / (N - 1.0)
				var y := c.dot(Vector3(0.27, 0.62, 0.11))
				var hi := maxf(c.x, maxf(c.y, c.z))
				var sat := (hi - minf(c.x, minf(c.y, c.z))) / maxf(hi, 0.001)
				var keep := 1.0 - 0.52 * pow(sat, 1.2)
				if c.y >= c.x and c.y >= c.z: # greens most of all
					keep *= 0.80
				keep = lerpf(keep, 0.92, smoothstep(0.55, 0.95, hi) * 0.8) # but fire is still fire
				c = Vector3(y, y, y).lerp(c, keep)
				c = c.lerp(c * Vector3(0.90, 0.985, 1.10), 0.75 * (1.0 - smoothstep(0.0, 0.40, y)))
				c = c.lerp(c * Vector3(1.035, 1.0, 0.93), smoothstep(0.35, 0.9, y))
				im.set_pixel(r, gr, Color(clampf(c.x, 0, 1), clampf(c.y, 0, 1), clampf(c.z, 0, 1)))
		L.append(im)
	var t := ImageTexture3D.new()
	t.create(Image.FORMAT_RGB8, N, N, N, false, L)
	return t
## Takes down the place you were in and builds the next one.
func enter(a: String) -> void:
	walls.clear()
	film = {}
	if a == area:
		return
	area = a
	fx.clear()
	magic.clear()
	if world:
		remove_child(world)
		world.queue_free()
	world = Node3D.new()
	add_child(world)
	var dir := Vector3(0.418, 0.837, -0.351)
	if a == "crypt":
		land = null
		pitch = PITCH
		room = JSON.parse_string(FileAccess.get_file_as_string("res://art/crypt.json"))
		build_room()
		for q in [["sun_dir", dir.normalized()], ["probe_rect", Vector4(-12, -10, 24, 19)], ["fire_two", 0.0], ["moon_k", Vector3.ONE], ["gale", 0.3], ["low_light", Vector3.ZERO], ["body_k", 1.0]]:
			Place.share(q[0], q[1])
		Body.relight("")
		sun.light_color = Color(0.62, 0.74, 1.0)
		env.fog_enabled = false
		env.background_color = Color(0.004, 0.004, 0.007)
		env.tonemap_exposure = 1.35
	else:
		land = Place.new()
		world.add_child(land)
		land.make(self, a)
		room = land.J
		room.braziers = []
		pitch = 0.88
		env.fog_enabled = true
		env.background_color = land.look.back
		env.tonemap_exposure = land.look.expose
		dir = Vector3(room.sun[0], room.sun[1], room.sun[2])
		land.wear()
	sun.look_at_from_position(dir.normalized() * 10, Vector3.ZERO)
## Makes sure there are at least this many of each kind waiting.
func need(n: Dictionary) -> void:
	for k in n:
		var have := enemies.filter(func(e): return e.kind == k).size()
		for i in maxi(0, n[k] - have):
			var e: Enemy = Stag.new() if k == "Stag" else Enemy.new()
			add_child(e)
			e.make(self, k)
			enemies.append(e)
## Through the dark, and out somewhere else.
func travel(a: String, at := "home") -> void:
	if going.is_empty():
		going = [a, at]
		dark_to = 1.0
func arrive() -> void:
	var a: String = going[0]
	var at: String = going[1]
	going = []
	for e in enemies:
		e.on = false
		e.visible = false
	enter(a)
	var p := Vector3(0, 0, 7.2)
	if land:
		p = land.at(at)
	place_player(p, PI if a != "greyhaven" else PI * 0.6)
	dark_to = 0.0
	hud.say(TITLES[a][0], TITLES[a][1], 4.2)
	story.entered(a, at)
func place_player(p: Vector3, y: float) -> void:
	player.position = Vector3(p.x, ground(p.x, p.z), p.z)
	player.yaw = y
	player.vel = Vector3.ZERO
	player.pose.last = [] as Array[Quaternion]
	player.settle()
	view = player.position
	camera(0.0)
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
func ground(x: float, z: float) -> float:
	if land:
		return land.ground(x, z)
	var y := 0.0
	var i := 1
	for s in [[4.1, 2.0], [3.4, 1.6], [2.7, 1.2]]:
		if absf(x) < s[0] and absf(z + 7.0) < s[1]:
			y = 0.17 * i
		i += 1
	return y
## Moves a point out of whatever solid thing it is in.
static func push_out(p: Vector3, s: Dictionary, r: float) -> Vector3:
	var x: float = p.x - s.x
	var z: float = p.z - s.z
	if s.k == "c":
		var m: float = s.r + r
		var l := sqrt(x * x + z * z)
		if l < m and l > 0.001:
			p.x = s.x + x * m / l
			p.z = s.z + z * m / l
		return p
	var c := 1.0
	var n := 0.0
	if s.k == "o":
		c = cos(s.a)
		n = sin(s.a)
	var u := x * c - z * n
	var v := x * n + z * c
	var ox: float = s.w * 0.5 + r - absf(u)
	var oz: float = s.d * 0.5 + r - absf(v)
	if ox > 0 and oz > 0:
		if ox < oz:
			u += ox * signf(u)
		else:
			v += oz * signf(v)
		p.x = s.x + u * c + v * n
		p.z = s.z - u * n + v * c
	return p
func keep_in(b: Node3D, r: float) -> void:
	var p := b.position
	var B: Array = room.bounds
	if land:
		p.x = clampf(p.x, B[0] + 0.6 + r, B[2] - 0.6 - r)
		p.z = clampf(p.z, B[1] + 0.6 + r, B[3] - 0.6 - r)
	else:
		p.x = clampf(p.x, B[0] + 0.5 + r, B[2] - 0.5 - r)
		p.z = clampf(p.z, B[1] + 0.5 + r, B[3] - 0.3 - r)
	for s in (land.near(p.x, p.z) if land else room.solid):
		p = push_out(p, s, r)
	for s in walls:
		p = push_out(p, s, r)
	b.position = p
## Only a few may strike at once; the rest wait and go round.
func turn_free(e: Enemy) -> bool:
	if e.k.has("slam"):
		return true
	var n := 0
	for o in enemies:
		if o.on and o != e and (o.state == "wind" or o.state == "strike") and o.k.has("cast") == e.k.has("cast"):
			n += 1
	return n < (2 if e.k.has("cast") else 3)
func crowd(e: Enemy) -> void:
	var px := e.position.x - player.position.x # nobody stands where he is standing
	var pz := e.position.z - player.position.z
	var pm := e.rad() + 0.42
	var pq := px * px + pz * pz
	if pq < pm * pm and pq > 0.0001 and player.dash <= 0:
		var pl := sqrt(pq)
		e.position.x += px / pl * (pm - pl)
		e.position.z += pz / pl * (pm - pl)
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

# ---------------------------------------------------------------- the fight
func reset() -> void:
	for e in enemies:
		e.on = false
		e.visible = false
	place_player(Vector3(0, 0, 7.2), PI)
	player.revive()
	kills = 0
	wave = 0
	wait = 2.2
## at: 0 a new story, -1 go on with the story, 1 or more the crypt from that wave with every spell in hand
func begin(at := 0) -> void:
	fx.clear()
	magic.clear()
	walls.clear()
	player.revive()
	kills = 0
	practice = at > 0
	mode = "play"
	if practice:
		player.know_all()
		enter("crypt")
		reset()
		wave = at - 1
		sfx.tune("chapel", -8.0)
		sfx.air("", 0.0)
		hud.say(TITLES.crypt[0], TITLES.crypt[1], 3.6)
	else:
		if at == 0:
			story.fresh()
		else:
			story.resume()
		dark = 1.0
		going = [story.where, story.spot]
		arrive()
func fallen() -> void:
	end_t = 3.4
	hud.say("You have fallen", "Something puts you back together", 3.2)
	sfx.play("void", null, -2.0, 0.8)
func killed(e: Enemy) -> void:
	kills += 1
	story.killed(e)
func call_up(k: String, delay: float, at = null) -> Enemy:
	for e in enemies:
		if not e.on and e.kind == k:
			var p: Vector3 = at if at != null else spot()
			e.spawn(p, delay)
			return e
	return null
func spot() -> Vector3:
	for i in 30:
		var a := randf() * TAU
		var p := player.position + Vector3(cos(a), 0, sin(a)) * randf_range(5, 10)
		if (not outside(p + (p - player.position).normalized() * 3.0) if land else absf(p.x) < 10.5 and p.z > -8.6 and p.z < 7.6) and not blocked(p):
			return p
	return Vector3(randf_range(-4, 4), 0, randf_range(-3, 4)) if land == null else player.position + Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).normalized() * 3.0
## Is there something solid here? Fences stop people, not spells.
func blocked(p: Vector3, r := 0.5, low := true) -> bool:
	for s in walls:
		if Place.inside(s, p.x, p.z, r * 0.5):
			return true
	if land:
		for s in land.near(p.x, p.z):
			if (low or not s.has("low")) and Place.inside(s, p.x, p.z, r):
				return true
		return false
	for s in room.solid:
		if s.k == "c" and Vector2(p.x - s.x, p.z - s.z).length() < s.r + 0.5 or s.k == "b" and absf(p.x - s.x) < s.w / 2 + 0.5 and absf(p.z - s.z) < s.d / 2 + 0.5:
			return true
	return false
func outside(p: Vector3) -> bool:
	if land:
		var B: Array = room.bounds
		return p.x < B[0] - 2 or p.x > B[2] + 2 or p.z < B[1] - 2 or p.z > B[3] + 2
	return absf(p.x) > 11.6 or p.z < -9.6 or p.z > 8.8
func waves(dt: float) -> void:
	if land or not practice:
		return
	if enemies.any(func(e): return e.on and e.state != "dead"):
		return
	wait -= dt
	if wait > 0:
		return
	wave += 1
	wait = 2.0
	if not pilot and practice:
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
func move() -> Vector2:
	return auto if pilot else hud.move().rotated(-turn_) if eye == 2 else hud.move()
## Towards the nearest enemy in reach, or the way you are walking.
func aim(r: float) -> Vector3:
	var m := move()
	var f := Vector3(m.x, 0, m.y).normalized() if m.length() > 0.2 else Vector3(sin(player.yaw), 0, cos(player.yaw))
	var best := -9.0
	var out := f
	for e in enemies:
		if not e.alive or e.hidden_away():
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
		if not e.alive or e.hidden_away():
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
	save.element = player.el
	save.eye = eye
	save.music = sfx.music
	save.sounds = sfx.sounds
	var f := FileAccess.open("user://save.json", FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(save))
func load_save() -> void:
	if FileAccess.file_exists("user://save.json"):
		var j = JSON.parse_string(FileAccess.get_file_as_string("user://save.json"))
		if j is Dictionary:
			save = j
	shaking = save.get("shake", true)
	eye = clampi(int(save.get("eye", 1)), 0, 2)
	sfx.music = save.get("music", true)
	sfx.sounds = save.get("sounds", true)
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
	clock += dt
	if mode == "play":
		tune(real)
	sfx.tick(real)
	dark = move_toward(dark, dark_to, real * 2.2)
	black.color.a = dark
	if not going.is_empty() and dark >= 0.999:
		arrive()
	if stop_t > 0:
		stop_t -= dt
		dt *= 0.06
	if mode == "play":
		if hud.holding() and not pilot:
			player.attack()
		waves(dt)
		story.tick(dt)
		if player.dead:
			end_t -= dt
			if end_t < 0 and going.is_empty():
				if practice:
					begin(int(save.get("wave", 1)))
				else:
					story.retry()
	player.tick(dt)
	for e in enemies:
		if e.on:
			e.tick(dt)
	magic.tick(dt)
	fx.tick(dt)
	if land:
		land.tick(dt)
	Place.share("stride", player.position)
	camera(dt)
func camera(dt: float) -> void:
	if eye == 2:
		behind(dt)
		return
	var p := player.position + Vector3(player.vel.x, 0, player.vel.z) * 0.22
	if land:
		var B: Array = room.bounds
		p.x = clampf(p.x, B[0] + 7.0, B[2] - 7.0)
		p.z = clampf(p.z, B[1] + 4.0, B[3] - 5.0)
	else:
		p.x = clampf(p.x, -6.5, 6.5)
		p.z = clampf(p.z, -5.2, 5.6)
	view = view.lerp(p, 1.0 - exp(-dt * 6.0)) if dt > 0.0 else p
	shake_k = maxf(0, shake_k - dt * 2.4)
	var s := shake_k * shake_k * 0.34
	kicked *= exp(-dt * 12.0)
	var o := Vector3(sin(clock * 61) * s, sin(clock * 47 + 1) * s, 0) + kicked
	var asp := get_viewport().get_visible_rect().size
	var d := dist * (1.0 if asp.x / asp.y < 1.6 else 0.90) * (0.74 if eye == 1 else 1.0)
	var pt := pitch - (0.27 if eye == 1 else 0.0)
	cam.fov = 41.0 if eye == 1 else 36.0
	cam.position = view + Vector3(0, 0.9, 0) + Vector3(0, sin(pt), cos(pt)) * d + o
	cam.rotation = Vector3(-pt, 0, sin(clock * 39) * s * 0.05)
	finish_shot(dt)
func finish_shot(dt: float) -> void:
	if not film.is_empty(): # a look at something, then back behind him
		film.t += dt
		var k := Body.ease2(film.t / film.n)
		var out := Body.ease2((film.n - film.t) / 1.6)
		var T := Transform3D(Basis.IDENTITY, (film.a as Vector3).lerp(film.b, k)).looking_at((film.la as Vector3).lerp(film.lb, k), Vector3.UP)
		cam.transform = cam.transform.interpolate_with(T, out)
		if film.t >= film.n:
			film = {}
	var c := cam.global_transform.affine_inverse() * (player.position + Vector3(0, 1.0, 0))
	var in_ := area == "chapel" and player.position.z < -4.2 and (absf(player.position.x) < 6.6 or player.position.z < -11.0 and player.position.z > -20.4 and player.position.x > 0.0)
	hole = lerpf(hole, (7.5 if in_ else 2.6) if eye != 2 else 1.6, minf(1.0, dt * 4.0))
	Place.share("cut", Vector4(c.x, c.y, c.z, hole) if film.is_empty() else Vector4(0, 0, -0.01, 0.01))

## Behind him and a little above. It swings round after him by itself; a thumb on the right half of the screen turns it.
func behind(dt: float) -> void:
	let_go += dt
	var v := Vector2(player.vel.x, player.vel.z)
	if dt <= 0.0:
		turn_ = player.yaw + PI
	elif let_go > 1.2 and v.length() > 1.0:
		var w := Body.wr(atan2(v.x, v.y) + PI - turn_)
		turn_ += w * minf(1.0, dt * 1.5) * absf(sin(w)) # walking towards the camera does not spin it
	view = view.lerp(player.position, 1.0 - exp(-dt * 11.0)) if dt > 0.0 else player.position
	shake_k = maxf(0, shake_k - dt * 2.4)
	var s := shake_k * shake_k * 0.16
	kicked *= exp(-dt * 12.0)
	var pt := 0.40
	var d := 6.6 * dist / 17.0
	var side := Vector3(cos(turn_), 0, -sin(turn_))
	var from := view + Vector3(0, 1.75, 0) + side * 0.55
	var back := Vector3(sin(turn_) * cos(pt), sin(pt), cos(turn_) * cos(pt))
	var room_ := d
	for i in range(3, 12):
		var q := from + back * d * i / 11.0
		if blocked(q, 0.15, false) and q.y - ground(q.x, q.z) < 3.4 or (land == null and outside(q)):
			room_ = maxf(2.2, d * (i - 1) / 11.0)
			break
	near_ = lerpf(near_, room_, minf(1.0, dt * (14.0 if room_ < near_ else 3.0))) if dt > 0.0 else room_
	cam.fov = 58.0
	cam.position = from + back * near_ + Vector3(sin(clock * 61) * s, sin(clock * 47 + 1) * s, 0) + kicked * 0.5
	cam.position.y = maxf(cam.position.y, ground(cam.position.x, cam.position.z) + 0.7)
	cam.basis = Basis(Vector3.UP, turn_) * Basis(Vector3.RIGHT, -pt + 0.10)
	finish_shot(dt)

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
	for e in 5:
		player.choose(e)
		for q in [1, 2]:
			magic.cast(player, e, q, at, Vector3.FORWARD, 0.0)
	player.choose(int(save.get("element", 0)))
	for k in ["HuskMan", "HuskWoman", "HuskOld", "Burst", "Crusher"]:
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
	player.cds[player.el][3] = 0.0
	finger(2, b[1][1], 1)
	go(0.5)
	var held_ := player.charge
	finger(2, b[1][1], 0)
	var cast: bool = player.cds[player.el][3] > 0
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
	if part == "room":
		await get_tree().create_timer(2.6).timeout
		await snap(dir + "/1_menu")
		menu.settings(true)
		await get_tree().create_timer(0.7).timeout
		await snap(dir + "/2_settings")
	pilot = true
	menu.visible = false
	menu.set_process(false)
	player.god = true
	if part == "look":
		await look_shots(dir)
		get_tree().quit()
		return
	if part in ["stress", "village", "ash", "chapel", "spells_a", "spells_b"]:
		await call({stress = "stress", village = "village_shots", ash = "ash_shots", chapel = "chapel_shots", spells_a = "spell_shots", spells_b = "spell_shots"}[part], dir)
		print("done ", part)
		get_tree().quit()
		return
	begin(1)
	dark = 0.0
	dark_to = 0.0
	hud.say_t = 0
	go(1.2)
	if part == "room":
		await room_shots(dir)
	elif part == "moves":
		await move_shots(dir)
	else:
		await element_shots(dir, int(part))
	print("nodes ", get_tree().get_node_count(), " ribbons ", magic.ribbons.size(), " shots ", magic.shots.size(), " pool ", fx.spare.size())
	get_tree().quit()
## The same places through each camera, so changes to the picture can be judged side by side.
func look_shots(dir: String) -> void:
	for a in [["greyhaven", [["green", Vector3(0.6, 0, 6.0), PI], ["farm", Vector3(-14.0, 0, 7.4), PI * 0.8], ["field", Vector3(14.0, 0, 10.0), PI * 0.6]]], ["chapel", [["wood", Vector3(4.0, 0, 27.0), PI], ["court", Vector3(0, 0, 9.4), PI], ["nave", Vector3(0, 0, -9.0), PI]]], ["crypt", [["crypt", Vector3(0, 0, 3.0), PI]]]]:
		story.fresh()
		story.now.stage = 1 if a[0] == "greyhaven" else 6
		mode = "play"
		travel(a[0])
		go(1.5)
		film = {}
		hud.say_t = 0
		if a[0] == "crypt":
			for q in 9:
				call_up(["HuskMan", "HuskWoman", "HuskOld", "Burst", "Crusher"][q % 5], 0.0, Vector3((q % 5 - 2) * 1.2, 0, -1.0 - int(q / 5.0) * 1.3))
		for q in a[1]:
			for e in 3:
				eye = e
				put(q[1], q[2])
				go(1.2)
				hud.say_t = 0
				await roll(0.12)
				await snap(dir + "/k_%s_%d" % [q[0], e])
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
		player.cds[n][3] = 0.0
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

# ---------------------------------------------------------------- playing the story through by itself
func put(p: Vector3, y := 0.0) -> void:
	place_player(p, y)
	go(0.2)
func brawl(limit: float, until: Callable) -> bool:
	var n := 0
	player.took_ = 0.0
	while n < int(limit * 60):
		n += 1
		if until.call():
			auto = Vector2.ZERO
			print("  fight took %.0f s, he would have lost %.0f of %.0f health" % [n / 60.0, player.took_, player.max_hp])
			return true
		var a := aim(24)
		var foes := enemies.filter(func(e): return e.alive)
		if not foes.is_empty():
			foes.sort_custom(func(x, y): return x.position.distance_to(player.position) < y.position.distance_to(player.position))
			a = (foes[0].position - player.position).normalized()
			auto = Vector2(a.x, a.z) if foes[0].position.distance_to(player.position) > 3.0 else Vector2(-a.z, a.x)
			player.attack()
		else:
			auto = Vector2.ZERO
		player.mana = 100
		if n % 150 == 20:
			player.use(1)
		if n % 150 == 70:
			player.use(2)
		if n % 150 == 100:
			player.hold()
		if n % 150 == 145:
			player.release()
			player.swap()
		advance(1.0 / 60, 0.016)
	auto = Vector2.ZERO
	print("  STUCK at ", player.position)
	print("    vel ", player.vel, " auto ", auto, " dash ", player.dash, " next ", player.next, " stop ", stop_t, " clock ", clock, " move ", player.move, " yaw ", player.yaw, " dead ", player.dead, " film ", film, " stage ", story.st())
	var p0 := player.position
	auto = Vector2(1, 0)
	go(0.5)
	print("    pushed right: ", player.position - p0, " vel ", player.vel)
	for e in enemies:
		if e.alive:
			print("    stun ", e.stun, " cool ", e.cool, " time ", e.time, " round ", e.round_, " caught ", e.caught, " snared ", e.snared, " frozen ", e.frozen, " vel ", e.vel, " dist ", e.position.distance_to(player.position))
	for e in enemies:
		if e.alive:
			print("    ", e.kind, " ", e.state, " hp ", e.hp, " tag ", e.tag, " at ", e.position, " crawl ", e.crawl)
	return false
func use_thing(id: String) -> void:
	for q in story.things:
		if q.id == id:
			put(q.at + Vector3(0.9, 0, 0.9))
			print("  at %s: offers '%s'" % [id, story.offer])
			story.use()
			return
	print("  MISSING ", id)
func tell(w: String) -> void:
	print("%s: area %s stage %d spells %d ash %.2f front %.0f foes %d hp %.0f at %s" % [w, area, story.st(), player.known.size(), land.ash if land else 0.0, land.front if land else 0.0, enemies.filter(func(e): return e.alive).size(), player.hp, player.position])
func village_shots(dir: String) -> void:
	begin(0)
	tell("begin")
	await roll(0.3)
	await snap(dir + "/a1_opening")
	go(2.4)
	await roll(0.1)
	await snap(dir + "/a2_opening")
	go(4.5)
	await roll(0.15)
	await snap(dir + "/a3_arrival")
	for q in [["a4_green", Vector3(0.6, 0, 4.0)], ["a5_market", Vector3(-1.6, 0, -0.4)], ["a6_farm", Vector3(-15.0, 0, 6.6)], ["a7_pasture", Vector3(9.4, 0, -11.0)], ["a8_field", Vector3(16.0, 0, 11.0)], ["a9_mill", Vector3(-20.0, 0, -9.4)]]:
		put(q[1])
		go(1.0)
		await roll(0.12)
		await snap(dir + "/" + q[0])
	var t0 := Time.get_ticks_usec()
	go(2.0)
	print("one step of the village: %.2f ms" % [(Time.get_ticks_usec() - t0) / 120000.0])
	use_thing("elira")
	go(1.0)
	await snap(dir + "/b1_elira")
	go(10.0)
	tell("after Elira")
	use_thing("tam")
	go(4.0)
	tell("wheat")
	await snap(dir + "/b2_wheat")
	print("wheat won ", brawl(40, func(): return story.st() == 3))
	tell("tam saved")
func ash_shots(dir: String) -> void:
	story.fresh()
	story.now.stage = 1
	story.learn([[1, 0], [1, 1]])
	mode = "play"
	travel("greyhaven", "elira")
	go(1.5)
	story.now.stage = 3
	put(story.elira.position + Vector3(3, 0, 4))
	go(0.3)
	go(2.0)
	await roll(0.15)
	await snap(dir + "/c1_warning")
	go(6.5)
	tell("ashfall")
	go(2.5)
	await roll(0.4)
	await snap(dir + "/c2_ashfall")
	print("ash held ", brawl(100, func(): return story.group >= 2))
	await roll(0.35)
	await snap(dir + "/c3_ashfall")
	print("ash won ", brawl(120, func(): return story.st() == 5))
	put(Vector3(-5, 0, 6))
	go(1.0)
	await roll(1.4)
	await snap(dir + "/c4_burning")
	tell("fled")
	for e in enemies:
		e.on = false
		e.visible = false
	put(Vector3(-3, 0, 5.4), 0.0)
	var n := 0
	for k in ["Soldier", "Chorister", "Soldier", "Crusher"]:
		for e in enemies:
			if not e.on and e.kind == k:
				e.stand(player.position + Vector3(-2.4 + n * 1.6, 0, -1.6 - 0.5 * (n % 2)), 0.0, "show")
				e.state = "stare"
				break
		n += 1
	dist = 9.0
	hud.visible = false
	go(0.4)
	await roll(0.2)
	await snap(dir + "/c5_soldiers")
	hud.visible = true
	for f in land.fires:
		pass
	dist = 17.0
	for e in enemies:
		e.on = false
		e.visible = false
	use_thing("out")
	go(3.0)
	tell("chapel road")
	pilot = false # does the save hold?
	var a := JSON.stringify(story.now)
	story.keep()
	load_save()
	story.resume()
	print("save holds ", a.length(), " ", JSON.stringify(story.now).length(), " ", story.where, " ", player.known.size())
	pilot = true
func chapel_shots(dir: String) -> void:
	story.fresh()
	story.now.stage = 6
	story.learn([[0, 1], [0, 2], [0, 3], [1, 0], [1, 1]])
	mode = "play"
	travel("chapel")
	go(2.0)
	tell("chapel")
	await roll(0.15)
	await snap(dir + "/d1_forest")
	put(Vector3(4.0, 0, 25.6), PI)
	go(0.6)
	await roll(0.15)
	await snap(dir + "/d2_forest")
	for e in enemies:
		if e.on and e.kind in ["Stag", "Rootwed", "Choir"]:
			var o := e.position
			var y := e.yaw
			e.position = player.position + Vector3(1.9, 0, -0.6)
			e.yaw = 0.35
			e.state = "stare"
			dist = 9.0
			hud.visible = false
			player.ward = 0
			player.veil = 0
			go(0.3)
			await roll(0.1)
			await snap(dir + "/d0_%s" % e.kind)
			hud.visible = true
			e.position = o
			e.yaw = y
			e.state = "idle"
	dist = 17.0
	print("wood won ", brawl(40, func(): return story.done("wood")))
	print("deer won ", brawl(60, func(): return story.done("deer")))
	put(Vector3(0, 0, 13.4), PI)
	go(0.5)
	await roll(0.15)
	await snap(dir + "/d3_gate")
	put(Vector3(0, 0, 4.4), PI)
	go(0.5)
	await roll(0.15)
	await snap(dir + "/d4_court")
	print("court won ", brawl(60, func(): return story.done("court")))
	use_thing("grave")
	go(2.0)
	await snap(dir + "/d5_grave")
	put(Vector3(0, 0, -8.0), PI)
	go(0.6)
	await roll(0.15)
	await snap(dir + "/d6_nave")
	print("nave won ", brawl(90, func(): return story.done("nave")))
	put(Vector3(10.0, 0, -15.4), PI * 0.5)
	go(0.5)
	await roll(0.15)
	await snap(dir + "/d7_reliquary")
	print("bones won ", brawl(40, func(): return story.done("bones")))
	use_thing("relic")
	go(1.0)
	tell("before the shrine")
	put(Vector3(0, 0, -26.8), PI)
	go(2.4)
	await roll(0.15)
	await snap(dir + "/e1_boss")
	dist = 9.0
	put(Vector3(0.4, 0, -28.4), PI)
	go(1.0)
	await snap(dir + "/e2_boss_close")
	dist = 17.0
	print("choir won ", brawl(150, func(): return story.done("choir")))
	go(2.0)
	await roll(0.15)
	await snap(dir + "/e3_after")
	use_thing("shrine")
	go(3.0)
	await roll(0.4)
	await snap(dir + "/e4_shrine")
	go(9.0)
	tell("shrine")
	await snap(dir + "/e5_end")
	use_thing("stair")
	go(2.0)
	tell("down")
	await snap(dir + "/e6_crypt")
	use_thing("up")
	go(2.0)
	tell("up")
	use_thing("back")
	go(2.0)
	tell("back")
	await roll(0.15)
	await snap(dir + "/e7_ruin")
func spell_shots(dir: String) -> void:
	begin(1)
	dark = 0.0
	dark_to = 0.0
	go(1.0)
	var a := "--part=spells_a" in OS.get_cmdline_user_args()
	for e in ([0, 1, 2] if a else [3, 4]):
		for s in [1, 2, 3]:
			for x in enemies:
				x.on = false
				x.visible = false
			wait = 99.0
			hud.say_t = 0
			player.choose(e)
			player.mana = 100
			player.next = 0
			player.move = ""
			player.position = Vector3(0.6, 0, 2.4)
			player.yaw = PI
			for q in 9:
				call_up(["HuskMan", "HuskWoman", "HuskOld", "HuskMan"][q % 4], 0.0, Vector3(0.6 + (q % 5 - 2) * 1.1, 0, -0.9 - int(q / 5.0) * 1.3))
			go(1.4)
			var h0 := 0.0
			for x in enemies:
				if x.on:
					h0 += maxf(0, x.hp)
			dist = 12.0
			var S: Dictionary = Magic.SPELLS[e][s]
			var p0 := player.position
			if s == 3:
				player.hold()
				await roll(0.7)
				player.release()
			else:
				print("  used ", player.use(s))
			await roll(Staff.MOVES[S.move].hit / Magic.PACE[e] + {flame_arc = 0.12, burning_ground = 0.8, water_veil = 0.7, rushing_tide = 0.3, earthen_wall = 0.5, root_snare = 0.75, chain_spark = 0.05, stormstep = 0.10, thunderclap = 0.06, astral_shield = 0.6, gravity_well = 0.9, starfall = 0.9, inferno = 0.8, frost_bind = 0.9, shatterquake = 0.3}[S.id])
			await snap(dir + "/s_%d%d_%s" % [e, s, S.id])
			go(1.2)
			var h1 := 0.0
			for x in enemies:
				if x.on:
					h1 += maxf(0, x.hp)
			print("%s: harm %.0f of %.0f, moved %.1f, veil %.1f, ward %.0f, walls %d, zones %d, wait %.1f" % [S.n, h0 - h1, h0, player.position.distance_to(p0), player.veil, player.ward, walls.size(), magic.zones.size(), player.cds[e][s]])
			go(1.0)
			magic.clear()
			fx.clear()
			walls.clear()
			player.veil = 0
			player.ward = 0
	dist = 17.0

## The same fights again and again with different luck, looking for one that cannot be finished.
func stress(_dir: String) -> void:
	for i in 14:
		seed(7 + i)
		story.fresh()
		story.now.stage = 1
		story.learn([[1, 0], [1, 1]])
		mode = "play"
		enter("crypt")
		travel("greyhaven")
		go(1.5)
		use_thing("tam")
		go(4.0)
		print("seed %d wheat %s" % [7 + i, brawl(40, func(): return story.st() == 3)])
		if story.st() != 3:
			continue
		put(story.elira.position + Vector3(3, 0, 4))
		go(12.0)
		print("  ash %s" % brawl(120, func(): return story.st() == 5))
