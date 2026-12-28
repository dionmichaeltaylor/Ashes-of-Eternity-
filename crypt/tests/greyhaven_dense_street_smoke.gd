extends SceneTree
## Actual playable scene, authored terrace visual/solid matching, cell routes and retained quest state.
var checks:=0
func _initialize()->void:call_deferred("run")
func check(ok:bool,label:String)->void:
	assert(ok,label);checks+=1
func run()->void:
	var game:Node3D=load("res://main.tscn").instantiate()
	game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false)
	game.begin_campaign(0,true)
	var world:GreyhavenWorld=game.greyhaven_world
	var active:=not OS.get_cmdline_user_args().has("--dense-baseline")
	var extended:=world.cohesion_active
	var spec:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://art/greyhaven/dense_r8/dense_street.json"))
	check(world.dense_collision_count==(15 if extended else (6 if active else 0)),"exact six intentional new solid structures")
	check(world.data.town_r4.homes.size()==(26 if extended else (18 if active else 12)),"actual home placement count")
	check(game.room.solid.size()==95+world.lived_in_collision_count+(15 if extended else (6 if active else 0)),"exact occupied collision count retained/yards/dense")
	check(game.kills==0 and game.siege.stage==0,"original starting quest")
	var t0:Array=game.room.solid.duplicate(true)
	var targets:=Array(world.data.group_centers).map(func(q):return Vector3(q[0],0,q[1]))
	for q in world.review_points.values()+game.hub_points.values():targets.append(q)
	for q in spec.review_points.values():targets.append(Vector3(q[0],q[1],q[2]))
	for i in spec.new_homes.size():
		var item:Dictionary=spec.new_homes[i];var n:Node3D=world.get_node_or_null(NodePath(item.id))
		check(is_instance_valid(n)==active,"actual authored rowhouse "+item.id)
		var r:Dictionary=spec.new_solids[i];var at:=Vector3(r.x,0,r.z)
		check(game.point_blocked(at,.35)==active,"actual matching residential collider "+item.id)
		if active:
			check(String(n.get_meta("architecture_variant_asset")).begins_with("dense_r8/"),"actual refined imported art route")
			check((n.transform*Vector3(item.from[0],0,item.from[1])).distance_to(at)<.001,"actual visual footprint transform exact")
			for mesh:MeshInstance3D in n.find_children("*","MeshInstance3D",true,false):
				for si in mesh.mesh.get_surface_count():check(mesh.get_surface_override_material(si)!=null,"all authored masonry/slate/sash PBR")
	if active:
		for id in spec.asset_overrides:
			var detail:=world.get_node(NodePath(String(id)))
			check(detail.get_meta("architecture_variant_asset")==spec.asset_overrides[id],"eleven detailed asset routes "+id)
		var mask:Texture2D=world.floor_material.get_shader_parameter("street_mask")
		check(mask.resource_path.ends_with("CohesiveTownContactMask.png" if extended else "DenseStreetContactMask.png") and mask.get_width()==768,"existing packed road mask with rebaked footprint contact")
		for item in spec.moves:
			var rects:Array=world.data.occupation_solids if item.phase=="occupied" else world.data.solid
			check(rects.any(func(r):return r.label==item.id and r.x==item.at[0] and r.z==item.at[1]),"moved geometry collider record same "+item.id)
	check(world.dense_lamps.size()==(4 if extended else (2 if active else 0)),"exact bounded practical light count")
	for phase in [false,true]:
		if phase:game.begin_campaign(GreyhavenSiege.STAGES.size())
		var start:Vector2i=game.open_nav_cell(GreyhavenSiege.FIELD_START)
		check(game.room.solid.size()==(90 if phase else 95)+world.lived_in_collision_count+(15 if extended else (6 if active else 0)),"both phases counts")
		for q in targets:
			check(not game.point_blocked(q,.44),"actual combat/service/review cell clear "+str(q))
			check(not game.nav_grid.get_point_path(start,game.open_nav_cell(q)).is_empty(),"actual AStar path intact "+str(q))
		for lamp in world.dense_lamps:
			check(not lamp.shadow_enabled and lamp.omni_range<=3.8+.01 and (lamp.light_energy>0.9 if phase else lamp.light_energy==0.0),"actual phased unshadowed wall lantern")
		for item in world.data.town_r4.blockers:
			check(game.point_blocked(Vector3(item.at[0],0,item.at[1]),.35)!=phase,"occupied wreck and opened shortcut")
		if phase:
			check(game.siege.phase=="liberated" and game.kills==72,"original liberated campaign unchanged")
			for id in game.recovery_residents:
				var actor:Node3D=game.recovery_residents[id]
				for i in actor.route.size():
					check(not game.point_blocked(actor.route[i],.44) and game.clear_attack_line(actor.route[i],actor.route[(i+1)%actor.route.size()],.44),"actual restored resident path "+id)
	game.begin_campaign(0,true)
	check(game.room.solid==t0,"exact phase reset no duplicates")
	print("GREYHAVEN DENSE STREET SMOKE PASS ",checks," assertions; active=",active," colliders=",game.room.solid.size())
	game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame
	quit(0)
