extends SceneTree
## Real Godot input events through Input.parse_input_event and actual live HUD.
## --out=... adds real native framebuffer captures; synthetic device identity
## only demonstrates supported glyph families, not physical controller pairing.
var game: Node3D
var hud: Hud
var checks := 0
var failures := 0
var output := ""

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			output = arg.trim_prefix("--out=")
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	checks += 1
	if ok:
		print("PASS: " + label)
	else:
		failures += 1
		push_error("FAIL: " + label)

func button(index: int, pressed: bool, device := 2) -> void:
	var e := InputEventJoypadButton.new()
	e.device = device
	e.button_index = index
	e.pressed = pressed
	e.pressure = 1.0 if pressed else 0.0
	Input.parse_input_event(e)

func axis(index: int, value: float, device := 2) -> void:
	var e := InputEventJoypadMotion.new()
	e.device = device
	e.axis = index
	e.axis_value = value
	Input.parse_input_event(e)

func touch(at: Vector2, pressed: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = 0
	e.position = root.get_final_transform() * at
	e.pressed = pressed
	Input.parse_input_event(e)

func frame() -> void:
	Input.flush_buffered_events()
	await process_frame

func advance(seconds: float) -> void:
	for _i in ceili(seconds*60.0):
		game.advance(1.0/60.0,1.0/60.0)

func shot(name: String) -> void:
	if output.is_empty():
		return
	DirAccess.make_dir_recursive_absolute(output)
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var im := root.get_texture().get_image()
	check(not im.is_empty(), "real native framebuffer " + name)
	check(im.save_jpg(output.path_join(name + ".jpg"),0.94)==OK, "actual screenshot saved " + name)

func run() -> void:
	game = load("res://main.tscn").instantiate()
	game.save_write_enabled = false
	game.pilot = true
	root.add_child(game)
	await process_frame
	game.menu.visible = false
	game.menu.set_process(false)
	game.set_process(false)
	game.begin_campaign(0,true)
	game.advance(1.0/60.0,1.0/60.0)
	await process_frame
	hud = game.hud
	# No physical pads in CI; explicitly begin with touch as a user might.
	hud.activate_touch()
	check(hud.touch and not hud.controller_visible(), "touch mode begins with floating touch controls")
	for area in [Rect2(0,0,1180,820),Rect2(24,18,900,640),Rect2(0,0,768,600),Rect2(38,28,540,400)]:
		var l := ControllerHotbar.layout(area)
		check(area.encloses(l.rect), "safe rect encloses centered hotbar " + str(area))
		check(absf(l.rect.get_center().x-area.get_center().x)<0.01, "bar horizontally centered")
		var prev := Rect2()
		for slot in l.slots:
			check(l.rect.encloses(slot) and not prev.intersects(slot), "actual active slot fits without overlap")
			prev=slot
	check(ControllerHotbar.ACTIONS.size()==4,"only four real mapped actions shown (no pretend spell slots)")
	check(ControllerHotbar.family_for("Xbox Wireless Controller")=="xbox","Xbox glyph family")
	check(ControllerHotbar.family_for("DualSense Wireless Controller")=="playstation","PlayStation glyph family")
	check(ControllerHotbar.family_for("Nintendo Switch Pro Controller")=="nintendo","Nintendo positional glyph family")
	check(ControllerHotbar.family_for("Wireless Controller")=="standard","ambiguous device uses standard fallback")
	check(ControllerHotbar.face_labels("playstation").west=="square" and ControllerHotbar.face_labels("xbox").west=="X","charged cast glyph matches physical west face button")
	check(ControllerHotbar.face_labels("nintendo").west=="Y","Nintendo logical position translated")
	axis(JOY_AXIS_LEFT_X,0.10)
	await frame()
	check(hud.touch,"axis drift does not steal touch mode")
	axis(JOY_AXIS_LEFT_X,0.75)
	await frame()
	check(hud.controller_visible() and hud.joy_device==2 and not hud.touch,"real synthetic joystick axis selects controller device 2")
	# Input.parse_input_event sets both event flow and Input polling state.
	check(hud.move().x>0.4,"actual controller axis still drives movement")
	axis(JOY_AXIS_LEFT_X,0.0)
	await frame()
	button(JOY_BUTTON_X,true)
	await frame()
	check(game.player.charging,"west/X starts existing charged cast")
	advance(0.55)
	check(game.player.charge>0.30,"same charging mechanic progresses")
	button(JOY_BUTTON_X,false)
	await frame()
	check(not game.player.charging and not game.player.pending_action.is_empty(),"west/X release keeps existing cast animation event")
	advance(1.9)
	var initial: int = game.player.el
	button(JOY_BUTTON_Y,true)
	await frame()
	button(JOY_BUTTON_Y,false)
	await frame()
	check(game.player.el==posmod(initial+1,5),"north/Y changes actual magic school")
	button(JOY_BUTTON_DPAD_LEFT,true)
	await frame()
	button(JOY_BUTTON_DPAD_LEFT,false)
	await frame()
	check(game.player.el==initial,"d-pad left chooses previous magic school")
	button(JOY_BUTTON_DPAD_RIGHT,true)
	await frame()
	button(JOY_BUTTON_DPAD_RIGHT,false)
	await frame()
	check(game.player.el==posmod(initial+1,5),"d-pad right chooses next magic school")
	button(JOY_BUTTON_A,true)
	await frame()
	button(JOY_BUTTON_A,false)
	await frame()
	check(game.player.dash_cd>0,"south/A preserves native dodge")
	advance(1.9)
	button(JOY_BUTTON_B,true)
	await frame()
	button(JOY_BUTTON_B,false)
	await frame()
	check(game.player.dash_cd>0,"east/B preserves alternate native dodge")
	advance(1.9)
	button(JOY_BUTTON_RIGHT_SHOULDER,true)
	await frame()
	check(hud.holding(),"right shoulder still holds basic attack")
	button(JOY_BUTTON_RIGHT_SHOULDER,false)
	await frame()
	axis(JOY_AXIS_TRIGGER_RIGHT,0.8)
	await frame()
	check(hud.holding(),"right trigger still holds basic attack")
	axis(JOY_AXIS_TRIGGER_RIGHT,0.0)
	await frame()
	check(not hud.holding(),"release clears basic attack")
	var safe: Rect2 = hud.safe_area()
	var bar: Rect2 = ControllerHotbar.layout(safe).rect
	check(not hud.contact_button().intersects(bar) and safe.encloses(hud.contact_button()),"context contact prompt stays above bar")
	# Native capture of Xbox and PS glyph families using synthetic identity,
	# actual game HUD and camera, no composed/mockup frames.
	game.player.choose(0)
	hud.joy_family = "xbox"
	hud.say_t = 0
	await shot("controller_xbox")
	game.player.choose(1)
	hud.joy_family = "playstation"
	await shot("controller_playstation")
	touch(hud.home(),true)
	await frame()
	check(hud.touch and not hud.controller_visible() and hud.stick_id==0,"first real touch restores joystick and receives touch control immediately")
	touch(hud.home(),false)
	await frame()
	check(hud.stick_id<0,"touch release clears movement")
	await shot("controller_touch_fallback")
	# Reconnect/fallback are simulated lifecycle calls, no actual USB/Bluetooth.
	hud.joy_connection_changed(2,true)
	check(hud.controller_visible() and hud.joy_device==2,"connection signal selects controller mode")
	hud.joy_connection_changed(2,false)
	check(hud.touch and not hud.controller_visible() and hud.joy_device==-1,"disconnect restores touch fallback")
	game.mode = "menu"
	game.combat_audio.sync_game()
	await create_timer(0.25).timeout
	game.combat_audio.shutdown()
	await create_timer(0.20).timeout
	game.queue_free()
	await process_frame
	print("CONTROLLER HOTBAR: %d checks, %d failures" % [checks,failures])
	quit(1 if failures else 0)
