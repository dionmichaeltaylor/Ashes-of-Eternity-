extends SceneTree
## Review-only actual native viewport film. Game, assets and normal input code
## are exactly the isolated exact 0.3.3 candidate source; a deterministic touch-event recording
## drives one real encounter. 60 gameplay ticks/s, 15 actual rendered samples/s.
const TICKS_PER_FRAME := 4
const FPS := 15
const FRAME_COUNT := 90
const SIZE := Vector2i(640, 444)
var game: Node3D
var destination := ""
var simulate_only := false
var home := Vector2.ZERO
var buttons: Array = []
var events: Array[Dictionary] = []

func _initialize() -> void:
	call_deferred("record")

func touch(tick: int, label: String, index: int, pos: Vector2, kind: int) -> void:
	events.append({"tick": tick, "seconds": float(tick) / 60.0, "action": label,
		"index": index, "kind": kind, "position": [pos.x, pos.y]})
	# The game's own native touch test entry point feeds actual Hud._input,
	# including the movement stick, held attack, charge/release and evade.
	game.finger(index, pos, kind)

func input_at(tick: int) -> void:
	match tick:
		0:
			touch(tick, "move_touch_down", 10, home, 1)
			touch(tick, "move_north_drag", 10, home + Vector2(0, -70), 2)
		45:
			touch(tick, "move_touch_up", 10, home, 0)
			touch(tick, "basic_attack_hold", 11, buttons[0][1], 1)
		125:
			touch(tick, "basic_attack_release", 11, buttons[0][1], 0)
			touch(tick, "strafe_touch_down", 10, home, 1)
			touch(tick, "strafe_left_drag", 10, home + Vector2(-70, 0), 2)
		165:
			touch(tick, "strafe_touch_up", 10, home, 0)
			touch(tick, "charged_fire_hold", 12, buttons[1][1], 1)
		205:
			touch(tick, "charged_fire_release", 12, buttons[1][1], 0)
		242:
			touch(tick, "evade_direction_down", 10, home, 1)
			touch(tick, "evade_right_drag", 10, home + Vector2(70, 0), 2)
			touch(tick, "evade_button_down", 13, buttons[2][1], 1)
			touch(tick, "evade_button_release", 13, buttons[2][1], 0)
		270:
			touch(tick, "evade_direction_up", 10, home, 0)
			touch(tick, "basic_attack_hold", 11, buttons[0][1], 1)
		350:
			touch(tick, "basic_attack_release", 11, buttons[0][1], 0)

