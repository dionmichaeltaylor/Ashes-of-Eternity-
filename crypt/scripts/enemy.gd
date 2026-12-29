class_name Enemy extends Body
const KINDS := {
	HuskMan = {hp = 30.0, speed = 3.1, reach = 1.5, hit = 7.0, wind = 0.36, tall = 1.8, scale = 1.0}, HuskWoman = {hp = 26.0, speed = 3.6, reach = 1.45, hit = 6.0, wind = 0.32, tall = 1.66, scale = 1.0},
	HuskOld = {hp = 38.0, speed = 2.6, reach = 1.5, hit = 8.0, wind = 0.5, tall = 1.75, scale = 1.0},
	# Explicit concept-fidelity review candidate; same existing HuskOld combat
	# timings/stat template. Its reconstructed appearance is not final canon.
	AshenHollow = {hp = 38.0, speed = 2.6, reach = 1.5, hit = 8.0, wind = 0.5, tall = 2.347, scale = 1.0}, Burst = {hp = 95.0, speed = 2.7, reach = 2.7, hit = 12.0, wind = 0.6, tall = 1.8, scale = 1.05, lash = "burst_"}, Crusher = {hp = 260.0, speed = 2.1, reach = 2.5, hit = 24.0, wind = 0.95, tall = 1.95, scale = 1.22, slam = true}}
const STYLE := {
	HuskMan = [["walkHunch", "sprint", "walkHunch", 0.75], ["walkArms", "run", "walkArms", 0.8], ["walkDrunk", "jog", "walkDrunk", 0.45], ["walkDead", "sprint", "", 0.0]],
	HuskWoman = [["walkHunch", "run", "walkArms", 0.55], ["walkArms", "sprint", "walkHunch", 0.8], ["walkDead", "jog", "walkArms", 0.9]], HuskOld = [["walkDrunk", "jog", "walkHunch", 0.8], ["walkDead", "jog", "walkDrunk", 0.7]],
	AshenHollow = [["walkDrunk", "jog", "walkHunch", 0.8], ["walkDead", "jog", "walkDrunk", 0.7]],
	Crusher = [["walkDead", "jog", "walkDead", 0.7]], Burst = [["walkDead", "jog", "walkHunch", 0.5], ["walkHunch", "run", "walkHunch", 0.6]]}
# Existing prototype timings; preserve contact, lunge and recovery intervals.
const CONTACT := 0.13
const LUNGE_END := 0.18
const STRIKE_END := 0.48
const ATTACK_HALF_ANGLE := 1.0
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
var travel_speed := 0.0
var warning: MeshInstance3D # only heavy enemy attacks; no generic glowing rings
var warning_original:Mesh
var warning_relief: ArrayMesh
var warning_src:=PackedVector3Array()
var outdoor_arrival := false
var hollow_ground_correction := 0.0
var arrival_mode := ""
var arrival_duration := 0.0
var arrival_origin := Vector3.ZERO
var arrival_target := Vector3.ZERO
var arrival_started := false
var entrance_fx: HollowEntrance

func make(game: Node3D, kd: String) -> Enemy:
	kind = kd
	k = KINDS[kd]
	setup(game, kd)
	if kd == "AshenHollow" and game.fx is Fx:
		entrance_fx = HollowEntrance.new()
		add_child(entrance_fx)
		entrance_fx.make(game)
	visible = false
	return self
var alive: bool:
	get: return on and not defeated()
func defeated() -> bool:
	return state == "dead" or state == "dead_air"
func rad() -> float:
	return 0.40 * big
func chest() -> Vector3:
	return position + Vector3(0, k.tall * 0.62 * big if crawl < 0.5 else 0.35, 0)

