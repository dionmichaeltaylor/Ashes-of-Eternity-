extends SceneTree
## End-to-end functional pilot using actual player inputs, animated staff
## contacts, creature navigation and damage. No direct Enemy.die/killed
## callbacks or quest counter mutation. Invulnerability isolates progression
## correctness rather than claiming human difficulty/health balance.
const Siege := preload("res://scripts/greyhaven_siege.gd")
var elapsed := 0.0
var game: Node3D
var route: PackedVector2Array = []
var route_index := 1
var cached_goal := Vector2i(9999, 9999)
var route_refresh := 0.0
var last_stage := -1
var last_group := -1

func _initialize() -> void:
	call_deferred("run")

func direction_to(target: Vector3) -> Vector2:
	var here: Vector3 = game.player.position
	var direct := Vector2(target.x - here.x, target.z - here.z)
	if direct.length() < 0.7:
		return Vector2.ZERO
	if game.clear_attack_line(here, target, 0.40):
		return direct.normalized()
	var start: Vector2i = game.open_nav_cell(here)
	var goal: Vector2i = game.open_nav_cell(target)
	if route_refresh <= 0 or goal != cached_goal or route_index >= route.size():
		route = game.nav_grid.get_point_path(start, goal, true)
		cached_goal = goal
		route_index = 1
		route_refresh = 0.25
	var flat := Vector2(here.x, here.z)
	while route_index < route.size() and flat.distance_to(route[route_index]) < 0.7:
		route_index += 1
	return (route[route_index] - flat).normalized() if route_index < route.size() else direct.normalized()

func run() -> void:
	game = load("res://main.tscn").instantiate()
	game.save_write_enabled = false
	game.pilot = true
	root.add_child(game)
	await process_frame
	game.menu.visible = false
	game.menu.set_process(false)
	game.set_process(false)
	game.begin_campaign(0, true)
	game.player.god = true
	game.player.choose(3)
	seed(20261228)
	var dt := 1.0 / 30.0
	var start := Time.get_ticks_msec()
	var max_audio_voices := 0
	while game.siege.phase != "liberated" and elapsed < 360.0:
		route_refresh -= dt
		if game.siege.stage != last_stage or game.siege.group != last_group:
			last_stage = game.siege.stage
			last_group = game.siege.group
			print("PILOT sector=%d group=%d kills=%d at %.2fs" % [last_stage, last_group, game.kills, elapsed])
		if game.siege.phase in ["travel","reinforcing"]:
			game.auto = direction_to(game.siege.location())
			if game.player.charging:
				game.player.release()
		elif game.siege.phase == "combat":
			var closest: Enemy = null
			var best := 9999.0
			var distance := 0.0
			var line_clear := false
			for e in game.enemies:
				if not e.alive or (e.state == "rise" and e.time < 0):
					continue
				var d: float = game.player.position.distance_to(e.position)
				var clear: bool = game.clear_attack_line(game.player.position, e.position)
				var score := d + (0.0 if clear else 30.0)
				if score < best:
					closest = e
					best = score
					distance = d
					line_clear = clear
			if is_instance_valid(closest):
				var target: Vector3 = closest.position
				var to: Vector2 = Vector2(target.x - game.player.position.x, target.z - game.player.position.z).normalized()
				if not line_clear or distance > 5.0:
					game.auto = direction_to(target)
				elif distance < 2.5:
					var here: Vector3 = game.player.position
					var back := here - Vector3(to.x, 0, to.y) * 1.2
					game.auto = -to if game.clear_attack_line(here, back, 0.4) else to.rotated(PI / 2)
				else:
					game.auto = Vector2.ZERO
				if game.player.charging:
					if game.player.charge > 0.72:
						game.player.release()
				elif line_clear and distance < 8:
					if game.siege.active_ids.size() > 3 and game.player.mana >= 30 and game.player.meteor_cd <= 0 and game.player.next <= 0:
						game.player.hold()
					else:
						game.player.attack()
			else:
				game.auto = Vector2.ZERO
		else:
			game.auto = Vector2.ZERO
		game.advance(dt, dt)
		max_audio_voices = maxi(max_audio_voices, game.combat_audio.active_count())
		elapsed += dt
	var expected := Siege.completed_enemy_count(Siege.STAGES.size())
	var audio_ok: bool = game.combat_audio.accepted_count > 0 and max_audio_voices <= CombatAudio.MAX_VOICES and game.combat_audio.get_child_count() == CombatAudio.MAX_VOICES + 1
	var success: bool = game.siege.phase == "liberated" and game.kills == expected and audio_ok
	print("ACTUAL PLAYTHROUGH AUDIO: accepted=%d dropped=%d max_positional_voices=%d pool_players=%d" % [game.combat_audio.accepted_count, game.combat_audio.dropped_count, max_audio_voices, game.combat_audio.get_child_count()])
	print("GREYHAVEN ACTUAL COMBAT PLAYTHROUGH: success=%s kills=%d/%d stage=%d simulation=%.2fs wall=%.2fs" % [success, game.kills, expected, game.siege.stage, elapsed, (Time.get_ticks_msec() - start) / 1000.0])
	if not success:
		for e in game.enemies:
			if e.alive:
				print("survivor %s hp %.1f state %s pos %s player %s direct %s" % [e.kind, e.hp, e.state, e.position, game.player.position, game.clear_attack_line(game.player.position, e.position)])
	game.mode = "menu"
	game.combat_audio.sync_game()
	await create_timer(0.25).timeout
	game.combat_audio.shutdown()
	await create_timer(0.20).timeout
	game.queue_free()
	await process_frame
	quit(0 if success else 1)
