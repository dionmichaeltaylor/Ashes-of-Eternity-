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
var pics := {}
var gem_t := 0.0
func make(game: Node3D) -> Hud:
	g = game
	font = load("res://art/body.woff2")
	title = load("res://art/title.woff2")
	for n in ["medal", "bar", "i_hit", "i_fire", "i_blood", "i_earth", "i_storm", "i_stars", "i_step", "i_face"]:
		var path := "res://art/ui_%s.png" % n
		pics[n] = load(path) if ResourceLoader.exists(path) else null
	pics.noise = load("res://art/noise.png")
	pics.spark = load("res://art/spark.png")
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	return self
func reset_inputs() -> void:
	held.clear()
	stick_id = -1
	stick = Vector2.ZERO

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
	return [["hit", c, 64.0], ["great", c + Vector2(-142, 14), 52.0], ["step", c + Vector2(-100, -108), 41.0], ["gem", c + Vector2(22, -132), 37.0]]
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
			if g.ui_blocks_touch(e.position):
				return
			if g.campaign and g.hub_contact != "" and contact_button().has_point(e.position):
				g.interact_contact()
				return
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
			if held.get(e.index, "") == "great":
				g.player.release()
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
	elif e is InputEventJoypadButton and not e.pressed:
		if e.button_index == JOY_BUTTON_X:
			g.player.release()
	elif e is InputEventJoypadButton:
		touch = false
		if e.button_index == JOY_BUTTON_LEFT_SHOULDER and g.campaign:
			g.interact_contact()
		elif e.button_index == JOY_BUTTON_X:
			press("great")
		elif e.button_index in [JOY_BUTTON_Y, JOY_BUTTON_DPAD_RIGHT]:
			press("gem")
		elif e.button_index == JOY_BUTTON_DPAD_LEFT:
			g.player.choose(g.player.el - 1)
			gem_t = 1.6
		elif e.button_index in [JOY_BUTTON_A, JOY_BUTTON_B]:
			press("step")
	elif e is InputEventKey and not e.pressed:
		if e.keycode == KEY_Q:
			g.player.release()
	elif e is InputEventKey and not e.echo:
		touch = false
		if e.keycode == KEY_R and g.campaign:
			g.interact_contact()
		elif e.keycode == KEY_Q:
			press("great")
		elif e.keycode == KEY_E:
			press("gem")
		elif e.keycode >= KEY_1 and e.keycode <= KEY_5:
			g.player.choose(e.keycode - KEY_1)
			gem_t = 1.6
		elif e.keycode == KEY_SPACE:
			press("step")
func press(b: String) -> void:
	if b == "hit":
		g.player.attack()
	elif b == "great":
		g.player.hold()
	elif b == "gem":
		g.player.choose(g.player.el + 1)
		gem_t = 1.6
	else:
		g.player.step()
func holding() -> bool:
	return held.values().has("hit") or Input.is_joy_button_pressed(0, JOY_BUTTON_RIGHT_SHOULDER) or Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT) > 0.4 or (not g.ui_blocks_attack() and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)) or Input.is_key_pressed(KEY_F)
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
	gem_t -= dt
	if g.mode == "play":
		hp_show = lerpf(hp_show, g.player.hp / g.player.max_hp, minf(1, dt * 7))
		queue_redraw()
## An iron medallion with a picture set into it.
func medal(c: Vector2, r: float, pic: String, cd := 0.0, down := false, tint := Color.WHITE) -> void:
	var k := 0.94 if down else 1.0
	r *= k
	draw_circle(c + Vector2(0, 3), r * 1.10, Color(0, 0, 0, 0.35), true, -1, true)
	draw_circle(c, r, Color(0.020, 0.017, 0.022, 0.92), true, -1, true)
	if pic != "" and pics.get(pic) is Texture2D:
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
	words(font, Vector2(a.position.x, a.position.y + 42), "%d slain" % g.kills, 25, Color(0.93, 0.88, 0.80), HORIZONTAL_ALIGNMENT_RIGHT, a.size.x - 28)
	if g.campaign:
		draw_siege(a)
	for e: Enemy in g.enemies:
		if e.alive and e.bar > 0 and e.hp > 0:
			var q: Vector2 = g.cam.unproject_position(e.position + Vector3(0, e.k.tall * e.big + 0.35, 0))
			var w := 70.0 if e.k.has("slam") else 44.0
			draw_rect(Rect2(q - Vector2(w / 2 + 1, 1), Vector2(w + 2, 6)), Color(0, 0, 0, 0.7))
			draw_rect(Rect2(q - Vector2(w / 2, 0), Vector2(w * e.hp / e.max_hp, 4)), Color(0.72, 0.11, 0.13))
			if e.kind == "AshenHollow":
				words(font, q + Vector2(-65, -9), "Ashen Hollow", 15, Color(0.91, 0.84, 0.76), HORIZONTAL_ALIGNMENT_CENTER, 130)
	if touch:
		var c := stick_at if stick_id >= 0 else home()
		draw_circle(c, 74, Color(0, 0, 0, 0.22), true, -1, true)
		draw_arc(c, 74, 0, TAU, 60, Color(1, 0.92, 0.85, 0.30 if stick_id >= 0 else 0.18), 2.0, true)
		draw_circle(c + stick * 60, 30, Color(0.80, 0.76, 0.76, 0.42 if stick_id >= 0 else 0.22), true, -1, true)
		for b in buttons():
			var on: bool = held.values().has(b[0])
			match b[0]:
				"hit": medal(b[1], b[2], "i_hit", 0.0, on)
				"great":
					medal(b[1], b[2], ["i_fire", "i_blood", "i_earth", "i_storm", "i_stars"][P.el], P.meteor_cd / 1.6, on, Color(0.5, 0.5, 0.5) if P.mana < 25 else Color.WHITE)
					if P.charging:
						draw_arc(b[1], b[2] * 1.02, -PI / 2, -PI / 2 + TAU * P.charge, 48, Color(Magic.TINT[P.el].lightened(0.3), 0.95), 4.0, true)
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
	if P.flash > 0 or P.hp < P.max_hp * 0.3:
		var k := maxf(P.flash * 0.35, 0.16 if P.hp < P.max_hp * 0.3 else 0.0)
		if g.reduced_flash_enabled():
			k = maxf(minf(P.flash * 0.10, 0.10), 0.12 if P.hp < P.max_hp * 0.3 else 0.0)
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.5, 0.0, 0.02, k))
	if say_t > 0:
		var k := clampf(say_t * 1.5, 0, 1)
		words(title, Vector2(0, size.y * 0.24), say_a.to_upper(), 44, Color(0.96, 0.90, 0.82, k), HORIZONTAL_ALIGNMENT_CENTER, size.x)
		words(font, Vector2(0, size.y * 0.24 + 38), say_b, 27, Color(0.86, 0.78, 0.70, k), HORIZONTAL_ALIGNMENT_CENTER, size.x)

