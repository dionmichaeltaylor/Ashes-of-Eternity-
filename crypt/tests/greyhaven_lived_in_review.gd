extends SceneTree
## Real game Mobile/Vulkan review, same authored positions and normal camera.
var game:Node3D
var output:=""
func _initialize()->void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):output=arg.trim_prefix("--out=")
	call_deferred("run")
func at(point:Vector3,label:String)->void:
	assert(not game.blocked(point),label+" actual approach clear")
	if output.is_empty():
		game.player.position=point;game.view=point;game.dist=18;game.go(.75)
	else:
		await game.review_at(point);await game.review_settle(.55);await game.snap(output.path_join(label))
func run()->void:
	seed(928721);game=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false)
	if not output.is_empty():DirAccess.make_dir_recursive_absolute(output)
	game.begin_campaign(0,true);game.player.god=true
	await at(Vector3(0,0,-1.5),"01_main_street_occupied")
	await at(Vector3(-15.7,0,3.0),"02_west_household_occupied")
	await at(Vector3(16.8,0,-1.6),"03_east_yards_occupied")
	game.begin_campaign(GreyhavenSiege.STAGES.size());game.player.god=true
	await at(Vector3(0,0,-9.8),"04_notice_garden_liberated")
	await at(Vector3(0,0,-13.2),"05_tavern_market_liberated")
	print("LIVED-IN REVIEW baseline=",OS.get_cmdline_user_args().has("--lived-in-baseline")," stage=",game.siege.stage," kills=",game.kills," colliders=",game.room.solid.size())
	game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame;quit(0)
