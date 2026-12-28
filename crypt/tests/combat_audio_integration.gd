extends SceneTree
## Verifies real scene hookups and user-facing Sound settings on Godot 4.7.2.
## Dummy device playback proves source/resource/event behavior, not listening QA.
var game: Node3D
var bank: CombatAudio
var passes := 0
var failures := 0

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	if ok:
		passes += 1
		print("PASS: ", label)
	else:
		failures += 1
		push_error("FAIL: " + label)

func active(kind: String) -> bool:
	return bank.slots.any(func(s): return not s.is_empty() and s.kind == kind)

func progress(seconds: float) -> void:
	for _i in ceili(seconds * 60.0):
		game.advance(1.0 / 60.0, 1.0 / 60.0)

func settle_action() -> void:
	for _i in 120:
		game.advance(1.0 / 60.0, 1.0 / 60.0)
		if game.player.pending_action.is_empty():
			break

func button(prefix: String) -> Button:
	for item in game.menu.box.get_children():
		if item is Button and item.text.begins_with(prefix):
			return item
	return null

func check_menu_bounds(label: String) -> void:
	var screen: Rect2 = game.menu.get_viewport_rect()
	for item in game.menu.box.get_children():
		if item is Button:
			check(screen.encloses(item.get_global_rect()), label + " visible: " + item.text)

