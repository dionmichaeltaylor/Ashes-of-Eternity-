class_name CharacterSheet extends Control
## Nonmodal live character sheet. Displays runtime state rather than a mock inventory.
## No pause, invulnerability, stat changes, or damage-triggered dismissal.
const GOLD := Color(0.59, 0.46, 0.28)
const PALE_GOLD := Color(0.84, 0.71, 0.47)
const INK := Color(0.055, 0.045, 0.05, 0.97)
const IVORY := Color(0.94, 0.90, 0.83)
const MUTED := Color(0.65, 0.60, 0.54)
const BODY_FONT := preload("res://art/body.woff2")
const TITLE_FONT := preload("res://art/grenze_gotisch_semibold.ttf")
# Actual equipped appearance supplies its own portrait. A missing image remains
# a neutral empty medallion, never the wrong Knight helmet.
var portrait_cache := {}
const MEDAL := preload("res://art/ui_medal.png")
const STAFF_ICON := preload("res://art/ui_i_hit.png")
const BAR_FRAME := preload("res://art/ui_bar.png")
var g: Node3D
var opened := false
var mouse_captured := false
var owned_touches := {}
var button_rect := Rect2()
var panel_rect := Rect2()
var close_rect := Rect2()
var ui_scale := 1.0
var refresh := 0.0
var data := {}
var frame_style := StyleBoxFlat.new()
var button_style := StyleBoxFlat.new()

func make(game: Node3D) -> CharacterSheet:
	g = game
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	focus_mode = Control.FOCUS_NONE
	clip_contents = false
	frame_style.bg_color = INK
	frame_style.border_color = GOLD.darkened(0.20)
	frame_style.set_border_width_all(1)
	frame_style.set_corner_radius_all(3)
	frame_style.shadow_color = Color(0, 0, 0, 0.7)
	frame_style.shadow_size = 14
	frame_style.shadow_offset = Vector2(4, 7)
	button_style.bg_color = Color(0.085, 0.065, 0.069, 0.95)
	button_style.border_color = GOLD
	button_style.set_border_width_all(1)
	button_style.set_corner_radius_all(2)
	resized.connect(_layout)
	return self

func _ready() -> void:
	_layout()

func open_sheet(v: bool = true) -> void:
	# Explicit tab selection may switch from mastery; combat damage never calls this.
	if v and is_instance_valid(g):
		var other: Variant = _value(g, &"mastery_menu", null)
		if other is Node and is_instance_valid(other) and other.has_method("close"):
			other.call("close")
	var was_open := opened
	opened = v
	if was_open != v and g.has_method("controller_menu_changed"):
		g.controller_menu_changed(v)
	refresh = 0.0
	queue_redraw()

func set_open(v: bool) -> void:
	open_sheet(v)

func _playing() -> bool:
	return is_instance_valid(g) and String(g.get("mode")) == "play"

func _value(object: Object, key: StringName, fallback: Variant) -> Variant:
	if not is_instance_valid(object):
		return fallback
	for p in object.get_property_list():
		if p.name == key:
			var v: Variant = object.get(key)
			return v if v != null else fallback
	return fallback

## Explicit snapshot: every number comes from current game state.
## Staff/appearance are identified only if the existing runtime actually has them.
func snapshot() -> Dictionary:
	var player: Object = g.get("player") if is_instance_valid(g) else null
	if not is_instance_valid(player):
		return {}
	var hp := maxf(0.0, float(_value(player, &"hp", 0.0)))
	var max_hp := maxf(1.0, float(_value(player, &"max_hp", 1.0)))
	var power := maxf(0.0, float(_value(player, &"aether", _value(player, &"mana", 0.0))))
	var cap := maxf(1.0, float(_value(player, &"max_aether", _value(player, &"max_mana", 100.0))))
	var weapon: Variant = _value(player, &"staff", null)
	var armour: Variant = _value(player, &"mesh", null)
	var actual_weapon: String = "Staff equipped" if weapon is Node and is_instance_valid(weapon) else "No staff equipped"
	var actual_armour: String = "Appearance equipped" if armour is Node and is_instance_valid(armour) else "No appearance equipped"
	if armour is Node and is_instance_valid(armour) and player.has_method("equipped_appearance_label"):
		actual_armour = String(player.call("equipped_appearance_label"))
	return {"hp": hp, "max_hp": max_hp, "aether": power, "capacity": cap,
		"weapon": actual_weapon, "armour": actual_armour,
		"kills": maxi(0, int(_value(g, &"kills", 0))),
		"staff_cooldown": maxf(0.0, float(_value(player, &"meteor_cd", 0.0))),
		"dash_cooldown": maxf(0.0, float(_value(player, &"dash_cd", 0.0)))}