func spawn(at: Vector3, delay := 0.0, presentation := {}) -> void:
	on = true
	outdoor_arrival = g.has_method("is_outdoor") and bool(g.call("is_outdoor"))
	arrival_mode = String(presentation.get("mode", "")) if outdoor_arrival else ""
	arrival_duration = 1.18 if arrival_mode == "hollow" else (0.88 if arrival_mode == "walk" else 0.0)
	arrival_origin = presentation.get("origin",at)
	arrival_target = at
	arrival_started = false
	if is_instance_valid(entrance_fx):
		entrance_fx.reset()
	visible = (not outdoor_arrival or delay <= 0.0) and arrival_duration <= 0.0
	big = k.scale * randf_range(0.94, 1.07)
	scale = Vector3.ONE
	tilt.scale = Vector3.ONE * big
	max_hp = k.hp
	hp = max_hp
	speed = k.speed * randf_range(0.9, 1.12)
	state = "rise"
	time = -delay - arrival_duration
	style = STYLE[kind].pick_random()
	mir = randf() < 0.5
	act = {}
	was = ""
	done = false
	travel_speed = 0.0
	hide_warning()
	die_n = ""
	lost = {}
	dmg = {}
	burn = 0
	burn_d = 0.0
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
	hollow_ground_correction = 0.0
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
	var origin := arrival_origin if arrival_mode == "walk" else at
	position = Vector3(origin.x, g.ground(origin.x, origin.z) - (0.0 if outdoor_arrival else 3.0), origin.z)
	yaw = randf() * TAU
	mesh.set_instance_shader_parameter("arrival_visibility",0.0 if arrival_mode == "walk" else 1.0)
	tint = Color.WHITE if kind == "AshenHollow" else TINTS.pick_random()
	mesh.set_instance_shader_parameter("mood", Color(tint, 0.0))
	mesh.set_instance_shader_parameter("burn", 0.0)
	mesh.set_instance_shader_parameter("frost", 0.0)
	for c in sk.get_children():
		if c is BoneAttachment3D:
			c.queue_free()

func hurt(d: float, dir: Vector3, o := {}) -> void:
	if not on or (state == "rise" and time < 0):
		return
	if defeated():
		return
	flash = 1.0
	hp -= d
	bar = 3.0
	jolt(dir, 4.0 + minf(9.0, 40.0 * d / max_hp))
	var at: Vector3 = chest()
	if not o.get("dot", false):
		if g.has_method("sfx"):
			g.sfx("flesh_hit", at, clampf(d / maxf(max_hp, 1.0) * 3.0, 0.28, 1.2), get_instance_id())
		g.fx.blood(at, (dir + Vector3(0, 0.3, 0)).normalized(), 10 + int(minf(26, 40 * d / max_hp)), 4.4)
		if randf() < 0.75 or o.get("burst", false):
			var choices: Array = LIMBS.filter(func(e): return not lost.has(e[0]) and sk.find_bone(e[0]) >= 0)
			var l: Array = choices.pick_random() if not choices.is_empty() else []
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
			done = true
			hide_warning()
			time = 0
			spin = Vector3(randf_range(-4, 4), 0, randf_range(-4, 4))
	if not o.get("dot", false) and poise <= 0 and (d > max_hp * 0.15 or o.has("stagger")) and (not k.has("slam") or d > 55):
		# knocked off balance, away from where the blow came from
		var flat := Vector3(dir.x, 0, dir.z).normalized()
		stag = 0.0
		stag_n = "fallFwd" if flat.dot(Vector3(sin(yaw), 0, cos(yaw))) > 0.2 else "fallBack"
		stag_k = clampf(0.55 + d / max_hp, 0.6, 1.0)
		stun = maxf(stun, 0.42)
		done = true
		hide_warning()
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
	var index := sk.find_bone(b)
	if lost.has(b) or index < 0:
		return
	var at := bone_at(b)
	lost[b] = true
	# Reduced gore changes presentation only; the existing limb/crawl mechanics
	# and damage outcomes remain authoritative.
	if g.fx.gore_enabled() and kind != "AshenHollow":
		hidden[index] = true
	if b.begins_with("upperarm"):
		lost["lowerarm" + b.right(2)] = true
	if kind != "AshenHollow":
		g.fx.limb(self, b, at, dir, burst)
		g.fx.stump(sk, b, big)
	if b.begins_with("calf"):
		crawl = maxf(crawl, 0.01)
	if b == "head":
		hp = minf(hp, 0.0)
func die(dir: Vector3) -> void:
	if defeated():
		return
	# A forced/early fixture death must never leave an invisible corpse or
	# an active emergence emitter on a pooled entity.
	if arrival_duration > 0.0:
		arrival_mode = ""
		arrival_duration = 0.0
		arrival_started = false
		mesh.set_instance_shader_parameter("arrival_visibility",1.0)
		if is_instance_valid(entrance_fx):
			entrance_fx.release()
		tilt.position.y = 0.0
	hp = 0.0
	done = true
	hide_warning()
	from = dir
	var air := state == "air"
	state = "dead_air" if air else "dead"
	time = 0.0
	g.killed(self) # defeat notification exactly once, including airborne deaths
	if not air:
		g.fx.pool(position, randf_range(0.8, 1.3))
		if g.has_method("sfx"):
			g.sfx("collapse", position, 0.8, get_instance_id())
	die_n = "fallFwd" if dir.dot(Vector3(sin(yaw), 0, cos(yaw))) > 0 else "fallBack"
