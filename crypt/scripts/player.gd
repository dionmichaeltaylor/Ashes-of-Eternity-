class_name Player extends Body
## The player. Staff-driven combat presentation; character class/lore decisions are separate.
## Appearance is a visible equipped model, not the protagonist's canonical class.
const STARTING_APPEARANCE := "VesselRags"
const APPEARANCES := {
	"VesselRags": {label = "Tattered starting rags", model = "VesselRagsHeroR7", portrait = "res://art/ui_i_vessel_hero_r7.png", armoured = false},
	"VesselFemaleRags": {label = "Tattered starting rags", model = "VesselFemaleRags", portrait = "res://art/ui_i_vessel_female.png", armoured = false},
	"Knight": {label = "Fragmented Knight armour", model = "Knight", portrait = "res://art/ui_i_face.png", armoured = true},
}
var appearance_id := STARTING_APPEARANCE
var hp := 160.0
var max_hp := 160.0
var mana := 100.0
var dead := false
var fall := 0.0
var dash := 0.0
var dash_d := Vector3.ZERO
var dash_cd := 0.0
var meteor_cd := 0.0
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
var gem_magic_material: Material
var pending_action := {} # one queued release, tied to the displayed move rather than an FX timer
var dash_pose := 0.0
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
func equipped_appearance_label() -> String:
	return APPEARANCES[appearance_id].label
func equipped_portrait_path() -> String:
	return APPEARANCES[appearance_id].portrait
func is_armoured() -> bool:
	return APPEARANCES[appearance_id].armoured

func make(game: Node3D, appearance := STARTING_APPEARANCE) -> Player:
	# Initial-campaign creation always uses the rags default. The Knight rig is
	# retained as an explicitly selected future equipment option; there is no
	# inventory/equip action exposed before progression is implemented.
	appearance_id = appearance if APPEARANCES.has(appearance) else STARTING_APPEARANCE
	configure_model(game)
	build_staff()
	lamp.light_energy = 1.5
	lamp.omni_range = 7.5
	lamp.omni_attenuation = 1.3
	g.add_child(lamp)
	now = Staff.REST.duplicate()
	return self

func configure_model(game: Node3D) -> void:
	setup(game, APPEARANCES[appearance_id].model)
	idle_n = "idleB"
	mir = false
	for r in ["robe_l", "robe_r", "robe_f", "robe_b", "cape_1", "cape_2", "cape_3"]:
		var b := sk.find_bone(r)
		if b < 0:
			continue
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
	mesh.set_instance_shader_parameter("mood", Color(1, 1, 1, 0))

## A confirmed new character or save restoration may replace the real rig.
## Staff, lamp, game/player object and quest state stay intact.
func apply_starting_appearance(value: Variant) -> bool:
	var next_id := "VesselFemaleRags" if value is String and value == "VesselFemaleRags" else STARTING_APPEARANCE
	if next_id == appearance_id:
		return true
	if not ResourceLoader.exists("res://art/%s.glb" % APPEARANCES[next_id].model):
		return false
	remove_child(tilt)
	tilt.free()
	tilt = Node3D.new()
	pose = Moves.Pose.new()
	extra = null
	robes.clear()
	shards.clear()
	hidden.clear()
	appearance_id = next_id
	configure_model(g)
	return true

func build_staff() -> void:
	g.add_child(staff)
	var m: Node3D = load("res://art/Staff.glb").instantiate()
	staff.add_child(m)
	steel = m.find_children("*", "MeshInstance3D", true, false)[0]
	steel.material_override = armour()
	if g.has_method("is_outdoor") and g.call("is_outdoor"):
		steel.set_instance_shader_parameter("outdoor", true)
	gem = MeshInstance3D.new()
	gem.mesh = g.fx.crystal_mesh()
	var gm := ShaderMaterial.new()
	gm.shader = load("res://shaders/crystal.gdshader")
	gm.set_shader_parameter("noise_tex", load("res://art/noise.png"))
	gem.material_override = gm
	gem_magic_material = gm
	gem.position.y = 0.80
	gem.scale = Vector3(0.13, 0.17, 0.13)
	gem.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	staff.add_child(gem)
