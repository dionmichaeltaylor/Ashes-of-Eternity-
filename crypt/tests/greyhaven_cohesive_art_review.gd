extends SceneTree
## Actual native game scene, camera, actor, quest UI, regional art and matching baseline.
## With no --out, all actual route and collision assertions still execute headless.
var game:Node3D
var out:=""
var failures:=0
func _initialize()->void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):out=arg.trim_prefix("--out=")
	call_deferred("run")
func at(p:Vector3,label:String)->void:
	if game.point_blocked(p,.44):
		failures+=1;push_error("COHESIVE CAMERA FAIL: blocked actual point "+label);return
	var start:Vector2i=game.open_nav_cell(GreyhavenSiege.FIELD_START)
	if game.nav_grid.get_point_path(start,game.open_nav_cell(p)).is_empty():
		failures+=1;push_error("COHESIVE CAMERA FAIL: missing actual field approach path "+label);return
	if out.is_empty():
		game.player.position=p;game.view=p;game.dist=18;game.go(.75)
	else:
		await game.review_at(p);await game.snap(out.path_join(label))
func run()->void:
	seed(728917)
	RenderingServer.render_loop_enabled=false
	game=load("res://main.tscn").instantiate()
	game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false)
	if not out.is_empty():DirAccess.make_dir_recursive_absolute(out)
	game.begin_campaign(0,true);game.player.god=true
	var w:GreyhavenWorld=game.greyhaven_world
	var baseline:=OS.get_cmdline_user_args().has("--dense-baseline")
	assert(w.dense_collision_count==(0 if baseline else (6 if OS.get_cmdline_user_args().has("--cohesion-baseline") else 15)))
	assert(w.lived_in_collision_count==(10 if OS.get_cmdline_user_args().has("--central-garden-baseline") else 11))
	assert(w.ground_art_enabled != OS.get_cmdline_user_args().has("--ground-art-baseline"))
	assert(game.room.solid.size()==95+w.dense_collision_count+w.lived_in_collision_count)
	await at(Vector3(0,0,-1.5),"01_occupied_main_street")
	await at(Vector3(22.1,0,-20.6),"02_occupied_dense_east_lane")
	await at(Vector3(8.1,0,-28.2),"03_occupied_central_well")
	await at(Vector3(0,0,18.8),"08_occupied_south_gate")
	game.begin_campaign(GreyhavenSiege.STAGES.size());game.player.god=true
	assert(game.kills==72 and game.siege.phase=="liberated" and game.room.solid.size()==90+w.dense_collision_count+w.lived_in_collision_count)
	await at(Vector3(8.1,0,-28.2),"04_liberated_central_well")
	await at(Vector3(21.5,0,-27.7),"05_liberated_dense_east_upper")
	await at(Vector3(0,0,-13.2),"06_liberated_tavern_market")
	await at(Vector3(6.8,0,-20),"07_liberated_smithy")
	await at(Vector3(-22,0,-29.2),"09_liberated_west_upper_lane")
	await at(Vector3(-24,0,-12),"10_liberated_west_lower_lane")
	await at(Vector3(13.6,0,-16),"11_liberated_market_frontage")
	# Verify the actual central landmark remains independently reversible and the normal-camera
	# cutaway restores it instead of leaving foliage permanently transparent.
	if w.lived_in.central_enabled:
		var tree:MeshInstance3D=w.lived_in.trees.back()
		var centre:=tree.global_position+Vector3.UP*1.5
		w.update_camera_occlusion(centre+Vector3(0,3,8),centre-Vector3(0,0,6),.8)
		assert(int(w.occlusion_values.get(tree,Vector2.ZERO).y)>0,"central canopy camera cutaway activates")
		w.update_camera_occlusion(Vector3(0,90,90),Vector3(0,90,95),.8)
		assert(int(w.occlusion_values.get(tree,Vector2.ZERO).y)==0,"central canopy cutaway restores")
	print("COHESIVE ACTUAL REVIEW: failures=",failures," stage=",game.siege.stage," kills=",game.kills," colliders=",game.room.solid.size()," dense=",w.dense_collision_count," yard=",w.lived_in_collision_count," ground=",w.ground_art_enabled)
	game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame
	quit(1 if failures else 0)
