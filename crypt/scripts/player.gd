class_name Player extends Body
## The Void Knight.
var hp := 160.0
var max_hp := 160.0
var mana := 100.0
var dead := false
var fall := 0.0
var dash := 0.0
var dash_d := Vector3.ZERO
var dash_cd := 0.0
var cds := [[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]]
var known := {}         # which spells he has: "school,slot"
var pace := 1.0         # how quickly the staff is moving
var veil := 0.0         # water turning aside part of every blow
var ward := 0.0         # how much the astral shield will still take
var ward_t := 0.0
var old := Vector3.ZERO # last frame's speed, to feel the weight change
var lean_f := 0.0
var lean_s := 0.0
var turning := 0.0
var last_yaw := 0.0
var stag := 9.0         # time since a blow moved him
var stag_n := "fallBack"
var drop := 0.0
var trod := [{on = false, at = Vector3.ZERO, w = 0.0, h = 0.0}, {on = false, at = Vector3.ZERO, w = 0.0, h = 0.0}]
var drag := Vector3.ZERO # the loose plates are slower than he is
var drag_v := Vector3.ZERO
var took_ := 0.0
var move := ""      # what the staff is doing
var move_t := 0.0
var from := []      # where the staff was when the move began
var blend := 1.0
var hand2 := 0.0
var blow := 0
var next := 0.0
var face := 0.0
var face_t := 0.0
var charging := false
var charge := 0.0
var cast_at := Vector3.ZERO
var rx := 0.0
var rz := 0.0
var rvx := 0.0
var rvz := 0.0
var staff := Node3D.new()
var gem: MeshInstance3D
var steel: MeshInstance3D
var lamp := OmniLight3D.new()
var god := false
var safe := 0.0
var robes := {}
var shards := []
var apart := 0.0    # how far the fragments have come away
var apart_v := 0.0
var pulse := 0.0
var flash := 0.0
var el := 0
var now := []       # middle, direction, both hands, twist, lean
var life := 0.0
func make(game: Node3D) -> Player:
	setup(game, "Knight")
	idle_n = "idleB"
	mir = false
	for r in ["robe_l", "robe_r", "robe_f", "robe_b", "cape_1", "cape_2", "cape_3"]:
		var b := sk.find_bone(r)
		robes[r] = [b, sk.get_bone_rest(b).basis.get_rotation_quaternion(), sk.get_bone_global_rest(sk.get_bone_parent(b)).basis.get_rotation_quaternion()]
	var heart := Vector3(0, 1.38, -0.02)
	for i in 10:
		var b := sk.find_bone("shard_%d" % i)
		if b >= 0:
			var p := sk.get_bone_global_rest(b).origin
			var pq := sk.get_bone_global_rest(sk.get_bone_parent(b)).basis.get_rotation_quaternion()
			var d := (p - heart)
			d.z = absf(d.z) + 0.10
			shards.append({b = b, p = sk.get_bone_rest(b).origin, q = sk.get_bone_rest(b).basis.get_rotation_quaternion(), pq = pq.inverse(), d = d.normalized(), ax = Vector3(sin(i * 2.1), cos(i * 1.3), sin(i * 3.7)).normalized(), w = 0.7 + 0.17 * (i * 7 % 5)})
	build_staff()
	lamp.light_energy = 1.5
	lamp.omni_range = 7.5
	lamp.omni_attenuation = 1.3
	g.add_child(lamp)
	now = Staff.REST.duplicate()
	mesh.set_instance_shader_parameter("mood", Color(1, 1, 1, 0))
	return self
func build_staff() -> void:
	g.add_child(staff)
	var m: Node3D = load("res://art/Staff.glb").instantiate()
	staff.add_child(m)
	steel = m.find_children("*", "MeshInstance3D", true, false)[0]
	steel.material_override = armour()
	gem = MeshInstance3D.new()
	gem.mesh = g.fx.crystal_mesh()
	var gm := ShaderMaterial.new()
	gm.shader = load("res://shaders/crystal.gdshader")
	gm.set_shader_parameter("noise_tex", load("res://art/noise.png"))
	gem.material_override = gm
	gem.position.y = 0.80
	gem.scale = Vector3(0.13, 0.17, 0.13)
	gem.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	staff.add_child(gem)
