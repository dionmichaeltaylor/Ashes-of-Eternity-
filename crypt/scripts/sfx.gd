class_name Sfx extends Node
## Every sound and all the music. Two music players fade across each other; short sounds share a small set of players.
const SIZE := 18
var g: Node3D
var pool: Array[AudioStreamPlayer] = []
var songs: Array[AudioStreamPlayer] = []
var beds: Array[AudioStreamPlayer] = []
var on := 0
var bed_on := 0
var song := ""
var bed := ""
var loud := 0.0      # how loud the current song should be, in decibels
var bed_loud := 0.0
var files := {}
var last := {}
var turn := 0
var music := true
var sounds := true
func make(game: Node3D) -> Sfx:
	g = game
	for i in SIZE:
		var p := AudioStreamPlayer.new()
		add_child(p)
		pool.append(p)
	for i in 2:
		for l in [songs, beds]:
			var p := AudioStreamPlayer.new()
			p.volume_db = -60
			add_child(p)
			l.append(p)
	return self
func file(n: String) -> AudioStream:
	if not files.has(n):
		files[n] = load("res://audio/%s.ogg" % n)
	return files[n]
## at: where in the world, or null for sounds that belong to no place.
func play(n: String, at = null, vol := 0.0, pitch := 1.0, gap := 0.04) -> void:
	if not sounds or g.clock - last.get(n, -9.0) < gap:
		return
	var v := vol
	if at is Vector3:
		var d: float = (at as Vector3).distance_to(g.view)
		if d > 34.0:
			return
		v -= d * 0.62
	last[n] = g.clock
	var p := pool[turn]
	for i in SIZE:
		turn = (turn + 1) % SIZE
		if not pool[turn].playing:
			p = pool[turn]
			break
	p.stream = file(n)
	p.volume_db = v
	p.pitch_scale = pitch * randf_range(0.94, 1.06)
	p.play()
func tune(n: String, db := -7.0) -> void:
	loud = db
	if n == song:
		return
	song = n
	on = 1 - on
	start(songs[on], n)
func air(n: String, db := -9.0) -> void:
	bed_loud = db
	if n == bed:
		return
	bed = n
	bed_on = 1 - bed_on
	start(beds[bed_on], n)
func start(p: AudioStreamPlayer, n: String) -> void:
	p.stop()
	if n == "":
		return
	var s := file(n)
	if s is AudioStreamOggVorbis:
		(s as AudioStreamOggVorbis).loop = true
	p.stream = s
	p.volume_db = -50
	p.play()
func tick(dt: float) -> void:
	for i in 2:
		songs[i].volume_db = move_toward(songs[i].volume_db, loud if i == on and music else -60.0, dt * (26.0 if i == on else 18.0))
		beds[i].volume_db = move_toward(beds[i].volume_db, bed_loud if i == bed_on and sounds else -60.0, dt * 22.0)
		for p in [songs[i], beds[i]]:
			if p.playing and p.volume_db <= -59.0:
				p.stop()
	if music and song != "" and not songs[on].playing:
		start(songs[on], song)
	if sounds and bed != "" and not beds[bed_on].playing:
		start(beds[bed_on], bed)
