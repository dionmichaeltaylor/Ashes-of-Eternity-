class_name Player extends Body
var hp := 160.0
var max_hp := 160.0
var mana := 100.0
var dead := false
var fall := 0.0
var dash := 0.0
var dash_d := Vector3.ZERO
var dash_cd := 0.0
var meteor_cd := 0.0
var act := {}
var blow := 0
var next := 0.0
var face := 0.0
var face_t := 0.0
var rx := 0.0
var rz := 0.0
var rvx := 0.0
var rvz := 0.0
var staff := Node3D.new()
var gem: MeshInstance3D
var lamp := OmniLight3D.new()
var raise := 0.0
var god := false
var safe := 0.0
var robes := {}
var flash := 0.0
var glow := 0.0
func make(game: Node3D) -> Player:
	setup(game, "Sorcerer")
	idle_n = "idleB"
	mir = false
	for r in ["robe_l", "robe_r", "robe_f", "robe_b"]:
		var b := sk.find_bone(r)
		if b >= 0:
			robes[r] = [b, sk.get_bone_rest(b).basis.get_rotation_quaternion(), sk.get_bone_global_rest(sk.get_bone_parent(b)).basis.get_rotation_quaternion()]
	build_staff()
	lamp.light_color = Color(1.0, 0.62, 0.34)
	lamp.light_energy = 1.5
	lamp.omni_range = 7.5
	lamp.omni_attenuation = 1.3
	g.add_child(lamp)
	mesh.set_instance_shader_parameter("mood", Color(1, 1, 1, 0))
	return self
func build_staff() -> void:
	g.add_child(staff)
	var wood := StandardMaterial3D.new()
	wood.albedo_texture = load("res://art/bark.webp")
	wood.albedo_color = Color(0.55, 0.42, 0.33)
	wood.roughness = 0.75
	wood.emission_enabled = true
	wood.emission = Color(0.05, 0.030, 0.018)
	var add := func(pts: PackedVector3Array, r0: float, r1: float, n: int):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var N := pts.size()
		for i in N:
			var d := (pts[mini(i + 1, N - 1)] - pts[maxi(i - 1, 0)]).normalized()
			var s := d.cross(Vector3(0.3, 0.1, 1)).normalized()
			var u := s.cross(d)
			var r := lerpf(r0, r1, float(i) / (N - 1)) * (1.0 + 0.18 * sin(i * 2.1))
			for a in n + 1:
				var t := a / float(n) * TAU
				var nn := s * cos(t) + u * sin(t)
				st.set_normal(nn)
				st.set_uv(Vector2(a / float(n), i * 0.25))
				st.add_vertex(pts[i] + nn * r)
		for i in N - 1:
			for a in n:
				var q := i * (n + 1) + a
				for e in [q, q + 1, q + n + 1, q + 1, q + n + 2, q + n + 1]:
					st.add_index(e)
		var m := MeshInstance3D.new()
		m.mesh = st.commit()
		m.material_override = wood
		staff.add_child(m)
	var P := PackedVector3Array()
	for i in 18:
		var t := i / 17.0
		P.append(Vector3(sin(t * 7) * 0.022, -1.0 + t * 1.75, cos(t * 5) * 0.022))
	add.call(P, 0.020, 0.027, 8)
	for k in 5:
		var a := k * TAU / 5 + 0.4
		var Q := PackedVector3Array()
		for i in 11:
			var t := i / 10.0
			var r := sin(t * PI * 0.92) * 0.105 + 0.014
			Q.append(Vector3(cos(a + t * 1.6) * r, 0.70 + t * 0.40, sin(a + t * 1.6) * r))
		add.call(Q, 0.017, 0.006, 6)
	gem = MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = 0.055
	s.height = 0.15
	s.radial_segments = 8
	s.rings = 4
	gem.mesh = s
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color.BLACK
	gm.emission_enabled = true
	gm.emission = Color(1.0, 0.34, 0.06)
	gm.emission_energy_multiplier = 5.0
	gem.material_override = gm
	gem.position.y = 0.90
	staff.add_child(gem)
func tip() -> Vector3:
	return gem.global_position
func chest() -> Vector3:
	return position + Vector3(0, 1.25, 0)
func hurt(d: float, e: Enemy) -> void:
	if dead or safe > 0 or god:
		return
	hp -= d
	flash = 1.0
	g.shake(0.2)
	var v := (position - e.position).normalized()
	vel += v * 3.0
	jolt(v, 7.0)
	g.fx.blood(chest(), v + Vector3(0, 0.3, 0), 14, 3.4)
	if hp <= 0:
		hp = 0
		dead = true
		g.fallen()
func attack() -> void:
	if dead or next > 0 or dash > 0:
		return
	next = 0.36
	blow += 1
	var a: Vector3 = g.aim(7.0)
	face = atan2(a.x, a.z)
	face_t = 0.4
	var n: String = ["cut", "throw", "slash"][blow % 3]
	act = {n = n, f = Moves.clips[n].hit - 5.0, w = 0.0}
	g.fx.flame_slash(self, a, blow)
	mana = minf(100, mana + 7)
func meteor() -> void:
	if dead or meteor_cd > 0 or mana < 25:
		return
	mana -= 25
	meteor_cd = 1.6
	var a: Vector3 = g.aim(11.0)
	face = atan2(a.x, a.z)
	face_t = 0.8
	raise = 0.8
	g.fx.meteor(g.target(a, 7.5))
