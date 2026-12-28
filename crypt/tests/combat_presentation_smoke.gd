extends SceneTree
## Headless deterministic integration checks using the actual imported player and
## hostile rigs, animation clips, Body/Player/Enemy/Fx scripts. Only world collision,
## spell outputs and heavy FX are spies here; this is not a rendered iPad test.

class ProbeMagic extends Node3D:
	var mats := {}
	var events: Array[Dictionary] = []
	var can_pay := true
	func basic(p: Player, aim: Vector3, combo: String) -> void:
		events.append({kind = "basic", el = p.el, t = p.move_t, at = p.tip(), aim = aim, combo = combo})
	func special(p: Player, at: Vector3, aim: Vector3, power: float) -> void:
		events.append({kind = "special", el = p.el, t = p.move_t, at = at, aim = aim, power = power})
	func wake(_p: Player) -> void:
		pass
	func can_pay_blood(_p: Player) -> bool:
		return can_pay
class ProbeFx extends Fx:
	var slams := 0
	func burst(_kind: String, _at: Vector3, _n: int, _o := {}) -> GPUParticles3D:
		return null
	func blood(_at: Vector3, _d: Vector3, _n: int, _sp: float) -> void:
		pass
	func dust(_at: Vector3, _n: int, _s := 1.0) -> void:
		pass
	func smoke_puff(_at: Vector3, _n: int) -> void:
		pass
	func pool(_at: Vector3, _r: float) -> void:
		pass
	func limb(_e: Enemy, _b: String, _at: Vector3, _d: Vector3, _burst_: bool) -> void:
		pass
	func stump(_sk: Skeleton3D, _b: String, _s: float) -> void:
		pass
	func slam(_at: Vector3) -> void:
		slams += 1
class ProbeGame extends Node3D:
	var player: Player
	var fx: ProbeFx
	var magic: ProbeMagic
	var room := {bounds = [-100.0, -100.0, 100.0, 100.0]}
	var save := {gore = false}
	var input_dir := Vector2.ZERO
	var wall := false
	var outdoor := false
	var line_ok := true
	var kills := 0
	var deaths := 0
	func keep_in(n: Node3D, radius: float) -> void:
		if not wall:
			return
		# Thin wall at z=1.00..1.05; use the same depenetration concept as world.
		var lo := 1.0 - radius
		var hi := 1.05 + radius
		if n.position.z > lo and n.position.z < hi:
			n.position.z = lo if n.position.z < (lo + hi) * 0.5 else hi
	func is_outdoor() -> bool:
		return outdoor
	func ground(_x: float, _z: float) -> float:
		return 0.0
	func move() -> Vector2:
		return input_dir
	func aim(_r: float) -> Vector3:
		return Vector3.BACK
	func target(a: Vector3, r: float) -> Vector3:
		return player.position + a * r
	func shake(_k: float) -> void:
		pass
	func kick(_d: Vector3, _k: float) -> void:
		pass
	func fallen() -> void:
		deaths += 1
	func killed(_e: Enemy) -> void:
		kills += 1
	func crowd(_e: Enemy) -> void:
		pass
	func clear_attack_line(_a: Vector3, _b: Vector3) -> bool:
		return line_ok

var game: ProbeGame
var actor: Player
var heavy: Enemy
var burst_enemy: Enemy
var failures := 0
var passes := 0
func check(ok: bool, label: String) -> void:
	if ok:
		passes += 1
		print("PASS: ", label)
	else:
		failures += 1
		push_error("FAIL: " + label)
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	seed(20261228)
	Moves.init()
	game = ProbeGame.new()
	root.add_child(game)
	game.fx = ProbeFx.new()
	game.add_child(game.fx)
	game.fx.g = game
	game.magic = ProbeMagic.new()
	game.add_child(game.magic)
	actor = Player.new()
	game.player = actor
	game.add_child(actor)
	actor.make(game)
	heavy = Enemy.new()
	game.add_child(heavy)
	heavy.make(game, "Crusher")
	burst_enemy = Enemy.new()
	game.add_child(burst_enemy)
	burst_enemy.make(game, "Burst")
	check(actor.sk.get_bone_count() > 20 and heavy.sk.get_bone_count() >= 20, "actual player and heavy enemy skeletal assets imported")
	for hz in [30, 60, 120]:
		test_player_release(hz)
		test_enemy_contact(hz)
	test_element_snapshot()
	test_superseded()
	test_blood_gate()
	test_dash()
	test_enemy_interrupt()
	test_enemy_block()
	test_enemy_escape()
	test_outdoor_arrival()
	test_defeat()
	test_gore_contract()
	test_fx_pool()
	print("COMBAT PRESENTATION: ", passes, " passed, ", failures, " failed")
	game.queue_free()
	await process_frame
	quit(1 if failures > 0 else 0)
