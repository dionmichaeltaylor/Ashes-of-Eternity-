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
var joy_basic_device := -1
var hotbar := ControllerHotbar.new()
var say_t := 0.0
var say_a := ""
var say_b := ""
var say_kind := "status"
var hp_show := 1.0
var pics := {}
var gem_t := 0.0
var tracker_cache: Dictionary = {}
var tracker_cache_key: Array = []
func make(game: Node3D) -> Hud:
	g = game
	font = load("res://art/body.woff2")
	title = load("res://art/grenze_gotisch_semibold.ttf")
	for n in ["medal", "bar", "i_hit", "i_fire", "i_blood", "i_earth", "i_storm", "i_stars", "i_step", "i_face", "i_vessel", "i_vessel_hero_r7", "i_vessel_female"]:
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
	# A new input source must not inherit a held action from the old pad.
	clear_controller_inputs()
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
	clear_controller_inputs()
	touch = true
	input_mode = "touch"
	queue_redraw()

func activate_keyboard() -> void:
	clear_controller_inputs()
	touch = false
	input_mode = "keyboard"
	queue_redraw()

func joy_connection_changed(device: int, connected: bool) -> void:
	if connected:
		activate_controller(device)
	else:
		if joy_basic_device == device:
			joy_basic_device = -1
		if joy_charge_device == device:
			if controller_menu_captured():
				cancel_controller_for_menu()
			else:
				joy_charge_device = -1
				if is_instance_valid(g.player):
					g.player.release()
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

# Optional integration hook owned by the separate controller-menu review.
# Keep this independent of the menu script so either isolated branch works.
func controller_menu_captured() -> bool:
	return g.has_method("controller_ui_captures") and bool(g.call("controller_ui_captures"))

func cancel_controller_for_menu() -> void:
	joy_basic_device = -1
	if joy_charge_device >= 0:
		joy_charge_device = -1
		if is_instance_valid(g.player) and g.player.charging:
			# Opening a menu is not a release/cast. Do not cancel unrelated
			# already-released animation events or touch/keyboard charge.
			g.player.charging = false
			g.player.charge = 0.0
			g.player.pending_action.clear()

func clear_controller_inputs() -> void:
	if controller_menu_captured():
		cancel_controller_for_menu()
		return
	joy_basic_device = -1
	if joy_charge_device >= 0:
		# Match the existing release-on-disconnect rule. Clear first so a late
		# release from the previous device cannot cast again.
		joy_charge_device = -1
		if is_instance_valid(g.player):
			g.player.release()

func controller_basic_held() -> bool:
	return controller_visible() and not controller_menu_captured() and joy_basic_device >= 0 and joy_basic_device == joy_device

func reset_inputs() -> void:
	joy_charge_device = -1
	joy_basic_device = -1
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
## Ordinary quest events only highlight the persistent corner tracker. Explicit
## resident dialogue and death notices use its small inline status area too.
func say(a: String, b := "", t := 2.6, kind := "status") -> void:
	say_a = a
	say_b = b
	say_kind = kind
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
	if (e is InputEventJoypadButton or e is InputEventJoypadMotion) and controller_menu_captured():
		cancel_controller_for_menu()
		return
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
		if e.button_index == JOY_BUTTON_A and e.device == joy_basic_device:
			joy_basic_device = -1
		elif e.button_index == JOY_BUTTON_X and e.device == joy_charge_device:
			joy_charge_device = -1
			g.player.release()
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
		elif e.button_index == JOY_BUTTON_A:
			# South face button: a tap starts attack immediately; hold uses the
			# existing combat cadence. A repeat event is not a second tap.
			if joy_basic_device != e.device:
				joy_basic_device = e.device
				press("hit")
		elif e.button_index == JOY_BUTTON_B:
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
	return held.values().has("hit") or controller_basic_held() or (not g.ui_blocks_attack() and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)) or Input.is_key_pressed(KEY_F)
