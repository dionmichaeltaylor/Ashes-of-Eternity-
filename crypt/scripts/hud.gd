class_name Hud extends Control
## Everything drawn over the fight, and the touch controls. Left thumb moves, right thumb fights.
var g: Node3D
var font: Font
var title: Font
var stick := Vector2.ZERO
var stick_id := -1
var look_id := -1      # the thumb that turns the camera
var stick_at := Vector2.ZERO
var held := {}
var touch := true
var say_t := 0.0
var say_a := ""
var say_b := ""
var hp_show := 1.0
var pics := {}
var gem_t := 0.0
var line_a := ""        # who is speaking
var line_b := ""
var line_t := 0.0
var goal := ""          # what there is to do
var goal_t := 0.0
var learnt := []        # names of spells just learnt, shown one after another
var learnt_t := 0.0
func make(game: Node3D) -> Hud:
	g = game
	font = load("res://art/body.woff2")
	title = load("res://art/title.woff2")
	for n in ["medal", "bar", "i_hit", "i_fire", "i_frost", "i_earth", "i_storm", "i_stars", "i_step", "i_face"]:
		pics[n] = load("res://art/ui_%s.png" % n)
	for q in Magic.SPELLS:
		for i in [1, 2]:
			pics[q[i].id] = load("res://art/ui_s_%s.png" % q[i].id)
	pics.i_use = load("res://art/ui_s_use.png")
	pics.dot = load("res://art/spark.png")
	pics.noise = load("res://art/noise.png")
	pics.spark = load("res://art/spark.png")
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
	var l := [["hit", c, 64.0], ["great", c + Vector2(-146, 22), 52.0], ["step", c + Vector2(-228, -44), 39.0], ["gem", c + Vector2(40, -226), 35.0], ["one", c + Vector2(-112, -92), 43.0], ["two", c + Vector2(4, -138), 43.0]]
	if g.story and g.story.offer != "":
		l.append(["use", Vector2(a.position.x + a.size.x * 0.5, a.end.y - 96), 46.0])
	return l
func home() -> Vector2:
	var a := safe_area()
	return Vector2(a.position.x + 145, a.end.y - 145)
func say(a: String, b := "", t := 2.6) -> void:
	say_a = a
	say_b = b
	say_t = t
func speak(a: String, b: String, t := 0.0) -> void:
	line_a = a
	line_b = b
	line_t = t if t > 0.0 else 2.0 + b.length() * 0.055
func task(t: String) -> void:
	if t != goal:
		goal = t
		goal_t = 0.0
func learn(names: Array) -> void:
	for n in names:
		learnt.append(n)
func _input(e: InputEvent) -> void:
	if g.mode != "play":
		return
	if e is InputEventScreenTouch:
		touch = true
		if e.pressed:
			for b in buttons():
				if e.position.distance_to(b[1]) < b[2] * 1.18 and shown(b[0]):
					held[e.index] = b[0]
					press(b[0])
					return
			if e.position.x < get_viewport_rect().size.x * 0.5 and stick_id < 0:
				stick_id = e.index
				stick_at = e.position
				stick = Vector2.ZERO
			elif look_id < 0:
				look_id = e.index
		else:
			if e.index == look_id:
				look_id = -1
			if held.get(e.index, "") == "great":
				g.player.release()
			held.erase(e.index)
			if e.index == stick_id:
				stick_id = -1
				stick = Vector2.ZERO
	elif e is InputEventScreenDrag:
		if e.index == look_id:
			g.turn_ -= e.relative.x * 0.0055
			g.let_go = 0.0
		if e.index == stick_id:
			var d: Vector2 = e.position - stick_at
			if d.length() > 74:
				stick_at = e.position - d.normalized() * 74
		if e.index == stick_id:
			stick = ((e.position - stick_at) / 74.0).limit_length(1.0)
	elif e is InputEventJoypadButton and not e.pressed:
		if e.button_index == JOY_BUTTON_X:
			g.player.release()
	elif e is InputEventJoypadButton:
		touch = false
		if e.button_index == JOY_BUTTON_X:
			press("great")
		elif e.button_index == JOY_BUTTON_LEFT_SHOULDER:
			press("one")
		elif e.button_index == JOY_BUTTON_LEFT_STICK or e.button_index == JOY_BUTTON_RIGHT_STICK:
			press("two")
		elif e.button_index == JOY_BUTTON_A and g.story.offer != "":
			press("use")
		elif e.button_index in [JOY_BUTTON_Y, JOY_BUTTON_DPAD_RIGHT]:
			press("gem")
		elif e.button_index == JOY_BUTTON_DPAD_LEFT:
			g.player.swap(-1)
			gem_t = 1.6
		elif e.button_index in [JOY_BUTTON_A, JOY_BUTTON_B]:
			press("step")
	elif e is InputEventKey and not e.pressed:
		if e.keycode == KEY_Q:
			g.player.release()
	elif e is InputEventKey and not e.echo:
		touch = false
		if e.keycode == KEY_Q:
			press("great")
		elif e.keycode == KEY_Z or e.keycode == KEY_R:
			press("one")
		elif e.keycode == KEY_X or e.keycode == KEY_T:
			press("two")
		elif e.keycode == KEY_E and g.story.offer != "":
			press("use")
		elif e.keycode == KEY_TAB:
			press("gem")
		elif e.keycode == KEY_E:
			press("gem")
		elif e.keycode >= KEY_1 and e.keycode <= KEY_5:
			if g.player.has_school(e.keycode - KEY_1):
				g.player.choose(e.keycode - KEY_1)
			gem_t = 1.6
		elif e.keycode == KEY_SPACE:
			press("step")