func shatter(dir: Vector3) -> void:
	for l in LIMBS:
		if not lost.has(l[0]) and randf() < 0.75:
			lose(l[0], (dir + Vector3(randf_range(-1, 1), randf_range(0, 1), randf_range(-1, 1))).normalized(), true)

func tick(dt: float) -> void:
	if not on:
		return
	if is_instance_valid(entrance_fx):
		entrance_fx.tick_tail(dt)
	# If the setting changes during a fight, restore previously hidden visual
	# limbs and remove stump visuals. Do not change limb damage/crawl mechanics.
	if not hidden.is_empty() and not g.fx.gore_enabled():
		for b in hidden:
			sk.set_bone_pose_scale(b, Vector3.ONE)
		hidden.clear()
		for c in sk.get_children():
			if c is BoneAttachment3D:
				c.queue_free()
	time += dt
	flash = maxf(0.0, flash - dt * 9.0)
	bar -= dt
	stag += dt
	poise -= dt
	shock -= dt
	chill -= dt
	var ice := 1.0 if frozen > 0 and not defeated() else 0.45 if chill > 0 and not defeated() else 0.0
	if frost != ice:
		frost = move_toward(frost, ice, dt * 5.0)
		mesh.set_instance_shader_parameter("frost", frost)
	if frozen > 0 and not defeated() and state != "rise":
		hide_warning()
		frozen -= dt
		mesh.set_instance_shader_parameter("mood", Color(tint, minf(flash, 0.14) if g.has_method("reduced_flash_enabled") and g.call("reduced_flash_enabled") else flash))
		position.y = lerpf(position.y, g.ground(position.x, position.z), minf(1, dt * 10))
		time -= dt
		return
	if shock > 0 and not defeated():
		jolt(Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)), 3.0)
		if randf() < dt * 9:
			var q := chest()
			g.magic.bolt(q + Vector3(randf_range(-0.4, 0.4), randf_range(-0.8, 0.5), randf_range(-0.4, 0.4)), q + Vector3(randf_range(-0.5, 0.5), randf_range(-0.8, 0.5), randf_range(-0.5, 0.5)), Magic.TINT[3], 0.022, 0.3, 0, 0.14)
	if chill > 0 and not defeated() and state != "air":
		time -= dt * 0.45
		dt *= 0.55
	mesh.set_instance_shader_parameter("mood", Color(tint, minf(flash, 0.14) if g.has_method("reduced_flash_enabled") and g.call("reduced_flash_enabled") else flash))
	var P: Player = g.player
	var gy: float = g.ground(position.x, position.z)
	if burn > 0 and not defeated():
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
			hide_warning()
			if outdoor_arrival and arrival_duration > 0.0:
				staged_arrival(dt, gy, P)
				return
			if time < 0:
				visible = false
				return
			visible = true
			if outdoor_arrival:
				# Direct fixture/diagnostic spawn preserves its previous immediate
				# ground behavior. Real siege groups always request staged_arrival.
				position.y = gy
				state = "chase"
				time = 0.0
				settle_state()
				finish(dt)
				return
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
			hide_warning()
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
					if g.has_method("sfx"):
						g.sfx("collapse", position, 0.8, get_instance_id())
				else:
					state = "chase"
					stun = 1.35
					down = 1.0
			settle_state()
			finish(dt)
			return
		"dead":
			hide_warning()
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
	var contact_due := false
	var reach := current_reach()
	if stun > 0:
		stun -= dt
		cool = maxf(cool, 0.3)
		if state == "wind" or state == "strike":
			time = 0.0
			done = true
		state = "chase"
	else:
		var aim := atan2(to.x, to.z)
		var heading := aim
		if state == "chase" and dist > reach * 0.6 and g.has_method("pursuit_direction"):
			var path_dir: Vector3 = g.call("pursuit_direction", self, P.position)
			if path_dir.length_squared() > 0.001:
				heading = atan2(path_dir.x, path_dir.z)
		if state != "strike":
			yaw += clampf(wr(heading - yaw), -4.6 * dt, 4.6 * dt)
		cool -= dt
		if state == "chase":
			sp = 1.0 if dist > reach * 0.6 else 0.0
			if dist < reach * 0.85 and absf(wr(aim - yaw)) < 0.6 and cool < 0 and not P.dead and clear_attack_line(P.position):
				state = "wind"
				if g.has_method("sfx"):
					g.sfx("enemy_heavy_tell" if k.has("slam") or k.has("lash") else "enemy_light_tell", chest(), 1.0, get_instance_id())
				time = 0.0
				sp = 0.0
				travel_speed = 0.0
		elif state == "wind":
			if time >= float(k.wind):
				# Carry bounded overshoot into the strike instead of dropping a frame
				# at each phase boundary. Heading now stays fixed through contact.
				time -= float(k.wind)
				state = "strike"
				if g.has_method("sfx") and not k.has("slam"):
					g.sfx("enemy_swing", chest(), 0.75, get_instance_id())
				done = false
		elif state == "strike":
			pass
		if state == "strike":
			sp = 0.9 if time < LUNGE_END else 0.0
			if not done and time + 0.000001 >= CONTACT:
				done = true
				contact_due = true
	g.crowd(self)
	if crawl > 0:
		crawl = minf(1.0, crawl + dt * 4)
	var goal_speed: float = speed * sp * (1.0 - 0.5 * crawl)
	# Accelerate into pursuit, but respect the committed attack and stun stop.
	if state == "chase" and stun <= 0.0:
		travel_speed = move_toward(travel_speed, goal_speed, dt * (18.0 if goal_speed > travel_speed else 24.0))
	else:
		travel_speed = goal_speed
	vel.x *= exp(-dt * 5.5)
	vel.z *= exp(-dt * 5.5)
	var moved := move_floor(Vector3(sin(yaw) * travel_speed + vel.x, 0, cos(yaw) * travel_speed + vel.z) * dt, rad())
	position.y = lerpf(position.y, g.ground(position.x, position.z), smooth_weight(dt, 14.0))
	vel.y = 0
	# Use the collision-accepted locomotion speed, never the intended speed
	# while pressed against a wall. Knockback does not drive a running gait.
	human(dt, minf(travel_speed, moved / maxf(dt, 0.000001)))
	settle_state()
	finish(dt)
	if g.has_method("sfx_step"):
		g.sfx_step(get_instance_id(), global_position, ph, minf(travel_speed, moved / maxf(dt, 0.000001)), true, state == "chase" and stun <= 0.0 and crawl < 0.5)
	# The same phase clock sets the pose and the damage event. Resolve after
	# movement, skeleton and facing were applied for this frame.
	if contact_due and state == "strike" and not defeated():
		if k.has("slam"):
			g.fx.slam(position + Vector3(sin(yaw), 0, cos(yaw)) * 1.5)
			if g.has_method("sfx"):
				g.sfx("heavy_impact", position + Vector3(sin(yaw), 0, cos(yaw)) * 1.5, 1.2, get_instance_id())
			g.shake(0.35)
		if not P.dead and attack_contains(P.position, reach) and clear_attack_line(P.position):
			P.hurt(k.hit, self)
	update_warning(reach)
	if state == "strike" and time >= STRIKE_END:
		state = "chase"
		cool = randf_range(0.3, 1.0)
		time = 0.0
		hide_warning()
