extends SceneTree
## Actual native viewpoint landmark review for the existing released first IPA.
## No gameplay/asset changes; no save writes; never used by the app.
var game: Node3D
var destination := ""
const Siege = preload("res://scripts/greyhaven_siege.gd")

func _initialize() -> void:
	call_deferred("capture")

func pose_at(pos: Vector3) -> bool:
	game.player.position = pos
	game.keep_in(game.player, 0.5)
	if game.point_blocked(game.player.position, 0.45):
		printerr("Capture point obstructed: ", pos, " adjusted ", game.player.position)
		return false
	game.view = game.player.position
	game.go(0.5)
	game.hud.say_t = 0
	return true

func shot(name_: String, pos: Vector3) -> bool:
	if not pose_at(pos):
		return false
	root.scaling_3d_scale = 1.0
	# Two genuine frame draws allow native light/shadow data to settle before
	# the existing real-viewport screenshot function.
	RenderingServer.render_loop_enabled = true
	await process_frame
	await process_frame
	await game.snap(destination.path_join(name_))
	print("LANDMARK_CAPTURE ", name_, " player=", game.player.position, " camera_dist=", game.dist)
	return true

func capture() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			destination = arg.get_slice("=", 1)
	if destination.is_empty():
		quit(2)
		return
	root.size = Vector2i(1180, 820)
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.pilot = true
	game.menu.visible = false
	game.menu.set_process(false)
	game.begin_campaign(0)
	game.player.god = true # screenshot fixture only
	game.hud.say_t = 0
	# Start at a safe, walkable landmark, then give the native viewport time
	# to initialize lighting before the first evidence frame.
	var points: Dictionary = game.greyhaven_world.hub_points
	var failed := false
	if not await shot("01_occupied_tavern", points["innkeeper"]): failed = true
	if not await shot("02_occupied_west_cottage", Vector3(-22.8, 0, -8)): failed = true
	if not await shot("03_occupied_east_home", Vector3(22, 0, -7)): failed = true
	game.begin_campaign(Siege.STAGES.size())
	game.player.god = true
	game.hud.say_t = 0
	if not await shot("04_liberated_tavern", points["innkeeper"]): failed = true
	if not await shot("05_liberated_market", points["merchant"]): failed = true
	if not await shot("06_liberated_smithy", points["blacksmith"]): failed = true
	if not await shot("07_liberated_well", points["well"]): failed = true
	print("LANDMARK_REVIEW ", "PASS" if not failed else "FAIL")
	quit(1 if failed else 0)
