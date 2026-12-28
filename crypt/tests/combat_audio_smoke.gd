extends SceneTree
## Actual Godot AudioStream resources/players; use Dummy audio output in CI.
## No claim that this is an iPad listening or CPU/GPU benchmark.
class FakeGame extends Node3D:
	var save := {sfx_volume = 0.75, ambience_volume = 0.45, gore = true}
	var mode := "menu"
	var outdoor := true
	var player: Node3D
	func is_outdoor() -> bool:
		return outdoor

var game: FakeGame
var bank: CombatAudio
var failures := 0
var passes := 0
func _initialize() -> void:
	call_deferred("_run")
func check(ok: bool, label: String) -> void:
	if ok:
		passes += 1
		print("PASS: ", label)
	else:
		failures += 1
		push_error("FAIL: " + label)
func _run() -> void:
	game = FakeGame.new()
	root.add_child(game)
	game.player = Node3D.new()
	game.add_child(game.player)
	bank = CombatAudio.new()
	game.add_child(bank)
	bank.make(game)
	bank.set_process(false)
	check(bank.loaded_sample_count() == 27 and bank.bank_streams.size() == 18, "all 26 original SFX WAVs and one original ambient Ogg imported by Godot")
	check(bank.voices.size() == CombatAudio.MAX_VOICES and bank.get_child_count() == CombatAudio.MAX_VOICES + 1, "fixed ten positional voices plus one ambience player")
	check(bank.voices.all(func(v): return v is AudioStreamPlayer3D and v.max_polyphony == 1 and v.max_db <= 0.0), "mono positional voices configured single-play and no distance boost")
	check(not bank.event("armour_hit", Vector3.ZERO, 1.0, 1), "menu warmup produces no game audio")
	game.mode = "play"
	bank.sync_game()
	check(bank.scene_active and bank.ambient_requested, "play mode opens the audio gate with outdoor ambience")
	test_release_bank()
	test_collision_and_cooldowns()
	test_pool()
	test_accessibility()
	test_steps()
	test_ambience()
	test_bounds()
	game.mode = "menu"
	bank.sync_game()
	check(bank.active_count() == 0 and not bank.ambient.playing, "leaving gameplay closes every positional voice and ambience")
	print("COMBAT AUDIO: ", passes, " passed, ", failures, " failed")
	bank.shutdown()
	# Dummy audio playback is queued on the mixer; let it release decoder
	# references before destroying the scene. Real games don't exhaust many
	# loop start/stops in a single render frame like this stress fixture.
	await create_timer(0.12).timeout
	await process_frame
	bank.queue_free()
	game.queue_free()
	await process_frame
	quit(1 if failures else 0)
func test_release_bank() -> void:
	bank.reset()
	bank.set_scene_active(true)
	for i in range(5):
		check(bank.cast_release(i, Vector3(0,1,0), 1.0, i + 100), "accepted original spell release %s" % CombatAudio.SCHOOL_RELEASES[i])
		check(bank.slots.any(func(s): return not s.is_empty() and s.kind == CombatAudio.SCHOOL_RELEASES[i]), "release maps to actual %s bank" % CombatAudio.SCHOOL_RELEASES[i])
		bank.tick(1.0)
	check(not bank.cast_release(5, Vector3.ZERO) and not bank.cast_release(-1, Vector3.ZERO), "unknown school rejected without playing")
	check(not bank.event("water", Vector3.ZERO), "no Water sound mapping")
func test_collision_and_cooldowns() -> void:
	bank.reset()
	bank.set_listener_center(Vector3.ZERO)
	check(not bank.event("enemy_step", Vector3(10,0,0), 1.0, 8), "distant enemy footstep culled around player")
	check(not bank.event("armour_hit", Vector3(100,0,0), 1.0, 8), "offscreen impact culled")
	check(bank.event("flesh_hit", Vector3(1,0,1), 1.0, 42), "accepted nearby flesh contact")
	check(not bank.event("flesh_hit", Vector3(1,0,1), 1.0, 42), "duplicate same-target contact sound rate-limited")
	bank.tick(0.09)
	check(bank.event("flesh_hit", Vector3(1,0,1), 1.0, 42), "same target accepts a genuinely later contact")
	check(bank.slots.any(func(s): return not s.is_empty() and s.kind == "flesh_hit"), "hit uses actual imported AudioStreamWAV")
	bank.tick(2.0)
	check(bank.active_count() == 0 and bank.voices.all(func(v): return not v.playing), "expired voices reclaimed")
