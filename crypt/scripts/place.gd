class_name Place extends Node3D
## One outdoor area: its land, its light, what grows on it, and what stands in the way.
const LOOKS := {
	greyhaven = {sun = Color(1.0, 0.66, 0.42), sun_e = 1.0, fire_a = Vector3(3.6, 1.75, 0.60), fire_b = Vector3(3.4, 1.15, 0.26), blaze = -9.0, sky = "sky_dusk.webp", cloud = Vector3(0.95, 0.42, 0.40), day = Vector3(0.62, 0.36, 0.20), shade = Vector3(0.12, 0.095, 0.115), fog = Color(0.33, 0.225, 0.19), fog_d = 0.0085, day_k = Vector3(1.75, 1.80, 1.95), low = Vector3(0.075, 0.066, 0.082), body = 0.44, grass = Vector3(0.98, 0.98, 0.84), mud = Vector3(0.80, 0.80, 0.80), leaf = [0.05, 0.55], gale = 0.8, expose = 1.55, back = Color(0.10, 0.05, 0.06), forest = 0.0},
	chapel = {sun = Color(0.62, 0.74, 1.0), sun_e = 0.95, fire_a = Vector3(2.4, 1.15, 0.38), fire_b = Vector3(0.62, 0.20, 1.45), blaze = 999.0, sky = "", cloud = Vector3(0.24, 0.30, 0.42), day = Vector3(0.28, 0.34, 0.44), shade = Vector3(0.075, 0.095, 0.12), fog = Color(0.085, 0.105, 0.145), fog_d = 0.011, day_k = Vector3(1.35, 1.35, 1.35), low = Vector3(0.030, 0.038, 0.052), body = 0.72, grass = Vector3(0.74, 0.77, 0.72), mud = Vector3(0.62, 0.62, 0.62), leaf = [0.0, 0.35], gale = 0.45, expose = 1.95, back = Color(0.030, 0.038, 0.055), forest = 1.0}}
var g: Node3D
var id := ""
var J: Dictionary
var look: Dictionary
var H: PackedFloat32Array
var hx := 0.0
var hz := 0.0
var hs := 0.5
var hw := 1
var hh := 1
var cells := {}
var sky: MeshInstance3D
var sky_m: ShaderMaterial
var sails: Node3D
var burning := 0.0      # 0 peace, 1 everything on fire
var ash := 0.0          # how far the sky has turned
var front := -9.0
var fires: Array = []
var chims: Array = []
var pick := 0.0
var roof: MultiMeshInstance3D   # what burns on the roofs
var roof_l: Array = []
var noise: Texture2D
static func tex(n: String) -> Texture2D:
	return load("res://art/" + n)
static func share(n: StringName, v: Variant) -> void:
	RenderingServer.global_shader_parameter_set(n, v)
func make(game: Node3D, nm: String) -> Place:
	g = game
	id = nm
	look = LOOKS[nm]
	noise = tex("noise.png")
	J = JSON.parse_string(FileAccess.get_file_as_string("res://art/%s.json" % nm))
	H = FileAccess.get_file_as_bytes("res://art/%s.bin" % nm).to_float32_array()
	hx = J.height[0]
	hz = J.height[1]
	hs = J.height[2]
	hw = int(J.height[3])
	hh = int(J.height[4])
	front = look.blaze
	for s in J.solid:
		var r: float = (s.r if s.k == "c" else Vector2(s.w, s.d).length() * 0.5) + 1.6
		for i in range(floori((s.x - r) / 4.0), floori((s.x + r) / 4.0) + 1):
			for j in range(floori((s.z - r) / 4.0), floori((s.z + r) / 4.0) + 1):
				var k := Vector2i(i, j)
				if not cells.has(k):
					cells[k] = []
				cells[k].append(s)
	stone_and_soil()
	plants()
	dressing()
	return self
func ground(x: float, z: float) -> float:
	var u := clampf((x - hx) / hs, 0.0, hw - 1.01)
	var v := clampf((z - hz) / hs, 0.0, hh - 1.01)
	var i := int(u)
	var j := int(v)
	var a := u - i
	var b := v - j
	var k := j * hw + i
	return lerpf(lerpf(H[k], H[k + 1], a), lerpf(H[k + hw], H[k + hw + 1], a), b)
