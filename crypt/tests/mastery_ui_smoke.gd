extends SceneTree
const MenuReview = preload("res://scripts/mastery_menu.gd")
var fails := 0
func check(ok: bool, label: String) -> void:
	if ok:
		print("PASS: " + label)
	else:
		fails += 1
		push_error("FAIL: " + label)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var g: Node3D = load("res://main.tscn").instantiate()
	g.process_mode = Node.PROCESS_MODE_DISABLED
	root.add_child(g)
	await process_frame
	g.mode = "play"
	var ui := MenuReview.new()
	root.add_child(ui)
	ui.make(g)
	ui.planner.reset()
	ui._process(0.0)
	ui.toggle()
	# Container minima may be transient before wrapped labels have their width.
	for i in 8:
		await process_frame
	var safe: Rect2 = ui._safe()
	check(safe.encloses(ui.panel.get_global_rect()), "settled Mastery panel fits the safe viewport")
	check(safe.encloses(ui.school_buttons[0].get_global_rect()) and safe.encloses(ui.node_buttons["0-0-01"].get_global_rect()) and safe.encloses(ui.details_title.get_global_rect()), "tabs, first node and details are actually on screen")
	check(ui.opened and ui.panel.visible and not paused, "mastery opens without pausing scene")
	check(ui.school_buttons.size()==5 and ui.branch_buttons.size()==3 and ui.node_buttons.size()==21, "five school tabs / 3 branch tabs / 21 selectable nodes")
	ui._select_school(1)
	check(ui.school==1 and ui.node_buttons.has("1-0-01"), "Blood school loaded from real review catalogue")
	ui._focus("1-0-01")
	ui._act()
	check(ui.planner.total()==1 and ui.planner.selected.has("1-0-01"), "select and allocate actual preview node")
	ui._focus("1-0-08")
	check(ui.action.disabled, "locked node visible but allocate disabled")
	var before: float = g.player.hp
	g.player.hp = maxf(0.0,before-12.0)
	ui._process(0.1)
	check(ui.opened and not paused and is_equal_approx(g.player.hp,before-12.0), "health damage leaves panel open and health unchanged by planner")
	check(ui.blocks_touch(ui.open_button.get_global_rect().get_center()) and ui.blocks_touch(ui.panel.get_global_rect().get_center()), "GUI bounds block gameplay touch")
	ui._reset()
	check(ui.planner.total()==0, "explicit UI reset")
	ui.close()
	check(not ui.opened and not ui.panel.visible, "explicit close")
	ui.queue_free()
	g.queue_free()
	await process_frame
	print("Mastery UI: ", "PASS" if fails==0 else "FAIL")
	quit(fails)
