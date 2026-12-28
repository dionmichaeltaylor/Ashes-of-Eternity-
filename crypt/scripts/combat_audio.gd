class_name CombatAudio extends Node3D
## Original non-musical SFX. Fixed 3D voice pool plus one ambience voice;
## presentation only, never a source of damage or timing authority.
const AUDIO_DIR := "res://art/audio/"
const MAX_VOICES := 10
const REDUCED_VOICES := 6
const MAX_TRACKED_EMITTERS := 256
const SCHOOL_RELEASES := ["cast_fire", "cast_blood", "cast_earth", "cast_lightning", "cast_celestial"]
# db is conservative mix attenuation on top of pre-mastered asset peaks.
# range is a player-centred cull radius, not the camera's attenuation sphere.
const BANK := {
	"player_step": {files = ["player_step_1", "player_step_2", "player_step_3"], category = "step", priority = 28, db = -9.0, cooldown = 0.14, range = 12.0},
	"enemy_step": {files = ["enemy_step_1", "enemy_step_2"], category = "step", priority = 10, db = -13.0, cooldown = 0.18, range = 8.5},
	"dash": {files = ["dash"], category = "motion", priority = 65, db = -8.0, cooldown = 0.16, range = 21.0},
	"staff_windup": {files = ["staff_windup"], category = "motion", priority = 34, db = -13.0, cooldown = 0.11, range = 18.0},
	"charge_start": {files = ["charge_start"], category = "motion", priority = 62, db = -10.0, cooldown = 0.22, range = 22.0},
	"cast_fire": {files = ["cast_fire"], category = "spell", priority = 73, db = -7.0, cooldown = 0.06, range = 24.0},
	"cast_blood": {files = ["cast_blood"], category = "spell", priority = 73, db = -7.5, cooldown = 0.06, range = 24.0},
	"cast_earth": {files = ["cast_earth"], category = "spell", priority = 76, db = -7.5, cooldown = 0.06, range = 24.0},
	"cast_lightning": {files = ["cast_lightning"], category = "spell", priority = 76, db = -9.0, cooldown = 0.06, range = 24.0},
	"cast_celestial": {files = ["cast_celestial"], category = "spell", priority = 73, db = -8.0, cooldown = 0.06, range = 24.0},
	"enemy_light_tell": {files = ["enemy_light_tell"], category = "tell", priority = 45, db = -12.0, cooldown = 0.20, range = 13.0},
	"enemy_heavy_tell": {files = ["enemy_heavy_tell"], category = "tell", priority = 88, db = -6.0, cooldown = 0.35, range = 20.0},
	"enemy_swing": {files = ["enemy_swing"], category = "motion", priority = 40, db = -12.0, cooldown = 0.12, range = 12.0},
	"flesh_hit": {files = ["flesh_hit_1", "flesh_hit_2"], category = "hit", priority = 58, db = -9.0, cooldown = 0.08, range = 16.0},
	"flesh_hit_soft": {files = ["flesh_soft_1", "flesh_soft_2"], category = "hit", priority = 58, db = -9.0, cooldown = 0.08, range = 16.0},
	"armour_hit": {files = ["armour_hit_1", "armour_hit_2"], category = "hit", priority = 82, db = -7.0, cooldown = 0.10, range = 22.0},
	"heavy_impact": {files = ["heavy_impact_1", "heavy_impact_2"], category = "impact", priority = 98, db = -6.5, cooldown = 0.14, range = 24.0},
	"collapse": {files = ["collapse_1", "collapse_2"], category = "impact", priority = 54, db = -11.0, cooldown = 0.27, range = 13.0},
}
const CATEGORY_CAP := {"step": 3, "motion": 3, "spell": 3, "tell": 2, "hit": 4, "impact": 2}
const QUIET_CATEGORY_CAP := {"step": 1, "motion": 2, "spell": 2, "tell": 2, "hit": 2, "impact": 2}
# Sum of conservative source peak * gain estimates stays below 0.75 before
# 3D attenuation. This is a presentation headroom heuristic, not audio DSP.
const PEAK_BUDGET := 0.75