func _safe_area() -> Rect2:
	var view: Vector2 = get_viewport_rect().size
	var physical := Vector2(DisplayServer.window_get_size())
	var area := Rect2(DisplayServer.get_display_safe_area())
	if not OS.has_feature("mobile") or physical.x < 1 or physical.y < 1 or area.size.x < 1 or area.size.y < 1:
		return Rect2(Vector2.ZERO, view)
	return Rect2(area.position / physical * view, area.size / physical * view)

func _layout() -> void:
	var safe := _safe_area()
	# Deliberately below the left vitals; leaves the upper-right quest HUD,
	# bottom-left movement pad and right attack cluster alone.
	button_rect = Rect2(safe.position + Vector2(24, 125), Vector2(185, 48))
	var available := Vector2(safe.size.x * 0.48 - 40, safe.size.y - 355)
	ui_scale = clampf(minf(available.x / 454.0, available.y / 404.0), 0.45, 1.0)
	panel_rect = Rect2(safe.position + Vector2(24, 181), Vector2(454, 404) * ui_scale)
	close_rect = Rect2(panel_rect.position + Vector2(402, 9) * ui_scale, Vector2(44, 44) * ui_scale)
	queue_redraw()

## Public guards for the game's global-input HUD.
func blocks_touch(at: Vector2) -> bool:
	if not _playing():
		return false
	return button_rect.has_point(at) or (opened and panel_rect.has_point(at))

func blocks_mouse_attack() -> bool:
	return mouse_captured

func _click(at: Vector2) -> void:
	if button_rect.has_point(at):
		open_sheet(not opened)
	elif opened and close_rect.has_point(at):
		open_sheet(false)

## Consume only events that belong to this sheet. All other input, world
## simulation and combat timing continue unchanged.
func consume_input(event: InputEvent) -> bool:
	if not _playing():
		return false
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_I:
		open_sheet(not opened)
		return true
	if event is InputEventJoypadButton:
		if event.pressed and event.button_index == JOY_BUTTON_BACK:
			open_sheet(not opened)
			return true
		if opened:
			if event.pressed and event.button_index == JOY_BUTTON_B:
				open_sheet(false)
			return true
	if opened and event is InputEventJoypadMotion:
		return true
	if event is InputEventScreenTouch:
		if event.pressed:
			if not blocks_touch(event.position):
				return false
			owned_touches[event.index] = true
			_click(event.position)
			return true
		if owned_touches.has(event.index):
			owned_touches.erase(event.index)
			return true
	elif event is InputEventScreenDrag:
		return owned_touches.has(event.index)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed and blocks_touch(event.position):
			mouse_captured = true
			_click(event.position)
			return true
		elif not event.pressed and mouse_captured:
			mouse_captured = false
			return true
	elif event is InputEventMouseMotion:
		return mouse_captured
	return false

func _input(event: InputEvent) -> void:
	if consume_input(event):
		# Panel-owned input may be consumed before the independent HUD sees it.
		# It still counts as intentional device selection, not combat input.
		var hud: Variant = _value(g, &"hud", null)
		if is_instance_valid(hud):
			if event is InputEventJoypadButton and event.pressed and hud.has_method("activate_controller"):
				hud.call("activate_controller", event.device)
			elif event is InputEventScreenTouch and event.pressed and hud.has_method("activate_touch"):
				hud.call("activate_touch")
		get_viewport().set_input_as_handled()

func _process(dt: float) -> void:
	# Drawing at 12 Hz is plenty for a static information surface.
	# The actual player and mob animation/gameplay rates are unaffected.
	if not _playing():
		mouse_captured = false
		owned_touches.clear()
	refresh -= dt
	if refresh <= 0.0:
		refresh = 1.0 / 12.0
		if opened and _playing():
			data = snapshot()
		queue_redraw()

func _text(f: Font, pos: Vector2, s: String, size_px: int, c: Color, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0) -> void:
	draw_string(f, pos, s, align, width, size_px, c)

func _rule(y: float) -> void:
	draw_line(Vector2(22, y), Vector2(432, y), GOLD.darkened(0.4), 1.0, true)
	draw_line(Vector2(22, y + 2), Vector2(432, y + 2), Color(0.02, 0.018, 0.022, 0.8), 1.0)

func _portrait() -> Texture2D:
	var player: Variant = g.get("player") if is_instance_valid(g) else null
	if not is_instance_valid(player) or not player.has_method("equipped_portrait_path"):
		return null
	var path: String = player.call("equipped_portrait_path")
	if not portrait_cache.has(path):
		portrait_cache[path] = load(path) if ResourceLoader.exists(path) else null
	return portrait_cache[path]

func _gem(at: Vector2, r: float, tex: Texture2D) -> void:
	draw_circle(at, r * 0.90, Color(0.025, 0.02, 0.025, 1), true, -1.0, true)
	if is_instance_valid(tex):
		draw_texture_rect(tex, Rect2(at - Vector2.ONE * r * 0.85, Vector2.ONE * r * 1.70), false)
	draw_texture_rect(MEDAL, Rect2(at - Vector2.ONE * r * 1.20, Vector2.ONE * r * 2.40), false, Color(0.9, 0.84, 0.73))