func tip() -> Vector3:
	return staff.global_transform * Vector3(0, 0.92, 0)
func chest() -> Vector3:
	return position + Vector3(0, 1.38, 0)
func revive() -> void:
	hp = max_hp
	mana = 100
	dead = false
	fall = 0
	charging = false
	veil = 0.0
	ward = 0.0
	stag = 9.0
	move = ""
	tilt.rotation = Vector3.ZERO
	tilt.position = Vector3.ZERO
	vel = Vector3.ZERO
	pose.last = [] as Array[Quaternion]
	for c in cds:
		c.fill(0.0)
	settle()
func settle() -> void: # forget where the feet were
	for f in trod:
		f.on = false
		f.w = 0.0
	drop = 0.0
	old = vel
	last_yaw = yaw
func know(e: int, slot: int) -> void:
	known["%d,%d" % [e, slot]] = true
func knows(e: int, slot: int) -> bool:
	return known.has("%d,%d" % [e, slot])
func has_school(e: int) -> bool:
	return range(4).any(func(s): return knows(e, s))
func know_all() -> void:
	for e in 5:
		for s in 4:
			know(e, s)
## src: where the blow came from.
func hurt(d: float, src: Vector3, heavy := false) -> void:
	if god and not dead and safe <= 0: # tests only: how much he would have lost
		took_ += d
	if dead or safe > 0 or god:
		return
	if ward > 0.0:
		var took := minf(ward, d)
		ward -= took
		d -= took
		g.fx.burst("star", chest(), 14, {speed = 4.0, damp = 2.0, size = 0.08, life = 0.5, rad = 0.7})
		g.sfx.play("star", chest(), -5.0, 1.3)
		flash = maxf(flash, 0.35)
		if ward <= 0.0:
			g.fx.ring(position, 0.4, 5.0)
		if d <= 0.0:
			return
	if veil > 0.0:
		d *= 0.4
		g.fx.burst("drop", chest(), 16, {speed = 4.0, gravity = -9.0, size = 0.05, life = 0.5, rad = 0.4})
		g.sfx.play("water", chest(), -7.0, 1.3)
	hp -= d
	flash = 1.0
	apart_v += 1.6
	g.shake(0.2 if not heavy else 0.5)
	g.sfx.play("hurt", null, -3.0)
	var v := position - src
	v.y = 0
	v = v.normalized() if v.length() > 0.01 else Vector3.BACK
	vel += v * (3.0 if not heavy else 9.0)
	jolt(v, 7.0)
	if heavy or d > 13.0: # enough to move his feet
		stag = 0.0
		stag_n = "fallFwd" if v.dot(Vector3(sin(yaw), 0, cos(yaw))) > 0.2 else "fallBack"
		if charging and heavy:
			charging = false
	g.fx.burst("spark", chest(), 14, {dir = v + Vector3(0, 0.4, 0), spread = 50.0, speed = 6.0, gravity = -8.0, size = 0.035, life = 0.4})
	g.fx.blood(chest(), v + Vector3(0, 0.3, 0), 8, 3.0)
	if hp <= 0:
		hp = 0
		dead = true
		charging = false
		apart_v += 5.0
		pose.hold(0.18)
		g.fallen()
func begin_move(n: String) -> void:
	from = now.duplicate()
	blend = 0.0
	move = n
	move_t = 0.0
func turn_to(a: Vector3, t: float) -> void:
	face = atan2(a.x, a.z)
	face_t = t
func attack() -> void:
	if dead or next > 0 or dash > 0 or charging or not knows(el, 0):
		return
	blow += 1
	var a: Vector3 = g.aim(9.5)
	turn_to(a, 0.45)
	var n: String = Staff.TURNS[el][blow % 3]
	pace = Magic.PACE[el]
	begin_move(n)
	next = (Staff.MOVES[n].hit + 0.22) / pace
	mana = minf(100, mana + 7)
	g.sfx.play("staff", null, -8.0, pace)
	g.fx.after(Staff.MOVES[n].hit / pace, g.magic.basic.bind(self, a, n))