func record() -> void:
	simulate_only = "--simulate-only" in OS.get_cmdline_user_args()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			destination = arg.get_slice("=", 1)
	if destination.is_empty():
		printerr("Missing --out directory")
		quit(2)
		return
	var frames_dir := destination.path_join("frames")
	DirAccess.make_dir_recursive_absolute(frames_dir)
	root.size = SIZE
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.save_write_enabled = false
	game.pilot = true
	game.menu.visible = false
	game.menu.set_process(false)
	# The same approved campaign gate stage as the screenshot QA.
	seed(7)
	game.begin_campaign(1)
	game.player.god = false
	game.player.position = game.siege.location() + Vector3(0, 0, 4.0)
	game.keep_in(game.player, 0.4)
	game.view = game.player.position
	game.hud.say_t = 0.0
	game.player.choose(0)
	game.go(0.2)
	# The fixture drives the normal advance loop itself instead of letting
	# wall-clock frame timing alter combat. The actual Hud movement/held input
	# path is active (not the invulnerable combat autopilot).
	game.pilot = false
	game.set_process(false)
	RenderingServer.render_loop_enabled = true
	root.scaling_3d_scale = 0.65
	await process_frame
	if not simulate_only:
		await RenderingServer.frame_post_draw
	home = game.hud.home()
	buttons = game.hud.buttons()
	var start_pos: Vector3 = game.player.position
	var previous: Vector3 = start_pos
	var traveled := 0.0
	var start_kills: int = game.kills
	var start_blow: int = game.player.blow
	var hp_min: float = game.player.hp
	var min_enemy_ratio := 1.0
	var peak_shots := 0
	var peak_ribbons := 0
	var seen_evade := false
	var seen_charge := false
	var seen_release := false
	for frame in FRAME_COUNT:
		for sub in TICKS_PER_FRAME:
			var tick := frame * TICKS_PER_FRAME + sub
			input_at(tick)
			game.advance(1.0 / 60.0, 1.0 / 60.0)
			var pos: Vector3 = game.player.position
			traveled += previous.distance_to(pos)
			previous = pos
			hp_min = minf(hp_min, game.player.hp)
			peak_shots = maxi(peak_shots, game.magic.shots.size())
			peak_ribbons = maxi(peak_ribbons, game.magic.ribbons.size())
			seen_evade = seen_evade or game.player.dash_cd > 0
			seen_charge = seen_charge or game.player.charging
			seen_release = seen_release or game.player.meteor_cd > 0
			for enemy in game.enemies:
				if enemy.on and enemy.alive and enemy.max_hp > 0:
					min_enemy_ratio = minf(min_enemy_ratio, enemy.hp / enemy.max_hp)
		root.scaling_3d_scale = 0.65
		await process_frame
		if not simulate_only:
			await RenderingServer.frame_post_draw
			var image := root.get_texture().get_image()
			if image.is_empty():
				printerr("Empty native viewport frame ", frame)
				quit(1)
				return
			if image.get_size() != SIZE:
				image.resize(SIZE.x, SIZE.y, Image.INTERPOLATE_LANCZOS)
			if image.save_png(frames_dir.path_join("frame_%04d.png" % frame)) != OK:
				printerr("Failed to save native viewport frame ", frame)
				quit(1)
				return
		if frame % 15 == 0:
			print("NATIVE_FRAME ", frame, "/", FRAME_COUNT, " pos=", game.player.position, " hp=", game.player.hp, " kills=", game.kills)
	var stop_pos: Vector3 = game.player.position
	var impact: bool = game.kills > start_kills or min_enemy_ratio < 0.99
	var success: bool = traveled > 1.0 and game.player.blow > start_blow and peak_shots + peak_ribbons > 0 and impact and seen_evade
	var manifest := {
		"source": "df8f33ff31cc28ae2fb30d38c7dd30f32cdfaa51",
		"mode": "headless input-only preflight" if simulate_only else "real deterministic native touch review; no invulnerability; no save writes",
		"simulation_hz": 60, "native_sample_fps": FPS, "frames": FRAME_COUNT,
		"resolution": [SIZE.x, SIZE.y], "duration_s": float(FRAME_COUNT) / FPS,
		"render_scale": 0.65, "audio": "silent review (Dummy driver)",
		"start_position": [start_pos.x, start_pos.y, start_pos.z],
		"end_position": [stop_pos.x, stop_pos.y, stop_pos.z], "traveled_m": traveled,
		"basic_attack_count_change": game.player.blow - start_blow,
		"peak_native_projectiles": peak_shots, "peak_native_ribbons": peak_ribbons,
		"minimum_enemy_health_fraction": min_enemy_ratio, "blocked_damage": not impact,
		"kills_delta": game.kills - start_kills, "player_min_health": hp_min,
		"charge_seen": seen_charge, "charged_release_seen": seen_release,
		"evade_seen": seen_evade, "events": events, "proof_pass": success,
		"disclaimer": "Offline software-rendered actual game samples. No measured physical iPad FPS or sound playback."
	}
	var file := FileAccess.open(destination.path_join("native_input_manifest.json"), FileAccess.WRITE)
	if file == null:
		printerr("Cannot save actual input manifest")
		quit(1)
		return
	file.store_string(JSON.stringify(manifest, "\t"))
	file.close()
	print("NATIVE_GAMEPLAY_PROOF ", success, " movement=", traveled, " attacks=", game.player.blow - start_blow,
		" shots=", peak_shots, " ribbons=", peak_ribbons, " impact=", impact, " evade=", seen_evade)
	if is_instance_valid(game.combat_audio):
		game.mode = "menu"
		game.combat_audio.sync_game()
		game.combat_audio.shutdown()
	game.queue_free()
	await process_frame
	await process_frame
	quit(0 if success else 1)