func test_pool() -> void:
	bank.reset()
	for i in range(3):
		check(bank.event("enemy_step", Vector3.ZERO, 0.4, i + 1), "enemy step admitted within category cap")
	check(not bank.event("enemy_step", Vector3.ZERO, 0.4, 50), "step category cap stops dense pack noise")
	for i in range(3):
		check(bank.event("staff_windup", Vector3.ZERO, 0.6, i + 10), "motion cue admitted")
	for i in range(2):
		check(bank.event("enemy_light_tell", Vector3.ZERO, 0.7, i + 20), "light tell admitted")
	for i in range(2):
		check(bank.event("flesh_hit", Vector3.ZERO, 0.8, i + 30), "minor hit admitted")
	check(bank.active_count() == CombatAudio.MAX_VOICES, "full positional pool never grows dynamically")
	check(bank.event("heavy_impact", Vector3.ZERO, 1.3, 70), "heavy impact displaces least important occupied voice")
	check(bank.active_count() == CombatAudio.MAX_VOICES and bank.active_count("impact") == 1, "priority replacement remains at fixed voice cap")
	check(not bank.event("enemy_step", Vector3.ZERO, 0.4, 71), "low priority cue cannot steal important voice")
	bank.configure({reduced_audio = true})
	check(bank.active_count() <= CombatAudio.REDUCED_VOICES, "quiet intensity trims to six concurrent 3D voices")
	check(bank.slots.any(func(s): return not s.is_empty() and s.kind == "heavy_impact"), "priority trimming preserves major telegraph/impact")
func test_accessibility() -> void:
	bank.reset()
	bank.configure({sfx_volume = 0.75, ambience_volume = 0.5, audio_enabled = true, reduced_audio = false, gore = false})
	check(bank.event("flesh_hit", Vector3.ZERO, 1.0, 1), "reduced gore still provides contact audio")
	check(bank.slots.any(func(s): return not s.is_empty() and s.kind == "flesh_hit_soft"), "gore off uses non-wet substitute, not silence")
	var i := -1
	for j in bank.slots.size():
		if not bank.slots[j].is_empty():
			i = j
			break
	if i >= 0:
		var before: float = bank.voices[i].volume_db
		bank.configure({sfx_volume = 0.35})
		check(bank.voices[i].volume_db < before, "active 3D voice immediately follows accessible volume")
	bank.configure({sfx_volume = 0.0})
	check(bank.active_count() == 0 and not bank.event("cast_fire", Vector3.ZERO), "SFX Off stops playing voices and prevents new playback")
	bank.configure({sfx_volume = 1.0, audio_enabled = false})
	check(not bank.event("enemy_heavy_tell", Vector3.ZERO), "master audio off stops even priority sounds without gameplay effects")
	bank.configure({audio_enabled = true, gore = true, sfx_volume = 0.75})
	check(bank.event("armour_hit", Vector3.ZERO, 1.0, 6), "audio can be restored without reallocating nodes")
func test_steps() -> void:
	bank.reset()
	bank.set_listener_center(Vector3.ZERO)
	check(not bank.footstep(111, Vector3.ZERO, 0.1, 3.0, false), "first footstep sample initializes cycle without fake contact")
	check(bank.footstep(111, Vector3.ZERO, 0.51, 3.0, false), "actual walking cycle crossing emits one footstep")
	check(not bank.footstep(111, Vector3.ZERO, 0.65, 3.0, false), "same cycle half does not repeat")
	bank.tick(0.2)
	check(not bank.footstep(111, Vector3.ZERO, 1.1, 0.0, false), "zero collision-accepted travel produces no step")
	check(not bank.footstep(111, Vector3.ZERO, 1.7, 3.0, false, false), "airborne/dash actor cannot emit a planted footstep")
	check(not bank.footstep(112, Vector3(20,0,0), 0.1, 3.0, true), "far hostile initial step does not play")
	check(not bank.footstep(112, Vector3(20,0,0), 0.6, 3.0, true), "far hostile footstep culled even on valid phase crossing")
func test_ambience() -> void:
	bank.configure({audio_enabled = true, ambience_volume = 0.45})
	bank.set_ambience(true)
	bank.tick(0.6)
	check(bank.ambient_stream is AudioStreamOggVorbis and bank.ambient_stream.loop and bank.ambient_stream.get_length() > 5.9, "Godot decoded the original six-second looping non-musical wind")
	check(bank.ambient.playing and bank.ambient_gain > 0.0, "outdoor ambience starts and fades in")
	bank.set_ambience(false)
	bank.tick(1.0)
	check(not bank.ambient.playing and bank.ambient_gain <= 0.0001, "ambience fades and stops before crypt/menu")
	bank.configure({ambience_volume = 0.0})
	bank.set_ambience(true)
	bank.tick(0.2)
	check(not bank.ambient.playing, "independent ambience volume off holds it silent")
	bank.configure({ambience_volume = 0.45})
func test_bounds() -> void:
	bank.reset()
	for i in range(500):
		bank.footstep(i, Vector3.ZERO, 0.0, 0.0, true)
	check(bank.steps.size() <= CombatAudio.MAX_TRACKED_EMITTERS, "footstep emitter tracking bounded for large/reused pools")
	for i in range(300):
		bank.event("armour_hit", Vector3.ZERO, 0.8, i)
		bank.tick(0.7)
	check(bank.cooldowns.size() <= CombatAudio.MAX_TRACKED_EMITTERS, "stale emitter cooldowns pruned")
	check(bank.get_child_count() == CombatAudio.MAX_VOICES + 1, "300 burst/release cycles leave exactly the initial eleven players")