## Holding the button gathers power round the staff; letting go spends it.
func hold() -> void:
	if dead or not knows(el, 3) or cds[el][3] > 0 or mana < 25 or charging:
		return
	charging = true
	charge = 0.0
	pace = 1.0
	begin_move("charge")
func release() -> void:
	if not charging:
		return
	charging = false
	mana -= 25
	cds[el][3] = Magic.SPELLS[el][3].cd
	var a: Vector3 = g.aim(12.0)
	turn_to(a, 0.8)
	cast_at = g.target(a, 7.0)
	var n: String = Magic.SPELLS[el][3].move
	pace = Magic.PACE[el]
	begin_move(n)
	next = (Staff.MOVES[n].hit + 0.3) / pace
	apart_v += 3.0 + 3.0 * charge
	g.sfx.play("staff", null, -4.0, 0.8)
	g.fx.after(Staff.MOVES[n].hit / pace, g.magic.special.bind(self, cast_at, a, charge))
## The two spells on their own buttons.
func use(slot: int) -> bool:
	var S: Dictionary = Magic.SPELLS[el][slot]
	if dead or not knows(el, slot) or cds[el][slot] > 0 or mana < S.cost or charging or dash > 0:
		return false
	mana -= S.cost
	cds[el][slot] = S.cd
	apart_v += 2.2
	if S.id == "stormstep":
		stormstep()
		return true
	var a: Vector3 = g.aim(10.0)
	turn_to(a, 0.6)
	pace = Magic.PACE[el]
	begin_move(S.move)
	next = (Staff.MOVES[S.move].hit + 0.25) / pace
	g.sfx.play("staff", null, -6.0, pace)
	g.fx.after(Staff.MOVES[S.move].hit / pace, g.magic.cast.bind(self, el, slot, g.target(a, 5.5), a, 0.0))
	return true
func way() -> Vector3:
	var m: Vector2 = g.move()
	var d := Vector3(m.x, 0, m.y)
	return d.normalized() if d.length() > 0.2 else Vector3(sin(yaw), 0, cos(yaw))
func stormstep() -> void:
	var a := position
	dash = 0.11
	safe = 0.16
	next = 0.34
	dash_d = way() * 48.0
	pace = 1.4
	begin_move("jab")
	g.fx.after(0.12, func(): g.magic.storm_line(a, position))
func step() -> void:
	if dead or dash_cd > 0:
		return
	charging = false
	dash_cd = 1.6
	dash = 0.16
	safe = 0.4
	dash_d = way() * 26.0
	apart_v += 2.0
	g.sfx.play("void", null, -11.0, 2.2)
	g.fx.smoke_puff(chest(), 10)
## The next school he knows anything of.
func swap(by := 1) -> void:
	for i in range(1, 6):
		var e := posmod(el + by * i, 5)
		if has_school(e):
			choose(e)
			g.sfx.play("tap", null, -4.0)
			return
func choose(i: int) -> void:
	el = posmod(i, 5)
	charging = false
	g.magic.wake(self)
