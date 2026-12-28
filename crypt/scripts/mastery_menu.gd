class_name MasteryMenu extends Control
## In-game dark fantasy mastery review planner. Never changes health, damage,
## combat state, time scale or pause; selections remain in a separate review file.
const Planner = preload("res://scripts/mastery_data.gd")
const SAVE_PATH := "user://mastery_review_v1.json"
const SCHOOL_ICONS := ["i_fire", "i_blood", "i_earth", "i_storm", "i_stars"]
const INK := Color("#141114")
const GOLD := Color("#96784b")
const IVORY := Color("#e4d3bb")
const DIM := Color("#ab9d8b")
const COLS := [Color("#c16a42"),Color("#a54959"),Color("#ae965d"),Color("#858cb8"),Color("#c2b3df")]
var g: Node3D
var planner := Planner.new()
var opened := false
var body_font: Font
var title_font: Font
var open_button: Button
var panel: PanelContainer
var school_row: HBoxContainer
var branch_row: HBoxContainer
var node_body: VBoxContainer
var points_label: Label
var details_title: Label
var details_body: Label
var action: Button
var reset_button: Button
var notice: Label
var school := 0
var branch := 0
var focused := ""
var icons: Array[Texture2D] = []
var node_buttons := {}
var school_buttons: Array[Button] = []
var branch_buttons: Array[Button] = []
var last_safe := Rect2()
var last_play := false
var layout_queued := false
var nav := ControllerMenuNav.new()
var pad_hint: Label

func make(game: Node3D) -> MasteryMenu:
	g = game
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	body_font = load("res://art/body.woff2")
	title_font = load("res://art/title.woff2")
	for icon in SCHOOL_ICONS:
		icons.append(load("res://art/ui_%s.png" % icon))
	_load_preview()
	open_button = _button("Mastery", 16, false)
	open_button.custom_minimum_size = Vector2(160, 46)
	open_button.focus_mode = Control.FOCUS_NONE
	open_button.pressed.connect(toggle)
	add_child(open_button)
	panel = PanelContainer.new()
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	panel.add_theme_stylebox_override("panel", _frame(Color(0.075, 0.062, 0.071, 0.98), GOLD, 2))
	add_child(panel)
	var margin := MarginContainer.new()
	for key in ["margin_left", "margin_right", "margin_top", "margin_bottom"]:
		margin.add_theme_constant_override(key, 16)
	panel.add_child(margin)
	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 8)
	margin.add_child(content)
	var top := HBoxContainer.new()
	content.add_child(top)
	var title := _label("MASTERY  //  THE FIVE DISCIPLINES", 25, IVORY, true)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(title)
	points_label = _label("", 20, IVORY, false)
	top.add_child(points_label)
	var close_button := _button("Close", 17, false)
	close_button.custom_minimum_size = Vector2(90, 44)
	close_button.pressed.connect(close)
	top.add_child(close_button)
	pad_hint = _label("", 14, DIM)
	content.add_child(pad_hint)
	content.add_child(_label("REVIEW PLANNER  •  Draft node effects are not applied to live combat.  •  The world remains active.", 14, DIM))
	content.add_child(_rule())
	school_row = HBoxContainer.new()
	school_row.add_theme_constant_override("separation", 6)
	content.add_child(school_row)
	for i in planner.schools.size():
		var tab := _button(str(planner.schools[i].name), 17, false)
		tab.icon = icons[i]
		tab.expand_icon = true
		tab.add_theme_constant_override("icon_max_width", 34)
		tab.custom_minimum_size = Vector2(112, 48)
		tab.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tab.pressed.connect(_select_school.bind(i))
		school_row.add_child(tab)
		school_buttons.append(tab)
	branch_row = HBoxContainer.new()
	branch_row.add_theme_constant_override("separation", 6)
	content.add_child(branch_row)
	for i in 3:
		var tab := _button("", 17, false)
		tab.custom_minimum_size = Vector2(140, 42)
		tab.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tab.pressed.connect(_select_branch.bind(i))
		branch_row.add_child(tab)
		branch_buttons.append(tab)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.custom_minimum_size.y = 282
	content.add_child(scroll)
	node_body = VBoxContainer.new()
	node_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	node_body.add_theme_constant_override("separation", 5)
	scroll.add_child(node_body)
	content.add_child(_rule())
	var bottom := HBoxContainer.new()
	content.add_child(bottom)
	var desc := VBoxContainer.new()
	desc.custom_minimum_size = Vector2(500, 105)
	desc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	desc.add_theme_constant_override("separation", 4)
	bottom.add_child(desc)
	details_title = _label("", 21, IVORY, true)
	desc.add_child(details_title)
	details_body = _label("", 16, IVORY)
	details_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	details_body.custom_minimum_size.y = 44
	desc.add_child(details_body)
	notice = _label("", 14, DIM)
	notice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	desc.add_child(notice)
	var choices := VBoxContainer.new()
	choices.custom_minimum_size = Vector2(180, 0)
	choices.add_theme_constant_override("separation", 6)
	bottom.add_child(choices)
	action = _button("Allocate", 18, true)
	action.custom_minimum_size.y = 48
	action.pressed.connect(_act)
	choices.add_child(action)
	reset_button = _button("Reset review points", 15, false)
	reset_button.custom_minimum_size.y = 44
	reset_button.pressed.connect(_reset)
	choices.add_child(reset_button)
	_refresh_branch()
	panel.visible = false
	open_button.visible = false
	resized.connect(_layout)
	# Container minima change after wrapped labels receive their real width.
	# Refit when they settle instead of keeping the oversized first-frame size.
	panel.minimum_size_changed.connect(_queue_panel_reflow)
	_layout()
	return self

