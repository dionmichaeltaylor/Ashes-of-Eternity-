extends SceneTree
## Identical native touch/camera sequence for baseline and candidate.
var g: Node3D
var out := ""
func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.get_slice("=",1)
	if out.is_empty():
		quit(1)
		return
	call_deferred("run")
func run() -> void:
	g = load("res://main.tscn").instantiate()
	root.add_child(g)
	await process_frame
	g.pilot = true
	g.menu.visible = false
	g.menu.set_process(false)
	g.quality = 2
	g.apply_quality()
	RenderingServer.render_loop_enabled = false
	for school in [2,3,4]:
		await capture(school)
	g.queue_free()
	await process_frame
	quit(0)
func capture(school: int) -> void:
	seed(7)
	g.begin_campaign(4)
	g.player.god = true
	g.player.position = g.siege.location()+Vector3(0,0,4.0)
	g.view = g.player.position
	g.dist = 18.0
	await g.review_settle(0.75)
	g.player.choose(school)
	g.hud.say_t = 0.0
	var n: String = ["","","earth","lightning","celestial"][school]
	var controls: Array = g.hud.buttons()
	g.finger(21,controls[0][1],1)
	g.finger(21,controls[0][1],0)
	var delay: float = g.player.pending_action.get("hit",0.2)
	await g.review_settle(delay*0.55)
	await g.snap(out+"/"+n+"_01_gather")
	var offset: float = [0.0,0.0,0.18,0.04,0.14][school]
	await g.review_settle(delay*0.45+offset)
	await g.snap(out+"/"+n+"_02_basic")
	await g.review_settle(1.4)
	g.player.mana = 100.0
	g.player.meteor_cd = 0.0
	g.finger(22,controls[1][1],1)
	await g.review_settle(0.78)
	await g.snap(out+"/"+n+"_03_charge")
	g.finger(22,controls[1][1],0)
	delay = g.player.pending_action.get("hit",0.35)
	await g.review_settle(delay+[0.0,0.0,0.25,0.30,0.45][school])
	await g.snap(out+"/"+n+"_04_charged")
	await g.review_settle([0.0,0.0,0.30,0.30,0.95][school])
	await g.snap(out+"/"+n+"_05_aftermath")
	print("R4 captured native school ",school)