func tick(dt: float) -> void:
	life += dt
	next -= dt
	for c in cds:
		for i in 4:
			c[i] = maxf(0.0, c[i] - dt)
	veil -= dt
	ward_t -= dt
	if ward_t <= 0.0:
		ward = 0.0
	stag += dt
	dash_cd = maxf(0, dash_cd - dt)
	safe -= dt
	face_t -= dt
	mana = minf(100, mana + dt * 4)
	flash = maxf(0, flash - dt * 5)
	if charging:
		charge = minf(1.0, charge + dt / 0.95)
		turn_to(g.aim(12.0), 0.2)
	mesh.set_instance_shader_parameter("mood", Color(1, 1, 1, flash))
	if not dead:
		hp = minf(max_hp, hp + dt * 1.2)
	begin(dt)
	var m: Vector2 = Vector2.ZERO if dead else g.move()
	var top := 5.4 * (0.45 if charging else 1.0) * (0.55 if stag < 0.3 else 1.0)
	var goal := Vector2(m.x, m.y) * top
	var now_v := Vector2(vel.x, vel.z)
	# he takes a stride to get going, less to stop, and turning hard costs him speed
	var rate := 21.0 if goal.length() > now_v.length() else 27.0
	if goal.length() > 0.5 and now_v.length() > 0.5 and goal.normalized().dot(now_v.normalized()) < 0.2:
		rate = 34.0
	now_v = now_v.move_toward(goal, rate * dt)
	vel.x = now_v.x
	vel.z = now_v.y
	if dash > 0:
		dash -= dt
		for i in 4: # in small steps, so he cannot pass through a wall
			position += dash_d * dt * 0.25
			g.keep_in(self, 0.40)
		visible = dash <= 0
		staff.visible = visible
		if dash <= 0:
			g.fx.smoke_puff(chest(), 10)
	else:
		position += Vector3(vel.x, 0, vel.z) * dt
	g.keep_in(self, 0.40)
	position.y = lerpf(position.y, g.ground(position.x, position.z), minf(1, dt * 16))
	var v := Vector2(vel.x, vel.z).length()
	var busy := face_t > 0
	var want := face if busy else (atan2(vel.x, vel.z) if v > 0.5 else yaw)
	if not dead:
		yaw += wr(want - yaw) * minf(1, dt * (16 if busy else 9))
	turning = lerpf(turning, wr(yaw - last_yaw) / maxf(dt, 0.001), minf(1, dt * 10))
	last_yaw = yaw
	var spin := clampf(absf(turning) / 5.0, 0.0, 1.0) if v < 0.4 else 0.0 # small steps round on the spot
	gait += (maxf(1.0 if v > 0.4 else 0.0, spin * 0.55) - gait) * minf(1, dt * (10 if v > 0.4 else 7))
	rw += (ease2((v - 1.4) / 1.6) - rw) * minf(1, dt * 8)
	var W: Moves.Clip = Moves.clips.walk
	var R: Moves.Clip = Moves.clips.run
	ph += dt * maxf(minf(2, v / ((W.dist * (1 - rw) + R.dist * rw) * 1.02)), spin * 1.1)
	var acc := (vel - old) / maxf(dt, 0.001)
	old = vel
	var fw := acc.x * sin(yaw) + acc.z * cos(yaw)
	lean_f = lerpf(lean_f, clampf(fw * 0.011, -0.20, 0.17) + 0.05 * gait * rw, minf(1, dt * 9))
	lean_s = lerpf(lean_s, clampf(turning * v * 0.012, -0.20, 0.20), minf(1, dt * 7))
	pose.mix("walk", ph * W.n, gait)
	pose.mix("run", ph * R.n, gait * rw * (0.55 if busy else 0.9))
	var L := pose.q[Moves.ix.thigh_l].get_euler().x
	var Rr := pose.q[Moves.ix.thigh_r].get_euler().x
	staff_step(dt)
	if dead: # he goes over the way anyone would
		fall += dt
		pose.mix(stag_n, 2.0 + fall * 31.0, ease2(minf(1.0, fall * 5.0)))
	elif stag < 0.5: # a step taken to stay up
		var e := sin(clampf(stag / 0.5, 0, 1) * PI)
		pose.mix(stag_n, 2.0 + 10.0 * e, ease2(minf(1.0, e * 1.5)) * 0.75)
	if dead:
		pass
	else:
		# the whole body goes with the staff
		turn("spine_01", Vector3.UP, now[3] * 0.45)
		turn("spine_02", Vector3.UP, now[3] * 0.40)
		turn("spine_03", Vector3.UP, now[3] * 0.25)
		turn("head", Vector3.UP, -now[3] * 0.85)
		turn("spine_01", Vector3.RIGHT, now[4] * 0.55)
		turn("spine_02", Vector3.RIGHT, now[4] * 0.55)
		turn("head", Vector3.RIGHT, -now[4] * 0.7)
		# weight: into a start, back against a stop, over the inside foot in a turn
		turn("pelvis", Vector3.RIGHT, lean_f * 0.35)
		turn("spine_01", Vector3.RIGHT, lean_f * 0.65)
		turn("head", Vector3.RIGHT, -lean_f * 0.6)
		turn("spine_01", Vector3.BACK, -lean_s)
		turn("head", Vector3.BACK, lean_s * 0.6)
		turn("spine_03", Vector3.UP, clampf(turning * 0.035, -0.22, 0.22)) # the shoulders lead
		turn("head", Vector3.UP, clampf(turning * 0.05, -0.30, 0.30))
		if gait > 0.05: # hips one way, shoulders the other
			var s := sin(ph * TAU) * gait * (0.05 + 0.05 * rw)
			turn("pelvis", Vector3.UP, s)
			turn("spine_02", Vector3.UP, -s * 1.9)
			turn("head", Vector3.UP, s * 0.9)
		# breath
		var b := sin(life * (1.5 + 1.2 * rw)) * (1.0 - 0.5 * gait)
		turn("spine_02", Vector3.RIGHT, -0.012 * b)
		turn("spine_03", Vector3.RIGHT, -0.016 * b)
		turn("head", Vector3.RIGHT, 0.024 * b)
	finish(dt, 1.0, -0.22 if not dead else -9.0, 0.06 if not dead else 9.0)
	if dash <= 0:
		feet(dt)
	place_staff(dt)
	cloth(dt, L, Rr)
	void_step(dt)
