class_name Magic extends Node3D
## Five distinct schools. Blood is a physical, scene-lit occult liquid, separate from injury gore.
const NAMES := ["Fire", "Blood", "Earth", "Lightning", "Celestial"]
const CALLS := ["Meteor", "Sanguine Burst", "Earthrend", "Stormfall", "Falling Star"]
const TINT := [Color(1.0, 0.40, 0.11), Color(0.46, 0.085, 0.115), Color(0.72, 0.66, 0.22), Color(0.52, 0.60, 1.0), Color(0.88, 0.72, 0.41)]
const HOT := [[0.0, Color(1, 0.85, 0.6)], [0.4, Color(1, 0.45, 0.15)], [1.0, Color(0.8, 0.08, 0.0, 0.0)]]
# Existing prototype balance, not approved final combat coefficients.
# The charged sacrifice uses the earlier 6% proposed tuning, and the 10% floor is mandatory.
const BLOOD_SACRIFICE_FRACTION := 0.06
const BLOOD_HP_FLOOR := 0.10
const BLOOD_PROJECTILE_DAMAGE := 15.0
const BLOOD_BURST_DAMAGE := 44.0
const BLOOD_TINT := Color(0.44, 0.040, 0.060)
const BLOOD_EDGE := Color(0.56, 0.065, 0.098)
const BLOOD_RIBBON_CAP := 48
const BLOOD_DROPLET_CAP := 48
const BLOOD_TUBE_SIDES := 6
const FIRE_LOBE_CAP := 24
var g: Node3D
var fx: Fx
var am := ArrayMesh.new()
var blood_am := ArrayMesh.new()
var earth_am := ArrayMesh.new()
var ribbon_mesh: MeshInstance3D
var blood_ribbon_mesh: MeshInstance3D
var earth_ribbon_mesh: MeshInstance3D
var earth_shards: Array[ArrayMesh] = []
var earth_pillar: ArrayMesh
var earth_gather: MeshInstance3D
var celestial_prism: ArrayMesh
var celestial_gather: MeshInstance3D
var celestial_orbit_mesh: ArrayMesh
var blood_charge: MeshInstance3D
var blood_drops: Array[Dictionary] = []
var blood_drop_pool: Array[MeshInstance3D] = []
var blood_spear: ArrayMesh
var blood_drop_mesh: ArrayMesh
var fire_quad := QuadMesh.new()
var fire_gather: MeshInstance3D
var fire_lobes: Array[Dictionary] = []
var fire_lobe_pool: Array[MeshInstance3D] = []
var floor_bounds := [-11.6, -9.6, 11.6, 8.8]
var ribbons: Array = []
var shots: Array = []
var wells: Array = []
var bits: Array[MeshInstance3D] = []   # what hangs round the head of the staff
var orb: MeshInstance3D
var sign_: MeshInstance3D
var sign_k := 0.0
var wait := 0.0
var sprout := 0.0
var life := 0.0
var gather: Array = []
var mats := {}
func make(game: Node3D) -> Magic:
	g = game
	fx = game.fx
	var m := MeshInstance3D.new()
	m.mesh = am
	m.material_override = fx.sh("trail")
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	ribbon_mesh = m
	blood_ribbon_mesh = MeshInstance3D.new()
	blood_ribbon_mesh.mesh = blood_am
	blood_ribbon_mesh.material_override = ShaderMaterial.new()
	blood_ribbon_mesh.material_override.shader = preload("res://shaders/blood_trail.gdshader")
	blood_ribbon_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(blood_ribbon_mesh)
	earth_ribbon_mesh = MeshInstance3D.new()
	earth_ribbon_mesh.mesh = earth_am
	earth_ribbon_mesh.material_override = fx.sh("earth_fracture")
	earth_ribbon_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(earth_ribbon_mesh)
	update_floor_bounds(g.room.bounds)
	mats.crystal = fx.sh("crystal")
	mats.orb = fx.sh("orb")
	mats.sigil = fx.sh("sigil")
	mats.well = ShaderMaterial.new()
	mats.well.shader = preload("res://shaders/celestial_lattice.gdshader")
	mats.earth_stone = fx.sh("earth_shard")
	mats.celestial = ShaderMaterial.new()
	mats.celestial.shader = preload("res://shaders/celestial_prism.gdshader")
	mats.orbit = ShaderMaterial.new()
	mats.orbit.shader = preload("res://shaders/celestial_orbit.gdshader")
	celestial_orbit_mesh = make_celestial_orbit()
	for i in 3:
		earth_shards.append(make_earth_shape(i, false))
	earth_pillar = make_earth_shape(1, true)
	earth_gather = earth_piece(1, 0.65)
	earth_gather.visible = false
	add_child(earth_gather)
	celestial_prism = make_celestial_prism()
	celestial_gather = celestial_piece()
	celestial_gather.visible = false
	add_child(celestial_gather)
	# Separate physical liquid: no emission, no red light, no injury mark interaction.
	var blood := StandardMaterial3D.new()
	blood.albedo_color = BLOOD_TINT
	blood.roughness = 0.24
	blood.metallic = 0.0
	blood.metallic_specular = 0.70
	blood.emission_enabled = false
	blood.cull_mode = BaseMaterial3D.CULL_DISABLED
	mats.blood_liquid = blood
	blood_spear = make_blood_spear()
	blood_drop_mesh = make_liquid_mesh([[-0.54, 0.003], [-0.43, 0.28], [-0.15, 0.43], [0.14, 0.35], [0.58, 0.003]], 8)
	mats.fire_body = fx.sh("fire_bolt_body")
	fire_quad.size = Vector2.ONE
	fire_gather = fire_piece()
	fire_gather.visible = false
	add_child(fire_gather)
	blood_charge = blood_piece()
	blood_charge.visible = false
	add_child(blood_charge)
	orb = ball(0.16)
	add_child(orb)
	orb.visible = false
	sign_ = plane(3.6, mats.sigil)
	add_child(sign_)
	sign_.visible = false
	return self
## Arena dimensions also configure projectile/culling bounds for the outdoor opening.
func update_floor_bounds(bounds: Array) -> void:
	if bounds.size() != 4:
		return
	floor_bounds = bounds.duplicate()
	var lo := Vector3(float(bounds[0]) - 8.0, -5.0, float(bounds[1]) - 8.0)
	var hi := Vector3(float(bounds[2]) + 8.0, 24.0, float(bounds[3]) + 8.0)
	var box := AABB(lo, hi - lo)
	ribbon_mesh.custom_aabb = box
	blood_ribbon_mesh.custom_aabb = box
	earth_ribbon_mesh.custom_aabb = box
func inside_floor(p: Vector3) -> bool:
	return p.x >= float(floor_bounds[0]) and p.z >= float(floor_bounds[1]) and p.x <= float(floor_bounds[2]) and p.z <= float(floor_bounds[3])