func _bar(y: float, word: String, amount: float, maximum: float, color: Color) -> void:
	_text(BODY_FONT, Vector2(25, y), word, 21, IVORY)
	_text(BODY_FONT, Vector2(200, y), "%d / %d" % [roundi(amount), roundi(maximum)], 19, PALE_GOLD, HORIZONTAL_ALIGNMENT_RIGHT, 228)
	var outer := Rect2(24, y + 6, 408, 33)
	draw_rect(Rect2(outer.position + Vector2(22, 10), Vector2(364, 12)), Color(0.025, 0.017, 0.02))
	var w := 364 * clampf(amount / maxf(1.0, maximum), 0.0, 1.0)
	draw_rect(Rect2(outer.position + Vector2(22, 10), Vector2(w, 12)), color)
	draw_rect(Rect2(outer.position + Vector2(22, 10), Vector2(w, 3)), color.lightened(0.25))
	draw_texture_rect(BAR_FRAME, outer, false, Color(0.8, 0.75, 0.64))

func _ready_word(seconds: float) -> String:
	return "Ready" if seconds <= 0.03 else "%.1fs" % seconds

func _draw() -> void:
	if not _playing():
		return
	# The button stays available even in combat, without pausing it.
	draw_style_box(button_style, button_rect)
	_gem(button_rect.position + Vector2(23, 24), 16, _portrait())
	if "hud" in g and is_instance_valid(g.hud) and g.hud.controller_visible():
		var back_label := ControllerHotbar.back_label_for(g.hud.joy_family, Input.get_joy_name(g.hud.joy_device))
		_text(BODY_FONT, button_rect.position + Vector2(47, 21), "CHARACTER", 18, IVORY)
		_text(BODY_FONT, button_rect.position + Vector2(47, 38), back_label, 14, PALE_GOLD)
	else:
		_text(BODY_FONT, button_rect.position + Vector2(47, 32), "CHARACTER", 19, IVORY)
	if not opened:
		return
	draw_set_transform(panel_rect.position, 0.0, Vector2.ONE * ui_scale)
	draw_style_box(frame_style, Rect2(0, 0, 454, 404))
	draw_rect(Rect2(6, 6, 442, 392), GOLD.darkened(0.5), false, 1.0)
	_gem(Vector2(53, 48), 32, _portrait())
	_text(TITLE_FONT, Vector2(99, 47), "THE VESSEL", 29, Color("bac3cb"))
	_text(BODY_FONT, Vector2(100, 72), "CHARACTER  /  FIELD RECORD", 16, PALE_GOLD)
	draw_style_box(button_style, Rect2(402, 9, 44, 44))
	var close_word := "×"
	if "hud" in g and is_instance_valid(g.hud) and g.hud.controller_visible():
		close_word = "○" if g.hud.joy_family == "playstation" else "A" if g.hud.joy_family == "nintendo" else "B" if g.hud.joy_family == "xbox" else "East"
	_text(BODY_FONT, Vector2(403, 41), close_word, 19 if close_word == "East" else 29, IVORY, HORIZONTAL_ALIGNMENT_CENTER, 42)
	_rule(87)
	if data.is_empty():
		_text(BODY_FONT, Vector2(26, 124), "Waiting for the Vessel...", 20, MUTED)
	else:
		_bar(113, "HEALTH", data.hp, data.max_hp, Color(0.53, 0.065, 0.09))
		_bar(164, "AETHER", data.aether, data.capacity, Color(0.25, 0.15, 0.45))
		_rule(205)
		_text(TITLE_FONT, Vector2(24, 232), "EQUIPPED", 22, PALE_GOLD)
		_gem(Vector2(45, 263), 18, STAFF_ICON)
		_text(BODY_FONT, Vector2(77, 260), data.weapon, 22, IVORY)
		_text(BODY_FONT, Vector2(78, 283), "Main hand  ·  " + _ready_word(data.staff_cooldown), 16, MUTED)
		_gem(Vector2(45, 312), 18, _portrait())
		_text(BODY_FONT, Vector2(77, 309), data.armour, 20, IVORY)
		_text(BODY_FONT, Vector2(78, 330), "Current appearance  ·  No changes applied", 15, MUTED)
		_rule(345)
		_text(BODY_FONT, Vector2(24, 367), "Slain: %d" % data.kills, 18, IVORY)
		_text(BODY_FONT, Vector2(200, 367), "Evade: " + _ready_word(data.dash_cooldown), 18, IVORY, HORIZONTAL_ALIGNMENT_RIGHT, 228)
		_text(BODY_FONT, Vector2(22, 388), "COMBAT REMAINS ACTIVE  ·  I / VIEW TO CLOSE", 14, PALE_GOLD)
	draw_set_transform(Vector2.ZERO)
