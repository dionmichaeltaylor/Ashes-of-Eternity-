class_name Enemy extends Body
const KINDS := {
	HuskMan = {hp = 30.0, speed = 3.1, reach = 1.5, hit = 7.0, wind = 0.36, tall = 1.8, scale = 1.0}, HuskWoman = {hp = 26.0, speed = 3.6, reach = 1.45, hit = 6.0, wind = 0.32, tall = 1.66, scale = 1.0},
	HuskOld = {hp = 38.0, speed = 2.6, reach = 1.5, hit = 8.0, wind = 0.5, tall = 1.75, scale = 1.0}, Burst = {hp = 95.0, speed = 2.7, reach = 2.7, hit = 12.0, wind = 0.6, tall = 1.8, scale = 1.05, lash = "burst_"}, Crusher = {hp = 260.0, speed = 2.1, reach = 2.5, hit = 24.0, wind = 0.95, tall = 1.95, scale = 1.22, slam = true}}
const STYLE := {
	HuskMan = [["walkHunch", "sprint", "walkHunch", 0.75], ["walkArms", "run", "walkArms", 0.8], ["walkDrunk", "jog", "walkDrunk", 0.45], ["walkDead", "sprint", "", 0.0]],
	HuskWoman = [["walkHunch", "run", "walkArms", 0.55], ["walkArms", "sprint", "walkHunch", 0.8], ["walkDead", "jog", "walkArms", 0.9]], HuskOld = [["walkDrunk", "jog", "walkHunch", 0.8], ["walkDead", "jog", "walkDrunk", 0.7]],
	Crusher = [["walkDead", "jog", "walkDead", 0.7]], Burst = [["walkDead", "jog", "walkHunch", 0.5], ["walkHunch", "run", "walkHunch", 0.6]]}
const LIMBS := [["head", 42.0], ["upperarm_l", 40.0], ["lowerarm_l", 28.0], ["upperarm_r", 40.0], ["lowerarm_r", 28.0], ["calf_l", 40.0], ["calf_r", 40.0]]
const TINTS := [Color.WHITE, Color("d8d0c4"), Color("c4ccd8"), Color("e6cdb8"), Color("bcc2b0")]
var kind: String
var k: Dictionary
var style: Array
var hp := 1.0
var max_hp := 1.0
var state := "rise"
var time := 0.0
var on := false
var big := 1.0
var cool := 0.0
var stun := 0.0
var down := 0.0
var act := {}
var die_n := ""
var lost := {}
var dmg := {}
var burn := 0.0
var burn_d := 0.0
var flash := 0.0
var crawl := 0.0
var y_off := 0.0
var done := false
var sway := 0.0
var held := ""
var bar := 0.0
var tint := Color.WHITE
var speed := 3.0
var from := Vector3.ZERO
var spin := Vector3.ZERO
var was := ""
var frozen := 0.0
var chill := 0.0
var shock := 0.0
var frost := 0.0
var stag := 9.0     # time since a blow knocked him off balance
var stag_n := "fallBack"
var stag_k := 1.0
var poise := 0.0

func make(game: Node3D, kd: String) -> Enemy:
	kind = kd
	k = KINDS[kd]
	setup(game, kd)
	visible = false
	return self
var alive: bool:
	get: return on and state != "dead"
func rad() -> float:
	return 0.40 * big
func chest() -> Vector3:
	return position + Vector3(0, k.tall * 0.62 * big if crawl < 0.5 else 0.35, 0)

func spawn(at: Vector3, delay := 0.0) -> void:
	on = true
	visible = true
	big = k.scale * randf_range(0.94, 1.07)
	scale = Vector3.ONE
	tilt.scale = Vector3.ONE * big
	max_hp = k.hp
	hp = max_hp
	speed = k.speed * randf_range(0.9, 1.12)
	state = "rise"
	time = -delay
	style = STYLE[kind].pick_random()
	mir = randf() < 0.5
	act = {}
	die_n = ""
	lost = {}
	dmg = {}
	burn = 0
	flash = 0
	crawl = 0
	stun = 0
	down = 0
	frozen = 0
	chill = 0
	shock = 0
	frost = 0
	stag = 9.0
	poise = 0
	y_off = 0
	vel = Vector3.ZERO
	gait = 0
	rw = 0
	cool = randf_range(0.2, 1.0)
	hidden = {}
	tilt.rotation = Vector3.ZERO
	tilt.position = Vector3.ZERO
	pose.last = [] as Array[Quaternion]
	held = ""
	bar = 0
	hx = 0
	hz = 0
	hvx = 0
	hvz = 0
	for b in sk.get_bone_count():
		sk.set_bone_pose_scale(b, Vector3.ONE)
	position = Vector3(at.x, g.ground(at.x, at.z) - 3.0, at.z)
	yaw = randf() * TAU
	tint = TINTS.pick_random()
	mesh.set_instance_shader_parameter("mood", Color(tint, 0.0))
	mesh.set_instance_shader_parameter("burn", 0.0)
	mesh.set_instance_shader_parameter("frost", 0.0)
	for c in sk.get_children():
		if c is BoneAttachment3D:
			c.queue_free()