## Buttons for things he cannot do yet are not there.
func shown(b: String) -> bool:
	var P: Player = g.player
	match b:
		"great": return P.knows(P.el, 3)
		"one": return P.knows(P.el, 1)
		"two": return P.knows(P.el, 2)
		"gem": return range(5).filter(func(e): return P.has_school(e)).size() > 1
	return true
func press(b: String) -> void:
	if not shown(b):
		return
	if b == "one" or b == "two":
		if g.player.use(1 if b == "one" else 2):
			g.sfx.play("tap", null, -10.0)
		return
	if b == "use":
		g.story.use()
		return
	if b == "hit":
		g.player.attack()
	elif b == "great":
		g.player.hold()
	elif b == "gem":
		g.player.swap()
		gem_t = 1.6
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
	line_t -= dt
	goal_t += dt
	if not learnt.is_empty() and say_t <= 0:
		learnt_t += dt
		if learnt_t > 2.6:
			learnt_t = 0.0
			learnt.pop_front()
	gem_t -= dt
	if g.mode == "play":
		var rs := Input.get_joy_axis(0, JOY_AXIS_RIGHT_X)
		if absf(rs) > 0.15:
			g.turn_ -= rs * dt * 2.6
			g.let_go = 0.0
		hp_show = lerpf(hp_show, g.player.hp / g.player.max_hp, minf(1, dt * 7))
		queue_redraw()
## An iron medallion with a picture set into it.
func medal(c: Vector2, r: float, pic: String, cd := 0.0, down := false, tint := Color.WHITE) -> void:
	var k := 0.94 if down else 1.0
	r *= k
	draw_circle(c + Vector2(0, 3), r * 1.10, Color(0, 0, 0, 0.35), true, -1, true)
	draw_circle(c, r, Color(0.020, 0.017, 0.022, 0.92), true, -1, true)
	if pic != "":
		draw_texture_rect(pics[pic], Rect2(c - Vector2(r, r) * 0.93, Vector2(r, r) * 1.86), false, tint.darkened(0.35) if cd > 0.03 else tint)
	if cd > 0.03:
		draw_arc(c, r * 0.46, -PI / 2, -PI / 2 + TAU * minf(cd, 1.0), 40, Color(0.0, 0.0, 0.0, 0.66), r * 0.90, false)
	var q := r * 1.44
	draw_texture_rect(pics.medal, Rect2(c - Vector2(q, q), Vector2(q, q) * 2.0), false, Color(1.45, 1.42, 1.42) if down else Color.WHITE)
func vial(at: Vector2, w: float, v: float, c: Color) -> void:
	var h := w / 8.0
	var a := at + Vector2(w * 0.075, h * 0.27)
	var s := Vector2(w * 0.85, h * 0.46)
	draw_rect(Rect2(a, s), Color(0.016, 0.012, 0.016, 0.90))
	var f := Vector2(s.x * clampf(v, 0, 1), s.y)
	draw_rect(Rect2(a, f), c)
	draw_texture_rect_region(pics.noise, Rect2(a, f), Rect2(fposmod(g.clock * 14.0, 512.0), 90, f.x * 0.9, 30), Color(c.lightened(0.25), 0.40))
	draw_rect(Rect2(a, Vector2(f.x, s.y * 0.30)), Color(1, 1, 1, 0.10))
	draw_rect(Rect2(a + Vector2(0, s.y * 0.72), Vector2(f.x, s.y * 0.28)), Color(0, 0, 0, 0.30))
	draw_texture_rect(pics.bar, Rect2(at, Vector2(w, h)), false)
func words(f: Font, at: Vector2, t: String, s: int, col: Color, al := HORIZONTAL_ALIGNMENT_LEFT, w := -1.0) -> void:
	draw_string_outline(f, at, t, al, w, s, 8, Color(0, 0, 0, 0.55 * col.a))
	draw_string(f, at, t, al, w, s, col)
