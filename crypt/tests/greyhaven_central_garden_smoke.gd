extends SceneTree
var game:Node3D
var checks:=0
var failures:=0
func _initialize()->void:call_deferred("run")
func check(ok:bool,what:String)->void:
	checks+=1
	if not ok:failures+=1;push_error("CENTRAL GARDEN FAIL: "+what)
func routes(world:GreyhavenWorld)->void:
	var start=game.open_nav_cell(GreyhavenSiege.FIELD_START)
	for group in world.data.group_centers:
		var at:=Vector3(group[0],0,group[1])
		check(not game.blocked(at) and not game.nav_grid.get_point_path(start,game.open_nav_cell(at)).is_empty(),"combat group route")
	for key in game.hub_points:
		var p:Vector3=game.hub_points[key];check(not game.blocked(p) and not game.nav_grid.get_point_path(start,game.open_nav_cell(p)).is_empty(),"original service "+key)
	for key in world.review_points:
		var p:Vector3=world.review_points[key];check(not game.blocked(p) and not game.nav_grid.get_point_path(start,game.open_nav_cell(p)).is_empty(),"original review point "+key)
func run()->void:
	seed(928721);game=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false);game.begin_campaign(0,true)
	var world:GreyhavenWorld=game.greyhaven_world
	var removed:=OS.get_cmdline_user_args().has("--central-garden-baseline")
	var dressing=world.lived_in
	check(dressing.central_enabled!=removed,"exact independently reversible landmark flag")
	check(world.lived_in_collision_count==(10 if removed else 11),"exact added authored collider count")
	check(game.room.solid.size()==(105 if removed else 106)+world.dense_collision_count,"occupied count")
	check(game.room.solid.filter(func(b):return b.get("label","")=="Well").size()==1,"one original communal well collision only")
	check(world.get_node_or_null("well")!=null,"original actual well retained")
	check(game.hub_points.well==Vector3(5.45,0,-26),"original well access position")
	routes(world)
	if not removed:
		var tree:MeshInstance3D=dressing.trees.back()
		check(tree.name=="Mature communal well tree" and tree.get_aabb().size.y*tree.scale.y>7.5,"actual mature tree scale")
		check(tree.mesh.get_surface_count()==3,"actual branch, leaf and trunk surfaces")
		check(tree in world.occlusion_meshes,"camera cutaway registration")
		check(game.room.solid.filter(func(b):return b.get("label","")=="lived_yard_central_well_garden").size()==1,"exact visible stone-edged garden collider")
		check(game.point_blocked(Vector3(11.3,0,-25.2),.35),"garden roots not traversable")
		for i in tree.mesh.get_surface_count():
			var m:=tree.get_surface_override_material(i) as StandardMaterial3D
			check(m!=null and m.normal_texture!=null and m.albedo_texture!=null and m.roughness_texture!=null and m.transparency==BaseMaterial3D.TRANSPARENCY_DISABLED,"real opaque source PBR surface")
		var centre:=tree.global_position+Vector3.UP*1.5
		world.update_camera_occlusion(centre+Vector3(0,3,8),centre-Vector3(0,0,6),.8)
		check(int(world.occlusion_values.get(tree,Vector2.ZERO).y)>0,"native mature tree cutaway activates")
		world.update_camera_occlusion(Vector3(0,90,90),Vector3(0,90,95),.8)
		check(int(world.occlusion_values.get(tree,Vector2.ZERO).y)==0,"native mature tree restored when not obstructing")
		for key in ["GardenSeat","CurbA","CurbC","CentralTree"]:check(dressing.mesh_cache.has(key),"actual imported "+key)
	check(dressing.occupied_root.visible and not dressing.recovered_root.visible,"occupation stage")
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	check(game.room.solid.size()==(100 if removed else 101)+world.dense_collision_count and game.kills==72 and game.siege.phase=="liberated","exact liberated count and original milestone")
	check(not dressing.occupied_root.visible and dressing.recovered_root.visible,"recovery stage")
	routes(world)
	var id=dressing.get_instance_id();game.begin_campaign(0,true)
	check(world.lived_in.get_instance_id()==id and game.room.solid.size()==(105 if removed else 106)+world.dense_collision_count,"reset exact count no duplicate garden")
	game.begin_crypt(0);check(not dressing.is_inside_tree(),"crypt no garden leakage")
	game.begin_campaign(GreyhavenSiege.STAGES.size());check(world.lived_in.get_instance_id()==id and game.room.solid.size()==(100 if removed else 101)+world.dense_collision_count,"restore true scene")
	print("CENTRAL GARDEN actual triangles=",dressing.triangles," instances=",dressing.instances," batches=",dressing.batches.size())
	game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame
	print("GREYHAVEN CENTRAL GARDEN: ",checks," checks, ",failures," failures, baseline=",removed)
	quit(1 if failures else 0)
