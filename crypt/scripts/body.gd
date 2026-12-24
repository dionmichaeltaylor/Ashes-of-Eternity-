class_name Body extends Node3D
## Anything with a skeleton that walks.
static var cache := {}
static var scrap: ShaderMaterial
static var lit: Array[ShaderMaterial] = []   # everything that takes its light from the map of the floor
static var light := ""
## Hands every body the light of the place it is in.
static func relight(pre: String) -> void:
	light = pre
	for m in lit:
		probes(m)
static func probes(m: ShaderMaterial) -> void:
	for k in ["probe_moon", "probe_fire", "probe_dir"]:
		m.set_shader_parameter(k, load("res://art/%s%s.png" % [light, k]))
static func glow(m: ShaderMaterial) -> void:
	lit.append(m)
	probes(m)
static func scrap_mat() -> ShaderMaterial:
	if scrap == null:
		scrap = ShaderMaterial.new()
		scrap.shader = load("res://shaders/body.gdshader")
		scrap.set_shader_parameter("painted", 1.0)
		scrap.set_shader_parameter("albedo_tex", load("res://art/rock.webp"))
		scrap.set_shader_parameter("normal_tex", load("res://art/rock_n.webp"))
		scrap.set_shader_parameter("rough_tex", load("res://art/noise.png"))
		glow(scrap)
	return scrap
var sk: Skeleton3D
var mesh: MeshInstance3D
var fit: Moves.Fit
var pose := Moves.Pose.new()
var tilt := Node3D.new()
var extra: AnimationPlayer
var g: Node3D
var vel := Vector3.ZERO
var yaw := 0.0
var idle_t := randf() * 90.0
var idle_n := "idleA" if randf() < 0.5 else "idleB"
var mir := randf() < 0.5
var ph := randf()
var gait := 0.0
var rw := 0.0
var hx := 0.0
var hz := 0.0
var hvx := 0.0
var hvz := 0.0
var hidden := {}

func setup(game: Node3D, kind: String) -> void:
	g = game
	add_child(tilt)
	var m: Node3D = load("res://art/%s.glb" % kind).instantiate()
	tilt.add_child(m)
	sk = m.find_children("*", "Skeleton3D", true, false)[0]
	mesh = m.find_children("*", "MeshInstance3D", true, false)[0]
	if kind == "Knight" and not cache.has(kind):
		cache[kind] = [armour(), Moves.fit(sk)]
	if not cache.has(kind):
		var sm := ShaderMaterial.new()
		sm.shader = load("res://shaders/body.gdshader")
		var o: BaseMaterial3D = mesh.mesh.surface_get_material(0)
		sm.set_shader_parameter("albedo_tex", o.albedo_texture)
		sm.set_shader_parameter("normal_tex", o.normal_texture)
		sm.set_shader_parameter("rough_tex", o.roughness_texture if o.roughness_texture else o.metallic_texture)
		glow(sm)
		cache[kind] = [sm, Moves.fit(sk)]
	if mesh.mesh.get_surface_count() > 1: # what grows out of them has its colour in the vertices
		scrap_mat()
		for i in mesh.mesh.get_surface_count():
			mesh.set_surface_override_material(i, scrap if mesh.mesh.surface_get_material(i).resource_name.begins_with("scrap") else cache[kind][0])
	else:
		mesh.material_override = cache[kind][0]
	fit = cache[kind][1]
	mesh.extra_cull_margin = 1.5
	for a: AnimationPlayer in m.find_children("*", "AnimationPlayer", true, false):
		# tentacles keep their own slow movement; the recorded motion drives everything human
		var l := a.get_animation_list()
		var an: Animation = a.get_animation(l[0]).duplicate()
		an.loop_mode = Animation.LOOP_LINEAR
		for t in range(an.get_track_count() - 1, -1, -1):
			var b := String(an.track_get_path(t).get_concatenated_subnames())
			if (Moves.ix.has(b) and not b.begins_with("robe")) or b == "root" or b == "":
				an.remove_track(t)
		if an.get_track_count() == 0:
			a.queue_free()
			continue
		var lib := AnimationLibrary.new()
		lib.add_animation("own", an)
		a.add_animation_library("x", lib)
		a.play("x/own")
		a.seek(randf() * an.length)
		extra = a

