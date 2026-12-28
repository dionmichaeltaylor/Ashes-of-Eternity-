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
var input_mode := "touch"
var joy_device := -1
var joy_family := "standard"
var joy_charge_device := -1
var hotbar := ControllerHotbar.new()
var say_t := 0.0
var say_a := ""
var say_b := ""
var hp_show := 1.0
var pics := {}
var gem_t := 0.0
var announcement_cache: Dictionary = {}
var announcement_cache_key: Array = []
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
	Input.joy_connection_changed.connect(joy_connection_changed)
	var pads := Input.get_connected_joypads()
	if not pads.is_empty():
		activate_controller(pads[0])
	return self
# Detect recognized standardized input events, not polling noise or a guessed
# controller model. Connection selects the controller; real touch restores touch.
func activate_controller(device: int) -> void:
	if device < 0 or (controller_visible() and joy_device == device):
		return
	if touch:
		if held.values().has("great") and is_instance_valid(g.player):
			g.player.release()
		reset_inputs()
	touch = false
	input_mode = "controller"
	joy_device = device
	joy_family = ControllerHotbar.family_for(Input.get_joy_name(device))
	queue_redraw()

func activate_touch() -> void:
	touch = true
	input_mode = "touch"
	queue_redraw()

func activate_keyboard() -> void:
	touch = false
	input_mode = "keyboard"
	queue_redraw()

func joy_connection_changed(device: int, connected: bool) -> void:
	if connected:
		activate_controller(device)
	else:
		if joy_charge_device == device and is_instance_valid(g.player):
			g.player.release()
			joy_charge_device = -1
		if device != joy_device:
			return
		joy_device = -1
		for other in Input.get_connected_joypads():
			if other != device:
				activate_controller(other)
				return
		if input_mode == "controller":
			activate_touch()

func controller_visible() -> bool:
	return input_mode == "controller" and not touch

func reset_inputs() -> void:
	joy_charge_device = -1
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
	# Standardized axes: ignore dead zone noise, trigger and left-stick intent.
	if e is InputEventJoypadButton and e.pressed:
		activate_controller(e.device)
	elif e is InputEventJoypadMotion:
		var is_trigger: bool = e.axis in [JOY_AXIS_TRIGGER_LEFT, JOY_AXIS_TRIGGER_RIGHT]
		if (e.axis_value > 0.4 if is_trigger else absf(e.axis_value) > 0.25):
			activate_controller(e.device)
	elif e is InputEventScreenTouch and e.pressed:
		activate_touch()
	elif e is InputEventScreenDrag:
		activate_touch()
	elif e is InputEventKey and e.pressed and not e.echo:
		activate_keyboard()
	if g.mode != "play":
		return
	if e is InputEventScreenTouch:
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
		if e.button_index == JOY_BUTTON_X and e.device == joy_charge_device:
			g.player.release()
			joy_charge_device = -1
	elif e is InputEventJoypadButton:
		if e.button_index == JOY_BUTTON_LEFT_SHOULDER and g.campaign:
			g.interact_contact()
		elif e.button_index == JOY_BUTTON_X:
			joy_charge_device = e.device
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
	return held.values().has("hit") or (joy_device >= 0 and (Input.is_joy_button_pressed(joy_device, JOY_BUTTON_RIGHT_SHOULDER) or Input.get_joy_axis(joy_device, JOY_AXIS_TRIGGER_RIGHT) > 0.4)) or (not g.ui_blocks_attack() and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)) or Input.is_key_pressed(KEY_F)
func move() -> Vector2:
	if stick_id >= 0:
		return stick if stick.length() > 0.12 else Vector2.ZERO
	var v := Vector2.ZERO
	if joy_device >= 0:
		v = Vector2(Input.get_joy_axis(joy_device, JOY_AXIS_LEFT_X), Input.get_joy_axis(joy_device, JOY_AXIS_LEFT_Y))
	if v.length() > 0.18:
		return v.limit_length(1.0)
	var k := func(a: Key, b: Key) -> float: return (1.0 if Input.is_key_pressed(b) else 0.0) - (1.0 if Input.is_key_pressed(a) else 0.0)
	return Vector2(k.call(KEY_A, KEY_D), k.call(KEY_W, KEY_S)).limit_length(1.0)
func _process(dt: float) -> void:
	# Keep the latest quest announcement ready while an explicit nonmodal
	# panel owns the display. The world and combat never stop or close panels.
	if not announcement_blocked():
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
	if controller_visible():
		hotbar.draw(self, a, P, joy_family, joy_device)
	if gem_t > 0 and not controller_visible():
		var k := clampf(gem_t * 2.0, 0, 1)
		var at: Vector2 = buttons()[3][1] if touch else Vector2(size.x - 150, size.y - 70)
		words(title, Vector2(size.x - 420, at.y - 58), Magic.NAMES[P.el].to_upper(), 25, Color(Magic.TINT[P.el].lightened(0.45), k), HORIZONTAL_ALIGNMENT_RIGHT, 372)
	if P.flash > 0 or P.hp < P.max_hp * 0.3:
		var k := maxf(P.flash * 0.35, 0.16 if P.hp < P.max_hp * 0.3 else 0.0)
		if g.reduced_flash_enabled():
			k = maxf(minf(P.flash * 0.10, 0.10), 0.12 if P.hp < P.max_hp * 0.3 else 0.0)
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.5, 0.0, 0.02, k))
	if announcement_visible():
		var k := clampf(say_t * 1.5, 0, 1)
		var layout := announcement_layout(a)
		words(title, Vector2(layout.left, layout.title_y), say_a.to_upper(), layout.title_font, Color(0.96, 0.90, 0.82, k), HORIZONTAL_ALIGNMENT_CENTER, layout.width)
		if not say_b.is_empty():
			words(font, Vector2(layout.left, layout.detail_y), say_b, layout.detail_font, Color(0.86, 0.78, 0.70, k), HORIZONTAL_ALIGNMENT_CENTER, layout.width)