func contact_button() -> Rect2:
	var a := safe_area()
	return Rect2(Vector2(a.get_center().x - 160, a.end.y - 114), Vector2(320, 60))

func draw_siege(a: Rect2) -> void:
	var q: GreyhavenSiege = g.siege
	var w := minf(420.0, a.size.x * 0.37)
	var at := Vector2(a.end.x - w - 22.0, a.position.y + 64.0)
	var ink := Color(0.9, 0.84, 0.70, 0.95)
	var amber := Color(0.82, 0.66, 0.38, 0.95)
	draw_rect(Rect2(at - Vector2(10, 18), Vector2(w + 15, 94)), Color(0.025, 0.016, 0.012, 0.80))
	draw_line(at + Vector2(-7, -15), at + Vector2(-7, 74), amber.darkened(0.3), 2, true)
	words(title, at + Vector2(0, 6), q.title().to_upper(), 21, amber)
	var objective := q.objective()
	var split := objective.find(" ", maxi(0, floori(objective.length() * 0.5) - 5))
	if objective.length() > 42 and split > 0:
		words(font, at + Vector2(0, 31), objective.left(split), 16, ink)
		words(font, at + Vector2(0, 50), objective.substr(split + 1), 16, ink)
	else:
		words(font, at + Vector2(0, 38), objective, 17, ink)
	words(font, at + Vector2(0, 70), q.counter(), 16, amber)
	if q.phase in ["travel", "reinforcing"]:
		var pt := q.location() + Vector3.UP * 1.0
		var delta: Vector3 = pt - g.player.position
		var marker: Vector2 = g.cam.unproject_position(pt)
		var middle := a.get_center()
		if g.cam.is_position_behind(pt):
			marker = middle + Vector2(delta.x, delta.z).normalized() * 1000.0
		marker.x = clampf(marker.x, a.position.x + 60.0, a.end.x - 60.0)
		marker.y = clampf(marker.y, a.position.y + 168.0, a.end.y - 185.0)
		var diamond := PackedVector2Array([marker + Vector2(0, -9), marker + Vector2(7, 0), marker + Vector2(0, 9), marker + Vector2(-7, 0), marker + Vector2(0, -9)])
		draw_polyline(diamond, amber, 2.0, true)
		words(font, marker + Vector2(-55, -18), "%dm" % int(Vector2(delta.x, delta.z).length()), 17, ink, HORIZONTAL_ALIGNMENT_CENTER, 110.0)
	elif q.phase == "liberated":
		for id in g.hub_points:
			var point: Vector3 = g.hub_points[id]
			if point.distance_to(g.player.position) < 12.0 and not g.cam.is_position_behind(point):
				var screen: Vector2 = g.cam.unproject_position(point + Vector3.UP * 1.5)
				words(font, screen + Vector2(-86, 0), str(id).capitalize(), 18, ink, HORIZONTAL_ALIGNMENT_CENTER, 172.0)
		if g.hub_contact != "":
			var rect := contact_button()
			draw_rect(rect, Color(0.04, 0.026, 0.014, 0.92))
			draw_rect(rect, amber.darkened(0.25), false, 1.5)
			words(font, rect.position + Vector2(0, 25), "Speak to " + g.hub_contact.capitalize(), 22, ink, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x)
			words(font, rect.position + Vector2(0, 47), "Tap  ·  R  ·  LB", 16, amber, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x)
