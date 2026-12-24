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
	if not cache.has(kind):
		var sm := ShaderMaterial.new()
		sm.shader = load("res://shaders/body.gdshader")
		var o: BaseMaterial3D = mesh.mesh.surface_get_material(0)
		sm.set_shader_parameter("albedo_tex", o.albedo_texture)
		sm.set_shader_parameter("normal_tex", o.normal_texture)
		sm.set_shader_parameter("rough_tex", o.roughness_texture if o.roughness_texture else o.metallic_texture)
		for k in ["probe_moon", "probe_fire", "probe_dir"]:
			sm.set_shader_parameter(k, load("res://art/%s.png" % k))
		cache[kind] = [sm, Moves.fit(sk)]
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