func near(x: float, z: float) -> Array:
	return cells.get(Vector2i(floori(x / 4.0), floori(z / 4.0)), [])
func at(k: String, i := 0) -> Vector3:
	var m: Array = J.get(k, [])
	return Vector3(m[i][0], m[i][1], m[i][2]) if i < m.size() else Vector3.ZERO

# ---------------------------------------------------------------- what the land and the buildings are made of
func stone_and_soil() -> void:
	var F := look.forest as float
	var S := {
		floor = {albedo_tex = "crack.webp", normal_tex = "crack_n.webp", scale = 0.42, bump = 1.5, gloss = 0.34, puddles = 0.8, tint = Vector3(0.40, 0.385, 0.38), moss = 0.55 * F}, wall = {albedo_tex = "rock.webp", normal_tex = "rock_n.webp", scale = 0.50, bump = 1.35, gloss = 0.16, tint = Vector3(0.44, 0.41, 0.38), moss = 0.35 + 0.6 * F},
		wood = {albedo_tex = "wood.webp", normal_tex = "wood_n.webp", scale = 0.55, bump = 1.2, gloss = 0.10, tint = Vector3(0.60, 0.52, 0.46), moss = 0.30 + 0.3 * F}, plaster = {albedo_tex = "plaster.webp", normal_tex = "plaster_n.webp", scale = 0.42, bump = 0.8, gloss = 0.04, tint = Vector3(0.56, 0.52, 0.45)},
		thatch = {albedo_tex = "thatch.webp", normal_tex = "thatch_n.webp", scale = 0.70, bump = 1.3, gloss = 0.03, tint = Vector3(1.55, 1.42, 1.15)}, metal = {albedo_tex = "rock.webp", normal_tex = "rock_n.webp", scale = 1.3, bump = 0.7, gloss = 0.60, tint = Vector3(0.11, 0.09, 0.08)},
		cloth = {albedo_tex = "wood.webp", normal_tex = "cloth_n.webp", scale = 1.6, bump = 0.8, gloss = 0.03, tint = Vector3(0.092, 0.050, 0.040), tex_mix = 0.95}, bark = {albedo_tex = "bark.webp", normal_tex = "bark_n.webp", scale = 0.70, bump = 1.5, gloss = 0.08, tint = Vector3(0.66, 0.60, 0.54) if F < 0.5 else Vector3(0.40, 0.40, 0.40), moss = 0.35 + 0.6 * F, over = 2.2},
		bone = {albedo_tex = "rock.webp", normal_tex = "rock_n.webp", scale = 3.0, bump = 0.6, gloss = 0.28, tint = Vector3(0.62, 0.53, 0.40), tex_mix = 0.55}, wax = {albedo_tex = "rock.webp", normal_tex = "rock_n.webp", scale = 2.0, bump = 0.2, gloss = 0.5, tint = Vector3(0.80, 0.66, 0.46), tex_mix = 0.15, glow_through = 1.3}, flesh = {albedo_tex = "flesh.webp", normal_tex = "flesh_n.webp", scale = 1.6, bump = 1.3, gloss = 0.92, tint = Vector3(0.30, 0.31, 0.31), glow_through = 0.2}}
	var moon := tex(id + "_moon.png")
	var fire := tex(id + "_fire.png")
	var M := {}
	for k in S:
		var sm := ShaderMaterial.new()
		sm.shader = load("res://shaders/stone.gdshader")
		for q in S[k]:
			sm.set_shader_parameter(q, tex(S[k][q]) if S[k][q] is String else S[k][q])
		sm.set_shader_parameter("moss_tex", tex("moss.webp"))
		M[k] = sm
	var gm := ShaderMaterial.new()
	gm.shader = load("res://shaders/ground.gdshader")
	for q in [["mask_tex", id + "_mask.png"], ["grass_tex", "grass.webp"], ["grass_n", "grass_n.webp"], ["mud_tex", "dirt.webp"], ["mud_n", "dirt_n.webp"], ["moss_tex", "moss.webp"]]:
		gm.set_shader_parameter(q[0], tex(q[1]))
	gm.set_shader_parameter("mask_rect", Vector4(J.mask[0], J.mask[1], J.mask[2], J.mask[3]))
	gm.set_shader_parameter("grass_tint", look.grass)
	gm.set_shader_parameter("mud_tint", look.mud)
	gm.set_shader_parameter("sky", look.cloud)
	gm.set_shader_parameter("forest", F)
	M.ground = gm
	for k in M:
		M[k].set_shader_parameter("moon_map", moon)
		M[k].set_shader_parameter("fire_map", fire)
		M[k].set_shader_parameter("noise_tex", noise)
	var gl := ShaderMaterial.new() # window light, or what comes through the chapel glass
	gl.shader = Shader.new()
	gl.shader.code = "shader_type spatial; render_mode unshaded, cull_disabled, shadows_disabled; uniform vec3 hue; global uniform vec4 cut; uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable; varying vec3 w; void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; } void fragment() { { float l = length(cut.xyz); vec3 d = cut.xyz / l; float al = dot(VERTEX, d); float rr = length(VERTEX - d * al); if (al < l - 1.5 && rr < cut.w * 1.3 && w.y > 1.4) discard; } float n = texture(noise_tex, w.xy * 0.35 + w.zz * 0.3 + vec2(0.0, TIME * 0.02)).r; float n2 = texture(noise_tex, w.xy * 1.6 + 0.3).g; ALBEDO = hue * (0.45 + 1.1 * n) * (0.6 + 0.6 * n2) * (0.92 + 0.08 * sin(TIME * 7.0 + w.x * 2.0)); }"
	gl.set_shader_parameter("noise_tex", noise)
	gl.set_shader_parameter("hue", Vector3(2.0, 0.62, 0.13) if F < 0.5 else Vector3(0.80, 0.26, 2.1))
	M.glass = gl
	var sc: Node = load("res://art/%s.glb" % id).instantiate()
	add_child(sc)
	for m: MeshInstance3D in sc.find_children("*", "MeshInstance3D", true, false):
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.lod_bias = 6.0
		for i in m.mesh.get_surface_count():
			var nm: String = m.mesh.surface_get_material(i).resource_name.get_slice(".", 0)
			m.set_surface_override_material(i, M[nm])

