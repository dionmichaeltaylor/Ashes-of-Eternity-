class_name Hud extends Control
## Everything drawn over the fight, and the touch controls. Left thumb moves, right thumb fights.
var g: Node3D
var font: Font
var title: Font
var stick := Vector2.ZERO
var stick_id := -1
var stick_at := Vector2.ZERO
var held := {}
var touch := true
var say_t := 0.0
var say_a := ""
var say_b := ""
var hp_show := 1.0
func make(game: Node3D) -> Hud:
	g = game
	font = load("res://art/body.woff2")
	title = load("res://art/title.woff2")
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	return self
func safe_area() -> Rect2:
	var w := Vector2(DisplayServer.window_get_size())
	var s := Rect2(DisplayServer.get_display_safe_area())
	var v := get_viewport_rect().size
	if w.x < 1 or s.size.x < 1 or not OS.has_feature("mobile"):
		return Rect2(Vector2.ZERO, v)
	return Rect2(s.position / w * v, s.size / w * v)
func buttons() -> Array:
	var a := safe_area()
	var c := a.end - Vector2(150, 140)
	return [["hit", c, 62.0], ["meteor", c + Vector2(-138, 16), 46.0], ["step", c + Vector2(-88, -108), 38.0]]
func home() -> Vector2:
	var a := safe_area()
	return Vector2(a.position.x + 145, a.end.y - 145)
func say(a: String, b := "", t := 2.6) -> void:
	say_a = a
	say_b = b
	say_t = t
func _input(e: InputEvent) -> void:
	if g.mode != "play":
		return
	if e is InputEventScreenTouch:
		touch = true
		if e.pressed:
			for b in buttons():
				if e.position.distance_to(b[1]) < b[2] * 1.25:
					held[e.index] = b[0]
					press(b[0])
					return
			if e.position.x < get_viewport_rect().size.x * 0.5 and stick_id < 0:
				stick_id = e.index
				stick_at = e.position
				stick = Vector2.ZERO
		else:
			held.erase(e.index)
			if e.index == stick_id:
				stick_id = -1
				stick = Vector2.ZERO
	elif e is InputEventScreenDrag:
		if e.index == stick_id:
			var d: Vector2 = e.position - stick_at
			if d.length() > 74:
				stick_at = e.position - d.normalized() * 74
		if e.index == stick_id:
			stick = ((e.position - stick_at) / 74.0).limit_length(1.0)
	elif e is InputEventJoypadButton and e.pressed:
		touch = false
		if e.button_index == JOY_BUTTON_X:
			press("meteor")
		elif e.button_index in [JOY_BUTTON_A, JOY_BUTTON_B]:
			press("step")
	elif e is InputEventKey and e.pressed and not e.echo:
		touch = false
		if e.keycode in [KEY_1, KEY_Q]:
			press("meteor")
		elif e.keycode == KEY_SPACE:
			press("step")
func press(b: String) -> void:
	if b == "hit":
		g.player.attack()
	elif b == "meteor":
		g.player.meteor()
	else:
		g.player.step()
func holding() -> bool:
	return held.values().has("hit") or Input.is_joy_button_pressed(0, JOY_BUTTON_RIGHT_SHOULDER) or Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT) > 0.4 or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or Input.is_key_pressed(KEY_F)
func move() -> Vector2:
	if stick_id >= 0:
		return stick if stick.length() > 0.12 else Vector2.ZERO
	var v := Vector2(Input.get_joy_axis(0, JOY_AXIS_LEFT_X), Input.get_joy_axis(0, JOY_AXIS_LEFT_Y))
	if v.length() > 0.18:
		touch = false
		return v.limit_length(1.0)
	var k := func(a: Key, b: Key) -> float: return (1.0 if Input.is_key_pressed(b) else 0.0) - (1.0 if Input.is_key_pressed(a) else 0.0)
	return Vector2(k.call(KEY_A, KEY_D), k.call(KEY_W, KEY_S)).limit_length(1.0)
func _process(dt: float) -> void:
	say_t -= dt
	if g.mode == "play":
		hp_show = lerpf(hp_show, g.player.hp / g.player.max_hp, minf(1, dt * 7))
		queue_redraw()