func run() -> void:
	game = load("res://main.tscn").instantiate()
	game.save_write_enabled = false
	game.pilot = true
	root.add_child(game)
	await process_frame
	bank = game.combat_audio
	check(is_instance_valid(bank) and bank.loaded_sample_count() == 27, "actual main scene loaded all original sources")
	check(bank.accepted_count == 0 and not bank.scene_active, "menu/warmup emits no audio")
	check(not bank.is_processing(), "audio bank uses single main real-clock owner")
	game.save.sfx_volume = 0.75
	game.save.ambience_volume = 0.45
	game.save.audio_enabled = true
	game.save.reduced_audio = false
	game.save.gore = true
	game.menu.settings(true)
	await process_frame
	check_menu_bounds("settings")
	var sound_button := button("Sound settings")
	check(is_instance_valid(sound_button), "accessible separate Sound settings entry point")
	sound_button.pressed.emit()
	await process_frame
	check(game.menu.page == "sound", "Sound subpage opens from actual menu button")
	check_menu_bounds("sound page")
	button("SFX:").pressed.emit()
	check(is_equal_approx(float(game.save.sfx_volume), 1.0) and is_equal_approx(float(game.save.ambience_volume), 0.45), "actual SFX preset changes independently")
	button("SFX:").pressed.emit()
	check(is_zero_approx(float(game.save.sfx_volume)) and is_zero_approx(bank.sfx_volume), "actual SFX Off updates live bank")
	button("SFX:").pressed.emit()
	check(is_equal_approx(float(game.save.sfx_volume), 0.35), "actual Quiet preset is reachable")
	button("Ambience:").pressed.emit()
	check(is_equal_approx(float(game.save.ambience_volume), 0.8) and is_equal_approx(float(game.save.sfx_volume), 0.35), "ambience preset changes independently")
	button("Reduced audio:").pressed.emit()
	check(bool(game.save.reduced_audio) and bank.reduced, "separate reduced-intensity preset")
	button("Audio:").pressed.emit()
	check(not bool(game.save.audio_enabled) and not bank.enabled, "actual master switch affects live bank")
	button("Audio:").pressed.emit()
	check(bank.enabled, "actual master can restore audio")
	game.menu.place()
	check(game.menu.page == "sound", "resizing preserves Sound page")
	button("Back").pressed.emit()
	check(game.menu.page == "settings", "Sound back navigation preserves title settings")
	# Actual atomic save/load on a temporary user:// path, never the original save.
	game.save_path = "user://audio-settings-smoke-%d.json" % Time.get_ticks_usec()
	game.save_write_enabled = true
	game.pilot = false
	game.write_save()
	var saved: Variant = JSON.parse_string(FileAccess.get_file_as_string(game.save_path))
	check(saved is Dictionary and is_equal_approx(float(saved.get("sfx_volume", -1)), 0.35) and is_equal_approx(float(saved.get("ambience_volume", -1)), 0.8), "actual persisted SFX/ambience presets remain independent")
	check(saved is Dictionary and bool(saved.get("audio_enabled", false)) and bool(saved.get("reduced_audio", false)), "actual persisted master and reduced-audio toggles")
	game.save = {}
	game.load_save()
	check(is_equal_approx(float(game.save.get("sfx_volume", -1)), 0.35) and bool(game.save.get("reduced_audio", false)), "actual game save reload restores audio settings")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(game.save_path))
	game.save_write_enabled = false
	game.pilot = true
	game.save.sfx_volume = 0.75
	game.save.ambience_volume = 0.45
	game.save.reduced_audio = false
	game.menu.visible = false
	game.menu.set_process(false)
	game.set_process(false)
	game.begin_campaign(0, true)
	game.advance(1.0 / 60.0, 1.0 / 60.0)
	check(bank.scene_active and bank.ambient_requested and bank.ambient.playing, "normal campaign starts actual outdoor ambience")
	var before_clock := bank.audio_clock
	game.stop_t = 0.2
	game.advance(0.01, 0.125)
	check(is_equal_approx(bank.audio_clock - before_clock, 0.125), "real audio clock independent of gameplay hit-stop")
	game.stop_t = 0.0
	var p: Player = game.player
	bank.reset()
	bank.sync_game()
	p.choose(0)
	p.attack()
	check(active("staff_windup"), "actual accepted staff attack emits windup")
	var before := bank.accepted_count
	p.attack()
	check(bank.accepted_count == before, "refused attack during cooldown emits no duplicate")
	settle_action()
	check(active("cast_fire") and p.pending_action.is_empty(), "actual pose-driven release emits Fire exactly once")
	progress(1.0)
	p.choose(1)
	p.hp = p.max_hp * 0.10
	p.mana = 100
	p.meteor_cd = 0.0
	bank.reset()
	bank.sync_game()
	before = bank.accepted_count
	p.hold()
	check(not p.charging and bank.accepted_count == before, "unaffordable Blood hold emits no sound")
	game.magic.special(p, p.position, Vector3.FORWARD, 0.5)
	check(bank.accepted_count == before and not active("cast_blood"), "refused special emits no release sound")
	p.hp = p.max_hp
	p.hold()
	check(p.charging and active("charge_start"), "accepted charge emits charge start")
	progress(0.80)
	p.release()
	settle_action()
	check(active("cast_blood"), "actual paid Blood release emits Blood instead of Water")
	bank.reset()
	bank.sync_game()
	var target: Enemy = game.enemies[0]
	target.spawn(p.position + Vector3(0, 0, -2), 0.0)
	target.state = "chase"
	target.hp = 100
	target.max_hp = 100
	target.hurt(6.0, Vector3.FORWARD, {})
	check(active("flesh_hit"), "accepted enemy hit emits real flesh contact")
	before = bank.accepted_count
	target.hurt(2.0, Vector3.FORWARD, {dot = true})
	check(bank.accepted_count == before, "damage-over-time tick does not spam impact audio")
	bank.reset()
	bank.sync_game()
	p.hp = p.max_hp
	p.safe = 0.0
	p.god = false
	p.hurt(8.0, target)
	check(active("flesh_hit") and not active("armour_hit"), "accepted rags-clad player damage emits flesh, not metal armour contact")
	bank.reset()
	bank.sync_game()
	game.save.gore = false
	game.advance(1.0 / 60.0, 1.0 / 60.0)
	p.safe = 0.0
	p.hurt(8.0, target)
	check(active("flesh_hit_soft") and not active("armour_hit"), "gore-off rags use the accessible soft impact variant")
	game.save.gore = true
	game.advance(1.0 / 60.0, 1.0 / 60.0)
	before = bank.accepted_count
	p.safe = 1.0
	p.hurt(8.0, target)
	check(bank.accepted_count == before, "ignored invulnerable damage emits no sound")
	bank.reset()
	bank.sync_game()
	p.dash_cd = 0.0
	p.step()
	check(active("dash"), "accepted dodge emits air and cloth transient")
	before = bank.accepted_count
	p.step()
	check(bank.accepted_count == before, "refused repeated dodge is silent")
	game.begin_campaign(0, true)
	game.auto = Vector2(0,-1)
	var heard_step := false
	for i in 100:
		game.advance(1.0 / 60.0, 1.0 / 60.0)
		heard_step = heard_step or active("player_step")
	check(heard_step, "real collision-accepted character movement produces footsteps")
	game.auto = Vector2.ZERO
	p.god = true
	bank.reset()
	bank.sync_game()
	var crusher: Enemy = game.enemies.filter(func(e): return e.kind == "Crusher")[0]
	crusher.spawn(p.position + Vector3(0, 0, 1.75), 0.0)
	crusher.state = "chase"
	crusher.yaw = PI
	crusher.cool = 0.0
	var heard_tell := false
	var heard_impact := false
	for i in 200:
		game.advance(1.0 / 60.0, 1.0 / 60.0)
		heard_tell = heard_tell or active("enemy_heavy_tell")
		heard_impact = heard_impact or active("heavy_impact")
		if heard_tell and heard_impact:
			break
	check(heard_tell, "actual Crusher windup emits a priority heavy telegraph")
	check(heard_impact, "actual heavy slam contact emits priority impact")
	game.begin_crypt()
	game.advance(1.0 / 60.0, 1.0 / 60.0)
	check(not bank.ambient_requested and not bank.ambient.playing, "crypt transition stops outdoor loop")
	check(bank.get_child_count() == CombatAudio.MAX_VOICES + 1, "full scene retains exactly ten positional voices and one ambience")
	print("COMBAT AUDIO INTEGRATION: %d passed, %d failed" % [passes, failures])
	game.mode = "menu"
	bank.sync_game()
	# Give the actual Dummy mixer time to retire streamed decoder references
	# before clearing resources; the stress test emitted many events in one frame.
	await create_timer(0.25).timeout
	bank.shutdown()
	await create_timer(0.20).timeout
	await process_frame
	game.queue_free()
	await process_frame
	quit(1 if failures else 0)
