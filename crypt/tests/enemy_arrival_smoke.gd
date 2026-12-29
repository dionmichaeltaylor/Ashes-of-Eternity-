extends SceneTree
## Actual native scene, staged arrival and corpse lifecycle. No screenshot
## mock, no private save writes, no premature damage or reward notification.
var game: Node3D
var checks := 0
var failures := 0
func _initialize() -> void:
	call_deferred("run")
func check(ok: bool, note: String) -> void:
	checks+=1
	if ok:print("PASS: ",note)
	else:
		failures+=1
		push_error("FAIL: "+note)
func step(e: Enemy,seconds: float) -> void:
	for _i in ceili(seconds*60.0):e.tick(1.0/60.0)
func run() -> void:
	game=load("res://main.tscn").instantiate()
	game.save_write_enabled=false
	game.pilot=true
	root.add_child(game)
	await process_frame
	game.menu.visible=false
	game.menu.set_process(false)
	game.set_process(false)
	game.begin_campaign(0,true)
	var walker: Enemy=game.enemies.filter(func(e): return e.kind=="HuskMan")[0]
	var target:=Vector3(2,0,23)
	var origin:=Vector3(4.4,0,23)
	target.y=game.ground(target.x,target.z);origin.y=game.ground(origin.x,origin.z)
	walker.spawn(target,.2,{mode="walk",origin=origin})
	check(not walker.visible and walker.state=="rise" and walker.position.distance_to(origin)<.01,"actual walker anticipates offscreen/hidden origin")
	step(walker,.21)
	check(walker.visible and walker.state=="rise" and float(walker.mesh.get_instance_shader_parameter("arrival_visibility"))<.3,"actual moving mesh fades into entry instead of blink")
	var hp_before: float = game.player.hp
	step(walker,.4)
	check(walker.position.distance_to(origin)>.5 and walker.position.distance_to(target)>.1 and walker.gait>.2,"actual animation-driven walking arrival traverses route")
	var hp:=walker.hp
	walker.hurt(4.0,Vector3.FORWARD)
	check(walker.hp==hp and game.player.hp==hp_before,"pre-active entrance cannot deal or receive combat hit")
	step(walker,.55)
	check(walker.state=="chase" and walker.visible and walker.position.distance_to(target)<.3 and float(walker.mesh.get_instance_shader_parameter("arrival_visibility"))>=.99,"grounded walker completes actual visible entrance and becomes targetable")
	walker.hurt(1.0,Vector3.FORWARD)
	check(walker.hp<hp,"active arriving walker accepts actual damage; no lingering immunity")
	game.begin_campaign(0,true)
	var hollow: Enemy=game.enemies.filter(func(e): return e.kind=="AshenHollow")[0]
	target=Vector3(-2,0,23)
	target.y=game.ground(target.x,target.z)
	hollow.spawn(target,.1,{mode="hollow",origin=target})
	step(hollow,.46)
	check(hollow.visible and hollow.state=="rise" and hollow.position.distance_to(target)<.01,"Hollow collision root stays at actual ground point")
	check(hollow.tilt.position.y<-.3 and is_instance_valid(hollow.entrance_fx) and hollow.entrance_fx.visible and hollow.entrance_fx.active,"actual skinned Hollow partially underground with visible crack/soil effect")
	check(hollow.entrance_fx.progress>0.1 and hollow.entrance_fx.progress<.8 and hollow.entrance_fx.clumps.multimesh.instance_count==10 and hollow.entrance_fx.dust.use_fixed_seed,"bounded actual fissure, soil clumps and fixed-seed dust resources")
	hp=hollow.hp
	hollow.hurt(4.0,Vector3.BACK)
	check(hollow.hp==hp,"buried Hollow cannot receive invisible hit")
	step(hollow,.9)
	check(hollow.state=="chase" and absf(hollow.tilt.position.y)<.001 and not hollow.entrance_fx.active,"ground emergence completes in ordinary chase pose")
	hollow.hurt(1.0,Vector3.BACK)
	check(hollow.hp<hp,"fully emerged Hollow accepts actual damage")
	step(hollow,2.0)
	check(not hollow.entrance_fx.visible,"emergence residue hides after bounded tail")
	# Real encounter route generates a staged entrance for every first group
	# member, with real registered IDs and no duplicate extra reward.
	game.begin_campaign(0,true)
	game.player.position=game.siege.location()+Vector3(0,0,3.5)
	game.siege_tick(.1)
	var enemies: Array=game.enemies.filter(func(e): return e.on)
	check(enemies.size()==4 and game.siege.active_ids.size()==4,"existing encounter counts unchanged")
	check(enemies.all(func(e): return e.arrival_mode=="walk" and not game.blocked(e.position)),"actual quest group uses validated moving street entrance")
	var first: Enemy=enemies[0]
	step(first,1.4)
	var kills: int=game.kills
	first.hurt(first.hp+10.0,Vector3.FORWARD)
	check(game.kills==kills+1,"actual staged enemy death reports exactly one reward/defeat")
	game.killed(first)
	check(game.kills==kills+1,"duplicate arrival enemy callback cannot count twice")
	game.begin_campaign(0,true)
	check(not hollow.visible and not hollow.entrance_fx.is_visible_in_tree(),"pool retry clears visible emergence")
	game.mode="menu";game.combat_audio.sync_game()
	await create_timer(.25).timeout
	game.combat_audio.shutdown()
	await create_timer(.2).timeout
	game.queue_free()
	await process_frame
	print("ENEMY ARRIVAL: ",checks," checks, ",failures," failures")
	quit(1 if failures else 0)