## Arrival is a separate, visibly telegraphed pre-combat phase. It never
## selects/executes an attack or changes existing wind/strike/recovery clocks.
## The body and hit target become active at the same completed ground pose.
func staged_arrival(dt: float, gy: float, player: Player) -> void:
	if time < -arrival_duration:
		visible = false
		return
	var t := clampf((time + arrival_duration) / arrival_duration,0.0,1.0)
	visible = true
	if not arrival_started:
		arrival_started = true
		if arrival_mode == "hollow" and is_instance_valid(entrance_fx):
			entrance_fx.start(Vector3(arrival_target.x,gy,arrival_target.z))
	if arrival_mode == "hollow":
		# Collision root/quest point stays at the actual validated ground
		# location; only the skinned body claws up through the cracked surface.
		var r := ease2(clampf((t-.14)/.86,0.0,1.0))
		tilt.position.y = -(1.0-r)*k.tall*big*1.06
		yaw += clampf(wr(atan2(player.position.x-position.x,player.position.z-position.z)-yaw),-4.0*dt,4.0*dt)
		turn("upperarm_l",Vector3.RIGHT,-2.4*(1.0-r)+.55*sin(t*TAU*1.3)*(1-r))
		turn("upperarm_r",Vector3.RIGHT,-2.5*(1.0-r)-.55*sin(t*TAU*1.3)*(1-r))
		turn("spine_02",Vector3.RIGHT,.5*(1.0-r))
		if is_instance_valid(entrance_fx):
			entrance_fx.animate(t)
	else:
		var desired := arrival_origin.lerp(arrival_target,t)
		var delta := desired-position
		delta.y = 0.0
		if delta.length_squared()>0.0001:
			yaw += wr(atan2(delta.x,delta.z)-yaw)*smooth_weight(dt,12.0)
		var walked := move_floor(delta,rad())
		human(dt,walked/maxf(dt,.000001))
		mesh.set_instance_shader_parameter("arrival_visibility",smoothstep(0.0,.38,t))
	if t >= 1.0:
		position.y = gy
		tilt.position.y = 0.0
		mesh.set_instance_shader_parameter("arrival_visibility",1.0)
		if is_instance_valid(entrance_fx):
			entrance_fx.release()
		arrival_mode = ""
		arrival_duration = 0.0
		state = "chase"
		time = 0.0
		settle_state()
	finish(dt)