func tip() -> Vector3:
	return staff.global_transform * Vector3(0, 0.92, 0)
func chest() -> Vector3:
	return position + Vector3(0, 1.38, 0)
func hurt(d: float, e: Enemy) -> void:
	if dead or safe > 0 or god:
		return
	hp -= d
	if g.has_method("sfx"):
		g.sfx("armour_hit" if is_armoured() else "flesh_hit", chest(), clampf(d / 20.0, 0.45, 1.4), get_instance_id())
	flash = 1.0
	apart_v += 1.6
	g.shake(0.2)
	var v := (position - e.position).normalized()
	vel += v * 3.0
	jolt(v, 7.0)
	if is_armoured():
		g.fx.burst("spark", chest(), 14, {dir = v + Vector3(0, 0.4, 0), spread = 50.0, speed = 6.0, gravity = -8.0, size = 0.035, life = 0.4})
	g.fx.blood(chest(), v + Vector3(0, 0.3, 0), 8, 3.0)
	if hp <= 0:
		hp = 0
		dead = true
		charging = false
		pending_action.clear()
		dash = 0.0
		dash_pose = 0.0
		visible = true
		staff.visible = true
		apart_v += 5.0
		g.fallen()
func begin_move(n: String) -> void:
	# A superseded animation must not leave a delayed invisible hit behind.
	pending_action.clear()
	from = now.duplicate()
	blend = 0.0
	move = n
	move_t = 0.0
func turn_to(a: Vector3, t: float) -> void:
	face = atan2(a.x, a.z)
	face_t = t
func attack() -> void:
	if dead or next > 0 or dash > 0 or charging:
		return
	blow += 1
	var a: Vector3 = g.aim(9.5)
	turn_to(a, 0.45)
	var n: String = ["thrust", "wheel", "sweep"][blow % 3]
	begin_move(n)
	if g.has_method("sfx"):
		g.sfx("staff_windup", chest(), 0.65, get_instance_id())
	next = Staff.MOVES[n].hit + 0.22
	mana = minf(100, mana + 7)
	pending_action = {move = n, hit = Staff.MOVES[n].hit, element = el, aim = a, special = false}
## Holding the button gathers power round the staff; letting go spends it.
func hold() -> void:
	if dead or meteor_cd > 0 or mana < 25 or charging or not can_charge_school():
		return
	charging = true
	charge = 0.0
	begin_move("charge")
	if g.has_method("sfx"):
		g.sfx("charge_start", chest(), 0.8, get_instance_id())
func release() -> void:
	if not charging:
		return
	charging = false
	if not can_charge_school():
		return
	mana -= 25
	meteor_cd = 1.6
	var a: Vector3 = g.aim(12.0)
	turn_to(a, 0.8)
	cast_at = g.target(a, 7.0)
	var n: String = ["call", "call", "plant", "plant", "call"][el]
	begin_move(n)
	next = Staff.MOVES[n].hit + 0.3
	apart_v += 3.0 + 3.0 * charge
	pending_action = {move = n, hit = Staff.MOVES[n].hit, element = el, aim = a, target = cast_at, power = charge, special = true}
# Dynamic call makes this isolated presentation branch work with the base project
# and the separately integrated, owner-approved Blood-school guard.
func can_charge_school() -> bool:
	return el != 1 or not g.magic.has_method("can_pay_blood") or bool(g.magic.call("can_pay_blood", self))
func release_pending() -> void:
	if pending_action.is_empty():
		return
	if dead:
		pending_action.clear()
		return
	if move_t + 0.000001 < float(pending_action.hit):
		return
	var action := pending_action.duplicate()
	pending_action.clear() # clear before invoking gameplay, so callbacks cannot release twice
	# Selection changes are immediate in the HUD, but this strike retains the
	# element selected at windup. Magic's public API reads el synchronously.
	var selected := el
	el = int(action.element)
	if action.special:
		# Health may change during the release animation. If Blood's floor check
		# now refuses the cast, no magic or health sacrifice is performed, and
		# refund the legacy mana/cooldown spent at release. Preserve pose recovery.
		if el == 1 and not can_charge_school():
			mana = minf(100.0, mana + 25.0)
			meteor_cd = 0.0
		else:
			g.magic.special(self, action.target, action.aim, action.power)
	else:
		g.magic.basic(self, action.aim, action.move)
	el = selected
