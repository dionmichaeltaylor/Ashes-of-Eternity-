extends SceneTree
## Four targeted actual normal-camera views: match occupied and liberated
## postern, real west combat and tavern. Can be copied unmodified to R5 to
## compare exact same seeded game state, no release/build changes.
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
func shot(name: String) -> void:
	if not output.is_empty():
		await game.snap(output.path_join(name))
func settle(seconds: float) -> void:
	if output.is_empty():
		game.go(seconds)
	else:
		await game.review_settle(seconds)
func landmark(at: Vector3, label: String) -> void:
	check(not game.blocked(at), "review point physically accessible: " + label)
	if output.is_empty():
		game.player.position = at
		game.view = at
		game.dist = 18.0
		game.go(.45)
	else:
		await game.review_at(at)
	await shot(label)
func run() -> void:
	seed(812321)
	game = load("res://main.tscn").instantiate()
	game.save_write_enabled = false
	game.pilot = true
	root.add_child(game)
	await process_frame
	game.menu.visible = false
	game.menu.set_process(false)
	game.set_process(false)
	if not output.is_empty():
		DirAccess.make_dir_recursive_absolute(output)
	game.begin_campaign(0,true)
	game.player.god = true
	var points: Dictionary = game.review_world_points()
	check(points.has("north_postern") and points.has("tavern") and points.has("main_street"),"exact existing camera landmarks available")
	await landmark(points.north_postern,"polish_01_occupied_postern")
	game.begin_campaign(2)
	game.player.god = true
	game.player.position = game.siege.location() + Vector3(0,0,4)
	game.view = game.player.position
	game.dist = 18.0
	await settle(1.8)
	check(game.siege.stage==2,"actual occupied west stage captured")
	await shot("polish_02_west_combat")
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	game.player.god = true
	await landmark(points.tavern,"polish_03_liberated_tavern")
	check(game.siege.phase=="liberated" and game.kills==72,"actual liberated state unchanged")
	await landmark(points.main_street,"polish_04_liberated_main_street")
	await landmark(points.north_postern,"polish_05_liberated_postern")
	var world = game.greyhaven_world
	print("GREYHAVEN ART REVIEW: stage=",game.siege.stage," kills=",game.kills," cutaway_cache=",world.fade_materials.size()," colliders=",game.room.solid.size()," failures=",failures)
	game.mode = "menu"
	game.combat_audio.sync_game()
	await create_timer(.25).timeout
	game.combat_audio.shutdown()
	await create_timer(.20).timeout
	game.queue_free()
	await process_frame
	quit(1 if failures else 0)