var game: Node3D
var voices: Array[AudioStreamPlayer3D] = []
var slots: Array[Dictionary] = []
var bank_streams: Dictionary = {}
var ambient: AudioStreamPlayer
var ambient_stream: AudioStreamOggVorbis
var audio_clock := 0.0
var serial := 0
var sfx_volume := 0.75
var ambience_volume := 0.45
var enabled := true
var reduced := false
var gore := true
var scene_active := false
var ambient_requested := false
var ambient_gain := 0.0
var listener_known := false
var listener_center := Vector3.ZERO
var cooldowns: Dictionary = {}
var steps: Dictionary = {}
var next_prune := 0.0
var rng := RandomNumberGenerator.new()
var accepted_count := 0
var dropped_count := 0

func make(owner_game: Node3D) -> CombatAudio:
	if not voices.is_empty():
		return self
	game = owner_game
	rng.seed = 20261228
	for e in BANK:
		var clips: Array[AudioStream] = []
		for file in BANK[e].files:
			var clip: AudioStream = load(AUDIO_DIR + String(file) + ".wav")
			if clip and clip.get_length() > 0.0:
				clips.append(clip)
		bank_streams[e] = clips
	for i in MAX_VOICES:
		var voice := AudioStreamPlayer3D.new()
		voice.name = "CombatVoice%02d" % i
		voice.max_polyphony = 1
		voice.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
		# Isometric camera sits well above the player. Unit size provides a
		# clear near-field mix while max_db forbids distance-based boosting.
		voice.unit_size = 13.0
		voice.max_distance = 40.0
		voice.max_db = 0.0
		voice.volume_db = -80.0
		add_child(voice)
		voices.append(voice)
		slots.append({})
	ambient = AudioStreamPlayer.new()
	ambient.name = "GreyhavenWind"
	ambient.max_polyphony = 1
	ambient.volume_db = -80.0
	add_child(ambient)
	var imported := load(AUDIO_DIR + "greyhaven_wind.ogg") as AudioStreamOggVorbis
	if imported:
		ambient_stream = imported.duplicate() as AudioStreamOggVorbis
		ambient_stream.loop = true
		ambient_stream.loop_offset = 0.0
		ambient.stream = ambient_stream
	sync_game()
	return self

func _process(dt: float) -> void:
	sync_game()
	tick(dt)

func sync_game() -> void:
	if not is_instance_valid(game):
		return
	var settings = game.get("save")
	if settings is Dictionary:
		configure(settings)
	var player = game.get("player")
	if is_instance_valid(player) and player is Node3D:
		set_listener_center(player.global_position)
	# All combat cues stay quiet in menu warmup. Character/inventory menus
	# don't change the world mode, so audio continues for actual gameplay.
	var world_mode = game.get("mode")
	if world_mode != null:
		set_scene_active(String(world_mode) == "play")
	var outdoor := game.has_method("is_outdoor") and bool(game.call("is_outdoor"))
	set_ambience(scene_active and outdoor)

func _normalized_volume(value, fallback: float) -> float:
	if value is int or value is float:
		var a := float(value)
		if is_finite(a):
			return clampf(a, 0.0, 1.0)
	return fallback

## Settings are independently saved by the game/menu owner. A caller can change
## just the affected fields; no global AudioServer bus or project setting edits.
func configure(settings: Dictionary) -> void:
	var new_sfx := _normalized_volume(settings.get("sfx_volume", sfx_volume), sfx_volume)
	var new_amb := _normalized_volume(settings.get("ambience_volume", ambience_volume), ambience_volume)
	var new_enabled := bool(settings.get("audio_enabled", enabled))
	var new_reduced := bool(settings.get("reduced_audio", reduced))
	var new_gore := bool(settings.get("gore", gore))
	if new_sfx == sfx_volume and new_amb == ambience_volume and new_enabled == enabled and new_reduced == reduced and new_gore == gore:
		return
	sfx_volume = new_sfx
	ambience_volume = new_amb
	enabled = new_enabled
	reduced = new_reduced
	gore = new_gore
	if not enabled or sfx_volume < 0.001:
		stop_voices()
	elif reduced:
		while active_count() > REDUCED_VOICES:
			var index := weakest()
			if index < 0:
				break
			stop_slot(index)
	apply_levels()
	if not enabled or ambience_volume < 0.001:
		ambient_gain = 0.0
		if is_instance_valid(ambient):
			ambient.stop()