## Keeps the feet where they were put down, on whatever the ground is doing there.
func feet(dt: float) -> void:
	var low := 0.0
	var A := []
	for i in 2:
		var s := "_l" if i == 0 else "_r"
		var a := sk.global_transform * sk.get_bone_global_pose(sk.find_bone("foot" + s)).origin
		var up := a.y - position.y - tilt.position.y  # height the recording gives this ankle
		var f: Dictionary = trod[i]
		var down: bool = up < 0.165 and not dead
		if down and not f.on and f.w < 0.05:
			f.on = true
			f.at = a
			if gait > 0.3:
				tread(a)
		if f.on and (not down or Vector2(f.at.x - a.x, f.at.z - a.z).length() > (0.30 if gait > 0.3 else 0.22)):
			f.on = false
		f.w = move_toward(f.w, 1.0 if f.on else 0.0, dt * (14.0 if f.on else 9.0))
		var k: float = ease2(f.w)
		var p := Vector3(lerpf(a.x, f.at.x, k), 0, lerpf(a.z, f.at.z, k))
		var h: float = g.ground(p.x, p.z) - position.y
		f.h = lerpf(f.h, clampf(h, -0.42, 0.42), minf(1, dt * 18))
		p.y = position.y + up + f.h
		low = minf(low, f.h)
		A.append(p)
	drop = lerpf(drop, low if not dead else 0.0, minf(1, dt * 11)) # the hips come down to let the lower foot reach
	tilt.position.y = drop
	if dead:
		return
	for i in 2:
		leg("_l" if i == 0 else "_r", A[i])
func tread(at: Vector3) -> void:
	var wet: bool = g.land != null and g.area == "greyhaven"
	g.sfx.play(("mud%d" if wet else "step%d") % (randi() % 3), at, -9.0 + 3.0 * rw, 1.0, 0.12)
func leg(s: String, at: Vector3) -> void:
	var U := sk.find_bone("thigh" + s)
	var L := sk.find_bone("calf" + s)
	var F := sk.find_bone("foot" + s)
	var inv := sk.global_transform.affine_inverse()
	var T := inv * at
	var gu := sk.get_bone_global_pose(U)
	var gl := sk.get_bone_global_pose(L)
	var gf := sk.get_bone_global_pose(F)
	if T.distance_to(gf.origin) < 0.004:
		return
	var keep := gf.basis.get_rotation_quaternion()
	var l1 := gu.origin.distance_to(gl.origin)
	var l2 := gl.origin.distance_to(gf.origin)
	var d := T - gu.origin
	var l := clampf(d.length(), absf(l1 - l2) + 0.02, (l1 + l2) * 0.998)
	var n := d.normalized()
	var ca := clampf((l1 * l1 + l * l - l2 * l2) / (2.0 * l1 * l), -1.0, 1.0)
	var pole := gl.origin - gu.origin
	pole = pole - n * pole.dot(n) + (inv.basis * global_transform.basis.z).normalized() * 0.04 # the knee keeps pointing the way it was
	pole = pole.normalized()
	var knee := gu.origin + n * ca * l1 + pole * sqrt(maxf(0.0, 1.0 - ca * ca)) * l1
	bend(U, (gl.origin - gu.origin).normalized(), (knee - gu.origin).normalized(), 1.0)
	gl = sk.get_bone_global_pose(L)
	gf = sk.get_bone_global_pose(F)
	bend(L, (gf.origin - gl.origin).normalized(), (gu.origin + n * l - gl.origin).normalized(), 1.0)
	var pq := sk.get_bone_global_pose(L).basis.get_rotation_quaternion()
	sk.set_bone_pose_rotation(F, (pq.inverse() * keep).normalized())
