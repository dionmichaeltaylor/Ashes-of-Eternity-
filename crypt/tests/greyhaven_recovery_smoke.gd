extends SceneTree
## Real full scene: recovery-only actual rigs, routes, RNG, source props and collision state.
var game:Node3D
var checks:=0
var failures:=0
func _initialize()->void:
	call_deferred("run")
func check(ok:bool,label:String)->void:
	checks+=1
	if not ok:
		failures+=1
		push_error("FAIL: "+label)
func run()->void:
	game=load("res://main.tscn").instantiate()
	game.save_write_enabled=false
	game.pilot=true
	root.add_child(game)
	await process_frame
	game.menu.visible=false
	game.menu.set_process(false)
	game.set_process(false)
	game.begin_campaign(0,true)
	check(game.recovery_residents.is_empty(),"no recovery actors before liberation")
	check(game.greyhaven_world.recovery_dressing.is_empty(),"no added supplies under siege")
	check(game.room.solid.size()==95+game.greyhaven_world.lived_in_collision_count+game.greyhaven_world.dense_collision_count and game.kills==0,"existing occupation state unchanged")
	var world=game.greyhaven_world
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	check(game.siege.phase=="liberated" and game.kills==72,"actual liberated checkpoint")
	check(game.residents.size()==3 and game.hub_points.size()==4,"original three services plus well unchanged")
	check(game.recovery_residents.size()==3 and world.recovery_dressing.size()==2,"actual recovery actors/props")
	check(game.room.solid.size()==90+game.greyhaven_world.lived_in_collision_count+game.greyhaven_world.dense_collision_count,"liberated colliders unchanged")
	var released_solids:=JSON.stringify(game.room.solid)
	var paths:={}
	var ids:={}
	var points:={"townswoman":Vector3(-6.5,0,-15.1),"recovery_helper":Vector3(0,0,-1.5),"rubble_worker":Vector3(0,0,-36.5)}
	for key in game.recovery_residents:
		var actor:GreyhavenRecoveryResident=game.recovery_residents[key]
		check(actor.visible and actor.active,"actual visible recovery "+key)
		check(actor.sk.get_bone_count()==28 and actor.mesh.mesh.get_surface_count()==1,"rig/PBR surface "+key)
		check(actor.mesh.mesh.resource_path.begins_with("res://art/Greyhaven"),"actual imported model "+key)
		check(bool(actor.mesh.get_instance_shader_parameter("outdoor")) and actor.mesh.visibility_range_end<=31.0,"outdoor shader/bounded render radius "+key)
		check(actor.find_children("*","CollisionObject3D",true,false).is_empty(),"no physical body or hurtbox "+key)
		paths[actor.mesh.mesh.resource_path]=true
		for i in actor.route.size():
			check(not game.point_blocked(actor.route[i],GreyhavenRecoveryResident.RADIUS),"clear actual route point "+key)
			check(game.clear_attack_line(actor.route[i],actor.route[(i+1)%actor.route.size()],GreyhavenRecoveryResident.RADIUS),"clear entire route segment "+key)
			var cell:Vector2i=game.open_nav_cell(actor.route[i])
			check(not game.nav_grid.get_point_path(game.open_nav_cell(GreyhavenSiege.FIELD_START),cell).is_empty(),"reachable route "+key)
		var target:Vector3=points[key]
		check(not game.blocked(target),"free camera location "+key)
		game.player.position=target
		game.view=target
		actor.set_active(false)
		actor.set_active(true)
		var accepted:=0.0
		var drift:=0.0
		for i in 1200:
			game.advance(1.0/60.0,1.0/60.0)
			accepted+=actor.last_walked
			var a:=actor.route[0]
			var b:=actor.route[1]
			# Navigation route is the exact authored horizontal segment. Its
			# vertical path follows the shared terrain and is tested below.
			var aa:=Vector2(a.x,a.z);var bb:=Vector2(b.x,b.z)
			var at:=Vector2(actor.position.x,actor.position.z)
			var v:=bb-aa
			var on_route:=aa+v*clampf((at-aa).dot(v)/v.length_squared(),0,1)
			drift=maxf(drift,at.distance_to(on_route))
			check(is_equal_approx(actor.position.y,game.ground(actor.position.x,actor.position.z)), "per-frame actual route grounding "+key)
		check(accepted>.8 and actor.visited>=1,"actual locomotion and loop "+key)
		check(drift<.075,"no route drift "+key)
		check(is_equal_approx(actor.position.y,game.ground(actor.position.x,actor.position.z)),"grounded "+key)
		print("RECOVERY ROUTINE ",key,": distance=",accepted," visited=",actor.visited," max drift=",drift)
		game.player.position=actor.position
		var before:=actor.position
		actor.tick_recovery(.05)
		check(actor.position.distance_to(before)<.001,"yields to nearby player "+key)
		check(not game.blocked(actor.position),"background body imposes no obstacle "+key)
		check(game.near_hub_contact()=="" or game.hub_points.has(game.near_hub_contact()),"no new interaction "+key)
		check(game.kills==72 and game.siege.phase=="liberated","no new reward "+key)
	check(paths.size()==3,"three actual distinct imported assets")
	for prop in world.recovery_dressing:
		check(prop.get_parent()==world.liberated and prop.is_visible_in_tree(),"actual recovery prop")
		var meshes: Array=prop.find_children("*","MeshInstance3D",true,false)
		check(meshes.size()==1,"one extracted original cluster")
		for mi in meshes:
			check(mi.mesh.get_surface_count()==3,"actual iron/board/endgrain PBR slots")
			check(mi.find_children("*","CollisionObject3D",true,false).is_empty(),"prop not obstacle")
			for i in mi.mesh.get_surface_count():
				check(mi.get_surface_override_material(i)!=null,"actual shared PBR material")
	for actor in game.recovery_residents.values():
		actor.free()
	game.recovery_residents.clear()
	seed(754221)
	var expected:=randf()
	seed(754221)
	game.sync_recovery_residents(true)
	check(is_equal_approx(randf(),expected),"recovery construction consumes no gameplay RNG")
	check(game.recovery_residents.size()==3 and JSON.stringify(game.room.solid)==released_solids,"rebuild maintains colliders")
	for key in game.recovery_residents:
		ids[key]=game.recovery_residents[key].get_instance_id()
	game.begin_campaign(0,true)
	check(game.room.solid.size()==95+game.greyhaven_world.lived_in_collision_count+game.greyhaven_world.dense_collision_count and game.kills==0,"occupied state reset")
	check(game.recovery_residents.values().all(func(a):return not a.visible and not a.active),"recovery actors hidden")
	check(world.recovery_dressing.all(func(p):return not p.is_visible_in_tree()),"recovery props hidden")
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	check(game.recovery_residents.size()==3 and world.recovery_dressing.size()==2,"no duplicate actors/props")
	for key in game.recovery_residents:
		check(game.recovery_residents[key].get_instance_id()==ids[key],"same reused actor "+key)
	check(JSON.stringify(game.room.solid)==released_solids,"exact original liberated collision entries")
	game.begin_crypt(0)
	check(world.get_parent()==null and not world.is_inside_tree(),"crypt detaches the outdoor world")
	for key in game.recovery_residents:
		var actor: GreyhavenRecoveryResident = game.recovery_residents[key]
		check(not actor.active and not actor.visible and not actor.is_inside_tree() and not actor.is_visible_in_tree(),"crypt contains no recovery actor "+key)
	check(world.recovery_dressing.all(func(p):return not p.is_inside_tree()),"crypt contains no recovery props")
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	check(game.recovery_residents.size()==3 and world.recovery_dressing.size()==2,"return from crypt reuses exact recovery population")
	for key in game.recovery_residents:
		var actor: GreyhavenRecoveryResident = game.recovery_residents[key]
		check(actor.get_instance_id()==ids[key] and actor.active and actor.is_visible_in_tree(),"return from crypt restores existing resident "+key)
	check(JSON.stringify(game.room.solid)==released_solids,"return from crypt preserves exact liberated collision entries")
	game.mode="menu"
	game.combat_audio.sync_game()
	await create_timer(.25).timeout
	game.combat_audio.shutdown()
	await create_timer(.20).timeout
	game.queue_free()
	await process_frame
	print("GREYHAVEN RECOVERY: ",checks," checks; ",failures," failures")
	quit(1 if failures else 0)
