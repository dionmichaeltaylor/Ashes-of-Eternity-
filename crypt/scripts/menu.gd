class_name Menu extends Control
## The start menu: the painting in layers, so the fires burn, the plates drift and the void breathes. Sizes are in the painting's own pixels.
const ART := Vector2(1672, 941)
var g: Node3D
var back := ColorRect.new()
var mat := ShaderMaterial.new()
var front := ColorRect.new()
var fmat := ShaderMaterial.new()
var logo := TextureRect.new()
var lmat := ShaderMaterial.new()
var sub := Label.new()
var shards := Control.new()
var data: Dictionary
var strip: Texture2D
var box := Control.new()
var page := ""
var fade := 0.0
var out := false
var start := 0
var t := 0.0
var s := 1.0       # screen pixels per painting pixel
var bx := 0.0      # how far the background and the knight are moved left to fit
var kx := 0.0
var beat := 0.0
var nav := ControllerMenuNav.new()
var pad_hint := Label.new()
var creator_container: SubViewportContainer
var creator_stage: Node3D
var prior_root_disable_3d := false
var title_touches := {}
func make(game: Node3D) -> Menu:
	g = game
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	data = JSON.parse_string(FileAccess.get_file_as_string("res://art/menu.json"))
	strip = load("res://art/menu_shards.png")
	mat.shader = load("res://shaders/menu.gdshader")
	mat.set_shader_parameter("back", load("res://art/menu_back.png"))
	mat.set_shader_parameter("knight", load("res://art/menu_knight.png"))
	fmat.shader = load("res://shaders/menu_front.gdshader")
	lmat.shader = load("res://shaders/logo_r2.gdshader")
	# Owner-reviewed R2 letters retain their exact alpha silhouette. The old
	# logo's tentacle sway mask is deliberately not applied to the new art.
	for m in [mat, fmat]:
		m.set_shader_parameter("noise_tex", load("res://art/noise.png"))
	back.material = mat
	front.material = fmat
	front.mouse_filter = Control.MOUSE_FILTER_IGNORE
	logo.texture = load("res://art/logo_r2.png")
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.material = lmat
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shards.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shards.draw.connect(draw_shards)
	sub.text = "T H E   F O R S A K E N   V A L L E Y"
	sub.add_theme_font_override("font", load("res://art/body.woff2"))
	sub.add_theme_color_override("font_color", Color(0.80, 0.76, 0.73))
	sub.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	for c in [back, shards, front, sub, logo, box]:
		add_child(c)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pad_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pad_hint.add_theme_font_override("font", load("res://art/body.woff2"))
	pad_hint.add_theme_color_override("font_color", Color("d3c0a2"))
	pad_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(pad_hint)
	return self
func _ready() -> void:
	resized.connect(place)
	place()
func place() -> void:
	s = maxf(maxf(size.y / ART.y, size.x / ART.x), 0.05)
	var lack := maxf(0.0, ART.x - size.x / s)
	bx = lack * 0.24
	kx = lack * 0.73
	for c in [back, front, shards]:
		c.position = Vector2.ZERO
		c.size = size
	for m in [mat, fmat]:
		m.set_shader_parameter("size", size)
		m.set_shader_parameter("scale", s)
		m.set_shader_parameter("shift", Vector2(bx, kx))
	logo.position = Vector2(146 - bx, 4) * s
	logo.size = Vector2(590, 370) * s
	sub.position = Vector2(146 - bx, 378) * s
	sub.size = Vector2(590, 34) * s
	sub.add_theme_font_size_override("font_size", int(17 * s))
	pad_hint.position = Vector2(0, size.y - 36)
	pad_hint.size = Vector2(size.x, 30)
	pad_hint.add_theme_font_size_override("font_size", maxi(15, int(20 * s)))
	if page == "creator":
		return
	if page == "sound":
		sound_settings()
	else:
		settings(page == "settings")