func announcement_blocked() -> bool:
	if not is_instance_valid(g):
		return false
	return (is_instance_valid(g.character_sheet) and g.character_sheet.opened) or (is_instance_valid(g.mastery_menu) and g.mastery_menu.is_open())

func announcement_visible() -> bool:
	return say_t > 0.0 and not announcement_blocked()

## Layout is expressed in the same physical-safe-area coordinates as input
## controls. The measured glyph rectangle (including outline) starts below
## the actual Character/Mastery buttons; no fixed percentage can cover them.
func announcement_layout(area: Rect2 = Rect2()) -> Dictionary:
	if area.size.x <= 0 or area.size.y <= 0:
		area = safe_area()
	# Both panel buttons end at app-safe y+176. Keep an explicit margin plus
	# glyph outline, not just their text baselines, free of announcements.
	var control_bottom := area.position.y + 176.0
	if area == safe_area() and is_instance_valid(g):
		if is_instance_valid(g.character_sheet):
			control_bottom = maxf(control_bottom, g.character_sheet.button_rect.end.y)
		if is_instance_valid(g.mastery_menu) and is_instance_valid(g.mastery_menu.open_button):
			control_bottom = maxf(control_bottom, g.mastery_menu.open_button.get_global_rect().end.y)
	# Letter measurement can be expensive at 60 FPS. Reuse exact metrics
	# until the text, safe area or panel button geometry actually changes.
	var key := [say_a, say_b, area, control_bottom]
	if key == announcement_cache_key and not announcement_cache.is_empty():
		return announcement_cache
	var width := maxf(1.0, area.size.x - 64.0)
	var title_size := 40
	var detail_size := 24
	var heading := say_a.to_upper()
	while title_size > 22 and title.get_string_size(heading, HORIZONTAL_ALIGNMENT_LEFT, -1, title_size).x > width - 16:
		title_size -= 2
	while detail_size > 14 and font.get_string_size(say_b, HORIZONTAL_ALIGNMENT_LEFT, -1, detail_size).x > width - 16:
		detail_size -= 2
	var top := maxf(area.position.y + area.size.y * 0.255, control_bottom + 22.0)
	var first_y := top + title.get_ascent(title_size)
	var second_y := first_y + title.get_descent(title_size) + 8.0 + font.get_ascent(detail_size)
	var bottom := second_y + font.get_descent(detail_size) + 7.0 if not say_b.is_empty() else first_y + title.get_descent(title_size) + 7.0
	var measured := maxf(title.get_string_size(heading, HORIZONTAL_ALIGNMENT_LEFT, -1, title_size).x, font.get_string_size(say_b, HORIZONTAL_ALIGNMENT_LEFT, -1, detail_size).x)
	var content_width := minf(width, measured + 18.0)
	announcement_cache_key = key
	announcement_cache = {left = area.position.x + 32.0, width = width, title_y = first_y, detail_y = second_y,
		title_font = title_size, detail_font = detail_size,
		rect = Rect2(Vector2(area.get_center().x - content_width * 0.5, top - 7.0), Vector2(content_width, bottom - top + 7.0))}
	return announcement_cache

func contact_button() -> Rect2:
	var a := safe_area()
	var y := a.end.y - 114
	if controller_visible():
		y = ControllerHotbar.layout(a).rect.position.y - 72.0
	return Rect2(Vector2(a.get_center().x - 160, y), Vector2(320, 60))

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
		# Keep the diamond and distance label below the persistent top buttons
		# and above the joystick/attack medallions on touch displays.
		var marker_min := a.position.y + 216.0
		var marker_max := maxf(marker_min, a.end.y - (305.0 if touch else 185.0))
		if controller_visible():
			marker_max = maxf(marker_min, ControllerHotbar.layout(a).rect.position.y - 45.0)
		marker.y = clampf(marker.y, marker_min, marker_max)
		if announcement_visible():
			var banner: Rect2 = announcement_layout(a).rect
			if banner.intersects(Rect2(marker + Vector2(-55, -35), Vector2(110, 50))):
				marker.y = clampf(banner.end.y + 40.0, marker_min, marker_max)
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
			var binding := str(ControllerHotbar.face_labels(joy_family).left_shoulder) if controller_visible() else "Tap  ·  R  ·  LB"
			words(font, rect.position + Vector2(0, 47), binding, 16, amber, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x)
