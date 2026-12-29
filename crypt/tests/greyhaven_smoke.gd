extends SceneTree
## Live SceneTree integration: actual scene setup, enemy pool, quest callbacks,
## hard checkpoint/retry behavior and NPC interactions. Never writes real saves.
const Siege := preload("res://scripts/greyhaven_siege.gd")
var failures: Array[String] = []
var checks := 0
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var game: Node3D = load("res://main.tscn").instantiate()
	game.save_write_enabled = false
	game.pilot = true
	root.add_child(game)
	await process_frame
	game.menu.visible = false
	game.menu.set_process(false)
	game.begin_campaign(0, true)
	expect(game.campaign and game.siege.stage == 0, "campaign opens")
	var start_world:=Siege.FIELD_START
	start_world.y=game.ground(start_world.x,start_world.z)
	expect(game.player.position.distance_to(start_world) < 1.0, "awakens in field at same horizontal coordinate, on actual ground")
	expect(game.greyhaven_world.is_inside_tree(), "village is loaded")
	var hollows: Array = game.enemies.filter(func(e): return e.kind == "AshenHollow")
	expect(hollows.size() == 2, "two distinct Hollow review candidates in pool")
	for e in hollows:
		expect(e.sk.get_bone_count() == 28 and e.mesh.mesh.get_surface_count() == 1, "actual Hollow native rig")
		expect(bool(e.mesh.get_instance_shader_parameter("outdoor")), "Hollow outdoor lighting enabled")
	expect(game.player.appearance_id == Player.STARTING_APPEARANCE and game.player.appearance_id == "VesselRags", "actual campaign starts in the Vessel's tattered rags")
	expect(game.player.mesh.mesh.resource_path.begins_with("res://art/VesselRagsHeroR7.glb"), "actual provisional R7 mesh loaded, not just portrait")
	expect(not game.player.is_armoured() and game.player.shards.is_empty(), "no Knight armour or magical armour fragments on the opening Vessel")
	expect(game.player.sk.get_bone_count() >= 20 and game.player.mesh.mesh.get_surface_count() == 1, "actual rigged Vessel native mesh")
	expect(bool(game.player.mesh.get_instance_shader_parameter("outdoor")), "Vessel outdoor lighting enabled")
	expect(game.character_sheet.snapshot().armour == "Tattered starting rags", "character sheet shows actual starting garment")
	expect(game.player.equipped_portrait_path().ends_with("ui_i_vessel_hero_r7.png"), "Vessel uses its own rather than Knight portrait")
	expect(game.hud.pics.get("i_vessel_hero_r7") is Texture2D and game.character_sheet._portrait() is Texture2D, "actual Vessel portrait imported and drawn by HUD and character sheet")
	game.save.reduced_flash = true
	game.fx.flash(game.player.position, Color.WHITE, 24.0, 12.0, 0.08)
	expect(game.fx.lights.any(func(light): return float(light.get_meta("e")) <= 4.0 and float(light.get_meta("d")) >= 0.24 and is_zero_approx(float(light.get_meta("t")))), "reduced flash clamps actual dynamic light without timing changes")
	game.save.reduced_flash = false
	expect(game.crypt_root.get_parent() == null, "crypt arena detached")
	expect(game.hub_points.size() >= 3, "hub services supplied")
	var last := Siege.FIELD_START
	var authored_groups := []
	for stage_data in Siege.STAGES:
		for group_point in stage_data.get("group_locations", [stage_data.entry]):
			authored_groups.append([group_point.x, group_point.z])
			var start_cell: Vector2i = game.open_nav_cell(last)
			var end_cell: Vector2i = game.open_nav_cell(group_point)
			var path: PackedVector2Array = game.nav_grid.get_point_path(start_cell, end_cell)
			expect(not path.is_empty(), "authored encounter group is reachable via collision grid")
			last = group_point
	expect(authored_groups == game.greyhaven_world.data.group_centers, "all 10 actual encounter centers match the cohesive village manifest")
	var fort: Dictionary = game.greyhaven_world.data.town_r5
	expect(game.greyhaven_world.fortification_nodes.size()==41, "actual continuous fortress wall, six towers and open gate arch instantiated")
	for item in fort.fortifications:
		var point := Vector3(item.at[0],0,item.at[1])
		expect(game.blocked(point)==bool(item.collision), "physical fortress module or overhead open arch: "+item.id)
	for point in [Vector3(0,0,14.9),Vector3(0,0,-39.8)]:
		expect(not game.blocked(point) and not game.nav_grid.is_point_solid(Vector2i(roundi(point.x),roundi(point.z))), "main gate and damaged northern postern remain physically open")
	var blockers: Array = game.greyhaven_world.data.town_r4.blockers
	for item in blockers:
		var point := Vector3(item.at[0],0,item.at[1])
		expect(game.blocked(point) and game.nav_grid.is_point_solid(Vector2i(roundi(point.x),roundi(point.z))), "actual burning route obstruction blocks movement and nav: " + item.id)
		expect(game.greyhaven_world.occupation.get_node_or_null(NodePath(item.id)) != null, "actual visible occupation cart is present")
	for obstacle in game.room.solid:
		if obstacle.k == "b" and obstacle.w > 2.0:
			var a := Vector3(obstacle.x - obstacle.w * 0.5 - 1.0, 0, obstacle.z)
			var b := Vector3(obstacle.x + obstacle.w * 0.5 + 1.0, 0, obstacle.z)
			expect(not game.clear_attack_line(a, b), "authored building blocks cross-wall attacks")
			break
	expect(not game.siege.at_trigger(game.player.position), "field begins peaceful")
	# Simulate a pooled casualty's stump particle being freed before its
	# delayed quiet callback. Real repeated cast diagnostics exposed this.
	var transient := GPUParticles3D.new()
	transient.emitting = false
	game.fx.add_child(transient)
	game.fx.after(0.1, game.fx.quiet.bind(weakref(transient)))
	transient.queue_free()
	await process_frame
	game.fx.tick(0.2)
	expect(not is_instance_valid(transient), "deferred FX callback safely ignores a freed casualty attachment")
	# Check authored review locations on the same collision map, and project
	# actual house/tavern geometry through the ordinary gameplay camera rather
	# than a wider offline art camera. Actual rendered pixels are a separate QA.
	var review: Dictionary = game.review_world_points()
	for id in ["awakening", "gate", "west", "east", "tavern", "main_street", "north_lane", "west_lane", "east_lane", "blocked_west", "blocked_east", "outer_west_wall", "outer_east_wall", "north_postern"]:
		expect(review.has(id), "authored normal-camera landmark point: " + id)
		if not review.has(id):
			continue
		var point: Vector3 = review[id]
		expect(not game.blocked(point), "landmark approach is walkable: " + id)
		var route: PackedVector2Array = game.nav_grid.get_point_path(game.open_nav_cell(Siege.FIELD_START), game.open_nav_cell(point))
		expect(not route.is_empty(), "landmark reachable from field: " + id)
	var assets := {west = "homeb", east = "homed", tavern = "tavern", main_street = "homeb", gate = "main_gate_arch"}
	for id in assets:
		if not review.has(id):
			continue
		game.player.position = review[id]
		game.view = game.player.position
		game.dist = 18.0
		game.camera(0.0)
		var projected := landmark_bounds(game, assets[id])
		var viewport: Rect2 = game.get_viewport().get_visible_rect()
		var coverage := projected.intersection(viewport).size
		expect(coverage.x * coverage.y >= viewport.size.x * viewport.size.y * 0.012, "actual building geometry projects into ordinary isometric view: " + id)
		if id == "main_street":
			var opposite := landmark_bounds(game,"homed").intersection(viewport).size
			expect(opposite.x*opposite.y >= viewport.size.x*viewport.size.y*.012, "opposite frontage also visible at the exact normal main-street camera")
	expect(await game.review_spell_shot(0, "", false), "actual native Fire diagnostic touch input releases real projectile/trail")
	expect(await game.review_spell_shot(1, "", false), "actual native Blood diagnostic touch charge sacrifices health and retains liquid effect with gore off")
	game.begin_campaign(0, true)
	# Actual touch events through the existing controller and frame updates.
	game.pilot = false
	game.set_process(false)
	var start: Vector3 = game.player.position
	game.finger(0, game.hud.home(), 1)
	game.finger(0, game.hud.home() + Vector2(0, -60), 2)
	game.go(0.6)
	expect(game.player.position.z < start.z - 0.7, "touch joystick produces responsive movement")
	game.finger(0, game.hud.home(), 0)
	expect(game.hud.move() == Vector2.ZERO, "released joystick clears movement")
	var action: int = game.player.blow
	var hit_button: Vector2 = game.hud.buttons()[0][1]
	game.finger(1, hit_button, 1)
	game.go(0.5)
	game.finger(1, hit_button, 0)
	expect(game.player.blow > action, "touch attack executes staff action")
	var evade: Vector2 = game.hud.buttons()[2][1]
	game.finger(2, evade, 1)
	game.finger(2, evade, 0)
	expect(game.player.dash_cd > 0, "touch evade starts cooldown")
	game.pilot = true
	game.begin_campaign(0, true)
	game.player.god = true
	game.player.choose(3)
	seed(1234)
	var road_frames := 0
	while game.siege.stage == 0 and road_frames < 1800:
		if game.siege.phase == "travel":
			var direction: Vector3 = game.siege.location() - game.player.position
			game.auto = Vector2(direction.x, direction.z).normalized()
		else:
			var closest: Enemy = null
			var distance := 999.0
			for e in game.enemies:
				if not e.alive or (e.state == "rise" and e.time < 0):
					continue
				var d: float = e.position.distance_to(game.player.position)
				if d < distance:
					closest = e
					distance = d
			if closest:
				var direction: Vector3 = closest.position - game.player.position
				if distance > 5.0:
					game.auto = Vector2(direction.x, direction.z).normalized()
				elif distance < 2.6:
					game.auto = -Vector2(direction.x, direction.z).normalized()
				else:
					game.auto = Vector2.ZERO
				game.player.attack()
			else:
				game.auto = Vector2.ZERO
		game.advance(1.0 / 30.0, 1.0 / 30.0)
		road_frames += 1
	expect(game.siege.stage == 1 and game.kills == 4, "real staff attacks / spell contacts clear the first road encounter")
	print("AUTOMATED COMBAT ROAD: frames=%d kills=%d stage=%d" % [road_frames, game.kills, game.siege.stage])
	if game.siege.stage == 0:
		for e in game.enemies:
			if e.alive:
				print("remaining road enemy %s hp %.1f state %s pos %s player %s direct %s" % [e.kind, e.hp, e.state, e.position, game.player.position, game.clear_attack_line(game.player.position, e.position)])
	# The pilot was invulnerable: this proves actual attacks and transition,
	# not survival balance. Restart for deterministic full-state regression.
	game.auto = Vector2.ZERO
	game.begin_campaign(0, true)
	game.player.god = true
	var count := 0
	for stage in Siege.STAGES.size():
		expect(game.siege.stage == stage and game.siege.phase == "travel", "stage ordered %d" % stage)
		for sub in Siege.STAGES[stage].groups.size():
			game.player.position = game.siege.location() + Vector3(0, 0, 4.0)
			game.siege_tick(2.0)
			var active_ids: Array = game.siege.active_ids.keys()
			expect(game.siege.phase == "combat", "encounter activates")
			expect(active_ids.size() == Siege.STAGES[stage].groups[sub].size(), "all authored mobs spawned")
			for e in game.enemies:
				if active_ids.has(e.get_instance_id()):
					expect(e.on, "registered enemy is present")
					expect(not game.blocked(Vector3(e.position.x, 0, e.position.z)), "valid encounter spawn")
					# Exercise actual candidate pose and grounding once before defeat.
					if e.kind == "AshenHollow":
						e.time = 0.1
						e.tick(1.0 / 60)
						e.sk.force_update_all_bone_transforms()
						expect(absf(CharacterGrounding.hollow_low_sole(e.sk)) < 0.025, "integrated candidate stands on the floor")
					# Actual Enemy.die callback, not direct mutation of quest counters.
					e.die(Vector3.FORWARD)
					count += 1
					var before: int = game.kills
					game.killed(e)
					expect(game.kills == before, "duplicate callback does not count")
			if sub + 1 < Siege.STAGES[stage].groups.size():
				expect(game.siege.phase == "reinforcing", "reinforcement pending")
		expect(game.siege.stage == stage + 1, "checkpoint after complete sector")
	expect(game.siege.phase == "liberated", "all stages liberate hub")
	for item in blockers:
		var point := Vector3(item.at[0],0,item.at[1])
		var cell := Vector2i(roundi(point.x),roundi(point.z))
		expect(not game.blocked(point) and not game.nav_grid.is_point_solid(cell), "liberated burning shortcut physically reopens and nav rebuilds: " + item.id)
		expect(not game.greyhaven_world.occupation.visible and not game.greyhaven_world.fire_root.visible, "liberated wreck and fire disappear together")
		var path: PackedVector2Array = game.nav_grid.get_point_path(game.open_nav_cell(Siege.FIELD_START),cell)
		expect(not path.is_empty(), "reopened shortcut genuinely reachable")
	expect(game.kills == count and count >= 60, "substantial enemy totals")
	expect(game.siege.checkpoint_data().liberated, "liberation save state")
	# Exercise real atomic persistence on an isolated path, never user://save.json.
	game.save_path = "user://greyhaven-smoke-%d.json" % Time.get_ticks_usec()
	game.save_write_enabled = true
	game.pilot = false
	game.checkpoint_campaign()
	expect(FileAccess.file_exists(game.save_path), "checkpoint file written")
	game.save.checkpoint_test = "replaced"
	game.checkpoint_campaign()
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(game.save_path))
	expect(parsed is Dictionary and Siege.valid_checkpoint(parsed.get("greyhaven")) == Siege.STAGES.size(), "persisted liberation checkpoint")
	expect(parsed is Dictionary and parsed.get("checkpoint_test") == "replaced", "atomic replacement preserves new payload")
	expect(not FileAccess.file_exists(game.save_path + ".tmp"), "no incomplete temp file after successful rename")
	game.save = {}
	game.load_save()
	expect(Siege.valid_checkpoint(game.save.get("greyhaven")) == Siege.STAGES.size(), "real file reload")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(game.save_path))
	game.save_write_enabled = false
	game.pilot = true
	# Complete/reload and interact with each existing approved resident service.
	game.begin_campaign(Siege.STAGES.size())
	expect(game.siege.phase == "liberated", "continue restores hub")
	expect(game.residents.size()==3, "all three actual distinct living service residents are present after liberation")
	for id in ["innkeeper","blacksmith","merchant"]:
		var npc: GreyhavenResident = game.residents.get(id)
		expect(is_instance_valid(npc) and npc.visible and npc.sk.get_bone_count()>=20 and npc.mesh.mesh.get_surface_count()==1, "actual rigged visible service resident "+id)
		if is_instance_valid(npc):
			expect(npc.position.distance_to(game.hub_points[id])<3.2 and not game.blocked(npc.position), "resident stands on real service route "+id)
	var smith: GreyhavenResident = game.residents.get("blacksmith")
	if is_instance_valid(smith):
		expect(is_instance_valid(smith.tool_prop), "actual modeled smith hammer attached to right hand")
	var inn: GreyhavenResident = game.residents.get("innkeeper")
	if is_instance_valid(inn):
		inn.routine = 0.0
		inn.position = inn.anchor
		var start_pos := inn.position
		game.player.position = Vector3(0,0,-28)
		for _i in 210:
			inn.tick_resident(1.0/60.0)
		expect(inn.position.distance_to(start_pos)>.25 and not game.blocked(inn.position), "innkeeper performs real purposeful walk on traversable hub approach")
	for id in game.hub_points:
		game.player.position = game.hub_points[id]
		game.hub_contact_cooldown = 0.0
		game.interact_contact()
		expect(game.save.get("greyhaven_contacts", {}).has(id), "contact interaction %s" % str(id))
	# Death retry restores secured checkpoint, not all the way to zero.
	game.begin_campaign(3)
	expect(game.residents.values().all(func(n):return not n.visible), "occupied/death checkpoint hides all civilians until liberation")
	for item in blockers:
		var point := Vector3(item.at[0],0,item.at[1])
		expect(game.blocked(point) and game.nav_grid.is_point_solid(Vector2i(roundi(point.x),roundi(point.z))), "reloaded earlier checkpoint restores physical blockade and nav")
	game.player.god = false
	game.player.position = game.siege.location()
	game.siege_tick(0.1)
	expect(game.siege.phase == "combat", "mid-siege active")
	var checkpoint := int(game.siege.stage)
	game.player.dead = true
	game.end_t = -1.0
	game.advance(1.0 / 60.0, 1.0 / 60.0)
	expect(not game.player.dead and game.siege.stage == checkpoint and game.siege.phase == "travel", "death returns to secured checkpoint")
	expect(game.enemies.filter(func(e): return e.on).is_empty(), "retry clears enemy pool")
	game.begin_crypt()
	expect(not game.campaign and game.crypt_root.get_parent() == game, "legacy arena still works")
	game.mode = "menu"
	game.combat_audio.sync_game()
	await create_timer(0.25).timeout
	game.combat_audio.shutdown()
	await create_timer(0.20).timeout
	game.queue_free()
	await process_frame
	print("GREYHAVEN LIVE SMOKE: %d checks, %d failures, %d actual pooled defeats" % [checks, failures.size(), count])
	for f in failures:
		push_error(f)
	quit(0 if failures.is_empty() else 1)
func landmark_bounds(game: Node3D, asset_name: String) -> Rect2:
	var asset: Node = game.greyhaven_world.get_node_or_null(NodePath(asset_name))
	if not is_instance_valid(asset):
		return Rect2()
	var meshes: Array[Node] = asset.find_children("*", "MeshInstance3D", true, false)
	if asset is MeshInstance3D:
		meshes.append(asset)
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for child in meshes:
		var mesh := child as MeshInstance3D
		var box := mesh.get_aabb()
		for corner in 8:
			var point := mesh.global_transform * box.get_endpoint(corner)
			if game.cam.is_position_behind(point):
				continue
			var pixel: Vector2 = game.cam.unproject_position(point)
			lo = lo.min(pixel)
			hi = hi.max(pixel)
	return Rect2(lo, hi-lo) if lo.is_finite() and hi.is_finite() else Rect2()

func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