func reset_combat() -> void:
	pending_action.clear()
	move = ""
	move_t = 0.0
	now = Staff.REST.duplicate()
	from = now.duplicate()
	blend = 1.0
	charging = false
	charge = 0.0
	dash = 0.0
	dash_pose = 0.0
	dash_d = Vector3.ZERO
	dash_cd = 0.0
	meteor_cd = 0.0
	next = 0.0
	safe = 0.0
	face_t = 0.0
	gait = 0.0
	rw = 0.0
	visible = true
	staff.visible = true
func step() -> void:
	if dead or dash_cd > 0:
		return
	charging = false
	dash_cd = 1.6
	dash = 0.16
	dash_pose = 1.0
	safe = 0.4
	var m: Vector2 = g.move()
	var d := Vector3(m.x, 0, m.y)
	if d.length() < 0.2:
		d = Vector3(sin(yaw), 0, cos(yaw))
	dash_d = d.normalized() * 26.0
	if g.has_method("sfx"):
		g.sfx("dash", chest(), 1.0, get_instance_id())
	apart_v += 2.0
	g.fx.smoke_puff(chest(), 10)
func choose(i: int) -> void:
	el = posmod(i, 5)
	charging = false
	g.magic.wake(self)
func tick(dt: float) -> void:
	life += dt
	next -= dt
	meteor_cd = maxf(0, meteor_cd - dt)
	dash_cd = maxf(0, dash_cd - dt)
	safe = maxf(0.0, safe - dt)
	face_t -= dt
	mana = minf(100, mana + dt * 4)
	flash = maxf(0, flash - dt * 5)
	if charging:
		charge = minf(1.0, charge + dt / 0.95)
		turn_to(g.aim(12.0), 0.2)
	mesh.set_instance_shader_parameter("mood", Color(1, 1, 1, minf(flash, 0.14) if g.has_method("reduced_flash_enabled") and g.call("reduced_flash_enabled") else flash))
	if not dead:
		hp = minf(max_hp, hp + dt * 1.2)
	begin(dt)
	var m: Vector2 = Vector2.ZERO if dead else g.move()
	var top := 5.4 * (0.45 if charging else 1.0)
	var k := smooth_weight(dt, 9.0)
	vel.x = lerpf(vel.x, m.x * top, k)
	vel.z = lerpf(vel.z, m.y * top, k)
	# Dash stays visible and traverses the existing accepted distance in exact
	# subintervals, instead of disappearing or overshooting when dt is large.
	var remaining := dt
	var travelled := 0.0
	var was_dashing := dash > 0.0
	if was_dashing:
		var dash_dt := minf(dash, dt)
		travelled += move_floor(dash_d * dash_dt, 0.40)
		dash = maxf(0.0, dash - dash_dt)
		remaining -= dash_dt
		if dash <= 0.000001:
			dash = 0.0
			g.fx.smoke_puff(chest(), 8)
	else:
		dash_pose = move_toward(dash_pose, 0.0, dt * 7.0)
	if remaining > 0.0:
		travelled += move_floor(Vector3(vel.x, 0, vel.z) * remaining, 0.40)
	if was_dashing:
		visible = true
		staff.visible = true
	position.y = lerpf(position.y, g.ground(position.x, position.z), smooth_weight(dt, 14.0))
	var v := travelled / maxf(dt, 0.000001)
	var busy := face_t > 0
	var want := face if busy else (atan2(dash_d.x, dash_d.z) if was_dashing else (atan2(vel.x, vel.z) if v > 0.5 else yaw))
	if not dead:
		yaw += wr(want - yaw) * smooth_weight(dt, 16.0 if busy else 9.0)
	var gait_target := ease2(v / 0.85)
	gait = lerpf(gait, gait_target, smooth_weight(dt, 12.0))
	rw = lerpf(rw, ease2((v - 1.4) / 1.6), smooth_weight(dt, 8.0))
	var W: Moves.Clip = Moves.clips.walk
	var R: Moves.Clip = Moves.clips.run
	var stride := maxf(0.20, (W.dist * (1 - rw) + R.dist * rw) * fit.hip)
	ph = fposmod(ph + minf(dt * 2.4, travelled / stride), 1024.0)
	pose.mix("walk", ph * W.n, gait)
	pose.mix("run", ph * R.n, gait * rw)
	if dash_pose > 0.01 and not dead:
		var C: Moves.Clip = Moves.clips.lunge
		var phase := clampf(1.0 - dash / 0.16, 0.0, 1.0)
		pose.mix("lunge", lerpf(C.hit - 7.0, C.hit + 8.0, phase), dash_pose * 0.50, Moves.mostly)
	var L := pose.q[Moves.ix.thigh_l].get_euler().x
	var Rr := pose.q[Moves.ix.thigh_r].get_euler().x
	staff_step(dt)
	if dead:
		fall = minf(1, fall + dt * 1.1)
		var t := ease2(fall)
		tilt.rotation.x = -1.45 * t
		tilt.position.y = 0.16 * t
	else:
		# the whole body goes with the staff
		turn("spine_01", Vector3.UP, now[3] * 0.45)
		turn("spine_02", Vector3.UP, now[3] * 0.40)
		turn("spine_03", Vector3.UP, now[3] * 0.25)
		turn("head", Vector3.UP, -now[3] * 0.85)
		turn("spine_01", Vector3.RIGHT, now[4] * 0.55)
		turn("spine_02", Vector3.RIGHT, now[4] * 0.55)
		turn("head", Vector3.RIGHT, -now[4] * 0.7)
		if dash_pose > 0.01:
			turn("spine_01", Vector3.RIGHT, dash_pose * 0.13)
	finish(dt, 1.0, -0.22, 0.06)
	place_staff(dt)
	if g.has_method("sfx_step"):
		g.sfx_step(get_instance_id(), global_position, ph, v, false, not dead and not was_dashing)
	# Launch using the staff transform of the displayed attack pose.
	release_pending()
	cloth(dt, L, Rr)
	void_step(dt)