# ---------------------------------------------------------------- what grows
func card(w: float, h: float, cross: bool, sink := 0.06) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in (2 if cross else 1):
		var x := Vector3(1, 0, 0).rotated(Vector3.UP, k * PI * 0.5)
		var n := x.cross(Vector3.UP)
		for q in [[-1, 0], [-1, 1], [1, 1], [-1, 0], [1, 1], [1, 0]]:
			st.set_normal(n)
			st.set_uv(Vector2(q[0] * 0.5 + 0.5, 1.0 - q[1]))
			st.add_vertex(x * q[0] * w * 0.5 + Vector3(0, q[1] * h - sink, 0))
	return st.commit()
func twig() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 2:
		for q in [[0, 0], [0, 1], [1, 1], [0, 0], [1, 1], [1, 0]]:
			var u: float = (i + q[0]) * 0.5
			var v: float = q[1]
			st.set_normal(Vector3((u - 0.5) * 0.8, 0.25, 1).normalized())
			st.set_uv(Vector2(u, v))
			st.add_vertex(Vector3(u - 0.5, 0.5 - v, -0.35 * pow(absf(u - 0.5) * 2.0, 2.0) * 0.5))
	return st.commit()
func plants() -> void:
	var R := RandomNumberGenerator.new()
	R.seed = 5
	var im: Image = tex(id + "_mask.png").get_image()
	if im.is_compressed():
		im.decompress()
	var iw := im.get_width()
	var ih := im.get_height()
	var B: Array = J.bounds
	var pat := {}
	var put := func(kind: String, t: Transform3D, c: Color) -> void:
		var k := [kind, floori(t.origin.x / 16.0), floori(t.origin.z / 16.0)]
		if not pat.has(k):
			pat[k] = []
		pat[k].append([t, c])
	var F := look.forest as float
	var wide := 9.0
	var nz := FastNoiseLite.new()
	nz.seed = 3
	nz.frequency = 0.09
	var z: float = B[1] - wide
	var st: float = [0.72, 0.52, 0.40][g.quality]
	var Q: Array = J.get("field", [0, 0, 0, 0])
	var pl: Array = J.get("plow", [0, 0, 0, 0])
	while z < B[3] + wide:
		var x: float = B[0] - wide
		while x < B[2] + wide:
			var p := Vector3(x + R.randf_range(-0.3, 0.3), 0, z + R.randf_range(-0.3, 0.3))
			x += st
			var far: bool = p.x < B[0] - 1 or p.x > B[2] + 1 or p.z < B[1] - 1 or p.z > B[3] + 1
			if far and R.randf() < 0.45:
				continue
			var m := im.get_pixel(clampi(int((p.x - J.mask[0]) / J.mask[2] * iw), 0, iw - 1), clampi(int((p.z - J.mask[1]) / J.mask[3] * ih), 0, ih - 1))
			var field: bool = p.x > Q[0] and p.x < Q[2] and p.z > Q[1] and p.z < Q[3]
			if p.x > pl[0] and p.x < pl[2] and p.z > pl[1] and p.z < pl[3] and R.randf() < 0.93:
				continue
			if m.r > 0.12 and not field and not far and R.randf() < 0.42: # grit and stones along the tracks
				var z2 := pow(R.randf(), 3.5) * 1.7 + 0.18
				put.call("pebble", Transform3D(Basis(Vector3(R.randfn(), 3, R.randfn()).normalized(), R.randf() * TAU).scaled(Vector3(z2, z2 * 0.55, z2 * R.randf_range(0.7, 1.3))), Vector3(p.x, ground(p.x, p.z) + 0.003, p.z)), Color.WHITE)
			if m.r > 0.35 and not field or R.randf() < m.r * 1.6:
				continue
			var hit := false
			for o in near(p.x, p.z):
				if o.has("low"):
					continue
				if inside(o, p.x, p.z, 0.05 if o.k == "c" else 0.0):
					hit = true
					break
			if hit:
				continue
			if R.randf() < 0.16: # small stones, mostly sunk
				var q := p + Vector3(R.randf_range(-0.2, 0.2), 0, R.randf_range(-0.2, 0.2))
				var z2 := pow(R.randf(), 4.0) * 1.5 + 0.22
				put.call("pebble", Transform3D(Basis(Vector3(R.randfn(), 3, R.randfn()).normalized(), R.randf() * TAU).scaled(Vector3(z2, z2 * 0.6, z2 * R.randf_range(0.7, 1.3))), Vector3(q.x, ground(q.x, q.z) + 0.004, q.z)), Color.WHITE)
			var n := nz.get_noise_2d(p.x, p.z)
			var kind := 0
			var s := R.randf_range(0.75, 1.25)
			if field:
				kind = 2
				s = R.randf_range(1.05, 1.35)
			elif n > 0.20 + 0.12 * F and R.randf() < 0.55:
				kind = 3
				s = R.randf_range(0.7, 1.05)
			elif n < -0.10 and R.randf() < 0.5:
				kind = 1
				s = R.randf_range(0.7, 1.15) * (1.0 - 0.25 * F)
			else:
				s *= 0.62 + 0.25 * F
			p.y = ground(p.x, p.z)
			var b := Basis(Vector3.UP, R.randf() * TAU).scaled(Vector3(s, s * R.randf_range(0.85, 1.15), s))
			var c := Color(R.randf(), R.randf(), (kind + 0.5) / 4.0, 1)
			put.call("tuft", Transform3D(b, p), c)
			if field: # wheat stands close
				for i in 2:
					var q := p + Vector3(R.randf_range(-0.34, 0.34), 0, R.randf_range(-0.34, 0.34))
					put.call("tuft", Transform3D(Basis(Vector3.UP, R.randf() * TAU).scaled(Vector3.ONE * R.randf_range(1.0, 1.35)), q), c)
		z += st
	for l in J.get("leaf", []):
		var c0 := Vector3(l[0], l[1], l[2])
		var s: float = l[3]
		var red := R.randf_range(look.leaf[0], look.leaf[1]) if absf(c0.x) < 100 else 0.0
		for i in [2, 3, 4][g.quality]:
			var d := Vector3(R.randfn(), R.randfn() * 0.7, R.randfn()) * s * 0.34
			var y := (Vector3.UP * 0.9 + d.normalized() * 0.7).normalized()
			var b := Basis(Quaternion(Vector3(0, 0, 1), y)).rotated(y, R.randf() * TAU).scaled(Vector3.ONE * s * R.randf_range(1.0, 1.5))
			put.call("leaf", Transform3D(b, c0 + d), Color(red * R.randf_range(0.6, 1.2), R.randf(), 0, clampf(0.55 + d.y / s, 0.2, 1.0)))
	for l in J.get("shrub", []):
		var c0 := Vector3(l[0], ground(l[0], l[2]), l[2])
		var s: float = l[3]
		for i in 9:
			var a := i * 0.7 + R.randf()
			var o := Vector3(cos(a), 0, sin(a))
			var y := (Vector3.UP * R.randf_range(0.4, 1.1) + o).normalized()
			put.call("leaf", Transform3D(Basis(Quaternion(Vector3(0, 0, 1), y)).rotated(y, R.randf() * TAU).scaled(Vector3.ONE * s * R.randf_range(0.6, 0.95)), c0 + o * s * R.randf_range(0.05, 0.42) + Vector3(0, s * R.randf_range(0.15, 0.5), 0)), Color(l[4] * R.randf_range(0.8, 1.1), R.randf(), 0, R.randf_range(0.4, 0.9)))
	var mats := {}
	for k in ["tuft", "leaf"]:
		var sm := ShaderMaterial.new()
		sm.shader = load("res://shaders/flora.gdshader")
		sm.set_shader_parameter("card", tex("tufts.png" if k == "tuft" else "branch.webp"))
		sm.set_shader_parameter("leaf", 0.0 if k == "tuft" else 1.0)
		sm.set_shader_parameter("noise_tex", noise)
		sm.set_shader_parameter("probe_moon", tex(id + "_probe_moon.png"))
		sm.set_shader_parameter("probe_fire", tex(id + "_probe_fire.png"))
		sm.set_shader_parameter("soil_tex", tex("grass.webp"))
		sm.set_shader_parameter("soil_tint", look.grass)
		sm.set_shader_parameter("sunlight", look.day)
		sm.set_shader_parameter("skylight", look.shade)
		mats[k] = sm
	mats.pebble = g.fx.mats.stone
	var meshes := {pebble = g.fx.gore["rock"][0], tuft = card(1.05, 0.86, false), leaf = twig()}
	for k in pat:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = meshes[k[0]]
		mm.instance_count = pat[k].size()
		for i in pat[k].size():
			mm.set_instance_transform(i, pat[k][i][0])
			mm.set_instance_color(i, pat[k][i][1])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = mats[k[0]]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