func hurt(d: float, dir: Vector3, o := {}) -> void:
	if not on or (state == "rise" and time < 0):
		return
	if state == "dead":
		return
	flash = 1.0
	hp -= d
	bar = 3.0
	jolt(dir, 4.0 + minf(9.0, 40.0 * d / max_hp))
	var at: Vector3 = chest()
	if not o.get("dot", false):
		g.fx.blood(at, (dir + Vector3(0, 0.3, 0)).normalized(), 10 + int(minf(26, 40 * d / max_hp)), 4.4)
		if randf() < 0.75 or o.get("burst", false):
			var l: Array = LIMBS.filter(func(e): return not lost.has(e[0])).pick_random()
			if l and not (l[0] == "head" and hp > 0 and randf() < 0.6):
				dmg[l[0]] = dmg.get(l[0], 0.0) + d * o.get("limb", 1.0)
				if dmg[l[0]] > minf(l[1], max_hp * 0.6):
					lose(l[0], dir, o.get("burst", false))
	if o.has("push"):
		vel += dir * o.push / (2.2 if k.has("slam") else 1.0)
	if o.has("lift") and (not k.has("slam") or hp <= 0):
		vel.y = maxf(vel.y, o.lift)
		if o.lift > 3.0:
			state = "air"
			time = 0
			spin = Vector3(randf_range(-4, 4), 0, randf_range(-4, 4))
	if not o.get("dot", false) and poise <= 0 and (d > max_hp * 0.15 or o.has("stagger")) and (not k.has("slam") or d > 55):
		# knocked off balance, away from where the blow came from
		var flat := Vector3(dir.x, 0, dir.z).normalized()
		stag = 0.0
		stag_n = "fallFwd" if flat.dot(Vector3(sin(yaw), 0, cos(yaw))) > 0.2 else "fallBack"
		stag_k = clampf(0.55 + d / max_hp, 0.6, 1.0)
		stun = maxf(stun, 0.42)
		poise = 0.95
		vel += flat * 1.6
	if hp <= 0:
		if frozen > 0:
			break_up(dir)
		else:
			die(dir)
## Frozen through, he comes apart like ice.
func break_up(dir: Vector3) -> void:
	die(dir)
	frozen = 0
	for i in 7:
		g.magic.shard(chest() + Vector3(randf_range(-0.3, 0.3), randf_range(-0.6, 0.6), randf_range(-0.3, 0.3)), dir * 3.0 + Vector3(randf_range(-3, 3), randf_range(1, 4.5), randf_range(-3, 3)))
	shatter(dir)
func lose(b: String, dir: Vector3, burst: bool) -> void:
	if lost.has(b):
		return
	var at := bone_at(b)
	lost[b] = true
	hidden[sk.find_bone(b)] = true
	if b.begins_with("upperarm"):
		lost["lowerarm" + b.right(2)] = true
	g.fx.limb(self, b, at, dir, burst)
	g.fx.stump(sk, b, big)
	if b.begins_with("calf"):
		crawl = maxf(crawl, 0.01)
	if b == "head":
		hp = minf(hp, 0.0)
func die(dir: Vector3) -> void:
	if state == "dead":
		return
	from = dir
	var air := state == "air"
	state = "dead_air" if air else "dead"
	time = 0.0
	g.killed(self)
	g.fx.pool(position, randf_range(0.8, 1.3))
	die_n = "fallFwd" if dir.dot(Vector3(sin(yaw), 0, cos(yaw))) > 0 else "fallBack"
func shatter(dir: Vector3) -> void:
	for l in LIMBS:
		if not lost.has(l[0]) and randf() < 0.75:
			lose(l[0], (dir + Vector3(randf_range(-1, 1), randf_range(0, 1), randf_range(-1, 1))).normalized(), true)