func move() -> Vector2:
	if stick_id >= 0:
		return stick if stick.length() > 0.12 else Vector2.ZERO
	var v := Vector2.ZERO
	if controller_visible() and not controller_menu_captured() and joy_device >= 0:
		v = Vector2(Input.get_joy_axis(joy_device, JOY_AXIS_LEFT_X), Input.get_joy_axis(joy_device, JOY_AXIS_LEFT_Y))
	if v.length() > 0.18:
		return v.limit_length(1.0)
	var k := func(a: Key, b: Key) -> float: return (1.0 if Input.is_key_pressed(b) else 0.0) - (1.0 if Input.is_key_pressed(a) else 0.0)
	return Vector2(k.call(KEY_A, KEY_D), k.call(KEY_W, KEY_S)).limit_length(1.0)
func _process(dt: float) -> void:
	# An ordinary status update never interrupts combat, pauses a panel, or
	# queues a banner to be replayed after the player closes a menu.
	say_t = maxf(0.0, say_t - dt)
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
	medal(o, 46.0, P.equipped_portrait_path().get_file().get_basename().trim_prefix("ui_"))
	if g.campaign:
		draw_siege(a)
	else:
		draw_diagnostic_status(a)
	for e: Enemy in g.enemies:
		if e.alive and e.bar > 0 and e.hp > 0:
			var q: Vector2 = g.cam.unproject_position(e.position + Vector3(0, e.k.tall * e.big + 0.35, 0))
			var w := 70.0 if e.k.has("slam") else 44.0
			draw_rect(Rect2(q - Vector2(w / 2 + 1, 1), Vector2(w + 2, 6)), Color(0, 0, 0, 0.7))
			draw_rect(Rect2(q - Vector2(w / 2, 0), Vector2(w * e.hp / e.max_hp, 4)), Color(0.72, 0.11, 0.13))
			if e.kind == "AshenHollow":
				words(title, q + Vector2(-65, -9), "Ashen Hollow", 19, Color("c87973"), HORIZONTAL_ALIGNMENT_CENTER, 130)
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
	if gem_t > 0 and not controller_visible():
		var k := clampf(gem_t * 2.0, 0, 1)
		var at: Vector2 = buttons()[3][1] if touch else Vector2(size.x - 150, size.y - 70)
		words(title, Vector2(size.x - 420, at.y - 58), Magic.NAMES[P.el].to_upper(), 25, Color(Magic.TINT[P.el].lightened(0.45), k), HORIZONTAL_ALIGNMENT_RIGHT, 372)
	if P.flash > 0 or P.hp < P.max_hp * 0.3:
		var k := maxf(P.flash * 0.35, 0.16 if P.hp < P.max_hp * 0.3 else 0.0)
		if g.reduced_flash_enabled():
			k = maxf(minf(P.flash * 0.10, 0.10), 0.12 if P.hp < P.max_hp * 0.3 else 0.0)
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.5, 0.0, 0.02, k))
	if controller_visible():
		hotbar.draw(self, a, P, joy_family, joy_device)

## Permanent corner layout, measured with real font metrics rather than
## guessing character counts. Deliberately not centered and not modal.
func wrap_tracker(text: String, width: float, font_px: int) -> Array[String]:
	var rows: Array[String] = []
	var line := ""
	for word in text.split(" ", false):
		var next := word if line.is_empty() else line + " " + word
		if not line.is_empty() and font.get_string_size(next, HORIZONTAL_ALIGNMENT_LEFT, -1, font_px).x > width:
			rows.append(line)
			line = word
		else:
			line = next
	if not line.is_empty():
		rows.append(line)
	return rows