func staff_step(dt: float) -> void:
	var to: Array = Staff.REST.duplicate()
	if move != "":
		move_t += dt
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
	if is_armoured():
		mesh.set_instance_shader_parameter("pulse", pulse + 0.10 * sin(life * 1.7))
	steel.set_instance_shader_parameter("pulse", pulse)
	for s in shards:
		var t: float = life * s.w
		var o: Vector3 = s.d * (0.006 + 0.008 * sin(t * 1.3 + s.w * 20.0) + p * 0.13) + Vector3(sin(t * 0.9 + s.w * 9.0), sin(t * 1.1 + s.w * 31.0) * 1.4, 0) * 0.006
		sk.set_bone_pose_position(s.b, s.p + s.pq * o)
		sk.set_bone_pose_rotation(s.b, s.pq * Quaternion(s.ax, sin(t * 0.8 + s.w * 13.0) * 0.10 + p * 0.55) * s.pq.inverse() * s.q)
	var c: Color = Magic.TINT[el]
	var hot := clampf(charge if charging else (0.8 if move != "" else 0.0), 0.0, 1.0)
	# Blood's material is supplied by the separate school pass. It is a physical,
	# non-emissive liquid, not blue frost or a red neon light. Older scenes retain
	# their original staff shader until the Blood material is available.
	var physical_blood: bool = el == 1 and g.magic.mats.has("blood_liquid")
	var desired_material: Material = g.magic.mats.blood_liquid if physical_blood else gem_magic_material
	if gem.material_override != desired_material:
		gem.material_override = desired_material
	if not physical_blood:
		gem.set_instance_shader_parameter("tint", Color(c, 1.0))
		gem.set_instance_shader_parameter("heat", 2.4 + sin(life * 3.0) * 0.5 + hot * 7.0)
	lamp.light_color = Color(0.67, 0.59, 0.53) if physical_blood else c.lerp(Color(0.6, 0.35, 1.0), 0.25)
	lamp.position = lamp.position.lerp(position + Vector3(0.3, 2.7, 0.9), smooth_weight(dt, 12.0))
	lamp.light_energy = 1.15 if physical_blood else 1.15 + hot * 1.5 + p * 0.8
