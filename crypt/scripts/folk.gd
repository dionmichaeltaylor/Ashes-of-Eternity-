class_name Folk extends Body
## People with somewhere to be. They walk between a few places, stop, look about, work, and talk if you come near.
var who := ""
var stops: Array = []     # places he goes between
var i_at := 0
var wait := 0.0
var job := ""             # what he does when he stops
var says: Array = []
var fear: Array = []
var say_n := 0
var hush := 0.0
var speed := 1.25
var run_to := Vector3.INF
var gone := false
var follow := false
var hurt_ := false        # sitting on the ground
var look_at_you := 0.0
var work_f := 0.0
var alarm := 0.0
func make(game: Node3D, kind: String, nm: String, at: Vector3, face: float) -> Folk:
	who = nm
	setup(game, kind)
	yaw = face
	position = Vector3(at.x, g.ground(at.x, at.z), at.z)
	wait = randf_range(1.0, 5.0)
	speed = randf_range(1.12, 1.4)
	idle_n = "idleB"
	var t := randf_range(0.62, 0.98)
	mesh.set_instance_shader_parameter("mood", Color(t, t * randf_range(0.94, 1.04), t * randf_range(0.90, 1.04), 0.0) if nm == "" else Color(0.8, 0.8, 0.8, 0))
	big_ = randf_range(0.95, 1.05)
	tilt.scale = Vector3.ONE * big_
	return self
var big_ := 1.0
func tick(dt: float) -> void:
	if gone:
		return
	begin(dt)
	hush -= dt
	alarm -= dt
	var P: Player = g.player
	var to := P.position - position
	to.y = 0
	var near := to.length()
	var goal := Vector3.INF
	var v := 0.0
	if run_to != Vector3.INF:
		goal = run_to
		v = 4.6 * speed / 1.25
	elif follow:
		if near > 2.2:
			goal = P.position
			v = clampf(near - 1.0, 1.0, 4.4)
	elif hurt_:
		pass
	elif near < 2.7 or alarm > 0.0:
		look_at_you = 1.6
	elif look_at_you > 0:
		look_at_you -= dt
	elif not stops.is_empty():
		wait -= dt
		if wait < 0:
			goal = stops[i_at]
			v = speed
	if near < 2.7 and hush < 0 and not says.is_empty() and run_to == Vector3.INF and alarm <= 0.0 and g.story.quiet():
		hush = 14.0
		g.hud.speak(who if who != "" else "Villager", says[say_n % says.size()])
		say_n += 1
	var face := yaw
	if goal != Vector3.INF:
		var d := goal - position
		d.y = 0
		if d.length() < 0.5:
			if run_to != Vector3.INF:
				gone = true
				visible = false
				return
			i_at = (i_at + 1) % maxi(1, stops.size())
			wait = randf_range(3.0, 8.0)
			v = 0.0
		else:
			face = atan2(d.x, d.z)
	else:
		v = 0.0
		if look_at_you > 0 and alarm <= 0.0 or follow:
			face = atan2(to.x, to.z)
		elif alarm > 0.0: # towards the smoke
			face = atan2(-26.0 - position.x, 6.0 - position.z)
	yaw += wr(face - yaw) * minf(1, dt * (4.0 if v < 2.0 else 7.0))
	var s := Vector2(vel.x, vel.z).move_toward(Vector2(sin(yaw), cos(yaw)) * v, dt * 7.0)
	vel.x = s.x
	vel.z = s.y
	position += Vector3(vel.x, 0, vel.z) * dt
	g.keep_in(self, 0.34)
	position.y = lerpf(position.y, g.ground(position.x, position.z), minf(1, dt * 12))
	v = s.length()
	gait += ((1.0 if v > 0.25 else 0.0) - gait) * minf(1, dt * 7)
	rw += (ease2((v - 1.7) / 1.6) - rw) * minf(1, dt * 6)
	var W: Moves.Clip = Moves.clips.walk
	var R: Moves.Clip = Moves.clips.jog
	ph += dt * minf(2.0, v / ((W.dist * (1 - rw) + R.dist * rw) * fit.hip * big_))
	pose.mix("walk", ph * W.n, gait, Moves.full, mir)
	pose.mix("jog", ph * R.n, gait * rw, Moves.full, mir)
	if job == "hoe" and gait < 0.3 and look_at_you <= 0 and alarm <= 0 and not hurt_: # lift, and bring it down, and lift
		work_f = fposmod(work_f + dt * 15.0, 44.0)
		pose.mix("hack", work_f, 0.85 * (1.0 - gait / 0.3), Moves.mostly)
		turn("spine_01", Vector3.RIGHT, 0.30)
	elif hurt_:
		pose.mix("getup", 36.0 + sin(idle_t * 0.05) * 2.0, 1.0)
	else:
		var b := sin(idle_t * 0.045)
		turn("spine_03", Vector3.RIGHT, 0.02 * b)
		if gait < 0.3 and look_at_you <= 0:
			turn("head", Vector3.UP, 0.45 * sin(idle_t * 0.011 + ph * 9.0) * (1.0 - gait))
	if look_at_you > 0 and gait < 0.3:
		turn("head", Vector3.UP, clampf(wr(atan2(to.x, to.z) - yaw), -0.8, 0.8))
	finish(dt)
