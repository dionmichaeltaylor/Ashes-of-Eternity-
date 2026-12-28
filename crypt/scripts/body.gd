class_name Body extends Node3D
## Anything with a skeleton that walks.
static var cache := {}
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
		# The character-art pass optionally adds a black-default eye/emissive map.
		# Legacy creatures without an authored emission map remain unchanged.
		if o.emission_texture and sm.shader.get_shader_uniform_list().any(func(u): return u.name == "emissive_tex"):
			sm.set_shader_parameter("emissive_tex", o.emission_texture)
		for k in ["probe_moon", "probe_fire", "probe_dir"]:
			sm.set_shader_parameter(k, load("res://art/%s.png" % k))
		cache[kind] = [sm, Moves.fit(sk)]
	mesh.material_override = cache[kind][0]
	# Outdoor is an optional instance uniform on the Greyhaven character shaders.
	if g.has_method("is_outdoor") and g.call("is_outdoor"):
		mesh.set_instance_shader_parameter("outdoor", true)
		if g.has_method("greyhaven_r2_readability") and mesh.material_override is ShaderMaterial and mesh.material_override.shader.resource_path == "res://shaders/body.gdshader":
			mesh.set_instance_shader_parameter("greyhaven_readability",float(g.call("greyhaven_r2_readability")))
	fit = cache[kind][1]
	mesh.extra_cull_margin = 1.5
	for a: AnimationPlayer in m.find_children("*", "AnimationPlayer", true, false):
		# tentacles keep their own slow movement; the recorded motion drives everything human
		var l := a.get_animation_list()
		if l.is_empty():
			a.queue_free()
			continue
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
	for k in ["probe_moon", "probe_fire", "probe_dir"]:
		sm.set_shader_parameter(k, load("res://art/%s.png" % k))
	sm.set_shader_parameter("noise_tex", load("res://art/noise.png"))
	return sm
## Bends an arm so its hand reaches a place in the world.
func reach(side: String, at: Vector3, pole: Vector3, w: float) -> void:
	if w <= 0.001:
		return
	var U := sk.find_bone("upperarm" + side)
	var L := sk.find_bone("lowerarm" + side)
	var H := sk.find_bone("hand" + side)
	if U < 0 or L < 0 or H < 0:
		return
	var inv := sk.global_transform.affine_inverse()
	var T := inv * at
	var p := (inv.basis * pole).normalized()
	var gu := sk.get_bone_global_pose(U)
	var gl := sk.get_bone_global_pose(L)
	var gh := sk.get_bone_global_pose(H)
	var l1 := gu.origin.distance_to(gl.origin)
	var l2 := gl.origin.distance_to(gh.origin)
	var d := T - gu.origin
	if d.length_squared() < 0.000001 or l1 < 0.011 or l2 < 0.011:
		return
	var l := clampf(d.length(), absf(l1 - l2) + 0.02, l1 + l2 - 0.004)
	var n := d.normalized()
	var ca := clampf((l1 * l1 + l * l - l2 * l2) / (2.0 * l1 * l), -1.0, 1.0)
	var side_v := p - n * p.dot(n)
	if side_v.length_squared() < 0.0001:
		var fallback := Vector3.UP if absf(n.dot(Vector3.UP)) < 0.95 else Vector3.RIGHT
		side_v = fallback - n * fallback.dot(n)
	side_v = side_v.normalized()
	var el := n * ca * l1 + side_v * sqrt(maxf(0.0, 1.0 - ca * ca)) * l1
	bend(U, (gl.origin - gu.origin).normalized(), el.normalized(), w)
	gl = sk.get_bone_global_pose(L)
	gh = sk.get_bone_global_pose(H)
	bend(L, (gh.origin - gl.origin).normalized(), (gu.origin + n * l - gl.origin).normalized(), w)
func bend(b: int, from: Vector3, to: Vector3, w: float) -> void:
	if b < 0 or from.dot(to) < -0.9999 or not to.is_finite() or from.length_squared() < 0.00001 or to.length_squared() < 0.00001:
		return
	var r := Quaternion(from, to)
	var parent := sk.get_bone_parent(b)
	var pq := sk.get_bone_global_pose(parent).basis.get_rotation_quaternion() if parent >= 0 else Quaternion.IDENTITY
	var g0 := sk.get_bone_global_pose(b).basis.get_rotation_quaternion()
	sk.set_bone_pose_rotation(b, (pq.inverse() * Quaternion.IDENTITY.slerp(r, w) * g0).normalized())

func begin(dt: float) -> void:
	idle_t += dt * 30.0
	pose.mix(idle_n, idle_t, 1.0, Moves.full, mir)
	# Integrate the recoil spring with bounded substeps: one long frame must not
	# turn a small directional flinch into a whole-body snap.
	var steps := maxi(1, ceili(dt / (1.0 / 60.0)))
	var h := dt / float(steps)
	for _i in steps:
		hvx += (-hx * 150.0 - hvx * 13.0) * h
		hvz += (-hz * 150.0 - hvz * 13.0) * h
		hx += hvx * h
		hz += hvz * h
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
## Move across the actual collision-constrained floor in short bounded steps.
## Returns true distance travelled (not input speed); gait follows that distance.
## In particular a 4.16 m dash cannot simply cross a thin solid at low FPS.
func move_floor(displacement: Vector3, radius: float) -> float:
	displacement.y = 0.0
	var length := displacement.length()
	if length < 0.00001:
		g.keep_in(self, radius)
		return 0.0
	var steps := maxi(1, ceili(length / 0.20))
	var step := displacement / float(steps)
	var travelled := 0.0
	for _i in steps:
		var before := position
		position += step
		g.keep_in(self, radius)
		var accepted := position - before
		accepted.y = 0.0
		# Ignore any corrective depenetration beyond the requested step.
		travelled += minf(accepted.length(), step.length())
	return travelled
func bone_at(n: String) -> Vector3:
	var i := sk.find_bone(n)
	return sk.global_transform * sk.get_bone_global_pose(i).origin if i >= 0 else global_position + Vector3.UP
static func smooth_weight(dt: float, rate: float) -> float:
	return 1.0 - exp(-maxf(dt, 0.0) * rate)
static func wr(a: float) -> float:
	return atan2(sin(a), cos(a))
static func ease2(t: float) -> float:
	t = clampf(t, 0, 1)
	return t * t * (3.0 - 2.0 * t)