## Shows the settings, or the first page.
func settings(on: bool) -> void:
	var previous := page
	var focus_index := old_focus_index()
	page = "settings" if on else "first"
	for c in box.get_children():
		box.remove_child(c)
		c.queue_free()
	var y := 424.0
	if on:
		y = plate(g.quality_name(), y, true, func(): g.next_quality(); settings(true))
		y = plate("Camera Shake: " + ("On" if g.shaking else "Off"), y, false, func(): g.shaking = not g.shaking; g.save.shake = g.shaking; g.write_save(); settings(true))
		y = plate("Gore: " + ("On" if g.save.get("gore", true) else "Off"), y, false, func(): g.save.gore = not g.save.get("gore", true); g.write_save(); settings(true))
		y = plate("Reduced flashes: " + ("On" if g.save.get("reduced_flash", false) else "Off"), y, false, func(): g.save.reduced_flash = not g.save.get("reduced_flash", false); g.write_save(); settings(true))
		y = plate("Sound settings", y, false, func(): sound_settings())
		y = plate("Back", y, false, func(): settings(false))
	else:
		var progress: Variant = g.save.get("greyhaven", null)
		var can_continue: bool = progress is Dictionary and progress.get("schema", 0) == GreyhavenSiege.SCHEMA
		var cp := GreyhavenSiege.valid_checkpoint(progress)
		if can_continue:
			y = plate("Continue", y, true, func(): go(cp + 1))
		y = plate("New Game", y, not can_continue, func(): open_creator())
		y = plate("Settings", y, false, func(): settings(true))
		var review := Label.new()
		review.text = "Combat preview · spell access unlocked for review"
		review.position = Vector2(146 - bx, y + 15.0) * s
		review.size = Vector2(590.0, 26.0) * s
		review.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		review.add_theme_font_override("font",load("res://art/body.woff2"))
		review.add_theme_font_size_override("font_size",maxi(10,int(16*s)))
		review.add_theme_color_override("font_color",Color("a2aeb4"))
		review.mouse_filter=Control.MOUSE_FILTER_IGNORE
		box.add_child(review)
	restore_focus(focus_index if previous == page else 0)
# Use a separate page rather than adding two more rows off the iPad's
# bottom edge. Existing quality, gore and reduced-flash controls remain.
func audio_index(key: String, levels: Array, fallback: float) -> int:
	var saved: Variant = g.save.get(key, fallback)
	var value := float(saved) if (saved is float or saved is int) and is_finite(float(saved)) else fallback
	var nearest := 0
	for i in range(1, levels.size()):
		if absf(value - float(levels[i])) < absf(value - float(levels[nearest])):
			nearest = i
	return nearest

func change_audio(key: String, levels: Array, fallback: float) -> void:
	var n := (audio_index(key, levels, fallback) + 1) % levels.size()
	g.save[key] = levels[n]
	g.write_save()
	if is_instance_valid(g.combat_audio):
		g.combat_audio.configure(g.save)
	sound_settings()

func sound_settings() -> void:
	var index := old_focus_index() if page == "sound" else 0
	page = "sound"
	for c in box.get_children():
		box.remove_child(c)
		c.queue_free()
	var y := 424.0
	var labels := ["Off", "Quiet", "Normal", "Full"]
	var sfx_levels := [0.0, 0.35, 0.75, 1.0]
	var ambient_levels := [0.0, 0.25, 0.45, 0.80]
	y = plate("Audio: " + ("On" if g.save.get("audio_enabled", true) else "Off"), y, true, func():
		g.save.audio_enabled = not g.save.get("audio_enabled", true)
		g.write_save()
		if is_instance_valid(g.combat_audio):
			g.combat_audio.configure(g.save)
		sound_settings())
	y = plate("SFX: " + labels[audio_index("sfx_volume", sfx_levels, 0.75)], y, false,
		func(): change_audio("sfx_volume", sfx_levels, 0.75))
	y = plate("Ambience: " + labels[audio_index("ambience_volume", ambient_levels, 0.45)], y, false,
		func(): change_audio("ambience_volume", ambient_levels, 0.45))
	y = plate("Reduced audio: " + ("On" if g.save.get("reduced_audio", false) else "Off"), y, false, func():
		g.save.reduced_audio = not g.save.get("reduced_audio", false)
		g.write_save()
		if is_instance_valid(g.combat_audio):
			g.combat_audio.configure(g.save)
		sound_settings())
	y = plate("Back", y, false, func(): settings(true))
	restore_focus(index)