func quest_tracker_layout(area: Rect2 = Rect2()) -> Dictionary:
	if area.size.x <= 0 or area.size.y <= 0:
		area = safe_area()
	var q: GreyhavenSiege = g.siege
	var active := say_t > 0.0
	var note_title := say_a if active and say_kind != "status" else ""
	var note_body := say_b if active and say_kind != "status" else ""
	var section := q.title().to_upper()
	var status := q.counter()
	var whole := "%d/%d slain" % [q.total_defeated, GreyhavenSiege.completed_enemy_count(GreyhavenSiege.STAGES.size())]
	if q.phase == "combat" or q.phase == "pending":
		whole = "%d/%d sectors  ·  " % [q.stage, GreyhavenSiege.STAGES.size()] + whole
	if q.phase == "liberated":
		whole = "Greyhaven is safe  ·  %d slain" % q.total_defeated
	var key := [area, section, q.objective(), status, whole, note_title, note_body]
	if key == tracker_cache_key and not tracker_cache.is_empty():
		return tracker_cache
	var width := clampf(area.size.x * 0.29, 200.0, 318.0)
	width = minf(width, area.size.x - 32.0)
	var left := area.end.x - width - 16.0
	var top := area.position.y + 20.0
	# A particularly narrow safe viewport should not cover the player's vitals.
	if left < area.position.x + 490.0:
		top = area.position.y + 106.0
	var inner := width - 22.0
	var section_font := 17
	while section_font > 12 and title.get_string_size(section, HORIZONTAL_ALIGNMENT_LEFT, -1, section_font).x > inner:
		section_font -= 1
	var objective_rows := wrap_tracker(q.objective(), inner, 16)
	var status_rows := wrap_tracker(status, inner, 14)
	var whole_rows := wrap_tracker(whole, inner, 13)
	var note_rows := wrap_tracker(note_body, inner, 15)
	var heading_y := top + 19.0
	var objective_y := heading_y + 23.0
	var status_y := objective_y + 18.0 * objective_rows.size() + 5.0
	var whole_y := status_y + 16.0 * status_rows.size() + 3.0
	var note_y := whole_y + 16.0 * whole_rows.size() + 9.0
	var bottom := note_y - 9.0
	if not note_title.is_empty():
		bottom = note_y + 18.0 + 17.0 * note_rows.size()
	tracker_cache_key = key
	tracker_cache = {rect = Rect2(Vector2(left, top), Vector2(width, bottom - top + 5.0)), left = left + 12.0,
		section = section, section_font = section_font, heading_y = heading_y,
		objective = objective_rows, objective_y = objective_y, status = status_rows, status_y = status_y,
		whole = whole_rows, whole_y = whole_y, note_title = note_title, note = note_rows, note_y = note_y}
	return tracker_cache

func tracker_text(f: Font, at: Vector2, text: String, px: int, colour: Color) -> void:
	draw_string_outline(f, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, 2, Color(0.015, 0.008, 0.006, colour.a * 0.8))
	draw_string(f, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, colour)

func draw_quest_tracker(area: Rect2) -> Rect2:
	var l := quest_tracker_layout(area)
	var rect: Rect2 = l.rect
	var amber := Color(0.77, 0.62, 0.37, 0.96)
	var ink := Color(0.88, 0.83, 0.74, 0.96)
	var muted := Color(0.68, 0.61, 0.50, 0.93)
	# Compact translucent charcoal; quiet antique-gold bracket. A fresh
	# status briefly warms the bracket, never flashes and never obstructs play.
	draw_rect(rect, Color(0.025, 0.018, 0.014, 0.55))
	var warm := clampf(say_t / 2.0, 0.0, 1.0) * 0.24
	draw_line(rect.position + Vector2(1, 6), Vector2(rect.position.x + 1, rect.end.y - 6), amber.darkened(0.36 - warm), 1.5, true)
	draw_line(rect.position + Vector2(1, 6), rect.position + Vector2(15, 6), amber.darkened(0.35 - warm), 1.5, true)
	tracker_text(title, Vector2(l.left, l.heading_y), l.section, l.section_font, Color("bda173"))
	for i in l.objective.size():
		tracker_text(font, Vector2(l.left, l.objective_y + 18.0 * i), l.objective[i], 16, ink)
	for i in l.status.size():
		tracker_text(font, Vector2(l.left, l.status_y + 16.0 * i), l.status[i], 14, amber)
	for i in l.whole.size():
		tracker_text(font, Vector2(l.left, l.whole_y + 16.0 * i), l.whole[i], 13, muted)
	if not l.note_title.is_empty():
		draw_line(Vector2(l.left, l.note_y - 15), Vector2(rect.end.x - 10, l.note_y - 15), amber.darkened(0.45), 1.0, true)
		tracker_text(title, Vector2(l.left, l.note_y), l.note_title, 16, Color("bac3cb") if say_kind == "dialogue" else Color("c87973"))
		for i in l.note.size():
			tracker_text(font, Vector2(l.left, l.note_y + 18 + 17.0 * i), l.note[i], 15, ink)
	return rect