func tick(dt: float) -> void:
	if not on:
		return
	time += dt
	flash = maxf(0.0, flash - dt * 9.0)
	bar -= dt
	stag += dt
	poise -= dt
	shock -= dt
	chill -= dt
	var ice := 1.0 if frozen > 0 else 0.45 if chill > 0 and state != "dead" else 0.0
	if frost != ice:
		frost = move_toward(frost, ice, dt * 5.0)
		mesh.set_instance_shader_parameter("frost", frost)
	if frozen > 0 and state != "dead" and state != "rise":
		frozen -= dt
		mesh.set_instance_shader_parameter("mood", Color(tint, flash))
		position.y = lerpf(position.y, g.ground(position.x, position.z), minf(1, dt * 10))
		time -= dt
		return
	if shock > 0 and state != "dead":
		jolt(Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)), 3.0)
		if randf() < dt * 9:
			var q := chest()
			g.magic.bolt(q + Vector3(randf_range(-0.4, 0.4), randf_range(-0.8, 0.5), randf_range(-0.4, 0.4)), q + Vector3(randf_range(-0.5, 0.5), randf_range(-0.8, 0.5), randf_range(-0.5, 0.5)), Magic.TINT[3], 0.022, 0.3, 0, 0.14)
	if chill > 0 and state != "dead" and state != "air" and state != "dead_air":
		time -= dt * 0.45
		dt *= 0.55
	mesh.set_instance_shader_parameter("mood", Color(tint, flash))
	var P: Player = g.player
	var gy: float = g.ground(position.x, position.z)
	if burn > 0:
		burn -= dt
		mesh.set_instance_shader_parameter("burn", clampf(burn, 0, 1))
		burn_d -= dt
		if burn_d < 0:
			burn_d = 0.4
			g.fx.lick(chest())
			hurt(4.0, Vector3.UP, {dot = true})
	begin(dt)
	var sp := 0.0
	match state:
		"rise":
			if time < 0:
				visible = false
				return
			visible = true
			var t := clampf(time / 1.1, 0, 1)
			if time - dt <= 0:
				g.fx.dust(Vector3(position.x, gy + 0.1, position.z), 12)
			position.y = gy - (1.0 - ease2(t)) * k.tall * big * 1.05
			yaw += clampf(wr(atan2(P.position.x - position.x, P.position.z - position.z) - yaw), -4 * dt, 4 * dt)
			turn("upperarm_l", Vector3.RIGHT, -2.4 * (1 - t))
			turn("upperarm_r", Vector3.RIGHT, -2.6 * (1 - t))
			turn("spine_02", Vector3.RIGHT, 0.5 * (1 - t))
			if t >= 1:
				state = "chase"
				time = 0
			finish(dt)
			return
		"air", "dead_air":
			vel.y -= 9.8 * dt
			position += vel * dt
			g.keep_in(self, 0.4)
			tilt.rotation += spin * dt
			tilt.position = tilt.position.lerp(Vector3(0, -0.4, 0), dt * 5)
			var f := time * 9.0 + ph * 9.0
			for i in 2:
				var s := "_l" if i == 0 else "_r"
				turn("upperarm" + s, Vector3.RIGHT, sin(f + i * 2) * 0.9 - 0.8)
				turn("thigh" + s, Vector3.RIGHT, sin(f * 0.8 + i * 3) * 0.8)
				turn("calf" + s, Vector3.RIGHT, 0.7)
			if position.y < gy and vel.y < 0:
				position.y = gy
				g.fx.dust(position, 5)
				vel = Vector3.ZERO
				tilt.rotation = Vector3(wr(tilt.rotation.x), 0, wr(tilt.rotation.z))
				if state == "dead_air":
					state = "dead"
					time = 0.55
					g.fx.pool(position, 1.0)
				else:
					state = "chase"
					stun = 1.35
					down = 1.0
			settle_state()
			finish(dt)
			return
		"dead":
			level(dt)
			pose.mix(die_n, (0.0 if die_n == "fallFwd" else 2.0) + time * 32.0, 1.0, Moves.full, mir)
			vel *= exp(-dt * 5)
			position += Vector3(vel.x, 0, vel.z) * dt
			g.keep_in(self, 0.3)
			position.y = gy if time < 7 else gy - (time - 7) * 0.35
			if time > 9.0:
				on = false
				visible = false
			settle_state()
			finish(dt)
			return
	level(dt)
	var to := P.position - position
	to.y = 0
	var dist := to.length()
	if stun > 0:
		stun -= dt
		cool = maxf(cool, 0.3)
		state = "chase"
	else:
		var d := wr(atan2(to.x, to.z) - yaw)
		if state != "strike":
			yaw += clampf(d, -4.6 * dt, 4.6 * dt)
		cool -= dt
		var reach: float = k.reach * big * (0.7 if crawl > 0.5 else 1.0)
		if state == "chase":
			sp = 1.0 if dist > reach * 0.6 else 0.0
			if dist < reach * 0.85 and absf(d) < 0.6 and cool < 0 and not P.dead:
				state = "wind"
				time = 0
		elif state == "wind":
			if time > k.wind:
				state = "strike"
				time = 0
				done = false
		elif state == "strike":
			sp = 0.9 if time < 0.18 else 0.0
			if not done and time > 0.13:
				done = true
				var n := (P.position - position).length()
				if k.has("slam"):
					g.fx.slam(position + Vector3(sin(yaw), 0, cos(yaw)) * 1.5)
					g.shake(0.35)
				if n < reach * 1.12 and absf(wr(atan2(P.position.x - position.x, P.position.z - position.z) - yaw)) < 1.0:
					P.hurt(k.hit, self)
			if time > 0.48:
				state = "chase"
				cool = randf_range(0.3, 1.0)
				time = 0
	g.crowd(self)
	if crawl > 0:
		crawl = minf(1.0, crawl + dt * 4)
	var v: float = speed * sp * (1.0 - 0.5 * crawl)
	vel.x *= exp(-dt * 5.5)
	vel.z *= exp(-dt * 5.5)
	position += Vector3(sin(yaw) * v + vel.x, 0, cos(yaw) * v + vel.z) * dt
	g.keep_in(self, rad())
	position.y = lerpf(position.y, g.ground(position.x, position.z), minf(1, dt * 14))
	vel.y = 0
	human(dt, v)
	settle_state()
	finish(dt)
