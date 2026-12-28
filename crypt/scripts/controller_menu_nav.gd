class_name ControllerMenuNav extends RefCounted
## Scoped controller focus. Custom directional selection prevents a menu
## button press from also issuing a combat action. No global InputMap changes.
var stick_latched := false
var stick_axes := Vector2.ZERO

static func buttons_in(scope: Control) -> Array[Button]:
	var result: Array[Button] = []
	for node in scope.find_children("*", "Button", true, false):
		var b := node as Button
		if b and b.is_visible_in_tree() and not b.disabled and b.focus_mode != Control.FOCUS_NONE:
			result.append(b)
	return result

static func current(scope: Control) -> Button:
	var b := scope.get_viewport().gui_get_focus_owner() as Button
	if is_instance_valid(b) and scope.is_ancestor_of(b) and b.is_visible_in_tree() and not b.disabled:
		return b
	return null

static func ensure_focus(scope: Control) -> Button:
	var b := current(scope)
	if b:
		return b
	var buttons := buttons_in(scope)
	if buttons.is_empty():
		return null
	buttons.front().grab_focus()
	return buttons.front()

static func directional(scope: Control, dir: Vector2) -> void:
	var focused := ensure_focus(scope)
	if not focused:
		return
	var origin := focused.get_global_rect().get_center()
	var best: Button = null
	var score := INF
	for candidate in buttons_in(scope):
		if candidate == focused:
			continue
		var delta := candidate.get_global_rect().get_center() - origin
		var along := delta.dot(dir)
		if along <= 1.0:
			continue
		var sideways := absf(delta.cross(dir))
		# Prefer a matching row or column, then the nearest forward control.
		var cost := along + sideways * 2.7 + sideways / maxf(1.0, along) * 70.0
		if cost < score:
			best = candidate
			score = cost
	if best:
		best.grab_focus()

static func glyph_hint(family: String, context := "") -> String:
	var labels := ControllerHotbar.face_labels(family)
	var south := str(labels.get("south", "South"))
	var east := str(labels.get("east", "East"))
	if family == "playstation":
		south = "✕"
		east = "○"
	elif family == "standard":
		south = "South"
		east = "East"
	return "%s Select   ·   %s Back%s" % [south, east, "   ·   " + context if not context.is_empty() else ""]

func handle(scope: Control, event: InputEvent, go_back: Callable) -> bool:
	if event is InputEventJoypadMotion:
		if event.axis not in [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y]:
			return false
		if event.axis == JOY_AXIS_LEFT_X:
			stick_axes.x = event.axis_value
		else:
			stick_axes.y = event.axis_value
		var peak := maxf(absf(stick_axes.x), absf(stick_axes.y))
		if peak < 0.30:
			stick_latched = false
		elif peak > 0.55 and not stick_latched:
			stick_latched = true
			var dir := Vector2(signf(stick_axes.x), 0.0) if absf(stick_axes.x) > absf(stick_axes.y) else Vector2(0.0, signf(stick_axes.y))
			directional(scope, dir)
		return true
	if not event is InputEventJoypadButton:
		return false
	if not event.pressed:
		return true
	match event.button_index:
		JOY_BUTTON_DPAD_UP: directional(scope, Vector2.UP)
		JOY_BUTTON_DPAD_DOWN: directional(scope, Vector2.DOWN)
		JOY_BUTTON_DPAD_LEFT: directional(scope, Vector2.LEFT)
		JOY_BUTTON_DPAD_RIGHT: directional(scope, Vector2.RIGHT)
		JOY_BUTTON_A:
			var b := ensure_focus(scope)
			if b:
				b.pressed.emit()
		JOY_BUTTON_B:
			if go_back.is_valid():
				go_back.call()
	# Any other controller buttons are owned by this menu while visible.
	return true