func _draw() -> void:
	var size := get_viewport_rect().size
	if g == null or g.mode != "play":
		return
	var P: Player = g.player
	var a := safe_area()
	var o := a.position + Vector2(74, 74)
	vial(o + Vector2(28, -44), 372.0, hp_show, Color(0.50, 0.018, 0.030))
	vial(o + Vector2(38, -6), 268.0, P.mana / 100.0, Color(0.20, 0.10, 0.46))
	medal(o, 46.0, "i_face")
	words(font, Vector2(a.position.x, a.position.y + 42), ("%d slain" % g.kills) if g.practice else "", 25, Color(0.93, 0.88, 0.80), HORIZONTAL_ALIGNMENT_RIGHT, a.size.x - 28)
	for e: Enemy in g.enemies:
		if e.alive and e.bar > 0 and e.hp > 0 and not e.k.has("boss"):
			var q: Vector2 = g.cam.unproject_position(e.position + Vector3(0, e.k.tall * e.big + 0.35, 0))
			var w := 70.0 if e.k.has("slam") else 44.0
			draw_rect(Rect2(q - Vector2(w / 2 + 1, 1), Vector2(w + 2, 6)), Color(0, 0, 0, 0.7))
			draw_rect(Rect2(q - Vector2(w / 2, 0), Vector2(w * e.hp / e.max_hp, 4)), Color(0.72, 0.11, 0.13))
	if touch:
		var c := stick_at if stick_id >= 0 else home()
		draw_circle(c, 74, Color(0, 0, 0, 0.22), true, -1, true)
		draw_arc(c, 74, 0, TAU, 60, Color(1, 0.92, 0.85, 0.30 if stick_id >= 0 else 0.18), 2.0, true)
		draw_circle(c + stick * 60, 30, Color(0.80, 0.76, 0.76, 0.42 if stick_id >= 0 else 0.22), true, -1, true)
		for b in buttons():
			if not shown(b[0]):
				continue
			var on: bool = held.values().has(b[0])
			match b[0]:
				"hit": medal(b[1], b[2], "i_hit", 0.0, on)
				"great":
					medal(b[1], b[2], ["i_fire", "i_frost", "i_earth", "i_storm", "i_stars"][P.el], P.cds[P.el][3] / Magic.SPELLS[P.el][3].cd, on, Color(0.5, 0.5, 0.5) if P.mana < 25 else Color.WHITE)
					if P.charging:
						draw_arc(b[1], b[2] * 1.02, -PI / 2, -PI / 2 + TAU * P.charge, 48, Color(Magic.TINT[P.el].lightened(0.3), 0.95), 4.0, true)
				"one", "two":
					var i := 1 if b[0] == "one" else 2
					var S: Dictionary = Magic.SPELLS[P.el][i]
					medal(b[1], b[2], S.id, P.cds[P.el][i] / S.cd, on, Magic.TINT[P.el].lightened(0.45) if P.mana >= S.cost else Color(0.36, 0.36, 0.38))
				"use":
					medal(b[1], b[2], "i_use", 0.0, on)
					words(font, b[1] + Vector2(-200, b[2] + 36), g.story.offer, 24, Color(0.96, 0.91, 0.84), HORIZONTAL_ALIGNMENT_CENTER, 400)
				"step": medal(b[1], b[2], "i_step", P.dash_cd / 1.6, on)
				"gem":
					medal(b[1], b[2], "", 0.0, on)
					var c2: Color = Magic.TINT[P.el]
					for q in [[1.5, 0.55], [0.85, 0.9], [0.40, 1.0]]:
						var z: float = b[2] * q[0]
						draw_texture_rect(pics.spark, Rect2(b[1] - Vector2(z, z), Vector2(z, z) * 2), false, Color(c2.lerp(Color.WHITE, 0.75 if q[0] < 0.5 else 0.0), q[1]))
	if gem_t > 0:
		var k := clampf(gem_t * 2.0, 0, 1)
		var at: Vector2 = buttons()[3][1] if touch else Vector2(size.x - 150, size.y - 70)
		words(title, Vector2(size.x - 420, at.y - 58), Magic.NAMES[P.el].to_upper(), 25, Color(Magic.TINT[P.el].lightened(0.45), k), HORIZONTAL_ALIGNMENT_RIGHT, 372)
	if not touch and g.story.offer != "":
		words(font, Vector2(0, size.y - 90), g.story.offer + "   (E)", 25, Color(0.96, 0.91, 0.84), HORIZONTAL_ALIGNMENT_CENTER, size.x)
	if P.ward > 0.0: # what the shield has left, over the health
		draw_rect(Rect2(o + Vector2(56, -31), Vector2(316.0 * P.ward / 70.0, 4)), Color(0.74, 0.58, 1.0, 0.9))
	if P.veil > 0.0:
		draw_rect(Rect2(o + Vector2(56, -31 + (6 if P.ward > 0.0 else 0)), Vector2(316.0 * P.veil / 5.0, 4)), Color(0.42, 0.76, 1.0, 0.9))
	if goal != "" and not g.practice:
		var k := clampf(goal_t * 1.5, 0.0, 1.0) * (1.0 if goal_t < 6.0 else 0.72)
		draw_line(Vector2(a.end.x - 28, a.position.y + 26), Vector2(a.end.x - 28, a.position.y + 58), Color(0.62, 0.45, 0.22, k), 2.0)
		words(font, Vector2(a.position.x, a.position.y + 50), goal, 24, Color(0.93, 0.88, 0.80, k), HORIZONTAL_ALIGNMENT_RIGHT, a.size.x - 42)
	var bs: Enemy = g.story.boss
	if bs and bs.alive: # the great enemies have their names written up
		var w := minf(620.0, size.x * 0.5)
		var at := Vector2((size.x - w) * 0.5, a.position.y + 122)
		words(title, Vector2(0, at.y - 12), bs.k.get("title", "").to_upper(), 24, Color(0.93, 0.86, 0.78), HORIZONTAL_ALIGNMENT_CENTER, size.x)
		draw_rect(Rect2(at - Vector2(3, 3), Vector2(w + 6, 15)), Color(0.01, 0.008, 0.01, 0.85))
		draw_rect(Rect2(at, Vector2(w * clampf(bs.hp / bs.max_hp, 0, 1), 9)), Color(0.50, 0.016, 0.028))
		draw_rect(Rect2(at + Vector2(0, 12), Vector2(w * clampf(bs.crack / 100.0, 0, 1), 3)), Color(0.86, 0.68, 0.34))
		if bs.weak > 0.0:
			words(font, Vector2(0, at.y + 40), "Its voice is broken", 22, Color(0.95, 0.82, 0.52), HORIZONTAL_ALIGNMENT_CENTER, size.x)
	if line_t > 0:
		var k := clampf(line_t * 2.0, 0, 1)
		var y := size.y - 236.0
		var w := minf(660.0, size.x - 600.0)
		var x := (size.x - w) * 0.5
		var n := font.get_multiline_string_size(line_b, HORIZONTAL_ALIGNMENT_CENTER, w, 27)
		draw_rect(Rect2(x - 30, y - 44 - n.y, w + 60, n.y + 58), Color(0.012, 0.010, 0.014, 0.62 * k))
		words(font, Vector2(x, y - 14 - n.y), line_a, 22, Color(0.80, 0.62, 0.36, k), HORIZONTAL_ALIGNMENT_CENTER, w)
		draw_multiline_string(font, Vector2(x, y + 22 - n.y), line_b, HORIZONTAL_ALIGNMENT_CENTER, w, 27, -1, Color(0.95, 0.91, 0.86, k))
	if not learnt.is_empty() and say_t <= 0:
		var k := clampf(minf(learnt_t * 3.0, (2.6 - learnt_t) * 2.5), 0, 1)
		words(font, Vector2(0, size.y * 0.26 - 40), "You have learnt", 25, Color(0.84, 0.76, 0.66, k), HORIZONTAL_ALIGNMENT_CENTER, size.x)
		words(title, Vector2(0, size.y * 0.26 + 6), String(learnt[0]).to_upper(), 40, Color(0.98, 0.90, 0.78, k), HORIZONTAL_ALIGNMENT_CENTER, size.x)
	if P.flash > 0 or P.hp < P.max_hp * 0.3:
		var k := maxf(P.flash * 0.75, 0.34 + 0.14 * sin(g.clock * 5.0) if P.hp < P.max_hp * 0.3 else 0.0)
		var none := Color(0.42, 0.0, 0.012, 0.0)
		var deep := Color(0.42, 0.0, 0.012, k)
		var e := size.y * 0.24
		var O := [Vector2.ZERO, Vector2(size.x, 0), size, Vector2(0, size.y)]
		var I := [Vector2(e, e), Vector2(size.x - e, e), size - Vector2(e, e), Vector2(e, size.y - e)]
		for i in 4: # only round the edge, so the fight stays readable
			var j := (i + 1) % 4
			draw_polygon(PackedVector2Array([O[i], O[j], I[j], I[i]]), PackedColorArray([deep, deep, none, none]))
	if say_t > 0:
		var k := clampf(say_t * 1.5, 0, 1)
		words(title, Vector2(0, size.y * 0.24), say_a.to_upper(), 44, Color(0.96, 0.90, 0.82, k), HORIZONTAL_ALIGNMENT_CENTER, size.x)
		words(font, Vector2(0, size.y * 0.24 + 38), say_b, 27, Color(0.86, 0.78, 0.70, k), HORIZONTAL_ALIGNMENT_CENTER, size.x)