func draw_diagnostic_status(a: Rect2) -> void:
	# The old crypt is only a diagnostic arena; even its status stays at the
	# upper-right edge, never a large center-screen quest title.
	var ink := Color(0.90, 0.85, 0.76, 0.94)
	var at := Vector2(a.end.x - minf(300.0, a.size.x * 0.29) - 18.0, a.position.y + 32.0)
	tracker_text(title, at, "THE CHAPEL CRYPT", 17, ink)
	tracker_text(font, at + Vector2(0, 24), "%d slain" % g.kills, 15, ink)
	if say_t > 0 and not say_a.is_empty():
		tracker_text(font, at + Vector2(0, 45), say_a, 15, Color(0.80, 0.64, 0.42, 0.96))

func contact_button() -> Rect2:
	var a := safe_area()
	var y := a.end.y - 114
	if controller_visible():
		y = ControllerHotbar.layout(a).rect.position.y - 72.0
	return Rect2(Vector2(a.get_center().x - 160, y), Vector2(320, 60))

func draw_siege(a: Rect2) -> void:
	var q: GreyhavenSiege = g.siege
	var tracker := draw_quest_tracker(a)
	var ink := Color(0.9, 0.84, 0.70, 0.95)
	var amber := Color(0.82, 0.66, 0.38, 0.95)
	if q.phase in ["travel", "reinforcing"]:
		var pt := q.location() + Vector3.UP * 1.0
		pt.y += g.ground(pt.x,pt.z)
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
		if tracker.intersects(Rect2(marker + Vector2(-55, -35), Vector2(110, 50))):
			marker.y = clampf(tracker.end.y + 40.0, marker_min, marker_max)
		var diamond := PackedVector2Array([marker + Vector2(0, -9), marker + Vector2(7, 0), marker + Vector2(0, 9), marker + Vector2(-7, 0), marker + Vector2(0, -9)])
		draw_polyline(diamond, amber, 2.0, true)
		words(font, marker + Vector2(-55, -18), "%dm" % int(Vector2(delta.x, delta.z).length()), 17, ink, HORIZONTAL_ALIGNMENT_CENTER, 110.0)
	elif q.phase == "liberated":
		for id in g.hub_points:
			var point: Vector3 = g.hub_points[id]
			if point.distance_to(g.player.position) < 12.0 and not g.cam.is_position_behind(point):
				var screen: Vector2 = g.cam.unproject_position(g.resident_label_position(String(id)))
				words(title, screen + Vector2(-86, 0), str(id).capitalize(), 20, Color("bac3cb"), HORIZONTAL_ALIGNMENT_CENTER, 172.0)
		if g.hub_contact != "":
			var rect := contact_button()
			draw_rect(rect, Color(0.04, 0.026, 0.014, 0.92))
			draw_rect(rect, amber.darkened(0.25), false, 1.5)
			words(font, rect.position + Vector2(0, 25), "Speak to " + g.hub_contact.capitalize(), 22, ink, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x)
			var binding := str(ControllerHotbar.face_labels(joy_family).left_shoulder) if controller_visible() else "Tap  ·  R  ·  LB"
			words(font, rect.position + Vector2(0, 47), binding, 16, amber, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x)
