extends SceneTree
## Actual matched gameplay entry point and fixed ordinary camera. No preview
## concept, standalone Blender render, or altered camera/renderer.
var game:Node3D
var out:=""
func _initialize()->void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):out=a.trim_prefix("--out=")
	call_deferred("run")
func at(pt:Vector3,label:String)->void:
	assert(not game.point_blocked(pt,.44),"actual walkable point "+label)
	var start:Vector2i=game.open_nav_cell(GreyhavenSiege.FIELD_START)
	assert(not game.nav_grid.get_point_path(start,game.open_nav_cell(pt)).is_empty(),"actual route "+label)
	if out.is_empty():return
	await game.review_at(pt)
	await game.snap(out.path_join(label))
func run()->void:
	seed(728917);RenderingServer.render_loop_enabled=false
	game=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false)
	if not out.is_empty():DirAccess.make_dir_recursive_absolute(out)
	game.begin_campaign(0,true);game.player.god=true;assert(game.room.solid.size()==121)
	if game.greyhaven_world.surface_relief_active and not out.is_empty():
		var uploaded:=0
		for inst in game.greyhaven_world.foliage:
			var records:PackedVector3Array=inst.get_meta("relief_positions")
			assert(records.size()==inst.multimesh.instance_count)
			for j in records.size():
				var actual:Vector3=inst.multimesh.get_instance_transform(j).origin
				assert(actual.distance_to(records[j])<.0002,"actual native MultiMesh buffer agrees with submitted transforms")
				uploaded+=1
		print("NATIVE REAL FOLIAGE TRANSFORMS VERIFIED ",uploaded)
	await at(Vector3(0,0,29.5),"01_approach")
	await at(Vector3(0,0,18.8),"02_gate")
	await at(Vector3(0,0,-1.5),"03_main_street")
	await at(Vector3(22.1,0,-20.6),"04_east")
	game.begin_campaign(GreyhavenSiege.STAGES.size());game.player.god=true;assert(game.kills==72 and game.room.solid.size()==116)
	await at(Vector3(0,0,-13.2),"05_tavern")
	await at(Vector3(8.1,0,-28.2),"06_square")
	await at(Vector3(21.5,0,-27.7),"07_east_terrace")
	await at(Vector3(-24,0,-12),"08_west_terrace")
	print(("SURFACE RELIEF REVIEW ROUTES PASS candidate=" if out.is_empty() else "SURFACE RELIEF NATIVE REVIEW PASS candidate="),game.greyhaven_world.surface_relief_active)
	game.mode="menu";game.combat_audio.sync_game();game.combat_audio.shutdown();game.queue_free();await process_frame;quit(0)