static func inside(s: Dictionary, x: float, z: float, r: float) -> bool:
	var dx: float = x - s.x
	var dz: float = z - s.z
	if s.k == "c":
		return dx * dx + dz * dz < (s.r + r) * (s.r + r)
	if s.k == "o":
		var c := cos(s.a)
		var n := sin(s.a)
		var u := dx * c - dz * n
		dz = dx * n + dz * c
		dx = u
	return absf(dx) < s.w * 0.5 + r and absf(dz) < s.d * 0.5 + r

## Particles that do not stop, and that belong to this place.
func keepgoing(kind: String, n: int, o: Dictionary) -> GPUParticles3D:
	var p: GPUParticles3D = g.fx.burst(kind, Vector3(0, -30, 0), n, o)
	p.reparent(self, true)
	return p

# ---------------------------------------------------------------- flames, smoke, flags, sails and sky
func dressing() -> void:
	var fl: Array = []
	for f in J.get("flame", []):
		fl.append([Vector3(f[0], f[1], f[2]), f[3]])
	for f in J.get("lamp", []):
		fl.append([Vector3(f[0], f[1], f[2]), 0.8])
	if not fl.is_empty():
		var fm := ShaderMaterial.new()
		fm.shader = load("res://shaders/flame.gdshader")
		fm.set_shader_parameter("noise_tex", noise)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = QuadMesh.new()
		mm.instance_count = fl.size()
		for i in fl.size():
			mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(0.115 * maxf(1.0, fl[i][1]), 0.21 * fl[i][1], 1)), fl[i][0]))
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = fm
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
	var bn: Array = J.get("banner", [])
	if not bn.is_empty():
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for i in 6:
			for j in 14:
				for q in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
					var u := Vector2((i + q[0]) / 6.0, (j + q[1]) / 14.0)
					st.set_normal(Vector3(0, 0, 1))
					st.set_tangent(Plane(1, 0, 0, 1))
					st.set_uv(u)
					st.add_vertex(Vector3((u.x - 0.5) * 0.94, -u.y * 2.0, 0))
		var ms := st.commit()
		var bm := ShaderMaterial.new()
		bm.shader = load("res://shaders/banner.gdshader")
		for q in [["noise_tex", "noise.png"], ["cloth_n", "cloth_n.webp"], ["probe_moon", id + "_probe_moon.png"], ["probe_fire", id + "_probe_fire.png"]]:
			bm.set_shader_parameter(q[0], tex(q[1]))
		for i in bn.size():
			var o := at("banner", i)
			var x := (at("bannerx", i) - o).normalized()
			var m := MeshInstance3D.new()
			m.mesh = ms
			m.material_override = bm
			m.extra_cull_margin = 0.5
			m.transform = Transform3D(Basis(x, Vector3.UP, x.cross(Vector3.UP)), o)
			add_child(m)
	var bz: Array = J.get("blaze", [])
	if not bz.is_empty():
		var R := RandomNumberGenerator.new()
		R.seed = 9
		for b in bz:
			for i in 9:
				var a := R.randf() * TAU
				var r := sqrt(R.randf()) * float(b[3]) * 0.50
				var h := R.randf_range(1.5, 3.6) * clampf(b[3] / 4.5, 0.7, 1.25)
				roof_l.append([Vector3(b[0] + cos(a) * r, b[1] + 0.55 + h * 0.2 - r * 0.25, b[2] + sin(a) * r * 0.6), h * 0.62, h, 0.0])
		roof = g.fx.flames(roof_l, 0.0)
		roof.custom_aabb = AABB(Vector3(-40, -4, -32), Vector3(80, 22, 64))
		roof.visible = false
		add_child(roof)
	if J.has("sails"):
		make_sails()
	if look.sky != "":
		sky = MeshInstance3D.new()
		var s := SphereMesh.new()
		s.radius = 120
		s.height = 240
		s.radial_segments = 48
		s.rings = 24
		sky.mesh = s
		sky_m = ShaderMaterial.new()
		sky_m.shader = load("res://shaders/sky.gdshader")
		sky_m.set_shader_parameter("pic", tex(look.sky))
		sky_m.set_shader_parameter("noise_tex", noise)
		sky_m.set_shader_parameter("power", 1.25)
		sky.material_override = sky_m
		sky.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		sky.sorting_offset = -100
		add_child(sky)
	for i in J.get("smoke", []).size():
		var p: GPUParticles3D = keepgoing("smoke", 14, {once = false, explode = 0.0, life = 5.5, dir = Vector3.UP, spread = 9.0, speed = 0.9, slow = 0.7, damp = 0.05, gravity = 0.10, size = 0.70, rad = 0.10, offset = 0.12, grow = [[0.0, 0.35], [1.0, 2.0]], color = [[0.0, Color(0.30, 0.22, 0.22, 0.0)], [0.12, Color(0.30, 0.22, 0.22, 0.30)], [1.0, Color(0.34, 0.24, 0.24, 0.0)]]})
		p.global_position = at("smoke", i)
		chims.append(p)
	if id == "chapel": # light standing in the damp air
		var B: Array = J.nave
		for q in [[Vector3(-1.5, 0.5, -10.4), 1.5, 0.9], [Vector3(-0.2, 0.5, -15.6), 1.6, 1.0], [Vector3(-1.8, 0.5, -20.8), 1.4, 0.8], [Vector3(2.0, 0.5, -30.0), 1.8, 0.7], [Vector3(1.0, 0.2, 14.0), 2.2, 0.7], [Vector3(-5.0, 0.2, 24.0), 2.4, 0.8], [Vector3(5.0, 0.2, 31.0), 2.2, 0.6], [Vector3(5.0, 0.2, 4.0), 2.0, 0.6]]:
			g.shaft(self, q[0], q[1], Vector3(-0.52, 0.80, 0.30).normalized(), 0.075 * q[2])