func _rule() -> HSeparator:
	var sep := HSeparator.new()
	sep.add_theme_stylebox_override("separator", _frame(Color(0.35, 0.27, 0.17, 0.50), Color.TRANSPARENT, 0))
	return sep

func _frame(fill: Color, border: Color, width: int) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.set_border_width_all(width)
	style.border_color = border
	style.set_corner_radius_all(3)
	style.content_margin_left = 7
	style.content_margin_right = 7
	style.content_margin_top = 5
	style.content_margin_bottom = 5
	return style

func _label(s: String, f: int, c: Color, display_font := false) -> Label:
	var l := Label.new()
	l.text = s
	l.add_theme_font_override("font", title_font if display_font else body_font)
	l.add_theme_font_size_override("font_size", f)
	l.add_theme_color_override("font_color", c)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

func _button(s: String, f: int, primary: bool) -> Button:
	var b := Button.new()
	b.text = s
	b.focus_mode = Control.FOCUS_ALL
	b.add_theme_font_override("font", body_font)
	b.add_theme_font_size_override("font_size", f)
	b.add_theme_color_override("font_color", IVORY)
	b.add_theme_color_override("font_hover_color", Color("#fff2dc"))
	b.add_theme_color_override("font_disabled_color", Color("#776b63"))
	b.add_theme_stylebox_override("normal", _frame(Color("#342128") if primary else Color("#201a1e"), GOLD.darkened(0.28), 1))
	b.add_theme_stylebox_override("hover", _frame(Color("#403038"), GOLD, 2))
	b.add_theme_stylebox_override("pressed", _frame(Color("#4a2e30"), GOLD.lightened(0.15), 2))
	b.add_theme_stylebox_override("disabled", _frame(Color("#1a171b"), GOLD.darkened(0.65), 1))
	var focus := _frame(Color.TRANSPARENT, GOLD.lightened(0.42), 2)
	focus.draw_center = false
	b.add_theme_stylebox_override("focus", focus)
	return b

func _safe() -> Rect2:
	if is_instance_valid(g) and "hud" in g and is_instance_valid(g.hud) and g.hud.has_method("safe_area"):
		return g.hud.safe_area()
	return Rect2(Vector2.ZERO, get_viewport_rect().size)

func _layout() -> void:
	if not is_instance_valid(panel):
		return
	var safe := _safe()
	last_safe = safe
	open_button.position = safe.position + Vector2(220, 130)
	open_button.size = Vector2(160, 46)
	_fit_panel()
	_queue_panel_reflow()

func _queue_panel_reflow() -> void:
	if layout_queued or not is_inside_tree():
		return
	layout_queued = true
	call_deferred("_fit_panel_deferred")

func _fit_panel_deferred() -> void:
	layout_queued = false
	_fit_panel()

