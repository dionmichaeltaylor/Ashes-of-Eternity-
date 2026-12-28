extends SceneTree
## Render true native input/pose spells in the same occupied Greyhaven scene.
## Dedicated diagnostic script. Does not alter the shipped game loop or main scene.
var g: Node3D
var out := ""
func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.get_slice("=", 1)
	if out.is_empty():
		push_error("Provide -- --out=/absolute/output/path")
		quit(1)
		return
	call_deferred("run")
func run() -> void:
	g = load("res://main.tscn").instantiate()
	root.add_child(g)
	await process_frame
	seed(7)
	g.pilot = true
	g.menu.visible = false
	g.menu.set_process(false)
	g.quality = 2
	g.apply_quality()
	RenderingServer.render_loop_enabled = false
	var ok0: bool = await g.review_spell_shot(0, out)
	var ok1: bool = await g.review_spell_shot(1, out)
	if not ok0 or not ok1:
		push_error("Matched native spell review failed")
		quit(1)
		return
	await capture_fire_flow()
	await capture_blood_flow()
	print("R3 actual spell review complete")
	g.queue_free()
	await process_frame
	quit(0)
func prepare(school: int) -> void:
	g.begin_campaign(4)
	g.player.god = true
	g.player.position = g.siege.location() + Vector3(0, 0, 4.0)
	g.view = g.player.position
	g.dist = 18.0
	await g.review_settle(0.75)
	g.player.choose(school)
	g.hud.say_t = 0.0
func capture_fire_flow() -> void:
	await prepare(0)
	var controls: Array = g.hud.buttons()
	g.finger(21, controls[0][1], 1)
	g.finger(21, controls[0][1], 0)
	var delay: float = g.player.pending_action.get("hit", 0.2)
	await g.review_settle(delay * 0.55)
	await g.snap(out + "/r3_fire_01_gather")
	await g.review_settle(delay * 0.45 + 0.04)
	await g.snap(out + "/r3_fire_02_release")
	await g.review_settle(0.12)
	await g.snap(out + "/r3_fire_03_travel")
	await g.review_settle(0.18)
	await g.snap(out + "/r3_fire_04_delayed_contact_or_travel")
func capture_blood_flow() -> void:
	await prepare(1)
	g.save.gore = false
	var controls: Array = g.hud.buttons()
	g.finger(21, controls[0][1], 1)
	g.finger(21, controls[0][1], 0)
	var delay: float = g.player.pending_action.get("hit", 0.2)
	await g.review_settle(delay + 0.13)
	await g.snap(out + "/r3_blood_01_basic")
	await g.review_settle(1.1)
	g.player.mana = 100.0
	g.player.meteor_cd = 0.0
	g.finger(22, controls[1][1], 1)
	await g.review_settle(0.78)
	await g.snap(out + "/r3_blood_02_charge")
	g.finger(22, controls[1][1], 0)
	delay = g.player.pending_action.get("hit", 0.35)
	await g.review_settle(delay + 0.10)
	await g.snap(out + "/r3_blood_03_surge")
	await g.review_settle(0.18)
	await g.snap(out + "/r3_blood_04_recession")