func set_listener_center(at: Vector3) -> void:
	listener_known = at.is_finite()
	listener_center = at

func set_scene_active(active: bool) -> void:
	if scene_active == active:
		return
	scene_active = active
	if not active:
		reset()

func set_ambience(active: bool) -> void:
	ambient_requested = active
	if not is_instance_valid(ambient) or not scene_active or not enabled or ambience_volume < 0.001 or not ambient_stream:
		return
	if active and not ambient.playing:
		ambient.volume_db = -80.0
		ambient.play()

func tick(dt: float) -> void:
	audio_clock += maxf(dt, 0.0)
	for i in slots.size():
		if not slots[i].is_empty() and float(slots[i].until) <= audio_clock:
			stop_slot(i)
	if audio_clock >= next_prune:
		next_prune = audio_clock + 2.0
		for key in cooldowns.keys():
			if float(cooldowns[key]) + 2.0 < audio_clock:
				cooldowns.erase(key)
		for key in steps.keys():
			if float(steps[key].seen) + 3.0 < audio_clock:
				steps.erase(key)
	if not is_instance_valid(ambient):
		return
	var desired := ambience_volume * 0.50 if ambient_requested and enabled and scene_active else 0.0
	# Soft fade only for ambience; muting a setting stops voices immediately.
	ambient_gain = move_toward(ambient_gain, desired, maxf(dt, 0.0) * 0.65)
	if desired > 0.0 and ambient_stream and not ambient.playing:
		ambient.play()
	ambient.volume_db = linear_to_db(maxf(0.0001, ambient_gain))
	if ambient_gain <= 0.0001 and desired <= 0.0 and ambient.playing:
		ambient.stop()

func reset() -> void:
	stop_voices()
	cooldowns.clear()
	steps.clear()
	ambient_requested = false
	ambient_gain = 0.0
	if is_instance_valid(ambient):
		ambient.stop()

## Explicit resource release for scene destruction / headless fixture shutdown.
## A campaign reset should keep the cached bank; only shutdown drops resources.
func shutdown() -> void:
	set_process(false)
	reset()
	if is_instance_valid(ambient):
		ambient.stream = null
	ambient_stream = null
	bank_streams.clear()
func _exit_tree() -> void:
	shutdown()
func stop_voices() -> void:
	for i in slots.size():
		stop_slot(i)

func stop_slot(i: int) -> void:
	if i < 0 or i >= slots.size():
		return
	voices[i].stop()
	voices[i].stream = null
	voices[i].volume_db = -80.0
	slots[i] = {}

func active_count(category := "") -> int:
	var count := 0
	for s in slots:
		if not s.is_empty() and (category == "" or s.category == category):
			count += 1
	return count

func weakest(category := "") -> int:
	var selected := -1
	for i in slots.size():
		var s := slots[i]
		if s.is_empty() or (category != "" and s.category != category):
			continue
		if selected < 0 or int(s.priority) < int(slots[selected].priority) or (s.priority == slots[selected].priority and int(s.serial) < int(slots[selected].serial)):
			selected = i
	return selected

func choose_slot(category: String, priority: int) -> int:
	var cap: int = (QUIET_CATEGORY_CAP if reduced else CATEGORY_CAP)[category]
	var total_cap := REDUCED_VOICES if reduced else MAX_VOICES
	if active_count(category) >= cap:
		var w := weakest(category)
		return w if w >= 0 and priority > int(slots[w].priority) else -1
	if active_count() < total_cap:
		for i in slots.size():
			if slots[i].is_empty():
				return i
	var w := weakest()
	return w if w >= 0 and priority > int(slots[w].priority) else -1

func _trim_oldest(map: Dictionary, value_field := "") -> void:
	if map.size() < MAX_TRACKED_EMITTERS:
		return
	var victim = null
	var age := INF
	for key in map:
		var at: float = float(map[key]) if value_field == "" else float(map[key][value_field])
		if at < age:
			victim = key
			age = at
	if victim != null:
		map.erase(victim)