func make_sails() -> void:
	sails = Node3D.new()
	add_child(sails)
	sails.position = at("sails")
	var hub := Vector3.ZERO
	var bd := 99.0
	for s in J.solid:
		if s.k == "c" and s.r > 2.0 and Vector2(s.x - sails.position.x, s.z - sails.position.z).length() < bd:
			bd = Vector2(s.x - sails.position.x, s.z - sails.position.z).length()
			hub = Vector3(s.x, sails.position.y, s.z)
	var f := (sails.position - hub).normalized()
	sails.basis = Basis(Vector3.UP.cross(f), Vector3.UP, f)
	var spin := Node3D.new()
	sails.add_child(spin)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bx := func(c: Vector3, s: Vector3, r: float, col: Color) -> void:
		var b := Basis(Vector3(0, 0, 1), r)
		for a in 3:
			for e in [-1.0, 1.0]:
				var n := Vector3.ZERO
				n[a] = e
				var u := Vector3.ZERO
				u[(a + 1) % 3] = 1.0
				var v := n.cross(u)
				for q in [[-1, -1], [1, 1], [1, -1], [-1, -1], [-1, 1], [1, 1]]:
					st.set_color(col)
					st.set_normal(b * n)
					st.set_uv(Vector2(q[0] * s[(a + 1) % 3], q[1] * 0.5) + Vector2(c.x, c.y))
					st.set_tangent(Plane(b * u, 1.0))
					st.add_vertex(b * (c + (n + u * q[0] + v * q[1]) * s * 0.5))
	var wood := Color(0.115, 0.078, 0.052, 0.9)
	bx.call(Vector3(0, 0, 0.05), Vector3(0.42, 0.42, 0.5), 0.0, wood)
	for i in 4:
		var r := i * PI * 0.5
		bx.call(Vector3(0, 2.6, 0.12), Vector3(0.13, 5.2, 0.11), r, wood)
		bx.call(Vector3(0.98, 3.1, 0.16), Vector3(0.06, 3.9, 0.05), r, wood)
		for j in 10:
			bx.call(Vector3(0.48, 1.25 + j * 0.42, 0.14), Vector3(1.02, 0.05, 0.05), r, wood)
		for j in 4:
			if (i * 3 + j * 5) % 7 != 0: # some of the canvas is gone
				bx.call(Vector3(0.52, 1.66 + j * 0.96, 0.19), Vector3(0.88, 0.92, 0.015), r, Color(0.24, 0.20, 0.155, 0.95) * (0.85 + 0.06 * j))
	var m := MeshInstance3D.new()
	m.mesh = st.commit()
	m.material_override = Body.scrap_mat()
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spin.add_child(m)
	sails.set_meta("spin", spin)