func _fit_panel() -> void:
	if not is_instance_valid(panel):
		return
	var safe := _safe()
	var extent := Vector2(maxf(1.0, minf(safe.size.x - 40, 1080)), maxf(1.0, minf(safe.size.y - 34, 702)))
	# A wrapped Label can report a transient 1987px minimum height before its
	# width is laid out. Always shrink/refit after minimum-size changes, and
	# scale only if the true minimum cannot fit the available safe area.
	panel.size = extent.max(panel.get_combined_minimum_size())
	var fit := minf(1.0, minf(extent.x / maxf(1.0, panel.size.x), extent.y / maxf(1.0, panel.size.y)))
	panel.scale = Vector2.ONE * fit
	panel.position = safe.position + (safe.size - panel.size * fit) * 0.5

func _process(_dt: float) -> void:
	if not is_instance_valid(g):
		return
	var playing: bool = g.mode == "play"
	if not playing and last_play and opened:
		close()
	# Health changes, damage, death and ongoing combat never close/pause this panel.
	last_play = playing
	open_button.visible = playing
	if "hud" in g and is_instance_valid(g.hud):
		pad_hint.visible = g.hud.controller_visible()
		var menu_label := "Options" if g.hud.joy_family == "playstation" else "Menu" if g.hud.joy_family == "xbox" else "Start"
		open_button.text = "Mastery  ·  " + menu_label if g.hud.controller_visible() else "Mastery"
		pad_hint.text = ControllerMenuNav.glyph_hint(g.hud.joy_family, "D-pad / stick")
	if _safe() != last_safe:
		_layout()

func _input(event: InputEvent) -> void:
	if g == null or g.mode != "play":
		return
	if event is InputEventJoypadButton or event is InputEventJoypadMotion:
		if not "hud" in g or not is_instance_valid(g.hud):
			return
		if event is InputEventJoypadButton and event.pressed and event.button_index == JOY_BUTTON_START:
			g.hud.activate_controller(event.device)
			toggle()
			get_viewport().set_input_as_handled()
			return
		if opened and nav.handle(panel, event, close):
			if event is InputEventJoypadButton and event.pressed or event is InputEventJoypadMotion and absf(event.axis_value) > 0.55:
				g.hud.activate_controller(event.device)
			get_viewport().set_input_as_handled()

func _unhandled_key_input(event: InputEvent) -> void:
	if g == null or g.mode != "play":
		return
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_K:
		toggle()
		get_viewport().set_input_as_handled()

func is_open() -> bool:
	return opened

func toggle() -> void:
	if g == null or g.mode != "play":
		return
	if opened:
		close()
	else:
		# This is a deliberate user opening action, not a combat-triggered closure.
		if "character_sheet" in g and is_instance_valid(g.character_sheet) and g.character_sheet.has_method("set_open"):
			g.character_sheet.set_open(false)
		opened = true
		panel.visible = true
		_layout()
		_refresh_branch()
		if g.has_method("controller_menu_changed"):
			g.controller_menu_changed(true)
		school_buttons[school].grab_focus()

func close() -> void:
	var was_open := opened
	opened = false
	if is_instance_valid(panel):
		var b := ControllerMenuNav.current(panel)
		if b:
			b.release_focus()
		panel.visible = false
	if was_open and is_instance_valid(g) and g.has_method("controller_menu_changed"):
		g.controller_menu_changed(false)

func blocks_touch(at: Vector2) -> bool:
	return (open_button.visible and open_button.get_global_rect().has_point(at)) or (opened and panel.visible and panel.get_global_rect().has_point(at))

func blocks_mouse_attack() -> bool:
	return blocks_touch(get_global_mouse_position())

func _select_school(index: int) -> void:
	school = index
	branch = 0
	focused = ""
	_refresh_branch()

func _select_branch(index: int) -> void:
	branch = index
	focused = ""
	_refresh_branch()

func _short(name_: String) -> String:
	var words := name_.split(" ")
	var out := ""
	var line := ""
	for w in words:
		if line.length() + w.length() > 15 and not line.is_empty():
			if not out.is_empty():
				out += "\n"
			out += line
			line = ""
		line += (" " if not line.is_empty() else "") + w
	if not out.is_empty():
		out += "\n"
	return out + line

