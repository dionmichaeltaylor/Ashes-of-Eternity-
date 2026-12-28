extends SceneTree
## Exact normal-camera matched visual diagnostic. Copy unchanged to baseline.
var game:Node3D
var output:=""
func _initialize()->void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			output=arg.trim_prefix("--out=")
	call_deferred("run")
func at(point:Vector3,label:String,seconds:=.75)->void:
	assert(not game.blocked(point),label+": unblocked actual approach")
	if output.is_empty():
		game.player.position=point
		game.view=point
		game.dist=18.0
		game.go(seconds)
	else:
		await game.review_at(point)
		await game.review_settle(seconds)
		await game.snap(output.path_join(label))
func run()->void:
	seed(928721)
	game=load("res://main.tscn").instantiate()
	game.save_write_enabled=false
	game.pilot=true
	root.add_child(game)
	await process_frame
	game.menu.visible=false
	game.menu.set_process(false)
	game.set_process(false)
	if not output.is_empty():
		DirAccess.make_dir_recursive_absolute(output)
	game.begin_campaign(0,true)
	game.player.god=true
	await at(Vector3(-6.5,0,-15.1),"recovery_01_occupied_commons")
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	game.player.god=true
	await at(Vector3(-6.5,0,-15.1),"recovery_02_liberated_table_a",1.20)
	await at(Vector3(3.4,0,-14.0),"recovery_03_liberated_table_b",1.1)
	game.begin_campaign(0,true)
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	game.player.god=true
	await at(Vector3(0,0,-1.5),"recovery_04_liberated_main_street",1.25)
	game.begin_campaign(0,true)
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	game.player.god=true
	await at(Vector3(0,0,-36.5),"recovery_05_liberated_postern",1.6)
	print("RECOVERY REVIEW: actual stage=",game.siege.stage," kills=",game.kills," colliders=",game.room.solid.size())
	game.mode="menu"
	game.combat_audio.sync_game()
	await create_timer(.25).timeout
	game.combat_audio.shutdown()
	await create_timer(.20).timeout
	game.queue_free()
	await process_frame
	quit(0)
