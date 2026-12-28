extends SceneTree
## Headless real script test; optional rendered review against the actual Chapel Crypt baseline.
const Sheet := preload("res://scripts/character_sheet.gd")
class FixturePlayer extends Node3D:
	var hp := 160.0
	var max_hp := 160.0
	var mana := 63.0
	var staff := Node3D.new()
	var mesh := MeshInstance3D.new()
	var meteor_cd := 0.0
	var dash_cd := 0.6
	var appearance := "Tattered starting rags"
	func equipped_appearance_label() -> String:
		return appearance
	func _ready() -> void:
		add_child(staff)
		add_child(mesh)
class FixtureGame extends Node3D:
	var mode := "play"
	var kills := 7
	var player := FixturePlayer.new()
	func _ready() -> void:
		add_child(player)
var failures: Array[String] = []
var checks := 0

func _initialize() -> void:
	call_deferred("_run")

func check(v: bool, note: String) -> void:
	checks += 1
	if not v:
		failures.append(note)
		printerr("Character sheet check failed: ", note)

func _run() -> void:
	root.size = Vector2i(1180, 820)
	var fixture := FixtureGame.new()
	root.add_child(fixture)
	var sheet := Sheet.new().make(fixture)
	root.add_child(sheet)
	await process_frame
	check(not sheet.opened, "initially closed")
	var t := InputEventScreenTouch.new()
	t.index = 4
	t.position = sheet.button_rect.get_center()
	t.pressed = true
	check(sheet.consume_input(t), "touch button owned")
	check(sheet.opened, "touch opened sheet")
	var drag := InputEventScreenDrag.new()
	drag.index = 4
	drag.position = Vector2(1100, 700)
	check(sheet.consume_input(drag), "owned drag remains captured")
	t.pressed = false
	check(sheet.consume_input(t), "owned release captured")
	check(not sheet.consume_input(t), "touch released once")
	check(not paused, "opening does not pause SceneTree")
	var state := sheet.snapshot()
	check(state.hp == 160 and state.max_hp == 160, "reads live health")
	check(state.aether == 63 and state.capacity == 100, "reads current Aether")
	check(state.weapon == "Staff equipped" and state.armour == "Tattered starting rags", "reads actual equipped model references")
	check(state.kills == 7, "reads current encounter kills")
	fixture.player.appearance = "Fragmented Knight armour"
	check(sheet.snapshot().armour == fixture.player.appearance, "equipment name follows runtime appearance rather than fixed protagonist outfit")
	fixture.player.appearance = "Tattered starting rags"
	fixture.player.hp = 48
	fixture.player.mana = 12
	await process_frame
	state = sheet.snapshot()
	check(state.hp == 48 and state.aether == 12, "updates after health and Aether change")
	check(sheet.opened and not paused, "damage does not close or pause panel")
	check(sheet.blocks_touch(sheet.panel_rect.get_center()), "sheet captures its own bounds")
	check(not sheet.blocks_touch(Vector2(1120, 760)), "combat area remains available")
	var mouse := InputEventMouseButton.new()
	mouse.button_index = MOUSE_BUTTON_LEFT
	mouse.position = sheet.panel_rect.get_center()
	mouse.pressed = true
	check(sheet.consume_input(mouse) and sheet.blocks_mouse_attack(), "sheet owns click, polling attack suppressed")
	mouse.pressed = false
	check(sheet.consume_input(mouse) and not sheet.blocks_mouse_attack(), "mouse released")
	fixture.mode = "menu"
	check(not sheet.blocks_touch(sheet.panel_rect.get_center()), "hidden outside live game without forced dismissal")
	fixture.mode = "play"
	var key := InputEventKey.new()
	key.keycode = KEY_I
	key.pressed = true
	check(sheet.consume_input(key) and not sheet.opened, "keyboard closes only on request")
	var joy := InputEventJoypadButton.new()
	joy.button_index = JOY_BUTTON_BACK
	joy.pressed = true
	check(sheet.consume_input(joy) and sheet.opened, "controller View opens")
	sheet.open_sheet(false)
	check(not sheet.opened and fixture.player.hp == 48, "explicit closure never edits health")
	sheet.queue_free()
	fixture.queue_free()
	await process_frame
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--render-review=") and failures.is_empty():
			await _review(arg.get_slice("=", 1))
	print("CHARACTER_SHEET_CHECKS ", checks, " failures ", failures.size())
	quit(0 if failures.is_empty() else 1)

func _review(path: String) -> void:
	# A real rendered game scene, never a standalone painted mock-up.
	# This intentionally uses the repo's current game scene; on the UI branch that
	# is the Chapel Crypt, not the not-yet-merged Greyhaven level.
	var packed: PackedScene = load("res://main.tscn")
	var game: Node3D = packed.instantiate()
	root.add_child(game)
	await process_frame
	game.menu.visible = false
	game.menu.set_process(false)
	game.pilot = true
	game.begin()
	game.player.god = true # screenshot fixture only; no gameplay code changes
	var layer := CanvasLayer.new()
	layer.layer = 3
	root.add_child(layer)
	var sheet := Sheet.new().make(game)
	layer.add_child(sheet)
	sheet.open_sheet(true)
	await create_timer(0.4).timeout
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	check(not image.is_empty(), "actual root viewport image exists")
	if not image.is_empty():
		check(image.save_png(path) == OK, "save actual game review image")
	game.queue_free()
	layer.queue_free()
	await process_frame