func reset_player() -> void:
	actor.reset_combat()
	actor.dead = false
	actor.hp = actor.max_hp
	actor.mana = 100
	actor.fall = 0.0
	actor.tilt.rotation = Vector3.ZERO
	actor.tilt.position = Vector3.ZERO
	actor.vel = Vector3.ZERO
	actor.position = Vector3.ZERO
	actor.yaw = 0.0
	actor.blow = 2
	actor.el = 0
	actor.god = false
	game.input_dir = Vector2.ZERO
	game.wall = false
	game.magic.events.clear()
	game.magic.can_pay = true
	game.line_ok = true
func tick_player(seconds: float, hz := 60) -> void:
	var dt := 1.0 / hz
	for i in ceili(seconds * hz):
		actor.tick(dt)
func test_player_release(hz: int) -> void:
	reset_player()
	actor.attack()
	var hit := float(Staff.MOVES[actor.move].hit)
	var dt := 1.0 / hz
	var before := floori((hit - 0.0001) / dt)
	for i in before:
		actor.tick(dt)
	check(game.magic.events.is_empty(), "player release not early at %d Hz" % hz)
	tick_player(0.9, hz)
	check(game.magic.events.size() == 1, "player release exactly once at %d Hz" % hz)
	if game.magic.events.size() == 1:
		var e := game.magic.events[0]
		check(e.t + 0.00001 >= hit and e.t <= hit + dt + 0.00001 and e.at.is_finite(), "release uses finite displayed staff transform within one sample at %d Hz" % hz)
func test_element_snapshot() -> void:
	reset_player()
	actor.attack()
	actor.choose(2)
	tick_player(0.7)
	check(game.magic.events.size() == 1 and game.magic.events[0].el == 0 and actor.el == 2, "queued strike keeps windup element while live selection changes")
func test_superseded() -> void:
	reset_player()
	actor.attack()
	actor.hold() # visually replaces ordinary attack before launch
	tick_player(0.5)
	check(game.magic.events.is_empty(), "superseded ordinary attack cannot fire while another move is displayed")
	actor.release()
	tick_player(1.0)
	check(game.magic.events.size() == 1 and game.magic.events[0].kind == "special", "charged replacement releases exactly once")
	reset_player()
	actor.attack()
	actor.hurt(1000.0, heavy)
	tick_player(0.6)
	check(game.magic.events.is_empty() and actor.dead, "death cancels queued release before any spell")
	reset_player()
	actor.attack()
	actor.reset_combat()
	tick_player(0.6)
	check(game.magic.events.is_empty(), "reset cancels queued release")
func test_blood_gate() -> void:
	reset_player()
	actor.el = 1
	game.magic.can_pay = false
	actor.hold()
	check(not actor.charging and actor.mana == 100, "optional Blood preflight refuses hold without spending")
	game.magic.can_pay = true
	actor.hold()
	check(actor.charging, "optional Blood preflight admits hold")
	game.magic.can_pay = false
	actor.release()
	check(actor.mana == 100 and actor.meteor_cd == 0.0 and actor.pending_action.is_empty(), "optional Blood preflight rechecks before release spend")
	game.magic.can_pay = true
	actor.hold()
	actor.release()
	check(actor.mana == 75 and actor.meteor_cd > 0.0, "affordable Blood release retains legacy mana and cooldown until contact")
	game.magic.can_pay = false
	tick_player(0.8)
	check(game.magic.events.is_empty() and actor.mana == 100 and actor.meteor_cd == 0.0, "Blood floor changed during windup: refund legacy mana/cooldown without emission")
func test_dash() -> void:
	reset_player()
	actor.step()
	for dt in [0.033, 0.041, 0.052, 0.034]:
		actor.tick(dt)
		check(actor.visible and actor.staff.visible, "dash remains visible through %.3f s sample" % dt)
	check(absf(actor.position.z - 4.16) < 0.0005 and actor.dash <= 0.000001, "dash preserves 26 m/s × 0.16 s travel across irregular samples")
	reset_player()
	game.wall = true
	actor.step()
	actor.tick(0.16)
	check(actor.position.z <= 0.601, "substepped dash cannot cross thin solid wall in collision fixture")
	game.wall = false
func ready_enemy(e: Enemy, player_at := Vector3(0, 0, 1.1)) -> void:
	reset_player()
	actor.position = player_at
	e.spawn(Vector3.ZERO)
	e.position = Vector3.ZERO
	e.yaw = 0.0
	e.state = "wind"
	e.time = 0.0
	e.held = "wind"
	e.was = ""
	e.speed = float(e.k.speed)
	e.stun = 0
	e.cool = 1000
	e.crawl = 0
	e.on = true
	e.lost.clear()
	e.done = false
	game.fx.slams = 0
