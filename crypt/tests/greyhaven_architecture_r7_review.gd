extends SceneTree
## Native actual main-scene camera in occupied and liberated town. Same seeded simulation and player positions.
## Pass --architecture-baseline to compare exact 0.3.5 R6.1 environment. No player/HUD test substitution.
var game:Node3D
var out:=""
func _initialize()->void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out=arg.trim_prefix("--out=")
	call_deferred("run")
func at(pt:Vector3,label:String)->void:
	assert(not game.blocked(pt),"accessible actual gameplay point "+label)
	await game.review_at(pt)
	await game.snap(out.path_join(label))
func run()->void:
	assert(not out.is_empty())
	seed(728917)
	RenderingServer.render_loop_enabled = false
	game=load("res://main.tscn").instantiate()
	game.save_write_enabled=false
	game.pilot=true
	root.add_child(game)
	await process_frame
	game.menu.visible=false
	game.menu.set_process(false)
	game.set_process(false)
	DirAccess.make_dir_recursive_absolute(out)
	game.begin_campaign(0,true)
	game.player.god=true
	var points:Dictionary=game.review_world_points()
	print("ARCH R7 REAL SCENE READY candidate=",game.greyhaven_world.architecture_r7," occupied colliders=",game.room.solid.size())
	await at(points.tavern,"arch_01_occupied_tavern")
	await at(points.main_street,"arch_02_occupied_main_street")
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	game.player.god=true
	assert(game.siege.phase=="liberated" and game.kills==72 and game.room.solid.size()==90+game.greyhaven_world.lived_in_collision_count+game.greyhaven_world.dense_collision_count)
	await at(points.tavern,"arch_03_liberated_tavern")
	await at(points.main_street,"arch_04_liberated_main_street")
	await at(points.north_lane,"arch_05_liberated_north_lane")
	assert(game.siege.phase=="liberated" and game.kills==72 and game.room.solid.size()==90+game.greyhaven_world.lived_in_collision_count+game.greyhaven_world.dense_collision_count)
	print("GREYHAVEN ARCHITECTURE REAL REVIEW PASS candidate=",game.greyhaven_world.architecture_r7," stage=",game.siege.stage," kills=",game.kills," colliders=",game.room.solid.size())
	game.mode="menu"
	game.combat_audio.sync_game()
	await create_timer(.25).timeout
	game.combat_audio.shutdown()
	await create_timer(.20).timeout
	game.queue_free()
	await process_frame
	quit(0)