func old_focus_index() -> int:
	var b := ControllerMenuNav.current(box) if box.is_inside_tree() else null
	return b.get_index() if b else 0

func restore_focus(index: int) -> void:
	var buttons := ControllerMenuNav.buttons_in(box)
	if not buttons.is_empty():
		buttons[clampi(index, 0, buttons.size() - 1)].grab_focus()

func open_creator() -> void:
	if out or page == "creator":
		return
	page = "creator"
	prior_root_disable_3d = get_viewport().disable_3d
	get_viewport().disable_3d = true
	for c in [back, front, logo, sub, shards, box, pad_hint]:
		c.visible = false
	creator_container = SubViewportContainer.new()
	creator_container.name = "VesselCreation"
	creator_container.stretch = true
	creator_container.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	creator_container.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(creator_container)
	var preview := SubViewport.new()
	preview.name = "VesselPreviewWorld"
	preview.own_world_3d = true
	preview.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	creator_container.add_child(preview)
	creator_stage = load("res://creator/creator_stage.gd").new()
	creator_stage.begin_requested.connect(confirm_creator)
	creator_stage.back_requested.connect(close_creator)
	preview.add_child(creator_stage)

func close_creator() -> void:
	if is_instance_valid(creator_container):
		remove_child(creator_container)
		creator_container.queue_free()
	creator_container = null
	creator_stage = null
	get_viewport().disable_3d = prior_root_disable_3d
	for c in [back, front, logo, sub, shards, box, pad_hint]:
		c.visible = true
	settings(false)

func confirm_creator(index: int) -> void:
	var id := "VesselFemaleRags" if index == 1 else Player.STARTING_APPEARANCE
	if not g.player.apply_starting_appearance(id):
		return
	close_creator()
	go(0)

func title_back() -> void:
	match page:
		"sound": settings(true)
		"settings": settings(false)

func _input(event: InputEvent) -> void:
	if not visible or out or g.mode != "menu":
		return
	if event is InputEventJoypadButton or event is InputEventJoypadMotion:
		if event is InputEventJoypadButton and event.pressed or event is InputEventJoypadMotion and absf(event.axis_value) > 0.55:
			g.hud.activate_controller(event.device)
		if page == "creator":
			if is_instance_valid(creator_stage) and creator_stage.controller_input(event, g.hud.joy_family):
				get_viewport().set_input_as_handled()
		elif nav.handle(box, event, title_back):
			get_viewport().set_input_as_handled()
	elif event is InputEventScreenTouch and (page != "creator" or title_touches.has(event.index)):
		# Native mobile touch does not need platform mouse emulation.
		if event.pressed:
			for b in ControllerMenuNav.buttons_in(box):
				if b.get_global_rect().has_point(event.position):
					title_touches[event.index] = true
					b.grab_focus()
					b.pressed.emit()
					get_viewport().set_input_as_handled()
					break
		elif title_touches.has(event.index):
			title_touches.erase(event.index)
			get_viewport().set_input_as_handled()
	elif page == "creator" and is_instance_valid(creator_stage) and (event is InputEventScreenTouch or event is InputEventScreenDrag):
		# SubViewport fills exactly the parent viewport; route native mobile
		# touch once with local coordinates (no synthesized mouse required).
		creator_stage.get_viewport().push_input(event, true)
		get_viewport().set_input_as_handled()

func go(w: int) -> void:
	start = w
	out = true
