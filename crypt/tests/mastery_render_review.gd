extends SceneTree
## Review-only screenshot capture of the *actual* native MasteryMenu over the live
## Godot game scene. Never shipped or invoked by the gameplay main menu.
const Mastery := preload("res://scripts/mastery_menu.gd")
const LABELS := ["Fire", "Blood", "Earth", "Lightning", "Celestial"]

func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var destination := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			destination = arg.get_slice("=", 1)
	if destination.is_empty():
		printerr("Missing --out directory")
		quit(2)
		return
	root.size = Vector2i(1180, 820)
	var game: Node3D = load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.menu.visible = false
	game.menu.set_process(false)
	game.pilot = true
	game.begin()
	game.hud.say_t = 0.0
	game.player.god = true # explicit screenshot fixture, not a gameplay change
	var layer := CanvasLayer.new()
	layer.layer = 3
	root.add_child(layer)
	var panel := Mastery.new()
	layer.add_child(panel)
	panel.make(game)
	panel._process(0.0)
	panel.toggle()
	await create_timer(0.3).timeout
	if not panel.opened or paused or panel.school_buttons.size() != 5:
		printerr("Actual Mastery UI did not open")
		quit(1)
		return
	for i in LABELS.size():
		panel._select_school(i)
		# Representative visible allocation uses the real planner rules and
		# changes only the transient review state, not player statistics or disk.
		panel.planner.reset()
		var node := "%d-0-01" % i
		if not panel.planner.spend(node):
			printerr("Cannot select preview node ", node)
			quit(1)
			return
		panel._focus(node)
		for frame in 8:
			await process_frame
		var safe: Rect2 = panel._safe()
		var pane: Rect2 = panel.panel.get_global_rect()
		if not safe.encloses(pane) or not safe.encloses(panel.school_buttons[i].get_global_rect()) or not safe.encloses(panel.node_buttons[node].get_global_rect()) or not safe.encloses(panel.details_title.get_global_rect()):
			printerr("Mastery controls outside safe viewport: ", LABELS[i], " panel ", pane, " safe ", safe)
			quit(1)
			return
		print("MASTERY_LAYOUT_OK ", LABELS[i], " panel ", pane, " node ", panel.node_buttons[node].get_global_rect())
		await RenderingServer.frame_post_draw
		var shot := root.get_texture().get_image()
		if shot.is_empty() or shot.save_png(destination.path_join("%s-Mastery-Review.png" % LABELS[i])) != OK:
			printerr("Cannot save real rendered screenshot ", LABELS[i])
			quit(1)
			return
		print("MASTERY_RENDER_OK ", LABELS[i], " ", shot.get_size(), " ", panel.node_buttons.size(), " nodes")
	quit()