func staff_step(dt: float) -> void:
	var to: Array = Staff.REST.duplicate()
	if move != "":
		move_t += dt * pace
		var M: Dictionary = Staff.MOVES[move]
		if move_t >= M.n or (move == "charge" and not charging) or dead:
			from = now.duplicate()
			blend = 0.0
			move = ""
		else:
			to = Staff.at(move, move_t)
			if move == "charge": # it shakes harder the more it holds
				var s := 0.010 * charge * charge
				to[0] += Vector3(sin(life * 53), sin(life * 47 + 1), sin(life * 59 + 2)) * s
				if el == 4: # weightless
					to[0] += Vector3(0, 0.05 * sin(life * 2.2), 0) * charge
				to[1] = (to[1] + Vector3(sin(life * 3.1), 0, cos(life * 3.1)) * 0.10).normalized()
			if M.legs != "" and gait < 0.5:
				var C: Moves.Clip = Moves.clips[M.legs]
				var w := ease2(minf(move_t / 0.10, (M.n - move_t) / 0.22)) * (1.0 - gait)
				pose.mix(M.legs, C.hit + (move_t - M.hit) * 34.0, w * 0.75, Moves.full)
	if move == "": # small shifts of grip and weight while he stands
		to[0] += Vector3(sin(life * 0.7) * 0.010, sin(life * 1.3) * 0.006, sin(life * 0.9) * 0.012)
		to[1] = (to[1] + Vector3(sin(life * 0.53) * 0.03, 0, 0.16 * gait * rw + sin(life * 0.71) * 0.03 + sin(ph * TAU) * 0.05 * gait)).normalized()
	if blend < 1.0:
		blend = minf(1.0, blend + dt / (0.09 if move != "" else 0.24))
		var e := ease2(blend)
		to[0] = from[0].lerp(to[0], e)
		to[1] = from[1].lerp(to[1], e).normalized()
		for i in [2, 3, 4]:
			to[i] = lerpf(from[i], to[i], e)
	now = to
func place_staff(dt: float) -> void:
	var B := global_transform.basis.orthonormalized()
	var sp := sk.find_bone("spine_03")
	var bob := sk.global_transform * sk.get_bone_global_pose(sp).origin - global_transform * sk.get_bone_global_rest(sp).origin
	if dead:
		staff.global_position = staff.global_position.lerp(position + B * Vector3(-0.75, 0.05, 0.1), minf(1, dt * 5))
		staff.global_basis = staff.global_basis.orthonormalized().slerp(Basis(Quaternion(Vector3.UP, (B * Vector3(0.25, 0.02, 1)).normalized())), minf(1, dt * 5))
	else:
		var d: Vector3 = (B * now[1]).normalized()
		staff.global_position = global_transform * (now[0] as Vector3) + bob * 0.8
		var x := d.cross(B.z if absf(d.dot(B.z)) < 0.9 else B.x).normalized()
		staff.global_basis = Basis(x, d, x.cross(d))
		var c := staff.global_position
		reach("_r", c - d * 0.20 * now[2] - d * 0.02, B * Vector3(-0.75, -0.75, -0.35), 1.0)
		reach("_l", c + d * 0.24, B * Vector3(0.85, -0.65, -0.20), now[2])
