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
	expect(game.player.position.distance_to(Siege.FIELD_START) < 1.0, "awakens in field")
	expect(game.greyhaven_world.is_inside_tree(), "village is loaded")
	expect(game.crypt_root.get_parent() == null, "crypt arena detached")
	expect(game.hub_points.size() >= 3, "hub services supplied")
	expect(not game.siege.at_trigger(game.player.position), "field begins peaceful")
	var count := 0
	for stage in Siege.STAGES.size():
		expect(game.siege.stage == stage and game.siege.phase == "travel", "stage ordered %d" % stage)
		game.player.position = game.siege.location() + Vector3(0, 0, 4.0)
		for sub in Siege.STAGES[stage].groups.size():
			game.siege_tick(2.0)
			var active_ids: Array = game.siege.active_ids.keys()
			expect(game.siege.phase == "combat", "encounter activates")
			expect(active_ids.size() == Siege.STAGES[stage].groups[sub].size(), "all authored mobs spawned")
			for e in game.enemies:
				if active_ids.has(e.get_instance_id()):
					expect(e.on, "registered enemy is present")
					expect(not game.blocked(Vector3(e.position.x, 0, e.position.z)), "valid encounter spawn")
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
	expect(game.kills == count and count >= 60, "substantial enemy totals")
	expect(game.siege.checkpoint_data().liberated, "liberation save state")
	# Complete/reload and interact with each existing approved resident service.
	game.begin_campaign(Siege.STAGES.size())
	expect(game.siege.phase == "liberated", "continue restores hub")
	for id in game.hub_points:
		game.player.position = game.hub_points[id]
		game.hub_contact_cooldown = 0.0
		game.interact_contact()
		expect(game.save.get("greyhaven_contacts", {}).has(id), "contact interaction %s" % str(id))
	# Death retry restores secured checkpoint, not all the way to zero.
	game.begin_campaign(3)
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
	game.queue_free()
	await process_frame
	print("GREYHAVEN LIVE SMOKE: %d checks, %d failures, %d actual pooled defeats" % [checks, failures.size(), count])
	for f in failures:
		push_error(f)
	quit(0 if failures.is_empty() else 1)
func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
