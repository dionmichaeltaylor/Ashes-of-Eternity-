class_name Menu extends Control
var g: Node3D
var pic := ColorRect.new()
var mat := ShaderMaterial.new()
var bolt := 0.0
var next := 1.6
var again := 0
var fade := 0.0
var out := false
var box: VBoxContainer
var note: Label
func make(game: Node3D) -> Menu:
	g = game
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mat.shader = load("res://shaders/menu.gdshader")
	for k in ["castle", "castle_bolt", "knight", "knight_void"]:
		mat.set_shader_parameter(k, load("res://art/menu_%s.png" % k))
	mat.set_shader_parameter("noise_tex", load("res://art/noise.png"))
	pic.material = mat
	pic.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(pic)
	var title: Font = load("res://art/title.woff2")
	var font: Font = load("res://art/body.woff2")
	var m := MarginContainer.new()
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for s in ["left", "right", "top", "bottom"]:
		m.add_theme_constant_override("margin_" + s, 58)
	add_child(m)
	var col := VBoxContainer.new()
	col.alignment = BoxContainer.ALIGNMENT_END
	col.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	col.add_theme_constant_override("separation", 6)
	m.add_child(col)
	var t := Label.new()
	t.text = "Ashes of\nEternity"
	t.add_theme_font_override("font", title)
	t.add_theme_font_size_override("font_size", 92)
	t.add_theme_constant_override("line_spacing", -34)
	t.add_theme_color_override("font_color", Color(0.97, 0.91, 0.84))
	t.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	t.add_theme_constant_override("shadow_outline_size", 18)
	col.add_child(t)
	var u := Label.new()
	u.text = "The Forsaken Valley"
	u.add_theme_font_override("font", font)
	u.add_theme_font_size_override("font_size", 27)
	u.add_theme_color_override("font_color", Color(0.93, 0.66, 0.50))
	col.add_child(u)
	var gap := Control.new()
	gap.custom_minimum_size.y = 24
	col.add_child(gap)
	box = VBoxContainer.new()
	box.add_theme_constant_override("separation", 10)
	col.add_child(box)
	button("Enter the Chapel Crypt", true, func(): out = true)
	var q := button("", false, Callable())
	q.text = g.quality_name()
	q.pressed.connect(func(): g.next_quality(); q.text = g.quality_name())
	note = Label.new()
	note.text = "Touch, controller, or keyboard and mouse"
	note.add_theme_font_override("font", font)
	note.add_theme_font_size_override("font_size", 19)
	note.add_theme_color_override("font_color", Color(0.80, 0.72, 0.68, 0.85))
	col.add_child(note)
	return self
func button(t: String, main: bool, f: Callable) -> Button:
	var b := Button.new()
	b.text = t
	b.custom_minimum_size = Vector2(360, 66 if main else 54)
	b.add_theme_font_override("font", load("res://art/title.woff2") if main else load("res://art/body.woff2"))
	b.add_theme_font_size_override("font_size", 31 if main else 22)
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	for s in ["normal", "hover", "pressed", "focus"]:
		var x := StyleBoxFlat.new()
		x.bg_color = (Color(0.40, 0.035, 0.045, 0.92) if main else Color(0.05, 0.035, 0.045, 0.80)).lightened(0.10 if s == "hover" else 0.0).darkened(0.25 if s == "pressed" else 0.0)
		x.border_color = Color(1.0, 0.45, 0.28, 0.75) if main else Color(0.75, 0.62, 0.56, 0.35)
		x.set_border_width_all(1)
		x.content_margin_left = 22
		x.content_margin_right = 22
		x.set_corner_radius_all(3)
		if s == "focus":
			x.draw_center = false
			x.border_color = Color(1, 0.92, 0.85, 0.9)
			x.set_border_width_all(2)
		b.add_theme_stylebox_override(s, x)
	b.add_theme_color_override("font_color", Color(0.98, 0.92, 0.86))
	if f.is_valid():
		b.pressed.connect(f)
	box.add_child(b)
	return b
func strike() -> void:
	bolt = 1.0
	mat.set_shader_parameter("bolt_at", Vector2(randf_range(-0.50, 0.12), randf_range(-0.22, -0.12)))
	mat.set_shader_parameter("bolt_seed", randf() * 10.0)
func _ready() -> void:
	box.get_child(0).grab_focus()
func _process(dt: float) -> void:
	if not visible:
		return
	next -= dt
	bolt *= exp(-dt * 5.5)
	if next < 0:
		if again > 0:
			again -= 1
			bolt = randf_range(0.6, 1.0)
			next = randf_range(0.05, 0.12)
		else:
			strike()
			again = randi_range(1, 3)
			next = 0.07
		if again == 0:
			next = randf_range(2.5, 6.5)
	fade = minf(1, fade + dt * 0.8) if not out else maxf(0, fade - dt * 1.8)
	mat.set_shader_parameter("size", size)
	mat.set_shader_parameter("bolt", bolt)
	mat.set_shader_parameter("fade", fade)
	mat.set_shader_parameter("look", Vector2(sin(Time.get_ticks_msec() * 0.00017), cos(Time.get_ticks_msec() * 0.00023) * 0.5))
	modulate.a = 1.0
	if out and fade <= 0:
		visible = false
		g.begin()
