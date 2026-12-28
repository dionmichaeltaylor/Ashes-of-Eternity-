extends SceneTree
## Actual R9 geometry, baked door, phase, service and full navigation gates.
var checks:=0
func _initialize()->void:call_deferred("run")
func check(ok:bool,label:String)->void:
	assert(ok,label);checks+=1
func run()->void:
	var game:Node3D=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false);game.begin_campaign(0,true)
	var w:GreyhavenWorld=game.greyhaven_world;var active:=not OS.get_cmdline_user_args().has("--cohesion-baseline")
	var spec:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://art/greyhaven/cohesion_r9/town_cohesion.json"))
	check(w.cohesion_active==active and w.dense_collision_count==(15 if active else 6),"exact R9/R8 source overlay")
	check(w.data.town_r4.homes.size()==(26 if active else 18),"actual primary homes")
	check(game.room.solid.size()==95+w.lived_in_collision_count+(15 if active else 6),"exact occupied collision count including original ten yards")
	check(w.fortification_nodes.size()==41 and game.kills==0 and game.siege.stage==0,"existing gate/perimeter and mission preserved")
	var original:Array=game.room.solid.duplicate(true)
	if active:
		for i in (spec.new_homes+spec.new_props).size():
			var item:Dictionary=(spec.new_homes+spec.new_props)[i];var c:Dictionary=spec.new_solids[i];var n:Node3D=w.get_node_or_null(NodePath(item.id))
			check(is_instance_valid(n) and n.get_meta("architecture_variant_asset")==spec.asset_overrides[item.id],"actual authored housing/stall route "+item.id)
			check((n.transform*Vector3(item.from[0],0,item.from[1])).distance_to(Vector3(c.x,0,c.z))<.001,"exact visual-collider placement")
			check(game.point_blocked(Vector3(c.x,0,c.z),.35),"actual permanent new building collider")
		for item in w.data.town_r4.homes:
			var n:Node3D=w.get_node(NodePath(String(item.id)))
			check(n.get_meta("architecture_variant_asset")==spec.asset_overrides[item.id],"all 26 homes use coherent actual detailed variants")
		for id in ["well","main_gate_arch","gate_west_tower","gate_east_tower","northwest_tower","northeast_tower","southwest_tower","southeast_tower"]:
			var n:Node3D=w.get_node_or_null(NodePath(id))
			check(is_instance_valid(n) and String(n.get_meta("architecture_variant_asset")).begins_with("cohesion_r9/"),"actual landmark/tower mesh route "+id)
		var plaster:StandardMaterial3D=w.material_cache["GH_Plaster"]
		check(plaster.albedo_texture.resource_path.ends_with("HistoricLimeWall_A.jpg") and plaster.albedo_texture.get_width()==1024 and plaster.normal_enabled and plaster.roughness_texture!=null and plaster.ao_enabled,"actual genuine lime-wall 1K PBR")
		check(is_instance_valid(w.cohesion_door) and w.cohesion_door.get_parent().name=="homea","actual high-to-low baked doorway attached to correct source facade")
		var door_tri:=0
		for mi:MeshInstance3D in w.cohesion_door.find_children("*","MeshInstance3D",true,false):
			for i in mi.mesh.get_surface_count():
				var material:StandardMaterial3D=mi.get_surface_override_material(i)
				check(material.albedo_texture!=null and material.albedo_texture.get_width()==1024 and material.normal_texture!=null and material.roughness_texture!=null,"actual baked original door atlas preserved, no generic texture override")
				var a:Array=mi.mesh.surface_get_arrays(i);door_tri+=int(a[Mesh.ARRAY_INDEX].size()/3)
			var box:AABB=mi.global_transform*mi.get_aabb();var c:Dictionary={}
			for solid in w.data.solid:
				if solid.label=="homea":c=solid
			check(not c.is_empty() and box.position.x>=c.x-c.w*.5-.01 and box.end.x<=c.x+c.w*.5+.01 and box.position.z>=c.z-c.d*.5-.01 and box.end.z<=c.z+c.d*.5+.01,"measured sculpted entrance inside original collision footprint")
		check(door_tri==5096,"exact original 5096 triangle baked asset")
		check(is_instance_valid(w.cohesion_window) and w.cohesion_window.get_parent()==w.cohesion_door.get_parent(),"actual matching baked window attached to same measured facade")
		var window_tri:=0
		for mi:MeshInstance3D in w.cohesion_window.find_children("*","MeshInstance3D",true,false):
			for i in mi.mesh.get_surface_count():
				var mat:StandardMaterial3D=mi.get_surface_override_material(i)
				check(mat.albedo_texture.get_width()==1024 and mat.normal_texture.get_width()==1024 and mat.roughness_texture.get_width()==1024 and mat.emission_texture.get_width()==1024,"actual preserved downsampled four-map Gothic atlas")
				var a:Array=mi.mesh.surface_get_arrays(i);window_tri+=int(a[Mesh.ARRAY_INDEX].size()/3)
		check(window_tri==5564,"original 5564 triangle window geometry")
		check(w.floor_material.get_shader_parameter("street_mask").resource_path.ends_with("CohesiveTownContactMask.png"),"existing packed terrain mask R9 contact only")
		check(w.dense_lamps.size()==4,"only four bounded density review lights incl previous R8 two")
	else:
		check(not is_instance_valid(w.cohesion_door) and not w.material_cache["GH_Plaster"].albedo_texture.resource_path.contains("HistoricLimeWall"),"exact retained R8 art flag")
	var targets:=[]
	for q in w.data.group_centers:targets.append(Vector3(q[0],0,q[1]))
	for q in w.review_points.values()+game.hub_points.values():targets.append(q)
	for q in spec.review_points.values():targets.append(Vector3(q[0],q[1],q[2]))
	for freed in [false,true]:
		if freed:game.begin_campaign(GreyhavenSiege.STAGES.size())
		check(game.room.solid.size()==(90 if freed else 95)+w.lived_in_collision_count+(15 if active else 6),"exact both colliders")
		var start:Vector2i=game.open_nav_cell(GreyhavenSiege.FIELD_START)
		for pt in targets:
			check(not game.point_blocked(pt,.44),"actual group/service/frontage approach clear")
			check(not game.nav_grid.get_point_path(start,game.open_nav_cell(pt)).is_empty(),"actual navigation across occupied/recovered town")
		if active:check(is_equal_approx(w.cohesion_window_material.emission_energy_multiplier,.85 if freed else .035),"phased baked amber window")
		for q in w.dense_lamps:check(not q.shadow_enabled and q.omni_range<3.81 and (q.light_energy>.9 if freed else is_zero_approx(q.light_energy)),"actual phased, short-range practical")
		for q in w.data.town_r4.blockers:check(game.point_blocked(Vector3(q.at[0],0,q.at[1]),.35)!=freed,"actual burning shortcut reopens")
		if freed:
			check(game.kills==72 and game.siege.phase=="liberated","actual full recovery state")
			for id in game.recovery_residents:
				var actor:Node3D=game.recovery_residents[id]
				for i in actor.route.size():check(not game.point_blocked(actor.route[i],.44) and game.clear_attack_line(actor.route[i],actor.route[(i+1)%actor.route.size()],.44),"actual resident route")
	game.begin_campaign(0,true);check(game.room.solid==original,"exact reset no duplicates")
	print("GREYHAVEN COHESION R9 SMOKE PASS ",checks," assertions; active=",active," occupied=",game.room.solid.size())
	game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame;quit(0)
