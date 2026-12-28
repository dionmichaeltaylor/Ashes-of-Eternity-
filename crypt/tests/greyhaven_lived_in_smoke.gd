extends SceneTree
## Exact native main scene, both phase lifecycles and actual navigation.
var game:Node3D
var checks:=0
var failures:=0
func _initialize()->void:call_deferred("run")
func check(ok:bool,label:String)->void:
	checks+=1
	if not ok:
		failures+=1
		push_error("LIVED-IN FAIL "+label)
func run()->void:
	seed(928721)
	game=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game)
	await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false)
	game.begin_campaign(0,true)
	var world=game.greyhaven_world
	var baseline:=OS.get_cmdline_user_args().has("--lived-in-baseline")
	if baseline:
		check(world.lived_in_collision_count==0 and not is_instance_valid(world.lived_in),"exact retained baseline flag")
		check(game.room.solid.size()==95+world.dense_collision_count,"baseline occupied collider count")
		game.begin_campaign(GreyhavenSiege.STAGES.size())
		check(game.room.solid.size()==90+world.dense_collision_count and game.kills==72,"baseline liberated collider count")
	else:
		var dressing:GreyhavenLivedInDressing=world.lived_in
		var extra:=0 if OS.get_cmdline_user_args().has("--central-garden-baseline") else 1
		check(is_instance_valid(dressing) and dressing.collision_count==10+extra,"actual ten enclosed yards")
		check(game.room.solid.size()==105+extra+world.dense_collision_count and game.kills==0,"actual occupied original + ten intentional yard solids")
		check(dressing.trees.size()==8+extra,"actual eight imported CC0 canopy mesh instances")
		check(dressing.permanent_root.visible and not dressing.recovered_root.visible,"no restored market fixtures before liberation")
		check(dressing.instances.always>=80 and dressing.instances.liberated>=12,"actual instanced source props and staged goods")
		check(dressing.triangles.always+maxi(dressing.triangles.occupied,dressing.triangles.liberated)<385000,"bounded unculled additional source triangles")
		check(dressing.batches.size()<85,"spatial batches instead of independent prop drawcalls")
		var keep=game.room.solid.duplicate(true)
		var old:=[]
		for r in keep:
			if not String(r.get("label","")).begins_with("lived_yard_"):old.append(r)
		check(old.size()==95+world.dense_collision_count,"all original occupied collision entries still present")
		var yard_labels:Dictionary={}
		for r in keep:
			if not String(r.get("label","")).begins_with("lived_yard_"):continue
			yard_labels[r.label]=true
			var p:=Vector3(r.x,0,r.z)
			check(game.point_blocked(p,.35),r.label+" actual visible closed-yard collider")
		check(yard_labels.size()==10+extra,"unique stable yard identities")
		# All authored combat centers, street route points, services and review
		# points remain navigation-reachable through the real gameplay AStar grid.
		var from:Vector2i=game.open_nav_cell(GreyhavenSiege.FIELD_START)
		for p in world.data.group_centers:
			var at:=Vector3(p[0],0,p[1]);check(not game.blocked(at),"actual spawn-group centroid clear")
			check(not game.nav_grid.get_point_path(from,game.open_nav_cell(at)).is_empty(),"actual occupied combat center reachable")
		for key in game.hub_points:
			var p:Vector3=game.hub_points[key];check(not game.blocked(p),"actual service approach "+key)
			check(not game.nav_grid.get_point_path(from,game.open_nav_cell(p)).is_empty(),"actual occupied route to service "+key)
		for key in world.review_points:
			var p:Vector3=world.review_points[key];check(not game.blocked(p),"actual review point clear "+key)
			check(not game.nav_grid.get_point_path(from,game.open_nav_cell(p)).is_empty(),"actual occupied review path "+key)
		var tree:MeshInstance3D=dressing.trees[0]
		check(tree.mesh.get_surface_count()==3 and tree.get_aabb().size.y>3.0,"actual three-surface source tree and canopy geometry")
		for surface in tree.mesh.get_surface_count():
			var m:=tree.get_surface_override_material(surface) as StandardMaterial3D
			check(m!=null and m.albedo_texture!=null and m.normal_texture!=null and m.roughness_texture!=null,"real imported source PBR tree surface "+str(surface))
			if m:
				check(m.transparency==BaseMaterial3D.TRANSPARENCY_DISABLED,"opaque genuine canopy geometry")
				check(m.albedo_texture.get_width()<=512 and m.albedo_texture.get_height()<=512,"bounded imported botanical map")
		check(tree in world.occlusion_meshes,"real canopy participates in existing camera cutaway")
		var centre:=tree.global_position+Vector3.UP*1.5
		world.update_camera_occlusion(centre+Vector3(0,3,8),centre-Vector3(0,0,6),.8)
		check(int(world.occlusion_values.get(tree,Vector2.ZERO).y)>0,"actual camera ray fades foreground canopy")
		world.update_camera_occlusion(Vector3(0,90,90),Vector3(0,90,95),.8)
		check(int(world.occlusion_values.get(tree,Vector2.ZERO).y)==0,"actual canopy opacity restored")
		world.set_quality(0)
		check(tree.visibility_range_end==27.0,"low-quality tree range bounded")
		world.set_quality(2)
		check(tree.visibility_range_end==42.0,"high-quality tree range bounded")
		game.begin_campaign(GreyhavenSiege.STAGES.size())
		check(game.room.solid.size()==100+extra+world.dense_collision_count and game.kills==72 and game.siege.phase=="liberated","all original milestones and two-phase obstacle states")
		check(dressing.recovered_root.visible and not dressing.occupied_root.visible,"actual recovery-only lanterns and market fixtures visible")
		check(game.residents.size()==3 and game.recovery_residents.size()==3,"all six friendly people retained")
		for key in game.recovery_residents:
			var actor:Node3D=game.recovery_residents[key]
			for i in actor.route.size():check(not game.point_blocked(actor.route[i],.44) and game.clear_attack_line(actor.route[i],actor.route[(i+1)%actor.route.size()],.44),"actual liberated civilian route "+key)
		for key in game.hub_points:
			var p:Vector3=game.hub_points[key];check(not game.nav_grid.get_point_path(game.open_nav_cell(GreyhavenSiege.FIELD_START),game.open_nav_cell(p)).is_empty(),"actual liberated path to service "+key)
		var id:=dressing.get_instance_id();game.begin_campaign(0,true)
		check(world.lived_in.get_instance_id()==id and world.lived_in.trees.size()==8+extra,"reuse same authored properties on reset")
		check(game.room.solid.size()==105+extra+world.dense_collision_count and not dressing.recovered_root.visible,"exact occupied reset no duplicated collider")
		game.begin_crypt(0)
		check(not dressing.is_inside_tree(),"crypt no outdoor props leakage")
		game.begin_campaign(GreyhavenSiege.STAGES.size())
		check(world.lived_in.get_instance_id()==id and game.room.solid.size()==100+extra+world.dense_collision_count and dressing.recovered_root.is_visible_in_tree(),"restore same yard art and collision")
		print("LIVED IN ACTUAL: triangles ",dressing.triangles," instances ",dressing.instances," batches ",dressing.batches.size()," all surfaces before frustum culling ",dressing.surface_calls)
	game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame
	print("GREYHAVEN LIVED-IN: ",checks," checks; ",failures," failures; baseline=",baseline)
	quit(1 if failures else 0)