func settle_state() -> void:
	if state != held:
		if held != "":
			pose.hold(0.36 if state == "dead" and die_n == "fallFwd" else 0.15)
		held = state
func level(dt: float) -> void:
	var e := exp(-dt * 9.0)
	tilt.rotation *= e
	tilt.position *= e
func human(dt: float, sp: float) -> void:
	var W: Moves.Clip = Moves.clips[style[0]]
	var N: Moves.Clip = Moves.clips[style[1]]
	var ln := fit.hip * big
	var v := sp / big
	gait += ((1.0 if sp > 0.1 else 0.0) - gait) * minf(1, dt * 8)
	rw += (ease2((v - 1.2) / 1.1) - rw) * minf(1, dt * 6)
	ph += dt * minf(2.1, sp / ((W.dist * (1 - rw) + N.dist * rw) * ln))
	pose.mix(style[0], ph * W.n, gait * (1.0 - rw * 0.5), Moves.full, mir)
	if rw > 0.01:
		pose.mix(style[1], ph * N.n, gait * rw, Moves.full, mir)
		if style[3] > 0:
			pose.mix(style[2], ph * 0.5 * Moves.clips[style[2]].n, style[3] * gait * rw, Moves.upper, mir)
	if down > 0:
		var G2: Moves.Clip = Moves.clips.getup
		if stun > 0:
			pose.mix("getup", (1.0 - stun / 1.35) * (G2.n - 1), 1, Moves.full, mir)
		else:
			down = maxf(0, down - dt * 5)
			pose.mix("getup", G2.n, down, Moves.full, mir)
	elif stag < 0.46: # a step taken to keep from falling
		var e := sin(clampf(stag / 0.46, 0, 1) * PI)
		pose.mix(stag_n, 2.0 + 11.0 * e, ease2(minf(1.0, e * 1.6)) * stag_k, Moves.full, mir)
		turn("head", Vector3.RIGHT, (0.35 if stag_n == "fallFwd" else -0.35) * e)
	elif stun > 0:
		sway += dt * 40
		pose.mix("walkDrunk", sway, 0.8, Moves.full, mir)
	if state == "wind" and was != "wind":
		var nm: String = ["slam", "hack"].pick_random() if k.has("slam") else ["claw", "lunge", "lungeB", "hack", "punch"].pick_random()
		act = {n = nm, h = Moves.clips[nm].hit, f = 0.0, w = 0.0, m = false if k.has("slam") else (true if lost.has("lowerarm_r") else false if lost.has("lowerarm_l") else randf() < 0.5)}
	if not act.is_empty():
		var pre: float = act.h - 4
		var ln2: int = Moves.clips[act.n].n
		if state == "wind":
			act.f = pre * ease2(time / k.wind)
		elif state == "strike" and time < 0.13:
			act.f = pre + 4.0 * time / 0.13
		else:
			act.f += dt * 30
		var out: bool = stun > 0 or act.f > ln2 - 9
		act.w = clampf(act.w + dt * (-5.0 if out else 9.0), 0, 1)
		if act.w <= 0 and out:
			act = {}
		else:
			pose.mix(act.n, act.f, ease2(act.w), Moves.mostly if gait > 0.6 and state != "strike" else Moves.full, act.m)
	if crawl > 0.01:
		pose.mix("crawl", ph * Moves.clips.crawl.n * 2.2, crawl, Moves.full, mir)
	was = state
