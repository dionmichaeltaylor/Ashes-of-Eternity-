extends SceneTree
## Optional matched R6/R7 review; does not configure or affect normal play.
## Run exact project with mobile renderer --fixed-fps 60 --script ... -- --out=...
var game: Node3D
var output := ""
var failures := 0
func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			output = arg.trim_prefix("--out=")
	call_deferred("run")
func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)
func shot(label: String) -> void:
	if not output.is_empty():
		await game.snap(output.path_join(label))
func run() -> void:
	seed(891236)
	game = load("res://main.tscn").instantiate()
	game.save_write_enabled = false
	game.pilot = true
	root.add_child(game)
	await process_frame
	game.menu.visible = false
	game.menu.set_process(false)
	game.set_process(false)
	game.begin_campaign(0,true)
	game.player.god = true
	game.dist = 18.0
	game.player.yaw = 0.0
	game.player.idle_t = 3.1
	game.player.ph = 0.0
	game.player.mir = false
	if not output.is_empty():
		DirAccess.make_dir_recursive_absolute(output)
	await settle(.6)
	await shot("vessel_01_actual_opening")
	game.dist = 7.0
	await settle(.45)
	await shot("vessel_02_close_idle")
	var start: Vector3 = game.player.position
	game.auto = Vector2(1.0,0.0)
	await settle(.60)
	check(game.player.position.distance_to(start)>0.5 and game.player.gait>0.4,"Actual player moved into gait")
	check(not game.player.is_armoured() and game.player.appearance_id == "VesselRags","Starting garment identifier/armour flags unchanged")
	await shot("vessel_03_close_stride")
	game.auto = Vector2.ZERO
	game.begin_campaign(6)
	game.player.god = true
	await settle(.45)
	game.character_sheet.open_sheet(true)
	if not output.is_empty():
		RenderingServer.render_loop_enabled = true
		for _i in 6:
			await process_frame
		await shot("vessel_04_liberated_character")
	check(game.character_sheet.snapshot().armour == "Tattered starting rags","Actual starting garment label unchanged")
	print("Vessel matched review ",game.player.mesh.mesh.resource_path,"; ",failures," failures")
	game.mode = "menu"
	game.combat_audio.sync_game()
	await create_timer(0.25).timeout
	game.combat_audio.shutdown()
	await create_timer(0.20).timeout
	game.queue_free()
	await process_frame
	quit(1 if failures else 0)
func settle(seconds: float) -> void:
	if output.is_empty():
		game.go(seconds)
	else:
		await game.review_settle(seconds)