func plate(text: String, y: float, main: bool, f: Callable) -> float:
	var b := Button.new()
	var z := Vector2(420, 78) if main else Vector2(358, 68)
	b.text = text
	b.position = Vector2(441 - bx - z.x * 0.5, y) * s
	b.custom_minimum_size = z * s
	b.size = z * s
	b.alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.add_theme_font_override("font", load("res://art/body.woff2"))
	b.add_theme_font_size_override("font_size", int((33 if main else 29) * s))
	for q in ["font_color", "font_hover_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(q, Color(0.98, 0.90, 0.82) if main else Color(0.80, 0.755, 0.71))
	b.add_theme_color_override("font_pressed_color", Color.WHITE)
	b.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	for q in ["normal", "hover", "pressed", "focus"]:
		var x: StyleBox
		if q == "focus":
			var frame := StyleBoxFlat.new()
			frame.bg_color = Color.TRANSPARENT
			frame.draw_center = false
			frame.border_color = Color(0.92, 0.74, 0.39, 0.95)
			frame.set_border_width_all(2)
			frame.set_corner_radius_all(3)
			x = frame
		else:
			x = StyleBoxTexture.new()
			x.texture = load("res://art/plate_hot.png" if main else "res://art/plate.png")
			x.modulate_color = Color(1.0, 1.0, 1.0) if q == "normal" else Color(1.35, 1.25, 1.2) if q == "hover" else Color(1.9, 1.5, 1.35)
		b.add_theme_stylebox_override(q, x)
	b.pressed.connect(f)
	b.focus_entered.connect(func(): b.modulate = Color(1.22, 1.16, 1.12))
	b.focus_exited.connect(func(): b.modulate = Color.WHITE)
	box.add_child(b)
	return y + (z.y + 6)
func _process(dt: float) -> void:
	if not visible:
		return
	if page == "creator":
		return
	pad_hint.visible = g.hud.controller_visible()
	pad_hint.text = ControllerMenuNav.glyph_hint(g.hud.joy_family, "D-pad / stick")
	t += dt
	beat = pow(0.5 + 0.5 * sin(t * 1.25), 6.0)
	fade = minf(1, fade + dt * 0.8) if not out else maxf(0, fade - dt * 1.8)
	var look := Vector2(sin(t * 0.17), cos(t * 0.23) * 0.5)
	for m in [mat, fmat]:
		m.set_shader_parameter("fade", fade)
		m.set_shader_parameter("beat", beat)
		m.set_shader_parameter("look", look)
	lmat.set_shader_parameter("fade", fade)
	for c in [sub, box, shards]:
		c.modulate.a = fade
	shards.queue_redraw()
	if out and fade <= 0:
		visible = false
		g.begin(start)
		g.controller_menu_changed(false)
## The broken plates hang beside him, and draw a little further away with each beat.
func draw_shards() -> void:
	var look := Vector2(sin(t * 0.17), cos(t * 0.23) * 0.5)
	var i := 0
	for q in data.shards:
		var c := Vector2(q[4], q[5])
		var d := (c - Vector2(1150, 360)).normalized()
		var w := 0.6 + 0.13 * i
		var p := c + d * (3.0 + beat * 9.0) + Vector2(sin(t * w + i * 2.0) * 3.0, sin(t * w * 1.3 + i * 4.0) * 6.0) + look * Vector2(9, 5) * 1.4 - Vector2(kx, 0)
		shards.draw_set_transform(p * s, sin(t * w * 0.7 + i) * 0.07 + beat * 0.05 * (1 if i % 2 else -1), Vector2.ONE * s * 0.5)
		shards.draw_texture_rect_region(strip, Rect2(-Vector2(q[2], q[3]) * 0.5, Vector2(q[2], q[3])), Rect2(q[0], q[1], q[2], q[3]), Color(1.0 + beat * 0.25, 1.0 + beat * 0.1, 1.0 + beat * 0.45))
		i += 1
	shards.draw_set_transform(Vector2.ZERO)
