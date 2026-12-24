class_name Stag extends Enemy
## A deer whose chest has opened. The mouth in it never stops moving; the legs are walked by hand.
var legs := []
var trot := 0.0
var rear := 0.0
var heads := []
func make(game: Node3D, kd: String) -> Enemy:
	kind = kd
	k = KINDS[kd]
	g = game
	add_child(tilt)
	var m: Node3D = load("res://art/Stag.glb").instantiate()
	tilt.add_child(m)
	sk = m.find_children("*", "Skeleton3D", true, false)[0]
	mesh = m.find_children("*", "MeshInstance3D", true, false)[0]
	if not cache.has(kd):
		var sm := ShaderMaterial.new()
		sm.shader = load("res://shaders/body.gdshader")
		var o: BaseMaterial3D = mesh.mesh.surface_get_material(0)
		sm.set_shader_parameter("albedo_tex", o.albedo_texture)
		sm.set_shader_parameter("normal_tex", o.normal_texture)
		sm.set_shader_parameter("rough_tex", o.roughness_texture if o.roughness_texture else o.metallic_texture)
		glow(sm)
		cache[kd] = [sm, null]
	mesh.material_override = cache[kd][0]
	mesh.extra_cull_margin = 1.5
	for i in 4:
		var n: String = ["foreleg_l_0", "foreleg_r_0", "hindleg_l_0", "hindleg_r_0"][i]
		var l := []
		for j in [1, 2, 3, 4]:
			var b := sk.find_bone(n + str(j))
			l.append([b, sk.get_bone_rest(b).basis.get_rotation_quaternion(), sk.get_bone_global_rest(sk.get_bone_parent(b)).basis.get_rotation_quaternion()])
		legs.append(l)
	for n in ["spine_02", "chest"]:
		var b := sk.find_bone(n)
		heads.append([b, sk.get_bone_rest(b).basis.get_rotation_quaternion(), sk.get_bone_global_rest(sk.get_bone_parent(b)).basis.get_rotation_quaternion()])
	for a: AnimationPlayer in m.find_children("*", "AnimationPlayer", true, false):
		var an: Animation = a.get_animation(a.get_animation_list()[0]).duplicate()
		an.loop_mode = Animation.LOOP_LINEAR
		for t in range(an.get_track_count() - 1, -1, -1):
			var b := String(an.track_get_path(t).get_concatenated_subnames())
			if "leg_" in b or b in ["root", "pelvis", "spine_01", "spine_02", "chest", ""]:
				an.remove_track(t)
		var lib := AnimationLibrary.new()
		lib.add_animation("own", an)
		a.add_animation_library("x", lib)
		a.play("x/own", -1, 1.5)
		a.seek(randf() * an.length)
		extra = a
	visible = false
	return self
func begin(dt: float) -> void:
	hvx += (-hx * 150.0 - hvx * 13.0) * dt
	hvz += (-hz * 150.0 - hvz * 13.0) * dt
	hx += hvx * dt
	hz += hvz * dt
func turn(_b: String, _axis: Vector3, _a: float) -> void:
	pass
func bone_at(_n: String) -> Vector3:
	return chest() + Vector3(sin(yaw), 0.1, cos(yaw)) * 0.8
func settle_state() -> void:
	held = state
## It does not come apart at the joints. It comes apart everywhere.
func lose(_b: String, dir: Vector3, burst: bool) -> void:
	if burst or hp <= 0:
		g.fx.limb(self, "head", chest() + Vector3(randf_range(-0.4, 0.4), 0, randf_range(-0.4, 0.4)), dir, burst)
func level(dt: float) -> void:
	if state != "dead":
		super(dt)
func human(dt: float, sp: float) -> void:
	gait += ((1.0 if sp > 0.1 else 0.0) - gait) * minf(1, dt * 7)
	trot += dt * clampf(sp / 1.9, 0.0, 2.6)
	var up := 0.0
	if state == "wind":
		up = ease2(time / k.wind)
	elif state == "strike":
		up = 1.0 - ease2(time / 0.16) * 1.35
		if time < 0.2: # it throws itself forward
			position += Vector3(sin(yaw), 0, cos(yaw)) * dt * 7.0
	rear = lerpf(rear, up, minf(1, dt * 16))
func finish(dt: float, _posk := 1.0, _lo := -9.0, _hi := 9.0) -> void:
	for i in 4:
		var off: float = [0.0, 0.5, 0.55, 0.05][i]
		var s := sin((trot + off) * TAU)
		var c := cos((trot + off) * TAU)
		var front := i < 2
		var A := [s * 0.52 * gait, maxf(0.0, c) * (0.85 if front else -0.55) * gait, maxf(0.0, c) * (-0.6 if front else 0.8) * gait, 0.0]
		if front:
			A[0] -= rear * 1.1
			A[1] += rear * 1.5
		else:
			A[0] += rear * 0.45
		if state == "dead":
			A[0] = 0.5 * (1.0 if front else -0.7)
			A[1] = 0.6
		for j in 4:
			var l: Array = legs[i][j]
			var pq: Quaternion = l[2]
			sk.set_bone_pose_rotation(l[0], pq.inverse() * Quaternion(Vector3.RIGHT, A[j]) * pq * l[1])
	var nod := sin(trot * TAU * 2.0) * 0.05 * gait + hx * 0.4
	for i in 2:
		var l: Array = heads[i]
		var pq: Quaternion = l[2]
		sk.set_bone_pose_rotation(l[0], pq.inverse() * Quaternion(Vector3.RIGHT, nod - rear * 0.22) * Quaternion(Vector3.BACK, hz * 0.4) * pq * l[1])
	if state == "dead":
		tilt.rotation.z = lerpf(tilt.rotation.z, 1.42 * side, minf(1, dt * 5))
		tilt.position.y = lerpf(tilt.position.y, 0.30, minf(1, dt * 5))
	else:
		tilt.rotation.x = -rear * 0.42
		tilt.position.y = rear * 0.30 + absf(sin(trot * TAU)) * 0.05 * gait
	rotation.y = yaw
