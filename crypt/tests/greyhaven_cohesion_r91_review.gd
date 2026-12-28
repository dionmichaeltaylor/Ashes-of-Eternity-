extends SceneTree
## Actual real-game R9.1 correction review, retained same fixed player camera.
var game:Node3D
var out:=""
func _initialize()->void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):out=arg.trim_prefix("--out=")
	call_deferred("run")
func at(pt:Vector3,label:String)->void:
	assert(not game.blocked(pt),"actual walkable point "+label)
	await game.review_at(pt);await game.snap(out.path_join(label))
func run()->void:
	assert(not out.is_empty());seed(710271);RenderingServer.render_loop_enabled=false
	game=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false);DirAccess.make_dir_recursive_absolute(out)
	game.begin_campaign(GreyhavenSiege.STAGES.size());game.player.god=true
	var active:bool=game.greyhaven_world.cohesion_active;assert(game.kills==72 and game.room.solid.size()==90+game.greyhaven_world.lived_in_collision_count+(15 if active else 6));print("COHESION REAL SCENE READY candidate=",active," kills=72 colliders=",game.room.solid.size())
	await at(Vector3(-22.,0,-29.2),"r91_01_liberated_west_upper")
	await at(Vector3(5.45,0,-26),"r91_02_liberated_smithy_well")
	await at(Vector3(6.8,0,-20),"r91_03_liberated_blacksmith")
	print("COHESION REAL REVIEW PASS candidate=",active," colliders=",game.room.solid.size());game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame;quit(0)