func _refresh_branch() -> void:
	if planner.schools.is_empty():
		return
	for child in node_body.get_children():
		node_body.remove_child(child)
		child.queue_free()
	node_buttons.clear()
	var tree: Dictionary = planner.schools[school].branches[branch]
	for tier in 3:
		var row := HBoxContainer.new()
		var required: int = Planner.REQUIREMENT[tier]
		var title := _label(Planner.TIERS[tier].to_upper() + ("  •  AS AVAILABLE" if tier == 0 else "  •  %d POINTS IN THIS BRANCH" % required), 13, DIM)
		title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(title)
		if tier == 2:
			row.add_child(_label("KEYSTONE: 20 + 5", 13, GOLD.lightened(0.35)))
		node_body.add_child(row)
		var grid := GridContainer.new()
		grid.columns = 7
		grid.add_theme_constant_override("h_separation", 5)
		grid.add_theme_constant_override("v_separation", 4)
		grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		node_body.add_child(grid)
		for j in 7:
			var n: Dictionary = tree.nodes[tier * 7 + j]
			var b := _button("", 13, false)
			b.custom_minimum_size = Vector2(96, 68)
			b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			b.pressed.connect(_focus.bind(str(n.id)))
			b.tooltip_text = n.name
			grid.add_child(b)
			node_buttons[n.id] = b
	if focused.is_empty():
		focused = str(tree.nodes[0].id)
	_refresh_state()

func _refresh_state() -> void:
	if planner.schools.is_empty():
		return
	points_label.text = "%d / 60 spent" % planner.total()
	for i in school_buttons.size():
		var n := 0
		for b in 3:
			n += planner.branch_points(i, b)
		school_buttons[i].text = "%s  %d" % [planner.schools[i].name, n]
		school_buttons[i].add_theme_stylebox_override("normal", _frame(Color("#39282e") if i == school else Color("#201a1e"), COLS[i] if i == school else GOLD.darkened(0.35), 2 if i == school else 1))
	for i in branch_buttons.size():
		branch_buttons[i].text = "%s  (%d)" % [planner.schools[school].branches[i].name, planner.branch_points(school, i)]
		branch_buttons[i].add_theme_stylebox_override("normal", _frame(Color("#39282e") if i == branch else Color("#201a1e"), COLS[school] if i == branch else GOLD.darkened(0.35), 2 if i == branch else 1))
	for id in node_buttons:
		var row: Dictionary = planner.by_id[id]
		var b: Button = node_buttons[id]
		var owned: bool = planner.selected.has(id)
		var locked: bool = not owned and not planner.reason(id).is_empty()
		var active: bool = id == focused
		var c: Color = COLS[school]
		var badge := "KEYSTONE" if row.tier == 3 else "%d PT" % row.cost
		b.text = "%s  ·  %s\n%s" % ["SET" if owned else "LOCK" if locked else "OPEN", badge, _short(row.name)]
		b.add_theme_color_override("font_color", IVORY if owned or not locked else DIM.darkened(0.25))
		b.add_theme_stylebox_override("normal", _frame(Color("#46332d") if owned else Color("#241e22") if not locked else Color("#181519"), c.lightened(0.35) if active else c if owned else GOLD.darkened(0.28 if not locked else 0.66), 2 if active or owned else 1))
	_update_details()

func _focus(id: String) -> void:
	focused = id
	_refresh_state()

func _update_details() -> void:
	if focused.is_empty() or not planner.by_id.has(focused):
		return
	var n: Dictionary = planner.by_id[focused]
	var owned: bool = planner.selected.has(focused)
	details_title.text = "%s  ·  %s  ·  %d point%s" % [n.name, Planner.TIERS[n.tier], n.cost, "" if n.cost == 1 else "s"]
	details_body.text = "Proposed: " + str(n.effect)
	var reason_: String = planner.reason(focused)
	notice.text = "Allocated in this review only. No combat effect." if owned else "Ready to allocate preview points." if reason_.is_empty() else reason_
	action.text = "Refund node" if owned else "Allocate"
	action.disabled = not owned and not reason_.is_empty()

func _act() -> void:
	if focused.is_empty():
		return
	if planner.selected.has(focused):
		if not planner.refund(focused):
			notice.text = "Refund later nodes first, or reset the review."
			return
	else:
		if not planner.spend(focused):
			_update_details()
			return
	_save_preview()
	_refresh_state()

func _reset() -> void:
	planner.reset()
	_save_preview()
	_refresh_state()
	notice.text = "Review allocations cleared. Combat progression unchanged."

func _load_preview() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var data = JSON.parse_string(FileAccess.get_file_as_string(SAVE_PATH))
	if data is Dictionary and data.get("selected") is Array:
		planner.restore(data.selected)

func _save_preview() -> void:
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify({"version": 1, "selected": planner.snapshot()}))