func current_reach() -> float:
	return float(k.reach) * big * (0.7 if crawl > 0.5 else 1.0)
func attack_contains(target: Vector3, reach: float) -> bool:
	var d := target - position
	return d.length() < reach * 1.12 and absf(wr(atan2(d.x, d.z) - yaw)) < ATTACK_HALF_ANGLE
func clear_attack_line(target: Vector3) -> bool:
	return not g.has_method("clear_attack_line") or bool(g.call("clear_attack_line", position, target))
func hide_warning() -> void:
	if is_instance_valid(warning):
		warning.visible = false
func update_warning(reach: float) -> void:
	# A narrow outer edge conveys the existing heavy attack envelope; it tracks
	# the actual actor and heading during the visible windup/lunge, never pretends
	# to be a detached fixed AoE. The pose remains the main tell for light attacks.
	var showing := (k.has("slam") or k.has("lash")) and (state == "wind" or (state == "strike" and not done))
	if not showing:
		hide_warning()
		return
	if not is_instance_valid(warning):
		warning = g.fx.melee_tell()
		add_child(warning)
		warning_original=warning.mesh
		warning_src=warning_original.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	warning.visible = true
	warning.position = Vector3(0.0, g.ground(position.x, position.z) - position.y + 0.045, 0.0)
	warning.scale = Vector3(reach * 1.12, 1.0, reach * 1.12)
	# Keep the exact original horizontal footprint and attack timing, but snap
	# every tell vertex to the real floor. One reusable vertex buffer per
	# active heavy enemy; no extra pass, collider, or per-frame mesh allocation.
	if g.has_method("terrain_relief_enabled") and g.terrain_relief_enabled():
		var projected:=PackedVector3Array()
		var here:float=g.ground(position.x,position.z)
		var rot:=Basis(Vector3.UP,yaw)
		for v in warning_src:
			var world:Vector3=position+rot*(v*reach*1.12)
			projected.append(Vector3(v.x,g.ground(world.x,world.z)-here,v.z))
		if warning_relief==null:
			var arr:=[];arr.resize(Mesh.ARRAY_MAX);arr[Mesh.ARRAY_VERTEX]=projected
			warning_relief=ArrayMesh.new()
			warning_relief.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr,[],{},Mesh.ARRAY_FLAG_USE_DYNAMIC_UPDATE)
			warning_relief.custom_aabb=AABB(Vector3(-1.1,-2.2,-1.1),Vector3(2.2,4.4,2.2))
		else:warning_relief.surface_update_vertex_region(0,0,projected.to_byte_array())
		warning.mesh=warning_relief
	elif warning_original!=null:
		warning.mesh=warning_original
func finish(dt: float, posk := 1.0, lo := -9.0, hi := 9.0) -> void:
	super.finish(dt, posk, lo, hi)
	# The actual candidate's weighted outsole anchors remove the 6–13cm
	# penetration observed when the existing mocap is applied to longer legs.
	if kind == "AshenHollow" and state in ["chase", "wind", "strike"] and crawl < 0.01 and down <= 0.01:
		sk.force_update_all_bone_transforms()
		if time <= 0.05:
			hollow_ground_correction = CharacterGrounding.hollow_delta(sk)
		hollow_ground_correction = CharacterGrounding.apply_hollow(sk, fit, hollow_ground_correction, dt)
	else:
		hollow_ground_correction = 0.0

func settle_state() -> void:
	if state != held:
		if held != "" and not (held == "wind" and state == "strike"):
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
	gait = lerpf(gait, ease2(sp / 0.55), smooth_weight(dt, 10.0))
	rw = lerpf(rw, ease2((v - 1.2) / 1.1), smooth_weight(dt, 6.0))
	var stride := maxf(0.15, (W.dist * (1 - rw) + N.dist * rw) * ln)
	ph = fposmod(ph + dt * minf(2.1, sp / stride), 1024.0)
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
		elif state == "strike":
			# Contact frame of the recorded clip corresponds to the existing 0.13 s hit.
			act.f = lerpf(pre, act.h, clampf(time / CONTACT, 0.0, 1.0)) + maxf(time - CONTACT, 0.0) * 30.0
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