func step() -> void:
	if dead or dash_cd > 0:
		return
	dash_cd = 1.6
	dash = 0.16
	safe = 0.4
	var m: Vector2 = g.move()
	var d := Vector3(m.x, 0, m.y)
	if d.length() < 0.2:
		d = Vector3(sin(yaw), 0, cos(yaw))
	dash_d = d.normalized() * 26.0
	g.fx.smoke_puff(chest(), 10)
func tick(dt: float) -> void:
	next -= dt
	meteor_cd = maxf(0, meteor_cd - dt)
	dash_cd = maxf(0, dash_cd - dt)
	safe -= dt
	face_t -= dt
	raise = maxf(0, raise - dt)
	mana = minf(100, mana + dt * 4)
	flash = maxf(0, flash - dt * 5)
	mesh.set_instance_shader_parameter("mood", Color(1, 1, 1, flash))
	if not dead:
		hp = minf(max_hp, hp + dt * 1.2)
	begin(dt)
	var m: Vector2 = Vector2.ZERO if dead else g.move()
	var k := minf(1, dt * 9)
	vel.x += (m.x * 5.4 - vel.x) * k
	vel.z += (m.y * 5.4 - vel.z) * k
	if dash > 0:
		dash -= dt
		position += dash_d * dt
		visible = dash <= 0
		staff.visible = visible
		if dash <= 0:
			g.fx.smoke_puff(chest(), 10)
	else:
		position += Vector3(vel.x, 0, vel.z) * dt
	g.keep_in(self, 0.36)
	position.y = lerpf(position.y, g.ground(position.x, position.z), minf(1, dt * 14))
	var v := Vector2(vel.x, vel.z).length()
	var busy := face_t > 0
	var want := face if busy else (atan2(vel.x, vel.z) if v > 0.5 else yaw)
	if not dead:
		yaw += wr(want - yaw) * minf(1, dt * (16 if busy else 9))
	gait += ((1.0 if v > 0.4 else 0.0) - gait) * minf(1, dt * 9)
	rw += (ease2((v - 1.4) / 1.6) - rw) * minf(1, dt * 8)
	var W: Moves.Clip = Moves.clips.walk
	var R: Moves.Clip = Moves.clips.run
	ph += dt * minf(2, v / ((W.dist * (1 - rw) + R.dist * rw) * 0.93))
	pose.mix("walk", ph * W.n, gait)
	pose.mix("run", ph * R.n, gait * rw * (0.55 if busy else 0.9))
	var L := pose.q[Moves.ix.thigh_l].get_euler().x
	var Rr := pose.q[Moves.ix.thigh_r].get_euler().x
	if not act.is_empty():
		act.f += dt * 42
		var out: bool = act.f > Moves.clips[act.n].hit + 11
		act.w = clampf(act.w + dt * (-5.0 if out else 14.0), 0, 1)
		if out and act.w <= 0:
			act = {}
	if not act.is_empty():
		pose.mix(act.n, act.f, ease2(act.w) * 0.9, Moves.upper if gait > 0.3 else Moves.full)
	var u := ease2(minf(1, raise * 4) if raise < 0.25 else minf(1, (0.8 - raise) * 6)) if raise > 0 else 0.0
	if dead:
		fall = minf(1, fall + dt * 1.1)
		var t := ease2(fall)
		tilt.rotation.x = -1.45 * t
		tilt.position.y = 0.16 * t
	else:
		turn("upperarm_r", Vector3.RIGHT, -0.18 - u * 1.9)
		turn("lowerarm_r", Vector3.RIGHT, -0.2 - u * 0.2)
		turn("upperarm_l", Vector3.RIGHT, -u * 1.5)
		turn("head", Vector3.RIGHT, -u * 0.3)
	finish(dt, 1.0, -0.08, 0.06)
	# the robe is pushed by the strides under it and trails behind like cloth
	var c := cos(yaw)
	var s := sin(yaw)
	var lx := vel.x * c - vel.z * s
	var lz := vel.x * s + vel.z * c
	rvx += ((-lx * 0.05 - rx) * 70 - rvx * 9) * dt
	rvz += ((-lz * 0.058 - rz) * 70 - rvz * 9) * dt
	rx += rvx * dt
	rz += rvz * dt
	for n in robes:
		var a := (L * 0.42 if n == "robe_l" else Rr * 0.42 if n == "robe_r" else minf(L, Rr) * 0.34 if n == "robe_f" else maxf(L, Rr) * 0.30) * gait + rz * (-0.35 if n == "robe_f" else -1.1 if n == "robe_b" else -0.7)
		var e: Array = robes[n]
		var pq: Quaternion = e[2]
		sk.set_bone_pose_rotation(e[0], pq.inverse() * Quaternion(Vector3.RIGHT, a) * Quaternion(Vector3.BACK, rx) * pq * e[1])
	var hand := bone_at("hand_r")
	staff.position = hand + Vector3(0, u * 0.1, 0)
	var sw: float = ease2(act.w) if not act.is_empty() else 0.0
	staff.rotation = Vector3(0.12 + sw * 0.75 - u * 0.3 + (1.4 * fall), yaw, -0.10 + sw * 0.35 * (1 if blow % 2 else -1))
	glow = lerpf(glow, 1.0 if raise > 0 or sw > 0.3 else 0.0, dt * 8)
	(gem.material_override as StandardMaterial3D).emission_energy_multiplier = 4.0 + sin(Time.get_ticks_msec() * 0.003) + glow * 14
	lamp.position = lamp.position.lerp(position + Vector3(0.3, 2.7, 0.9), minf(1, dt * 12))
	lamp.light_energy = 1.4 + glow * 2.2