func cloth(dt: float, L: float, Rr: float) -> void:
	# pushed by the strides under it, and trailing behind like cloth
	var c := cos(yaw)
	var s := sin(yaw)
	var v := vel + (dash_d * 0.35 if dash > 0 else Vector3.ZERO)
	var lx := v.x * c - v.z * s
	var lz := v.x * s + v.z * c
	rvx += ((-lx * 0.05 - rx) * 70 - rvx * 9) * dt
	rvz += ((-lz * 0.058 - rz) * 70 - rvz * 9) * dt
	rx += rvx * dt
	rz += rvz * dt
	var fl := 0.5 + minf(1.0, v.length() * 0.2)
	for n: String in robes:
		var a := 0.0
		var b := rx
		match n:
			"robe_l": a = minf(L * 0.60 * gait, 0.1)
			"robe_r": a = minf(Rr * 0.60 * gait, 0.1)
			"robe_f": a = minf(L, Rr) * 0.42 * gait - rz * 0.25
			"robe_b": a = maxf(L, Rr) * 0.40 * gait - rz * 0.9
			"cape_1": a = 0.05 - rz * 1.0 + sin(life * 1.9) * 0.02 * fl
			"cape_2": a = 0.02 - rz * 0.65 - rvz * 0.030 + sin(life * 2.6 - 1.0) * 0.045 * fl
			"cape_3": a = -rz * 0.45 - rvz * 0.055 + sin(life * 3.4 - 2.2) * 0.08 * fl
		if n.begins_with("cape"):
			b = rx * 0.6 + sin(life * 1.5 + a * 9.0) * 0.02 * fl
		var e: Array = robes[n]
		var pq: Quaternion = e[2]
		sk.set_bone_pose_rotation(e[0], pq.inverse() * Quaternion(Vector3.RIGHT, a) * Quaternion(Vector3.BACK, b) * pq * e[1])
func void_step(dt: float) -> void:
	var goal := charge * 0.85 if charging else (1.6 if dead else 0.0)
	apart_v += ((goal - apart) * 60.0 - apart_v * 8.5) * dt
	apart = clampf(apart + apart_v * dt, -0.12, 1.8)
	var p := maxf(apart, 0.0)
	pulse = lerpf(pulse, clampf(p * 1.1 + (0.35 if move != "" else 0.0), 0.0, 1.5), minf(1, dt * 14)) 
	mesh.set_instance_shader_parameter("pulse", pulse + 0.10 * sin(life * 1.7))
	steel.set_instance_shader_parameter("pulse", pulse)
	drag_v += ((-vel * 0.016 - drag) * 55.0 - drag_v * 6.5) * dt
	drag += drag_v * dt
	drag = drag.limit_length(0.12)
	var pull := Basis(Vector3.UP, -yaw) * drag
	for s in shards:
		var t: float = life * s.w
		var o: Vector3 = s.d * (0.006 + 0.008 * sin(t * 1.3 + s.w * 20.0) + p * 0.13) + Vector3(sin(t * 0.9 + s.w * 9.0), sin(t * 1.1 + s.w * 31.0) * 1.4, 0) * 0.006 + pull * (0.5 + 0.7 * s.w)
		sk.set_bone_pose_position(s.b, s.p + s.pq * o)
		sk.set_bone_pose_rotation(s.b, s.pq * Quaternion(s.ax, sin(t * 0.8 + s.w * 13.0) * 0.10 + p * 0.55) * s.pq.inverse() * s.q)
	var c: Color = Magic.TINT[el]
	var hot := clampf(charge if charging else (0.8 if move != "" else 0.0), 0.0, 1.0)
	gem.set_instance_shader_parameter("tint", Color(c, 1.0))
	gem.set_instance_shader_parameter("heat", 2.4 + sin(life * 3.0) * 0.5 + hot * 7.0)
	lamp.light_color = c.lerp(Color(0.6, 0.35, 1.0), 0.25)
	lamp.position = lamp.position.lerp(position + Vector3(0.3, 2.7, 0.9), minf(1, dt * 12))
	lamp.light_energy = 1.15 + hot * 1.5 + p * 0.8