func ring(c: Vector2, r: float, col: Color, cd: float, down: bool, pic: String) -> void:
	draw_circle(c, r, Color(0.035, 0.026, 0.034, 0.72 if not down else 0.92), true, -1, true)
	draw_arc(c, r, 0, TAU, 56, Color(col, 0.85), 2.5, true)
	draw_arc(c, r - 5, 0, TAU, 56, Color(col, 0.18), 1.5, true)
	var k := r / 46.0
	var w := Color(1.0, 0.86, 0.72)
	if pic == "hit":
		for i in 3:
			draw_arc(c + Vector2(-7, 9) * k, (15 + i * 8) * k, -1.75 + i * 0.10, 0.35 - i * 0.06, 20, Color(col.lerp(w, i * 0.35), 0.95), (6 - i * 1.4) * k, true)
	elif pic == "meteor":
		draw_circle(c + Vector2(-7, 9) * k, 11 * k, col.lerp(w, 0.55), true, -1, true)
		for i in 3:
			var o := Vector2(i * 9 - 9, i * 9 - 9) * k * 0.9
			draw_line(c + Vector2(3, -3) * k + o, c + Vector2(20, -21) * k + o * 0.75, Color(col, 0.95), 4.0 * k, true)
	else:
		for i in 2:
			var o := Vector2(i * 13 - 12, 0) * k
			draw_polyline(PackedVector2Array([c + o + Vector2(-4, -13) * k, c + o + Vector2(9, 0) * k, c + o + Vector2(-4, 13) * k]), Color(0.78, 0.68, 1.0, 0.95), 4.5 * k, true)
	if cd > 0.03:
		draw_arc(c, r * 0.5, -PI / 2, -PI / 2 + TAU * minf(cd, 1.0), 40, Color(0.0, 0.0, 0.0, 0.58), r * 0.92, false)
func words(f: Font, at: Vector2, t: String, s: int, col: Color, al := HORIZONTAL_ALIGNMENT_LEFT, w := -1.0) -> void:
	draw_string_outline(f, at, t, al, w, s, 8, Color(0, 0, 0, 0.55 * col.a))
	draw_string(f, at, t, al, w, s, col)
func _draw() -> void:
	var size := get_viewport_rect().size
	if g == null or g.mode != "play":
		return
	var P: Player = g.player
	var a := safe_area()
	var o := a.position + Vector2(26, 24)
	var bar := func(y: float, h: float, w: float, v: float, c: Color):
		draw_rect(Rect2(o + Vector2(-3, y - 3), Vector2(w + 6, h + 6)), Color(0.02, 0.014, 0.018, 0.82))
		draw_rect(Rect2(o + Vector2(0, y), Vector2(w * clampf(v, 0, 1), h)), c)
		draw_rect(Rect2(o + Vector2(0, y), Vector2(w * clampf(v, 0, 1), h * 0.38)), Color(1, 1, 1, 0.13))
		draw_rect(Rect2(o + Vector2(-3, y - 3), Vector2(w + 6, h + 6)), Color(0.62, 0.50, 0.40, 0.45), false, 1.5)
	bar.call(0.0, 18.0, 310.0, hp_show, Color(0.62, 0.05, 0.08))
	bar.call(28.0, 8.0, 310.0, P.mana / 100.0, Color(0.93, 0.42, 0.10))
	words(font, Vector2(a.position.x, a.position.y + 42), "%d slain" % g.kills, 24, Color(0.93, 0.88, 0.80), HORIZONTAL_ALIGNMENT_RIGHT, a.size.x - 28)
	for e: Enemy in g.enemies:
		if e.alive and e.bar > 0 and e.hp > 0:
			var q: Vector2 = g.cam.unproject_position(e.position + Vector3(0, e.k.tall * e.big + 0.35, 0))
			var w := 70.0 if e.k.has("slam") else 44.0
			draw_rect(Rect2(q - Vector2(w / 2 + 1, 1), Vector2(w + 2, 6)), Color(0, 0, 0, 0.7))
			draw_rect(Rect2(q - Vector2(w / 2, 0), Vector2(w * e.hp / e.max_hp, 4)), Color(0.72, 0.11, 0.13))
	if touch:
		var c := stick_at if stick_id >= 0 else home()
		draw_circle(c, 74, Color(0, 0, 0, 0.22), true, -1, true)
		draw_arc(c, 74, 0, TAU, 60, Color(1, 0.92, 0.85, 0.30 if stick_id >= 0 else 0.18), 2.0, true)
		draw_circle(c + stick * 60, 30, Color(1, 0.92, 0.85, 0.42 if stick_id >= 0 else 0.22), true, -1, true)
		for b in buttons():
			ring(b[1], b[2], Color(1.0, 0.45, 0.14) if b[0] != "step" else Color(0.62, 0.45, 1.0), 0.0 if b[0] == "hit" else P.meteor_cd / 1.6 if b[0] == "meteor" else P.dash_cd / 1.6, held.values().has(b[0]), b[0])
	if P.flash > 0 or P.hp < P.max_hp * 0.3:
		var k := maxf(P.flash * 0.35, 0.16 if P.hp < P.max_hp * 0.3 else 0.0)
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.5, 0.0, 0.02, k))
	if say_t > 0:
		var k := clampf(say_t * 1.5, 0, 1)
		words(title, Vector2(0, size.y * 0.24), say_a, 62, Color(0.96, 0.90, 0.82, k), HORIZONTAL_ALIGNMENT_CENTER, size.x)
		words(font, Vector2(0, size.y * 0.24 + 38), say_b, 25, Color(0.86, 0.78, 0.70, k), HORIZONTAL_ALIGNMENT_CENTER, size.x)
