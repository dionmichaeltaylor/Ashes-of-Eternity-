extends SceneTree
# Review-only probe. Exact released title Menu and shaders, no mockup.
var output := ""
var game: Node3D
func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="): output = arg.trim_prefix("--out=")
	call_deferred("run")
func shot(name: String, expects: Array[String]) -> bool:
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var names: Array[String] = []
	for b in game.menu.box.get_children():
		if b is Button: names.append(b.text)
	print(name, " buttons ", names)
	if names != expects:
		push_error("unexpected native buttons " + str(names))
		return false
	var image := root.get_texture().get_image()
	return not image.is_empty() and image.save_jpg(output.path_join(name + ".jpg"), 0.96) == OK
func run() -> void:
	if output.is_empty(): quit(2); return
	DirAccess.make_dir_recursive_absolute(output)
	game = load("res://main.tscn").instantiate()
	game.save_write_enabled = false
	game.pilot = true
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.menu.set_process(false)
	game.save.erase("greyhaven")
	game.menu.settings(false)
	game.menu._process(2.60)
	var ok := await shot("greyhaven_title_fresh", ["New Game", "Settings"])
	game.save.greyhaven = {schema = GreyhavenSiege.SCHEMA, next_stage = 1, liberated = false}
	game.menu.settings(false)
	game.menu._process(0.20)
	ok = (await shot("greyhaven_title_continue", ["Continue", "New Game", "Settings"])) and ok
	game.menu.settings(true)
	game.menu._process(0.20)
	ok = (await shot("greyhaven_title_settings", [game.quality_name(), "Camera Shake: " + ("On" if game.shaking else "Off"), "Gore: " + ("On" if game.save.get("gore", true) else "Off"), "Reduced flashes: " + ("On" if game.save.get("reduced_flash", false) else "Off"), "Sound settings", "Back"])) and ok
	print("ACTUAL TITLE MENU REVIEW ", "PASS" if ok else "FAIL")
	game.combat_audio.shutdown()
	game.queue_free()
	await process_frame
	quit(0 if ok else 1)