static func armour() -> ShaderMaterial:
	var sm := ShaderMaterial.new()
	sm.shader = load("res://shaders/armour.gdshader")
	for k in {rock_tex = 0, rock_n = 0, cloth_n = 0}:
		sm.set_shader_parameter(k, load("res://art/%s.webp" % String(k).replace("_tex", "")))
	glow(sm)
	sm.set_shader_parameter("noise_tex", load("res://art/noise.png"))
	return sm
## Bends an arm so its hand reaches a place in the world.
func reach(side: String, at: Vector3, pole: Vector3, w: float) -> void:
	if w <= 0.001:
		return
	var U := sk.find_bone("upperarm" + side)
	var L := sk.find_bone("lowerarm" + side)
	var H := sk.find_bone("hand" + side)
	var inv := sk.global_transform.affine_inverse()
	var T := inv * at
	var p := (inv.basis * pole).normalized()
	var gu := sk.get_bone_global_pose(U)
	var gl := sk.get_bone_global_pose(L)
	var gh := sk.get_bone_global_pose(H)
	var l1 := gu.origin.distance_to(gl.origin)
	var l2 := gl.origin.distance_to(gh.origin)
	var d := T - gu.origin
	var l := clampf(d.length(), absf(l1 - l2) + 0.02, l1 + l2 - 0.004)
	var n := d.normalized()
	var ca := clampf((l1 * l1 + l * l - l2 * l2) / (2.0 * l1 * l), -1.0, 1.0)
	var side_v := (p - n * p.dot(n)).normalized()
	var el := n * ca * l1 + side_v * sqrt(maxf(0.0, 1.0 - ca * ca)) * l1
	bend(U, (gl.origin - gu.origin).normalized(), el.normalized(), w)
	gl = sk.get_bone_global_pose(L)
	gh = sk.get_bone_global_pose(H)
	bend(L, (gh.origin - gl.origin).normalized(), (gu.origin + n * l - gl.origin).normalized(), w)
func bend(b: int, from: Vector3, to: Vector3, w: float) -> void:
	if from.dot(to) < -0.9999 or not to.is_finite():
		return
	var r := Quaternion(from, to)
	var pq := sk.get_bone_global_pose(sk.get_bone_parent(b)).basis.get_rotation_quaternion()
	var g0 := sk.get_bone_global_pose(b).basis.get_rotation_quaternion()
	sk.set_bone_pose_rotation(b, (pq.inverse() * Quaternion.IDENTITY.slerp(r, w) * g0).normalized())

func begin(dt: float) -> void:
	idle_t += dt * 30.0
	pose.mix(idle_n, idle_t, 1.0, Moves.full, mir)
	hvx += (-hx * 150.0 - hvx * 13.0) * dt
	hvz += (-hz * 150.0 - hvz * 13.0) * dt
	hx += hvx * dt
	hz += hvz * dt
func jolt(d: Vector3, k: float) -> void:
	var c := cos(yaw)
	var s := sin(yaw)
	hvx = clampf(hvx + (d.x * s + d.z * c) * k, -11, 11)
	hvz = clampf(hvz - (d.x * c - d.z * s) * k, -11, 11)
func turn(b: String, axis: Vector3, a: float) -> void:
	if fit.kids.has(b):
		pose.swing(fit.kids[b], axis, a)
func finish(dt: float, posk := 1.0, lo := -9.0, hi := 9.0) -> void:
	if absf(hx) + absf(hz) > 0.002:
		turn("spine_01", Vector3.RIGHT, hx * 0.55)
		turn("spine_01", Vector3.BACK, hz * 0.55)
		turn("spine_03", Vector3.RIGHT, hx * 0.5)
		turn("head", Vector3.RIGHT, -hvx * 0.035)
		turn("head", Vector3.BACK, -hvz * 0.035)
	pose.write(fit, sk, dt, posk, lo, hi)
	for b in hidden:
		sk.set_bone_pose_scale(b, Vector3.ONE * 0.0001)
	rotation.y = yaw
func bone_at(n: String) -> Vector3:
	return sk.global_transform * sk.get_bone_global_pose(sk.find_bone(n)).origin
static func wr(a: float) -> float:
	return atan2(sin(a), cos(a))
static func ease2(t: float) -> float:
	t = clampf(t, 0, 1)
	return t * t * (3.0 - 2.0 * t)
