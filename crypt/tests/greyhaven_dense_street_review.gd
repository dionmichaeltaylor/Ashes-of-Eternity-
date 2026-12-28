extends SceneTree
## Actual game camera/actor and gameplay UI, not a concept image or model-only lab.
var game:Node3D
var out:=""
func _initialize()->void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):out=arg.trim_prefix("--out=")
	call_deferred("run")
func at(pt:Vector3,label:String)->void:
	assert(not game.blocked(pt),"accessible real lane "+label)
	await game.review_at(pt)
	await game.snap(out.path_join(label))
func run()->void:
	assert(not out.is_empty());seed(371169)
	RenderingServer.render_loop_enabled=false
	game=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false);DirAccess.make_dir_recursive_absolute(out)
	game.begin_campaign(GreyhavenSiege.STAGES.size());game.player.god=true
	var active:=not OS.get_cmdline_user_args().has("--dense-baseline")
	assert(game.kills==72 and game.room.solid.size()==90+game.greyhaven_world.lived_in_collision_count+(15 if game.greyhaven_world.cohesion_active else (6 if active else 0)))
	print("DENSE STREET REAL REVIEW ready candidate=",active," liberated colliders=",game.room.solid.size())
	await at(Vector3(22.1,0,-20.6),"dense_01_liberated_east_lower")
	await at(Vector3(21.5,0,-27.7),"dense_02_liberated_east_upper")
	await at(Vector3(0,0,-1.5),"dense_03_liberated_main_street")
	game.begin_campaign(0,true);game.player.god=true
	assert(game.room.solid.size()==95+game.greyhaven_world.lived_in_collision_count+(15 if game.greyhaven_world.cohesion_active else (6 if active else 0)))
	await at(Vector3(22.1,0,-20.6),"dense_04_occupied_east_lower")
	await at(Vector3(0,0,-1.5),"dense_05_occupied_main_street")
	print("DENSE STREET REAL REVIEW PASS candidate=",active," phase=",game.siege.phase," colliders=",game.room.solid.size())
	game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame;quit(0)