func test_enemy_contact(hz: int) -> void:
	ready_enemy(heavy)
	var hit := float(heavy.k.wind) + Enemy.CONTACT
	var dt := 1.0 / hz
	var first := -1.0
	var first_pose := -1000.0
	var elapsed := 0.0
	var early := true
	var shown := false
	for i in ceili((hit + 0.3) * hz):
		heavy.tick(dt)
		elapsed += dt
		if is_instance_valid(heavy.warning) and heavy.warning.visible:
			shown = true
		if actor.hp < actor.max_hp and first < 0:
			first = elapsed
			first_pose = heavy.act.f - heavy.act.h
		if elapsed + 0.00001 < hit and actor.hp < actor.max_hp:
			early = false
	check(early and first >= 0.0 and first + 0.00001 >= hit and first <= hit + dt + 0.00001, "heavy contact at existing wind + 0.13 s, not early (%d Hz)" % hz)
	check(absf((actor.max_hp - actor.hp) - float(heavy.k.hit)) < 0.0001 and game.fx.slams == 1, "one accepted damage event and one slam (%d Hz)" % hz)
	check(first_pose >= -0.0001 and first_pose <= dt * 30 + 0.01, "contact animation clip is at hit frame or next sample (%d Hz)" % hz)
	check(shown and is_instance_valid(heavy.warning) and not heavy.warning.visible, "heavy edge appears before contact and clears after (%d Hz)" % hz)
func test_enemy_interrupt() -> void:
	ready_enemy(burst_enemy)
	burst_enemy.tick(0.1)
	burst_enemy.hurt(5.0, Vector3.FORWARD, {stagger = true})
	burst_enemy.tick(0.65)
	check(actor.hp == actor.max_hp and burst_enemy.state != "strike", "stagger cancels pending enemy attack")
func test_enemy_block() -> void:
	ready_enemy(heavy)
	game.line_ok = false
	for i in 80:
		heavy.tick(1.0 / 60)
	check(actor.hp == actor.max_hp, "world line obstruction prevents heavy damage")
	game.line_ok = true
func test_enemy_escape() -> void:
	ready_enemy(heavy)
	while heavy.state == "wind":
		heavy.tick(1.0 / 60)
	actor.position = Vector3(0, 0, -1.1)
	for i in 18:
		heavy.tick(1.0 / 60)
	check(actor.hp == actor.max_hp, "attack heading is locked; actor behind strike sector takes no damage")
func test_outdoor_arrival() -> void:
	reset_player()
	game.outdoor = true
	burst_enemy.spawn(Vector3.ZERO, 0.4)
	check(not burst_enemy.visible and burst_enemy.position.y == 0.0, "outdoor arrival begins hidden at ground instead of below it")
	burst_enemy.tick(0.2)
	check(not burst_enemy.visible and burst_enemy.state == "rise", "outdoor hidden stagger delay stays intact")
	burst_enemy.tick(0.21)
	check(burst_enemy.visible and burst_enemy.state == "chase" and burst_enemy.position.y == 0.0, "outdoor attacker emerges as ground-level patrol, not a buried spawn")
	game.outdoor = false
	burst_enemy.spawn(Vector3.ZERO)
	check(burst_enemy.position.y == -3.0 and burst_enemy.state == "rise", "legacy crypt rise remains unchanged")
func test_defeat() -> void:
	ready_enemy(heavy)
	heavy.state = "air"
	heavy.position.y = 1
	var prior := game.kills
	heavy.hurt(10000.0, Vector3.FORWARD, {dot = true})
	check(heavy.state == "dead_air" and not heavy.alive, "airborne corpse is not a live target")
	heavy.hurt(1000.0, Vector3.FORWARD, {dot = true})
	heavy.die(Vector3.FORWARD)
	check(game.kills == prior + 1, "airborne death callback emitted exactly once")
	for i in 90:
		heavy.tick(1.0 / 60)
	check(game.kills == prior + 1 and heavy.state == "dead", "corpse lands without another quest/kill notification")
func test_gore_contract() -> void:
	ready_enemy(burst_enemy)
	game.save.gore = false
	burst_enemy.lose("calf_l", Vector3.BACK, false)
	check(burst_enemy.lost.has("calf_l") and burst_enemy.crawl > 0 and not burst_enemy.hidden.has(burst_enemy.sk.find_bone("calf_l")), "reduced gore preserves limb mechanics without visible sever")
func test_fx_pool() -> void:
	var poolfx := Fx.new()
	game.add_child(poolfx)
	poolfx.g = game
	for i in 70:
		var p := GPUParticles3D.new()
		poolfx.add_child(p)
		poolfx.rest(p, "same" if i < 12 else "key%d" % i)
	check(poolfx.spare_count <= Fx.MAX_SPARE_TOTAL and poolfx.spare["same"].size() <= Fx.MAX_SPARE_PER_KEY, "particle retention is bounded globally and per variant")
	poolfx.queue_free()