## Original irregular angular rock wedge. Flat facets, quiet mineral variation,
## no self-illumination. Pillar variant starts exactly at ground.
func make_earth_shape(variant: int, anchored: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	const SEG := 5
	var profile := [[-0.48, 0.045], [-0.24, 0.18], [0.10, 0.23], [0.34, 0.13], [0.52, 0.011]]
	var palette := [Color(0.22,0.20,0.18), Color(0.36,0.31,0.26), Color(0.45,0.41,0.35), Color(0.28,0.25,0.22), Color(0.38,0.37,0.34)]
	for i in profile.size() - 1:
		for j in SEG:
			var points := []
			for pair in [[i, j], [i+1,j], [i+1,j+1], [i,j+1]]:
				var a := float(pair[1]) * TAU / SEG + float(variant) * 0.24 + float(pair[0]) * 0.13
				var y: float = profile[pair[0]][0]
				var r: float = profile[pair[0]][1] * (1.0 + 0.18*sin(a*3.0+variant*2.3+float(pair[0])))
				var shift := Vector3(sin(y*4.0+variant)*0.035, 0, cos(y*3.2+variant)*0.025)
				points.append(Vector3(cos(a)*r*(2.7 if anchored else 1.0), y+0.48 if anchored else y, sin(a)*r*(2.2 if anchored else 1.0))+shift)
			var c: Color = palette[posmod(j+i*2+variant, palette.size())]
			for k in [0,2,1,0,3,2]:
				st.set_color(c)
				st.add_vertex(points[k])
	st.generate_normals()
	return st.commit()

func earth_piece(variant: int, s: float, pillar := false) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = earth_pillar if pillar else earth_shards[posmod(variant, earth_shards.size())]
	m.material_override = mats.earth_stone
	m.scale = Vector3.ONE * s
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m

## A compact solid radiant gemstone, built from ordered geometric facets.
func make_celestial_prism() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	var top := Vector3(0, 0.30, 0)
	var base := Vector3(0, -0.26, 0)
	var ring := [Vector3(0.115,0,0), Vector3(0,0,0.095), Vector3(-0.115,0,0), Vector3(0,0,-0.095)]
	var colors := [Color(0.95,0.77,0.34),Color(0.52,0.33,0.08),Color(1.0,0.91,0.64),Color(0.72,0.54,0.20)]
	for i in 4:
		var j := posmod(i+1,4)
		var c: Color = colors[i]
		for p in [top, ring[j],ring[i],base,ring[i],ring[j]]:
			st.set_color(c)
			st.add_vertex(p)
	st.generate_normals()
	return st.commit()

## Low-poly genuine 3D segmented armature. Three arcs and their inset brass/ivory
## collars form a rotating astronomical instrument, not a flat screen glyph.
func make_celestial_orbit() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	const PARTS := 48
	const SIDES := 4
	for i in PARTS:
		if i % 16 >= 14:
			continue
		for j in SIDES:
			var points := []
			var tint := Color(0.92,0.61,0.22,0.90) if i % 8 else Color(1.0,0.90,0.57,1.0)
			for pair in [[i,j],[i+1,j],[i+1,j+1],[i,j+1]]:
				var phase := float(pair[0])*TAU/PARTS
				var roll := float(pair[1])*TAU/SIDES
				var arc := posmod(pair[0],16)
				var taper := clampf(minf(float(arc),14.0-float(arc))*0.45+0.25,0.25,1.0)
				var width := (0.046 if i%8 else 0.075)*taper
				var radius := 1.0+cos(roll)*width
				points.append(Vector3(cos(phase)*radius,sin(roll)*width,sin(phase)*radius))
			for n in [0,2,1,0,3,2]:
				st.set_color(tint)
				st.add_vertex(points[n])
	st.generate_normals()
	return st.commit()

func orbit_piece() -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = celestial_orbit_mesh
	m.material_override = mats.orbit
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.set_instance_shader_parameter("reveal", 0.0)
	return m

func celestial_piece() -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = celestial_prism
	m.material_override = mats.celestial
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m

func blood_cost(P: Player) -> float:
	return P.max_hp * BLOOD_SACRIFICE_FRACTION
func can_pay_blood(P: Player) -> bool:
	return not P.dead and P.hp - blood_cost(P) >= P.max_hp * BLOOD_HP_FLOOR
func pay_blood(P: Player) -> bool:
	if not can_pay_blood(P):
		return false
	P.hp = maxf(P.max_hp * BLOOD_HP_FLOOR, P.hp - blood_cost(P))
	return true

## Tapered aerodynamic liquid mass, generated once; +Y points toward the tip.
func make_blood_spear() -> ArrayMesh:
	return make_liquid_mesh([[-0.55, 0.004], [-0.42, 0.050], [-0.24, 0.112], [0.03, 0.135], [0.26, 0.090], [0.55, 0.003]], 10)

## Closed tapered lathe, smooth analytic normals and irregular organic cross section.
func make_liquid_mesh(profile: Array, seg: int) -> ArrayMesh:
	var V := PackedVector3Array()
	var N := PackedVector3Array()
	var I := PackedInt32Array()
	for i in profile.size():
		var slope: float = (profile[mini(i + 1, profile.size() - 1)][1] - profile[maxi(i - 1, 0)][1]) / maxf(0.001, profile[mini(i + 1, profile.size() - 1)][0] - profile[maxi(i - 1, 0)][0])
		for j in seg:
			var angle := float(j) * TAU / seg
			var h: float = profile[i][0]
			var r: float = profile[i][1] * (1.0 + 0.075 * sin(angle * 3.0 + h * 7.0))
			V.append(Vector3(cos(angle) * r, h, sin(angle) * r))
			N.append(Vector3(cos(angle), -slope, sin(angle)).normalized())
	for i in profile.size() - 1:
		for j in seg:
			var a := i * seg + j
			var b := i * seg + posmod(j + 1, seg)
			var c := (i + 1) * seg + j
			var d := (i + 1) * seg + posmod(j + 1, seg)
			I.append_array(PackedInt32Array([a, d, c, a, b, d]))
	var low := V.size()
	V.append(Vector3(0.0, float(profile[0][0]), 0.0))
	N.append(Vector3.DOWN)
	var high := V.size()
	V.append(Vector3(0.0, float(profile[-1][0]), 0.0))
	N.append(Vector3.UP)
	var last_ring := (profile.size() - 1) * seg
	for j in seg:
		var next := posmod(j + 1, seg)
		I.append_array(PackedInt32Array([low, j, next, high, last_ring + next, last_ring + j]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = V
	arrays[Mesh.ARRAY_NORMAL] = N
	arrays[Mesh.ARRAY_INDEX] = I
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh

func blood_piece() -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = blood_spear
	m.material_override = mats.blood_liquid
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m
func blood_droplets(at: Vector3, d: Vector3, count: int) -> void:
	# Core projectile/tendril stays readable with gore off; spare droplets are cosmetic.
	var n := count if bool(g.save.get("gore", true)) else mini(count, 2)
	n = mini(n, BLOOD_DROPLET_CAP - blood_drops.size())
	for i in n:
		var m: MeshInstance3D
		if blood_drop_pool.is_empty():
			m = MeshInstance3D.new()
			m.mesh = blood_drop_mesh
			m.material_override = mats.blood_liquid
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(m)
		else:
			m = blood_drop_pool.pop_back()
		var forward := (d.normalized() + Vector3(randf_range(-0.6, 0.6), randf_range(0.0, 0.6), randf_range(-0.6, 0.6))).normalized()
		var speed := randf_range(1.7, 4.5)
		var size_ := randf_range(0.036, 0.082)
		m.global_position = at
		aim_blood_piece(m, forward)
		m.scale = Vector3(size_ * 1.30, size_ * 1.88, size_ * 1.30)
		m.visible = true
		var duration := randf_range(0.23, 0.43)
		blood_drops.append({m = m, v = forward * speed, t = duration, max_t = duration, sz = size_})
func tick_blood_drops(dt: float) -> void:
	for i in range(blood_drops.size() - 1, -1, -1):
		var b: Dictionary = blood_drops[i]
		b.t -= dt
		b.v *= maxf(0.0, 1.0 - dt * 2.5)
		b.v.y -= dt * 9.8
		b.m.global_position += b.v * dt
		if b.v.length_squared() > 0.001:
			aim_blood_piece(b.m, b.v)
		var shrink := clampf(b.t / 0.15, 0.22, 1.0)
		var width: float = b.sz * 1.30 * shrink
		b.m.scale = Vector3(width, width * (1.20 + minf(0.65, b.v.length() * 0.09)), width)
		var p: Vector3 = b.m.global_position
		if b.t <= 0.0 or p.y <= g.ground(p.x, p.z) + 0.015:
			b.m.visible = false
			blood_drop_pool.append(b.m)
			blood_drops.remove_at(i)

func ball(r: float) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2
	s.radial_segments = 20
	s.rings = 12
	m.mesh = s
	m.material_override = mats.orb
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m
func plane(size: float, mt: Material) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(size, size)
	m.mesh = q
	m.material_override = mt
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m
func bit(kind: String, s: float, c: Color, glow := 0.4) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = fx.gore["rock"][0] if kind == "rock" else fx.crystal_mesh() if kind == "crystal" else fx.drop_mesh()
	m.material_override = fx.mats.stone if kind == "rock" else mats.crystal if kind == "crystal" else mats.blood_liquid if kind == "blood" else fx.mats.drop
	m.scale = Vector3.ONE * s
	if kind == "crystal":
		m.set_instance_shader_parameter("tint", Color(c, 1.0))
		m.set_instance_shader_parameter("heat", glow)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m

# ---------------------------------------------------------------- ribbons of light
## kind: 0 flame, 1 scene-lit blood, 2 lightning, 3 starlight, 4 roots
func ribbon(kind: int, c: Color, w: float, keep: int, last := 0.35) -> Dictionary:
	if kind == 1:
		prune_blood_ribbons()
	var r := {k = kind, c = c, w = w, n = keep, p = PackedVector3Array(), t = 0.0, last = last, live = true, s = randf(), fade = 1.0, flat = false}
	ribbons.append(r)
	return r
func line(kind: int, pts: PackedVector3Array, c: Color, w: float, last: float, flat := false, presentation := {}) -> void:
	if kind == 1:
		prune_blood_ribbons()
	var seed_ := float(presentation.seed_override) if presentation.has("seed_override") else randf()
	var r := {k = kind, c = c, w = w, n = pts.size(), p = pts, t = 0.0, last = last, live = false, s = seed_, fade = 1.0, flat = flat}
	r.merge(presentation, false)
	ribbons.append(r)
func prune_blood_ribbons() -> void:
	var count := 0
	var first_finished := -1
	for i in ribbons.size():
		if ribbons[i].k == 1:
			count += 1
			if not ribbons[i].live and first_finished < 0:
				first_finished = i
	if count >= BLOOD_RIBBON_CAP and first_finished >= 0:
		ribbons.remove_at(first_finished)
func draw_ribbons(dt: float) -> void:
	am.clear_surfaces()
	blood_am.clear_surfaces()
	earth_am.clear_surfaces()
	for i in range(ribbons.size() - 1, -1, -1):
		var r: Dictionary = ribbons[i]
		if not r.live:
			r.t += dt
			r.fade = 1.0 - r.t / r.last
			if r.fade <= 0.0:
				ribbons.remove_at(i)
				continue
	draw_ribbon_group(am, 0)
	draw_ribbon_group(earth_am, 4)
	draw_blood_tubes()

## One pooled opaque draw surface for all occult-liquid tendrils. Cross sections
## are actual six-sided tubes with smooth radial normals rather than billboards.
func draw_blood_tubes() -> void:
	# Count first so the mobile render path allocates one packed buffer per
	# attribute, not temporary arrays per segment.
	var active: Array = []
	var vertex_count := 0
	var index_count := 0
	for r in ribbons:
		if r.k != 1 or r.p.size() < 2:
			continue
		if active.size() >= BLOOD_RIBBON_CAP:
			break
		active.append(r)
		vertex_count += r.p.size() * BLOOD_TUBE_SIDES
		index_count += (r.p.size() - 1) * BLOOD_TUBE_SIDES * 6
	if vertex_count == 0:
		return
	var V := PackedVector3Array()
	var N := PackedVector3Array()
	var C := PackedColorArray()
	var U := PackedVector2Array()
	var W := PackedVector2Array()
	var I := PackedInt32Array()
	V.resize(vertex_count)
	N.resize(vertex_count)
	C.resize(vertex_count)
	U.resize(vertex_count)
	W.resize(vertex_count)
	I.resize(index_count)
	var v := 0
	var qi := 0
	for r in active:
		var P: PackedVector3Array = r.p
		var n := P.size()
		var base := v
		var L := 0.0
		var fade := pow(clampf(float(r.fade), 0.0, 1.0), 0.62)
		var col: Color = r.c
		var extend := 1.0
		if r.has("burst_origin"):
			extend = 1.0 - pow(1.0 - clampf((r.t + 0.025) / 0.095, 0.0, 1.0), 2.0)
			extend *= 1.0 - 0.12 * smoothstep(0.30, float(r.last), r.t)
		for j in n:
			var tangent := (P[mini(j + 1, n - 1)] - P[maxi(j - 1, 0)]).normalized()
			if tangent.length_squared() < 0.001:
				tangent = Vector3.FORWARD
			var side := tangent.cross(Vector3.UP).normalized()
			if side.length_squared() < 0.001:
				side = tangent.cross(Vector3.RIGHT).normalized()
			var up := tangent.cross(side).normalized()
			var t := float(j) / float(n - 1)
			if j > 0:
				L += P[j].distance_to(P[j - 1])
			var envelope := pow(maxf(0.015, sin(PI * t)), 0.62)
			var thick := float(r.w) * envelope * fade * (0.88 + 0.12 * sin(L * 14.0 - life * 6.0 + r.s * TAU))
			var center: Vector3 = P[j]
			if r.has("burst_origin"):
				var origin: Vector3 = r.burst_origin
				center = origin.lerp(center, extend)
			center += up * (envelope * thick * 0.12 * sin(L * 11.0 + life * 5.0 + r.s * TAU))
			for k in BLOOD_TUBE_SIDES:
				var a := TAU * float(k) / BLOOD_TUBE_SIDES
				var radial := (side * cos(a) + up * sin(a)).normalized()
				var r2 := thick * (1.0 + 0.07 * sin(a * 2.0 + L * 6.0 + r.s * TAU))
				V[v] = center + radial * r2
				N[v] = radial
				C[v] = col
				U[v] = Vector2(L, float(k) / BLOOD_TUBE_SIDES)
				W[v] = Vector2(1.0, r.s)
				v += 1
			if j > 0:
				for k in BLOOD_TUBE_SIDES:
					var a := base + (j - 1) * BLOOD_TUBE_SIDES + k
					var b := base + (j - 1) * BLOOD_TUBE_SIDES + posmod(k + 1, BLOOD_TUBE_SIDES)
					var c := base + j * BLOOD_TUBE_SIDES + k
					var d := base + j * BLOOD_TUBE_SIDES + posmod(k + 1, BLOOD_TUBE_SIDES)
					I[qi] = a
					I[qi + 1] = d
					I[qi + 2] = c
					I[qi + 3] = a
					I[qi + 4] = b
					I[qi + 5] = d
					qi += 6
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = V
	arrays[Mesh.ARRAY_NORMAL] = N
	arrays[Mesh.ARRAY_COLOR] = C
	arrays[Mesh.ARRAY_TEX_UV] = U
	arrays[Mesh.ARRAY_TEX_UV2] = W
	arrays[Mesh.ARRAY_INDEX] = I
	blood_am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)

func draw_ribbon_group(target: ArrayMesh, group: int) -> void:
	var total := 0
	var idx := 0
	for r in ribbons:
		if r.k == 1 or (r.k == 4) != (group == 4):
			continue
		var n: int = r.p.size()
		if n > 1:
			total += n * 2
			idx += (n - 1) * 6
	if total == 0:
		return
	var V := PackedVector3Array()
	var C := PackedColorArray()
	var U := PackedVector2Array()
	var W := PackedVector2Array()
	var I := PackedInt32Array()
	V.resize(total)
	C.resize(total)
	U.resize(total)
	W.resize(total)
	I.resize(idx)
	var v := 0
	var q := 0
	var eye: Vector3 = g.cam.global_position
	for r in ribbons:
		if r.k == 1 or (r.k == 4) != (group == 4):
			continue
		var P: PackedVector3Array = r.p
		var n := P.size()
		if n < 2:
			continue
		var L := 0.0
		var kind: int = r.k
		var even := kind == 2 or kind == 4
		var c: Color = r.c
		var two := Vector2(kind, r.s)
		for j in n:
			var here := P[j]
			var s: Vector3 = (P[mini(j + 1, n - 1)] - P[maxi(j - 1, 0)]).cross(Vector3.UP if r.flat else eye - here).normalized()
			var t := j / float(n - 1)
			var w: float = r.w
			if not even:
				w *= sqrt(t)

			if j > 0:
				L += here.distance_to(P[j - 1])
				I[q] = v - 2
				I[q + 1] = v - 1
				I[q + 2] = v + 1
				I[q + 3] = v - 2
				I[q + 4] = v + 1
				I[q + 5] = v
				q += 6
			c.a = r.fade * (1.0 if even else t)
			V[v] = here - s * w
			V[v + 1] = here + s * w
			C[v] = c
			C[v + 1] = c
			U[v] = Vector2(L, 0)
			U[v + 1] = Vector2(L, 1)
			W[v] = two
			W[v + 1] = two
			v += 2
	var A := []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = V
	A[Mesh.ARRAY_COLOR] = C
	A[Mesh.ARRAY_TEX_UV] = U
	A[Mesh.ARRAY_TEX_UV2] = W
	A[Mesh.ARRAY_INDEX] = I
	target.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
func push(r: Dictionary, p: Vector3) -> void:
	var P: PackedVector3Array = r.p
	P.append(p)
	if P.size() > r.n:
		P.remove_at(0)
	r.p = P
func bolt(a: Vector3, b: Vector3, c: Color, w := 0.10, rough := 0.16, forks := 2, last := 0.22) -> void:
	var P := PackedVector3Array([a, b])
	var amp := a.distance_to(b) * rough
	for k in (5 if forks > 0 else 4):
		var Q := PackedVector3Array()
		for i in P.size() - 1:
			Q.append(P[i])
			Q.append((P[i] + P[i + 1]) * 0.5 + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * amp)
		Q.append(P[-1])
		P = Q
		amp *= 0.52
	line(2, P, c, w, last * randf_range(0.8, 1.3))
	for i in forks:
		var s := P[randi_range(3, P.size() - 6)]
		bolt(s, s + (b - a) * randf_range(0.12, 0.30) + Vector3(randf_range(-1, 1), randf_range(-0.7, 0.4), randf_range(-1, 1)) * a.distance_to(b) * 0.16, c, w * 0.5, rough, 0, last * 0.7)

# ---------------------------------------------------------------- the ordinary attack
func hurt(e: Enemy, d: float, dir: Vector3, o := {}) -> void:
	e.hurt(d, dir, o)
func near(at: Vector3, r: float) -> Array:
	return g.enemies.filter(func(e): return e.alive and not (e.state == "rise" and e.time < 0) and Vector2(e.position.x - at.x, e.position.z - at.z).length() < r + e.rad() and blood_clear_line(at, e.position))
func basic(P: Player, a: Vector3, combo: String) -> void:
	if P.dead:
		return
	var at := P.tip()
	if g.has_method("sfx_cast"):
		g.sfx_cast(P.el, at, 0.8, P.get_instance_id())
	var fan := combo == "sweep"
	var c: Color = TINT[P.el]
	if P.el == 0:
		fx.flash(at, c, 2.6, 5.5, 0.22)
	elif P.el == 3 or P.el == 4:
		fx.flash(at, c, 1.6, 4.0, 0.12)
	g.kick(a, 0.05)
	match P.el:
		0:
			fx.burst("fire", at, 8, {dir = a, spread = 24.0, speed = 4.5, damp = 5.0, size = 0.24, life = 0.32, rad = 0.05, offset = 0.2})
			fx.burst("spark", at, 16, {dir = a, spread = 34.0, speed = 8.0, damp = 2.0, gravity = -3.0, size = 0.030, life = 0.45, swirl = 1.0, color = HOT})
			if fan:
				for i in 5:
					fire(at, a.rotated(Vector3.UP, (i - 2) * 0.24), 12.0, 0.38, 0.0, i)
			else:
				for i in 2: # two flames winding round each other
					fire(at, a, 15.0, 0.85, 0.34, i)
		1:
			var shown := 3 if fan else 2
			blood_droplets(at, a, 6)
			for i in shown:
				var d := a.rotated(Vector3.UP, (i - 1) * 0.30 if fan else (i - 0.5) * 0.03).normalized()
				var q := {k = "blood", p = at, v = d * 13.0, t = 0.0, life = 0.62 if fan else 0.85, dmg = BLOOD_PROJECTILE_DAMAGE, amp = 0.0, pierce = true, hit = {}, drop_wait = 0.06}
				q.rib = ribbon(1, BLOOD_EDGE, 0.102, 13, 0.25)
				q.m = blood_piece()
				add_child(q.m)
				q.m.global_position = at
				# The spear's long axis follows real projectile travel.
				aim_blood_piece(q.m, d)
				shots.append(q)
		2:
			for i in (4 if fan else 3): # stones lift, hang for a moment, and go
				var size_ := randf_range(1.2, 1.9) if i % 3 else 1.46
				var s := earth_piece(i, size_ * 0.58)
				add_child(s)
				var d := a.rotated(Vector3.UP, (i - 1.5) * 0.26 if fan else (i - 1) * 0.05)
				var side := a.cross(Vector3.UP) * (i - 1) * 0.42
				shots.append({k = "stone", p = at + side, v = d * 19.0, t = -0.05 - 0.07 * i, life = 0.7, dmg = 15.0, m = s, hit = {}, spin = Vector3(randf(), randf(), randf()).normalized()})
				fx.dust(P.position + side * 1.5 + a * 0.6, 3, 0.5)
		3:
			var used := {}
			for i in (3 if fan else 1):
				chain(at, a.rotated(Vector3.UP, (i - 1) * 0.45 if fan else 0.0), 4 if not fan else 2, 19.0 if not fan else 13.0, used)
		4:
			for i in (4 if fan else 3):
				var d := a.rotated(Vector3.UP, (i - 1.5) * 0.7 if fan else (i - 1) * 0.55) + Vector3(0, 0.25, 0)
				var q := {k = "star", p = at, v = d * 9.0, t = 0.0, life = 1.3, dmg = 13.0, hit = {}, home = true}
				q.rib = ribbon(3, c, 0.052, 18, 0.31)
				q.m = celestial_piece()
				add_child(q.m)
				q.m.global_position = at
				aim_blood_piece(q.m, d)
				shots.append(q)
			fx.burst("star", at, 8, {dir = a, spread = 60.0, speed = 3.0, damp = 3.0, size = 0.06, life = 0.6})
func aim_blood_piece(m: MeshInstance3D, d: Vector3) -> void:
	var y := d.normalized()
	var x := y.cross(Vector3.UP).normalized()
	if x.length_squared() < 0.001:
		x = y.cross(Vector3.RIGHT).normalized()
	m.basis = Basis(x, y, x.cross(y))

## Shared one-quad material, replaces the old additive orb head. The mesh is
## projected onto the actual game camera then aligned with world travel.
func fire_piece() -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = fire_quad
	m.material_override = mats.fire_body
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m
func shape_fire(m: MeshInstance3D, at: Vector3, direction: Vector3, length_: float, width: float) -> void:
	var z: Vector3 = (g.cam.global_position - at).normalized()
	if z.length_squared() < 0.001:
		z = Vector3.UP
	var x: Vector3 = (direction - z * direction.dot(z)).normalized()
	if x.length_squared() < 0.001:
		x = Vector3.RIGHT
	var y: Vector3 = z.cross(x).normalized()
	m.global_transform = Transform3D(Basis(x * length_, y * width, z), at - x * length_ * 0.22)

## Bounded contact tongues. Their time and positions are presentation only.
func fire_impact_lobes(at: Vector3, d: Vector3, strength := 1.0) -> void:
	var count := 3 if int(g.quality) == 0 else 5
	for i in mini(count, FIRE_LOBE_CAP - fire_lobes.size()):
		var m: MeshInstance3D
		if fire_lobe_pool.is_empty():
			m = fire_piece()
			add_child(m)
		else:
			m = fire_lobe_pool.pop_back()
		var a := TAU * float(i) / count
		var side := Vector3(cos(a), 0.0, sin(a)) * 0.60
		var v := (side + Vector3.UP * (0.64 + 0.18 * sin(a * 2.0)) - d * 0.30).normalized()
		m.visible = true
		m.set_instance_shader_parameter("seed", fposmod(float(i) * 0.237 + life * 0.31, 1.0))
		m.set_instance_shader_parameter("fade", 1.0)
		m.set_instance_shader_parameter("power", 0.86)
		shape_fire(m, at + v * 0.18, v, 0.70 * strength, 0.46 * strength)
		fire_lobes.append({m = m, at = at, d = v, age = 0.0, end = 0.38 + 0.04 * (i % 3), power = strength})
func tick_fire_lobes(dt: float) -> void:
	for i in range(fire_lobes.size() - 1, -1, -1):
		var b: Dictionary = fire_lobes[i]
		b.age += dt
		var u := clampf(b.age / b.end, 0.0, 1.0)
		if u >= 1.0:
			b.m.visible = false
			fire_lobe_pool.append(b.m)
			fire_lobes.remove_at(i)
			continue
		var v: Vector3 = b.d
		var p: Vector3 = b.at + v * (0.12 + 0.60 * sin(u * PI * 0.5))
		var fade := 1.0 - smoothstep(0.23, 1.0, u)
		b.m.set_instance_shader_parameter("fade", fade)
		shape_fire(b.m, p, v, float(b.power) * (0.65 + 0.38 * sin(u * PI)), float(b.power) * (0.37 + 0.16 * sin(u * PI)))

func fire(at: Vector3, d: Vector3, v: float, life_: float, amp: float, i: int) -> void:
	var q := {k = "fire", p = at, v = d * v, t = 0.0, life = life_, dmg = 20.0, amp = amp, ph = i * PI, w = 13.0, hit = {}}
	q.rib = ribbon(0, TINT[0], 0.13, 12, 0.21)
	q.m = fire_piece()
	q.m.set_instance_shader_parameter("seed", float(i) * 0.173 + fposmod(life * 0.37, 1.0))
	q.wake_wait = 0.04
	q.wake_lane = i
	add_child(q.m)
	shape_fire(q.m, at, d, 1.37 if amp > 0 else 1.20, 0.50 if amp > 0 else 0.42)
	shots.append(q)
func chain(at: Vector3, a: Vector3, jumps: int, dmg: float, used: Dictionary) -> void:
	var p := at
	for j in jumps:
		var best: Enemy = null
		var bd := 99.0
		for e in near(p, 9.0 if j == 0 else 4.2):
			if used.has(e):
				continue
			var d: Vector3 = e.position - p
			d.y = 0
			# The visible bolt still starts at the animated staff tip. First-hop
			# direction comes from the Vessel's cast heading so a close thrall
			# between body and tip cannot become unreachable by Lightning.
			var heading: Vector3 = e.position - g.player.position if j == 0 else d
			heading.y = 0
			var dot := heading.normalized().dot(a) if heading.length_squared() > 0.001 else 1.0
			var l := d.length() * (1.0 if j > 0 else 2.0 - dot)
			if (j > 0 or dot > 0.45) and l < bd:
				bd = l
				best = e
		if best == null:
			if j == 0:
				var q := at + a * 5.0 - Vector3(0, at.y - 0.1, 0)
				bolt(at, q, TINT[3], 0.09, 0.14, 3)
				zap(q, 0.6)
			return
		used[best] = true
		var c := best.chest()
		bolt(p, c, TINT[3], 0.11 if j == 0 else 0.08, 0.13, 2 if j == 0 else 1)
		zap(c, 1.0)
		best.shock = 0.5
		hurt(best, dmg * pow(0.82, j), (best.position - p).normalized(), {push = 2.0})
		p = c
func zap(at: Vector3, k: float) -> void:
	fx.flash(at, Color(0.69, 0.82, 1.0), 4.8 * k, 5.5, 0.13)
	fx.burst("mote", at, int(9 * k), {speed = 7.0 * k, gravity = -9.0, damp = 1.0, size = 0.026, life = 0.4, color = [[0.0, Color(0.85, 0.92, 1)], [0.5, Color(0.45, 0.6, 1)], [1.0, Color(0.2, 0.2, 1.0, 0)]]})
func earth_contact_fracture(at: Vector3, d: Vector3) -> void:
	var center := Vector3(at.x, g.ground(at.x, at.z) + 0.055, at.z)
	for i in 3:
		var direction := d.rotated(Vector3.UP, (i - 1) * 0.74)
		var points := PackedVector3Array()
		for j in 5:
			var u := float(j) * 0.18
			var q := center + direction*u + direction.cross(Vector3.UP)*sin(j*2.2+i)*0.03
			q.y = g.ground(q.x,q.z)+0.055
			if j > 0 and (g.blocked(q) or not blood_clear_line(points[-1], q)):
				break
			points.append(q)
		if points.size() > 1:
			line(4, points, Color(0.15,0.12,0.09), 0.048, 0.55, true, {seed_override = float(i)*0.21})
func celestial_contact(at: Vector3, d: Vector3) -> void:
	var side := d.cross(Vector3.UP).normalized()
	if side.length_squared() < 0.001:
		side = Vector3.RIGHT
	for i in 3:
		var v := side.rotated(d if d.length_squared()>0.001 else Vector3.FORWARD, float(i)*TAU/3.0)
		# Only a compact ordered contact accent, not additional hit destinations.
		line(3, PackedVector3Array([at, at+v*0.27, at+v*0.40 + Vector3.UP*0.08]), Color(0.99,0.88,0.54), 0.032, 0.22, false, {seed_override = float(i)*0.23})

func land(q: Dictionary, e: Enemy) -> void:
	var d: Vector3 = q.v
	d.y = 0
	d = d.normalized()
	match q.k:
		"fire":
			fx.flash(q.p, TINT[0], 3.8, 5.5, 0.16)
			fire_impact_lobes(q.p, d)
			fx.burst("fire", q.p, 10, {speed = 4.0, damp = 5.0, size = 0.42, life = 0.45, rad = 0.12, offset = 0.12, grow = [[0.0, 0.5], [1.0, 1.2]]})
			fx.burst("spark", q.p, 24, {dir = -d + Vector3(0, 0.8, 0), spread = 75.0, speed = 8.0, gravity = -10.0, size = 0.035, life = 0.55, color = HOT})
			fx.burst("smoke", q.p, 4, {speed = 1.2, gravity = 1.0, damp = 1.5, size = 0.45, life = 0.9, rad = 0.1, offset = 0.2, color = [[0.0, Color(0.10, 0.05, 0.03, 0.0)], [0.2, Color(0.06, 0.05, 0.045, 0.45)], [1.0, Color(0.03, 0.03, 0.03, 0.0)]]})
			for o in near(q.p, 1.0):
				o.burn = maxf(o.burn, 2.0)
				hurt(o, q.dmg * (1.0 if o == e else 0.55), d, {push = 2.6})
		"blood":
			# A real impact, dark occult liquid only; ordinary injury gore belongs to enemy.hurt.
			blood_droplets(q.p, -d + Vector3(0, 0.38, 0), 7)
			for i in 2:
				var side := d.cross(Vector3.UP) * (-1.0 if i == 0 else 1.0)
				line(1, PackedVector3Array([q.p - d * 0.13, q.p + side * 0.24 + Vector3.UP * 0.10, q.p + side * 0.45 + Vector3.UP * 0.02]), BLOOD_TINT, 0.070, 0.24)
			if e != null:
				hurt(e, q.dmg, d, {push = 3.4})
		"stone":
			fx.dust(q.p - Vector3(0, 0.15, 0), 6, 0.7)
			fx.rocks(q.p, 3, 2.6, false, 0.5)
			earth_contact_fracture(q.p, d)
			g.shake(0.10)
			if e:
				hurt(e, q.dmg, d, {push = 5.0, stagger = true})
		"star":
			fx.flash(q.p, TINT[4], 2.5, 4.8, 0.15)
			fx.burst("star", q.p, 6, {speed = 3.2, damp = 2.5, size = 0.050, life = 0.42})
			celestial_contact(q.p, d)
			if e:
				hurt(e, q.dmg, d, {push = 1.6})

# ---------------------------------------------------------------- the great ones, stronger the longer they were held
func special(P: Player, at: Vector3, a: Vector3, c: float) -> void:
	if P.dead:
		return
	var k := 1.0 + 0.8 * c
	at.y = g.ground(at.x, at.z)
	if P.el == 1:
		if not blood_clear_line(P.position, at):
			return
		# Re-check in case health changed during the release animation.
		if not pay_blood(P):
			return
		blood_droplets(P.tip(), a, 5)
	elif P.el == 0:
		fx.flash(P.tip(), TINT[P.el], 9.0, 9.0, 0.45)
	elif P.el == 3 or P.el == 4:
		fx.flash(P.tip(), TINT[P.el], 4.0, 6.0, 0.18)
	# Accepted spell release only. Refused Blood returns above without sound.
	if g.has_method("sfx_cast"):
		g.sfx_cast(P.el, P.tip(), 1.2, P.get_instance_id())
	match P.el:
		0:
			fx.meteor(at, k)
			if c > 0.6:
				for i in 2:
					fx.after(0.35 + 0.28 * i, func(): fx.meteor(at + Vector3(randf_range(-3, 3), 0, randf_range(-2.4, 2.4)), 0.7))
		1: sanguine_burst(at, k)
		2: rend(P.position + a * 1.0, a, k)
		3: storm(at, k)
		4: star_fall(at, k)
func circle(at: Vector3, r: float, c: Color, last: float) -> void:
	var m := plane(r * 2, mats.sigil)
	add_child(m)
	m.global_position = at + Vector3(0, 0.03, 0)
	m.set_instance_shader_parameter("tint", Color(c, 1))
	fx.grown.append({m = m, t = 0.0, kind = "sigil", last = last, c = c})
func grow(at: Vector3, tall: float, wide: float, lean: Vector3, c: Color, last: float, delay := 0.0, glow := 1.0, physical_earth := false) -> void:
	var m := earth_piece(1, 1.0, true) if physical_earth else bit("crystal", 1.0, c, glow)
	if glow <= 0.0 and not physical_earth:
		m.material_override = fx.mats.stone
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(m)
	var y := (Vector3.UP + lean).normalized()
	var x := y.cross(Vector3(0.3, 0, 1)).normalized().rotated(y, randf() * TAU)
	m.global_transform = Transform3D(Basis(x, y, x.cross(y)), at)
	m.visible = false
	fx.grown.append({m = m, t = -delay, kind = "crystal", last = last, s = Vector3(wide, tall, wide), b = m.basis, at = at, c = c})
## Staged native prototype of a targeted Sanguine Burst. Retains the legacy charged
## target/radius/damage tuning for this build; the old freeze and delayed ice damage are gone.
func blood_clear_line(from: Vector3, to: Vector3) -> bool:
	return not g.has_method("clear_attack_line") or bool(g.call("clear_attack_line", from, to))
func sanguine_burst(at: Vector3, k: float) -> void:
	const RADIUS := 3.9
	# Fluid streams expand unevenly in bounded arcs. Opaque dimensional tubes
	# preserve the Blood school even with injury-gore turned off.
	for i in 8:
		# Preserve the original single RNG draw per radial strand, even if
		# the new cosmetic path clips at a wall. Forks use derived seeds.
		var strand_seed := randf()
		var angle := i * TAU / 8.0 + 0.13 * sin(i * 5.1)
		var pts := PackedVector3Array()
		var length_: float = RADIUS * (0.78 + 0.20 * (0.5 + 0.5 * sin(i * 2.3)))
		for j in 12:
			var u := float(j) / 11.0
			var a := angle + sin(u * PI) * (0.32 + 0.17 * sin(i * 2.7)) - sin(u * TAU) * 0.12
			var r := length_ * u
			var h := 0.16 + sin(u * PI) * (0.65 + 0.29 * sin(i * 2.9)) + 0.12 * sin(u * PI * 2.0)
			var q := at + Vector3(cos(a) * r, h, sin(a) * r)
			q.y = g.ground(q.x, q.z) + h
			if j > 0 and (g.blocked(q) or not blood_clear_line(pts[-1], q)):
				break
			pts.append(q)
		if pts.size() < 2:
			continue
		line(1, pts, BLOOD_EDGE if i % 2 else BLOOD_TINT, 0.19 + 0.025 * sin(i * 4.2), 0.58, false, {burst_origin = at, seed_override = strand_seed})
		# A small secondary fork on alternating thick strands, no injury particles.
		if i % 2 == 0 and pts.size() > 5:
			var secondary := PackedVector3Array()
			var hinge := pts[5]
			var out := Vector3(cos(angle + 0.28), 0, sin(angle + 0.28))
			for j in 6:
				var u := float(j) / 5.0
				var q := hinge + out * (0.85 * u) + Vector3.UP * (sin(PI * u) * 0.22)
				if j > 0 and (g.blocked(q) or not blood_clear_line(secondary[-1], q)):
					break
				secondary.append(q)
			if secondary.size() > 1:
				line(1, secondary, BLOOD_TINT, 0.075, 0.43, false, {burst_origin = at, seed_override = fposmod(strand_seed + 0.37, 1.0)})
	blood_droplets(at + Vector3(0, 0.36, 0), Vector3.UP, 18)
	g.shake(0.38)
	g.stop(0.025)
	for e in near(at, RADIUS):
		if not blood_clear_line(at, e.position):
			continue
		var d: Vector3 = e.position - at
		d.y = 0.0
		hurt(e, BLOOD_BURST_DAMAGE * k, d.normalized(), {})
		blood_droplets(e.chest(), d, 3)
	# No freezing, false restraint, persistent terrain damage or unconfirmed healing.

func rend(from: Vector3, a: Vector3, k: float) -> void:
	var side := a.cross(Vector3.UP)
	g.shake(0.4)
	for i in 3: # Dark chipped seams run ahead of heavy stone slabs.
		var P := PackedVector3Array()
		var w := randf() * 9.0
		var seed_ := randf()
		for j in 26:
			var t := j / 25.0
			var q := from + a * t * 9.5 + side * ((i - 1) * 0.55 * t + sin(t * 9.0 + w) * 0.35 + sin(t * 23.0 + w) * 0.10)
			q.y = g.ground(q.x, q.z) + 0.065
			if j > 0 and (g.blocked(q) or not blood_clear_line(P[-1], q)):
				break
			P.append(q)
		if P.size() > 1:
			line(4, P, Color(0.16,0.13,0.10), 0.10, 1.6, true, {seed_override = seed_})
	var hit := {}
	for i in 11:
		var p := from + a * (0.6 + i * 0.84)
		if g.blocked(p):
			break
		fx.after(i * 0.042, func():
			p.y = g.ground(p.x, p.z)
			var big := 0.8 + 0.07 * i
			for j in 4: # uneven stone cleaves, no generic glowing crystals
				var o := side * randf_range(-0.75, 0.75) + a * randf_range(-0.45, 0.45)
				var lit := j == 0
				grow(p + o, randf_range(0.7, 1.7) * big * (1.0 if lit else 0.8), randf_range(0.20, 0.34) * big * (0.8 if lit else 1.5), o * randf_range(0.2, 0.9) + a * randf_range(0.0, 0.30), Color(0.72, 0.36, 0.08) if lit else Color(0.17, 0.145, 0.125), randf_range(1.4, 2.0) + i * 0.05, randf() * 0.06, 0.0, true)
			fx.dust(p, 6, 1.1)
			fx.rocks(p + Vector3(0, 0.2, 0), 3, 4.6, false, 0.8)
			g.shake(0.16)
			for e in near(p, 1.25):
				if not hit.has(e):
					hit[e] = true
					hurt(e, 60.0 * k, (a + side * randf_range(-0.3, 0.3) + Vector3(0, 0.4, 0)).normalized(), {push = 4.0, lift = 5.4, burst = true, limb = 1.3}))
func segmented_outline(at: Vector3, radius: float, c: Color, last: float, school_kind: int) -> void:
	for i in 8:
		var points := PackedVector3Array()
		for j in 4:
			var a := TAU * (float(i) + 0.10 + float(j) * 0.22) / 8.0
			var r := radius * (1.0 + (0.02*sin(j*2.5) if school_kind == 2 else 0.0))
			var q := at + Vector3(cos(a)*r, 0, sin(a)*r)
			q.y = g.ground(q.x,q.z)+0.06
			if j > 0 and (g.blocked(q) or not blood_clear_line(points[-1],q)):
				break
			points.append(q)
		if points.size()>1:
			line(school_kind,points,c,0.032,last,true,{seed_override=float(i)*0.087})

func storm(at: Vector3, k: float) -> void:
	circle(at, 3.6, TINT[3], 1.7) # retain rich readable original storm radius
	fx.burst("smoke", at + Vector3(0, 6.5, 0), 16, {speed = 2.0, damp = 1.0, size = 1.7, life = 1.9, rad = 2.6, offset = 0.3, color = [[0.0, Color(0.05, 0.055, 0.09, 0.0)], [0.3, Color(0.04, 0.045, 0.075, 0.55)], [1.0, Color(0.03, 0.03, 0.05, 0.0)]]})
	for i in int(9 * k):
		fx.after(0.18 + i * 0.105 + randf() * 0.05, func():
			var l := near(at, 5.0)
			var p := at + Vector3(randf_range(-3.4, 3.4), 0, randf_range(-3.0, 3.0))
			if not l.is_empty() and randf() < 0.85:
				p = l.pick_random().position
			p.y = g.ground(p.x, p.z)
			bolt(p + Vector3(randf_range(-1.6, 1.6), 9.5, randf_range(-1.6, 0.4)), p, TINT[3], 0.17, 0.09, 4, 0.28)
			bolt(p + Vector3(0, 0.15, 0), p + Vector3(randf_range(-2, 2), 0.1, randf_range(-2, 2)), TINT[3], 0.05, 0.2, 1, 0.3)
			zap(p + Vector3(0, 0.6, 0), 1.8)
			fx.scorch(p, 1.5, Color(0.5, 0.6, 1.0))
			g.shake(0.22)
			for e in near(p, 1.2):
				e.shock = 0.9
				hurt(e, 36.0, (e.position - p).normalized() + Vector3(0, 0.3, 0), {push = 3.0, burst = randf() < 0.4}))
func star_fall(at: Vector3, k: float) -> void:
	segmented_outline(at, 3.9, TINT[4], 2.2, 3)
	var m := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(6.4, 6.4)
	m.mesh = q
	m.material_override = mats.well
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	m.global_position = at + Vector3(0, 1.5, 0)
	m.set_instance_shader_parameter("k", 0.0)
	var R := []
	for i in 6:
		R.append(ribbon(3, TINT[4] if i % 2 else Color(1.0, 0.82, 0.5), 0.055, 26, 0.4))
	var arms: Array[MeshInstance3D] = []
	for i in 3:
		var arm := orbit_piece()
		m.add_child(arm)
		arms.append(arm)
	wells.append({m = m, at = at, t = 0.0, k = k, r = R, arms = arms})
func collapse(w: Dictionary) -> void:
	var at: Vector3 = w.at + Vector3(0, 1.3, 0)
	g.shake(0.9)
	g.stop(0.05)
	fx.flash(at, TINT[4], 5.5, 8.0, 0.20)
	segmented_outline(w.at, 4.0, TINT[4], 0.52, 3)
	fx.burst("star", at, 24, {speed = 7.0, damp = 3.5, size = 0.085, life = 0.8, rad = 0.4, swirl = 0.6})
	fx.burst("mote", at, 40, {speed = 9.0, damp = 2.0, gravity = -2.0, size = 0.026, life = 0.65, color = [[0.0, Color(1, 0.94, 0.78)], [0.4, Color(0.81, 0.69, 0.40)], [1.0, Color(0.34, 0.27, 0.14, 0)]]})
	for i in 14:
		var _legacy_random := Vector3(randf_range(-1, 1), randf_range(-0.1, 0.9), randf_range(-1, 1))
		var extent := randf_range(3.0, 5.4)
		var a := TAU * float(i) / 14.0
		var d := Vector3(cos(a), 0.12 + 0.08*(i%2), sin(a)).normalized()
		line(3, PackedVector3Array([at+d*0.35, at+d*1.6, at+d*minf(3.8,extent)]), Color(1.0, 0.88, 0.54), 0.038, 0.36)
	for e in near(w.at, 4.0):
		var v: Vector3 = (e.position - w.at)
		v.y = 0
		var f := 1.0 - 0.45 * minf(1.0, v.length() / 4.0)
		v = (v.normalized() if v.length() > 0.1 else Vector3.RIGHT) + Vector3(0, 0.4, 0)
		hurt(e, 82.0 * w.k * f, v.normalized(), {push = 8.0 * f, lift = 5.8 * f, burst = true, limb = 1.6})

# ---------------------------------------------------------------- the staff's own temper
func wake(P: Player) -> void:
	for b in bits:
		b.queue_free()
	bits.clear()
	var c: Color = TINT[P.el]
	for i in [0, 5, 4, 0, 6][P.el]:
		var size_: float = [0.0, 0.055, 0.42, 0.0, 0.030][P.el] * randf_range(0.7, 1.3)
		var b: MeshInstance3D
		if P.el == 2:
			b = earth_piece(i, size_*0.46)
		elif P.el == 4:
			b = celestial_piece()
			b.scale = Vector3.ONE * size_ * 3.0
		else:
			b = bit(["", "blood", "rock", "", "crystal"][P.el], size_, Color(1.0, 0.9, 0.75), 4.0)
		add_child(b)
		b.global_position = P.tip()
		bits.append(b)
	orb.set_instance_shader_parameter("tint", Color(c, 1))
	if P.el == 1:
		blood_droplets(P.tip(), Vector3.DOWN, 4)
		orb.visible = false
		return
	if P.el == 2:
		fx.dust(P.position, 3, 0.35)
		return
	if P.el == 0:
		fx.flash(P.tip(), c, 5.0, 6.0, 0.4)
	else:
		fx.flash(P.tip(), c, 2.6, 4.0, 0.17)
	fx.burst(["spark", "", "mote", "mote", "star"][P.el], P.tip(), 16, {speed = 2.8, damp = 2.0, size = [0.03, 0.04, 0.03, 0.025, 0.07][P.el], life = 0.6, color = HOT if P.el == 0 else [[0.0, Color(c.lerp(Color.WHITE, 0.5), 1.0)], [1.0, Color(c, 0.0)]]})
func temper(P: Player, dt: float) -> void:
	var t := P.tip()
	var c: Color = TINT[P.el]
	var quick := 1.0 + 3.0 * P.charge if P.charging else 1.0
	wait -= dt * quick
	for i in bits.size():
		var a := life * (1.5 + 0.21 * i) * (1.0 if i % 2 else -1.0) + i * 2.4
		var r := 0.21 + 0.05 * sin(life * 1.7 + i)
		var to := t + Vector3(cos(a) * r, sin(life * 2.1 + i * 1.9) * 0.13, sin(a) * r)
		bits[i].global_position = bits[i].global_position.lerp(to, minf(1, dt * 14))
		bits[i].rotate(Vector3(0.4, 0.8, 0.3).normalized(), dt * 2.5)
		bits[i].visible = P.visible
	if wait > 0 or not P.visible or P.dead:
		return
	match P.el:
		0:
			wait = 0.16
			fx.burst("fire", t - Vector3(0, 0.05, 0), 2, {dir = Vector3.UP, spread = 18.0, speed = 0.7, size = 0.15, life = 0.5, rad = 0.04, offset = 0.35, grow = [[0.0, 0.8], [1.0, 0.6]]})
			fx.burst("spark", t, 2, {dir = Vector3.UP, spread = 40.0, speed = 1.1, gravity = 0.8, size = 0.014, life = 1.1, swirl = 1.4, color = HOT})
			for b in g.room.get("braziers", []): # nearby fires lean towards it
				var q := Vector3(b[0], b[1] + 0.2, b[2])
				if q.distance_to(t) < 4.5:
					fx.burst("spark", q, 4, {dir = t - q + Vector3(0, 0.6, 0), spread = 9.0, speed = 4.2, damp = 0.4, size = 0.018, life = 0.9, rad = 0.12, swirl = 0.5, color = HOT})
		1:
			wait = 0.5
			if P.charging:
				blood_droplets(t - Vector3(0, 0.1, 0), Vector3.DOWN, 1)
		2:
			wait = 0.9
			if P.gait < 0.1 and P.move == "": # things grow where he stands still
				var a := randf() * TAU
				var o := Vector3(cos(a), 0, sin(a))
				var q := P.position + o * randf_range(0.45, 0.95)
				grow(q, randf_range(0.10, 0.24), randf_range(0.03, 0.06), o * 0.5, Color(0.34,0.29,0.23), 1.6, 0.0, 0.0, true)
				line(4, PackedVector3Array([P.position + o * 0.2 + Vector3(0, 0.05, 0), P.position + o * 0.4 + o.cross(Vector3.UP) * 0.1 + Vector3(0, 0.05, 0), q + Vector3(0, 0.05, 0)]), Color(0.12,0.09,0.07), 0.030, 1.6, true)
		3:
			wait = randf_range(0.05, 0.38)
			var a := Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized()
			bolt(t - a * 0.12, t + a * randf_range(0.12, 0.42), c, 0.020, 0.26, 0, 0.12)
		4:
			wait = 0.22
			fx.burst("star", t, 2, {speed = 0.5, damp = 0.4, size = 0.035, life = 1.2, rad = 0.22})
func charge(P: Player, dt: float) -> void:
	var k := P.charge if P.charging and not P.dead else 0.0
	var t := P.tip()
	var ready_fire := not P.dead and (P.el == 0 and P.charging or (not P.pending_action.is_empty() and int(P.pending_action.element) == 0))
	var windup := k if P.charging else (clampf(P.move_t / maxf(0.01, float(P.pending_action.get("hit", 1.0))), 0.0, 1.0) if ready_fire else 0.0)
	fire_gather.visible = ready_fire and windup > 0.025
	if fire_gather.visible:
		var aim_: Vector3 = P.pending_action.get("aim", Vector3(sin(P.yaw), 0, cos(P.yaw)))
		var d := (aim_ * 0.32 + Vector3.UP).normalized()
		fire_gather.set_instance_shader_parameter("seed", fposmod(life * 0.21, 1.0))
		fire_gather.set_instance_shader_parameter("fade", minf(1.0, windup * 3.0))
		fire_gather.set_instance_shader_parameter("power", 0.91)
		shape_fire(fire_gather, t, d, 0.29 + windup * 0.66, 0.18 + windup * 0.32)
	var queued_school := int(P.pending_action.get("element", -1))
	var gather_school: int = P.el if P.charging else queued_school
	var progress := k if P.charging else clampf(P.move_t / maxf(0.01, float(P.pending_action.get("hit", 1.0))), 0.0, 1.0)
	var aim_v: Vector3 = P.pending_action.get("aim", Vector3(sin(P.yaw), 0, cos(P.yaw)))
	earth_gather.visible = not P.dead and gather_school == 2 and progress > 0.03
	celestial_gather.visible = not P.dead and gather_school == 4 and progress > 0.03
	if earth_gather.visible:
		earth_gather.global_position = t - Vector3.UP * (0.22 * (1.0-progress))
		aim_blood_piece(earth_gather, (aim_v * 0.72 + Vector3.UP*0.28).normalized())
		earth_gather.scale = Vector3.ONE * (0.20 + progress*0.53)
	if celestial_gather.visible:
		celestial_gather.global_position = t
		aim_blood_piece(celestial_gather, aim_v.rotated(Vector3.UP, life*0.55))
		celestial_gather.scale = Vector3.ONE * (0.25 + progress*0.75)
	orb.visible = false
	blood_charge.visible = k > 0.02 and P.el == 1
	blood_charge.global_position = t
	if blood_charge.visible:
		aim_blood_piece(blood_charge, Vector3(sin(P.yaw), 0.22, cos(P.yaw)))
		blood_charge.scale = Vector3.ONE * (0.32 + k * 0.55)
	orb.global_position = t
	orb.scale = Vector3.ONE * (0.4 + 1.5 * k + 0.12 * sin(life * 24) * k)
	sign_k = move_toward(sign_k, 1.0 if P.charging else 0.0, dt * (2.4 if P.charging else 4.0))
	sign_.visible = sign_k > 0.01 and P.el == 0
	sign_.global_position = P.position + Vector3(0, 0.03, 0)
	sign_.set_instance_shader_parameter("open", 0.3 + 0.7 * sign_k)
	sign_.set_instance_shader_parameter("tint", Color(TINT[P.el] * 0.8, sign_k))
	if P.charging and not P.dead and gather.is_empty():
		for i in 4:
			gather.append(ribbon([0, 1, 4, 2, 3][P.el], TINT[P.el], [0.07, 0.07, 0.035, 0.03, 0.045][P.el], 18, 0.25))
	elif (not P.charging or P.dead) and not gather.is_empty():
		for r in gather:
			r.live = false
		gather.clear()
	for i in gather.size():
		if gather[i].k == 4:
			continue # solid stone gathers at the staff, cracks remain on ground
		var u := fposmod(life * 1.15 + i * 0.25, 1.0)
		var a := i * 1.57 + life * 5.0 + u * 5.0
		var r := (1.0 - u) * 1.35 + 0.06
		if gather[i].k == 3:
			# Celestial follows deliberate ordered orbits towards aligned facets.
			r = (1.0-u)*0.72+0.14
			a = i*1.57 + life*3.1 + u*2.3
		if u < 0.05:
			gather[i].p = PackedVector3Array()
		push(gather[i], t + Vector3(cos(a) * r, (1.0 - u) * (0.7 if i % 2 else -0.6), sin(a) * r))
func tick(dt: float) -> void:
	life += dt
	var P: Player = g.player
	if g.room.bounds != floor_bounds:
		update_floor_bounds(g.room.bounds)
	tick_blood_drops(dt)
	tick_fire_lobes(dt)
	temper(P, dt)
	charge(P, dt)
	for i in range(shots.size() - 1, -1, -1):
		var q: Dictionary = shots[i]
		q.t += dt
		if q.k == "stone" and q.t < 0:
			q.p.y += dt * 2.2
			q.m.global_position = q.p
			q.m.rotate(q.spin, dt * 4.2)
			continue

		if q.has("home"):
			var best: Enemy = null
			var bd := 8.0
			for e in near(q.p, 8.0):
				var l: float = e.chest().distance_to(q.p) + (4.0 if (absi(e.get_instance_id()) + i) % 3 else 0.0)
				if l < bd:
					bd = l
					best = e
			if best:
				q.v = q.v.slerp((best.chest() - q.p).normalized() * q.v.length(), minf(1, dt * (3.0 + q.t * 14.0)))
			q.v *= 1.0 + dt * 1.2
			q.v.y = maxf(q.v.y, -4.0)
		var before: Vector3 = q.p
		q.p += q.v * dt
		var at: Vector3 = q.p
		if q.has("amp") and q.amp > 0:
			var d: Vector3 = q.v.normalized()
			var s := d.cross(Vector3.UP).normalized()
			var e2 := s.cross(d)
			var o := minf(1.0, q.t * 6.0) * float(q.amp)
			at += s * cos(q.ph + q.t * q.w) * o + e2 * sin(q.ph + q.t * q.w) * o * 0.7
		if q.has("m"):
			q.m.global_position = at
			if q.k == "stone":
				q.m.rotate(q.spin, dt * 6.0)
			elif q.k == "star":
				aim_blood_piece(q.m, q.v.normalized())
			elif q.k == "fire":
				var d: Vector3 = q.v.normalized()
				shape_fire(q.m, at, d, 1.38 if q.amp > 0.0 else 1.20, 0.51 if q.amp > 0.0 else 0.44)
				q.wake_wait -= dt
				if q.wake_wait <= 0.0:
					q.wake_wait = 0.14
					# Secondary particles budgeted to one/two lanes; core survives Low.
					if int(g.quality) > 0 and int(q.wake_lane) % 2 == 0:
						fx.burst("spark", at - d * 0.24, 2, {dir = -d + Vector3.UP * 0.12, spread = 28.0, speed = 2.8, gravity = -4.0, damp = 1.8, size = 0.022, life = 0.36, color = HOT})
					if int(g.quality) > 1 and int(q.wake_lane) == 0:
						fx.burst("smoke", at - d * 0.43, 1, {dir = Vector3.UP, spread = 30.0, speed = 0.9, gravity = 0.9, damp = 1.8, size = 0.22, life = 0.46, offset = 0.16, color = [[0.0, Color(0.07, 0.045, 0.035, 0.20)], [1.0, Color(0.045, 0.035, 0.03, 0.0)]]})
			elif q.k == "blood":
				q.drop_wait -= dt
				if q.drop_wait < 0:
					q.drop_wait = 0.12
					blood_droplets(at, -q.v.normalized(), 1)
		if q.has("rib"):
			push(q.rib, at)
		var gone: bool = q.t > q.life or g.blocked(q.p) or not inside_floor(q.p)
		var wall_hit := not blood_clear_line(before, q.p)
		if wall_hit:
			gone = true
		var got: Enemy = null
		var candidates: Array = [] if wall_hit or (q.k == "blood" and gone) else near(q.p, 0.34)
		for e in candidates:
			if not blood_clear_line(q.p, e.position):
				continue
			if not q.hit.has(e) and absf(e.chest().y - q.p.y) < 1.5:
				q.hit[e] = true
				got = e
				land(q, e)
				if not q.has("pierce"):
					break
		if gone or (got and not q.has("pierce")):
			if got == null and q.k != "blood" and q.t <= q.life:
				land(q, null)
			if q.has("m"):
				q.m.queue_free()
			for n in ["rib", "rib2"]:
				if q.has(n):
					q[n].live = false
			shots.remove_at(i)
	for i in range(wells.size() - 1, -1, -1):
		var w: Dictionary = wells[i]
		w.t += dt
		var u: float = w.t / 1.55
		var reveal := smoothstep(0.0, 0.25, u) * (1.0 - smoothstep(0.93, 1.0, u))
		w.m.set_instance_shader_parameter("k", reveal)
		for j in w.arms.size():
			var arm: MeshInstance3D = w.arms[j]
			var axis := Vector3.UP if j == 0 else Vector3(0.93*cos(j*2.2),0.58,0.93*sin(j*2.2)).normalized()
			var basis_ := Basis(Quaternion(Vector3.UP,axis)) * Basis(Vector3.UP, w.t*(0.85+j*0.34)*(1.0 if j%2==0 else -1.0))
			var radius := (2.45-float(j)*0.46)*(1.0-0.55*u)
			arm.basis = basis_.scaled(Vector3.ONE*radius)
			arm.set_instance_shader_parameter("reveal", reveal*(1.0-float(j)*0.10))
		for j in w.r.size():
			var a: float = j * TAU / 6 - w.t * (2.9 + 2.2 * u)
			var r := 2.9 * (1.0 - u * 0.75)
			push(w.r[j], w.at + Vector3(cos(a) * r, 1.5 + (0.25 if j%2==0 else -0.25), sin(a) * r))
		for e in near(w.at, 6.0):
			var d: Vector3 = w.at - e.position
			d.y = 0
			if d.length() > 0.5:
				e.vel += d.normalized() * dt * (26.0 if not e.k.has("slam") else 10.0)
				e.stun = maxf(e.stun, 0.12)
		if u >= 1.0:
			collapse(w)
			for r in w.r:
				r.live = false
			w.m.queue_free()
			wells.remove_at(i)
	draw_ribbons(dt)
func clear() -> void:
	for q in shots:
		if q.has("m"):
			q.m.queue_free()
	for w in wells:
		w.m.queue_free()
	shots.clear()
	wells.clear()
	ribbons.clear()
	gather.clear()
	am.clear_surfaces()
	blood_am.clear_surfaces()
	earth_am.clear_surfaces()
	earth_gather.visible = false
	celestial_gather.visible = false
	for b in blood_drops:
		b.m.visible = false
		blood_drop_pool.append(b.m)
	blood_drops.clear()
	for b in fire_lobes:
		b.m.visible = false
		fire_lobe_pool.append(b.m)
	fire_lobes.clear()
	fire_gather.visible = false
	blood_charge.visible = false
	orb.visible = false
	sign_.visible = false
func shard(at: Vector3, v: Vector3) -> void:
	if fx.gibs.size() > 90:
		return
	var m := bit("crystal", 1.0, Color(0.40, 0.72, 1.0), 0.2)
	fx.add_child(m)
	m.global_position = at
	m.basis = Basis(Vector3(randf(), randf(), randf()).normalized(), randf() * TAU).scaled(Vector3(0.12, 0.26, 0.12) * randf_range(0.6, 1.3))
	fx.gibs.append({m = m, v = v, w = Vector3(randf_range(-9, 9), randf_range(-9, 9), randf_range(-9, 9)), t = 9.0, r = 0.07, rest = false, wet = false})