# ---------------------------------------------------------------- from evening to ash
func wear() -> void: # give the whole game this place's light
	share("sun_dir", Vector3(J.sun[0], J.sun[1], J.sun[2]).normalized())
	share("probe_rect", Vector4(J.probe[0], J.probe[1], J.probe[2], J.probe[3]))
	share("fire_two", 1.0)
	share("fire_a", look.fire_a)
	share("fire_b", look.fire_b)
	share("gale", look.gale)
	Body.relight(id + "_")
	tint()
func tint() -> void:
	share("moon_k", (look.day_k as Vector3).lerp(Vector3(0.95, 0.52, 0.48), ash))
	share("low_light", (look.low as Vector3).lerp(Vector3(0.075, 0.034, 0.030), ash))
	share("body_k", look.body)
	share("blaze", Vector3(-26.0, 6.0, front) if id == "greyhaven" else Vector3(0, 0, front))
	share("gale", lerpf(look.gale, 1.7, ash))
	g.env.fog_light_color = (look.fog as Color).lerp(Color(0.26, 0.055, 0.030), ash)
	g.env.fog_density = lerpf(look.fog_d, 0.010, ash)
	g.sun.light_color = (look.sun as Color).lerp(Color(1.0, 0.30, 0.16), ash)
	if sky_m:
		sky_m.set_shader_parameter("ash", ash)