func apply_levels() -> void:
	var estimated_peak := 0.0
	# All source samples master at <= -4.5dBFS. Use 0.60 as a conservative
	# decoded amplitude bound (WAV peak; Ogg only used for ambience).
	for s in slots:
		if not s.is_empty():
			estimated_peak += float(s.gain) * 0.60
	var master := sfx_volume * (0.74 if reduced else 1.0)
	var headroom := minf(1.0, PEAK_BUDGET / maxf(estimated_peak * master, 0.0001))
	for i in slots.size():
		if not slots[i].is_empty():
			voices[i].volume_db = linear_to_db(maxf(0.0001, float(slots[i].gain) * master * headroom))

## Only call on accepted impacts/authoritative animation events, not every tick.
## Returns true if admitted; dropping a cosmetic sound NEVER changes gameplay.
func event(kind: String, at: Vector3, strength := 1.0, source_id := 0) -> bool:
	if kind == "flesh_hit" and not gore:
		kind = "flesh_hit_soft"
	if not scene_active or not enabled or sfx_volume < 0.001 or not at.is_finite() or not BANK.has(kind) or not bank_streams.has(kind):
		dropped_count += 1
		return false
	var spec: Dictionary = BANK[kind]
	if listener_known and listener_center.distance_to(at) > float(spec.range):
		dropped_count += 1
		return false
	var clips: Array = bank_streams[kind]
	if clips.is_empty():
		dropped_count += 1
		return false
	var key := kind + ":" + str(source_id)
	if audio_clock < float(cooldowns.get(key, -1.0)):
		dropped_count += 1
		return false
	var priority := int(spec.priority)
	var i := choose_slot(String(spec.category), priority)
	if i < 0:
		dropped_count += 1
		return false
	stop_slot(i)
	var voice := voices[i]
	var clip: AudioStream = clips[rng.randi_range(0, clips.size() - 1)]
	var salt := rng.randf_range(0.965, 1.035)
	voice.stream = clip
	voice.pitch_scale = salt
	voice.global_position = at
	var scale := lerpf(0.72, 1.10, clampf(strength, 0.0, 1.4) / 1.4)
	var gain := db_to_linear(float(spec.db)) * scale
	serial += 1
	slots[i] = {kind = kind, category = String(spec.category), priority = priority, serial = serial,
		gain = gain, until = audio_clock + clip.get_length() / salt + 0.02, emitter = source_id}
	if not cooldowns.has(key):
		_trim_oldest(cooldowns)
	cooldowns[key] = audio_clock + float(spec.cooldown)
	apply_levels()
	voice.play()
	accepted_count += 1
	return true

func cast_release(school_index: int, at: Vector3, strength := 1.0, source_id := 0) -> bool:
	if school_index < 0 or school_index >= SCHOOL_RELEASES.size():
		return false
	return event(SCHOOL_RELEASES[school_index], at, strength, source_id)

## Two contacts per imported locomotion cycle; only call with the collision-
## accepted speed and ground state. Walking in place at a wall emits nothing.
func footstep(source_id: int, at: Vector3, cycle: float, accepted_speed: float, hostile: bool, grounded := true) -> bool:
	if not is_finite(cycle) or not is_finite(accepted_speed):
		return false
	var phase := floori(fposmod(cycle, 1024.0) * 2.0)
	var prior: int = int(steps[source_id].phase) if steps.has(source_id) else phase
	if not steps.has(source_id):
		_trim_oldest(steps, "seen")
	steps[source_id] = {phase = phase, seen = audio_clock}
	if not grounded or accepted_speed < 0.40 or phase == prior:
		return false
	var volume_strength := clampf(accepted_speed / (4.5 if hostile else 5.4), 0.25, 1.0)
	return event("enemy_step" if hostile else "player_step", at, volume_strength, source_id)

func loaded_sample_count() -> int:
	var count := 0
	for clips in bank_streams.values():
		count += clips.size()
	return count + (1 if ambient_stream else 0)