func tick(dt: float) -> void:
	if sky:
		sky.global_position = g.cam.global_position - Vector3(0, 4, 0)
	if sails:
		(sails.get_meta("spin") as Node3D).rotate_z(-dt * lerpf(0.32, 0.75, ash))
	if burning > 0.0:
		if roof: # each catches when the burning reaches it
			roof.visible = true
			for i in roof_l.size():
				var f: Array = roof_l[i]
				if f[3] < 1.0 and Vector2(f[0].x + 26.0, f[0].z - 6.0).length() < front - 1.0:
					f[3] = minf(1.0, f[3] + dt * 0.35)
					g.fx.flame_put(roof, i, f, f[3])
		pick -= dt
		if pick <= 0.0:
			pick = 0.35
			tend()
## Real flames only on the nearest burning roofs. The rest is in the light on the walls.
func tend() -> void:
	var P: Vector3 = g.view
	var l: Array = []
	for b in J.get("blaze", []):
		var p := Vector3(b[0], b[1], b[2])
		if Vector2(p.x + 26.0, p.z - 6.0).length() < front - 2.0:
			l.append([p.distance_squared_to(P), p, b[3]])
	l.sort_custom(func(a, b): return a[0] < b[0])
	var most: int = [4, 7, 10][g.quality]
	while fires.size() < mini(most, l.size()):
		var f: GPUParticles3D = keepgoing("fire", 26, {once = false, explode = 0.0, life = 1.1, dir = Vector3.UP, spread = 16.0, speed = 2.6, damp = 0.6, size = 1.15, rad = 1.5, offset = 0.0, grow = [[0.0, 0.7], [0.5, 1.0], [1.0, 0.45]], color = [[0.0, Color(1, 0.8, 0.6, 0.85)], [1.0, Color(0.8, 0.25, 0.08, 0)]]})
		var s: GPUParticles3D = keepgoing("smoke", 14, {once = false, explode = 0.0, life = 4.2, dir = Vector3(0.3, 1, 0.1), spread = 14.0, speed = 2.2, slow = 0.6, damp = 0.1, gravity = 0.4, size = 1.7, rad = 1.2, offset = 0.12, grow = [[0.0, 0.5], [1.0, 2.2]], color = [[0.0, Color(0.20, 0.07, 0.03, 0.0)], [0.14, Color(0.055, 0.040, 0.038, 0.62)], [1.0, Color(0.020, 0.018, 0.020, 0.0)]]})
		var e: GPUParticles3D = keepgoing("spark", 24, {once = false, explode = 0.0, life = 2.8, dir = Vector3(0.4, 1, 0.1), spread = 26.0, speed = 3.4, gravity = 0.5, damp = 0.2, size = 0.030, rad = 1.6, swirl = 1.6, color = [[0.0, Color(1, 0.75, 0.4)], [0.6, Color(1, 0.3, 0.06)], [1.0, Color(0.6, 0.05, 0.0, 0.0)]]})
		fires.append([f, s, e, Vector3.INF])
	var want := l.slice(0, fires.size())
	for f in fires: # the ones already in the right place stay there
		if not want.any(func(w): return w[1] == f[3]):
			f[3] = Vector3.INF
	for w in want:
		if fires.any(func(f): return f[3] == w[1]):
			continue
		for f in fires:
			if f[3] == Vector3.INF:
				f[3] = w[1]
				for i in 3:
					f[i].global_position = w[1] + Vector3(0, [0.0, 0.8, 0.4][i], 0)
					f[i].restart()
				break
