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
	for area in [Rect2(0,0,1180,820),Rect2(24,18,900,640),Rect2(0,0,1024,768),Rect2(0,0,768,600),Rect2(38,28,540,400),Rect2(12,10,294,260)]:
		var l := ControllerHotbar.layout(area)
		check(area.encloses(l.rect), "safe rect encloses centered hotbar " + str(area))
		check(absf(l.rect.get_center().x-area.get_center().x)<0.01, "bar horizontally centered")
		check(l.rect.size.x<=ControllerHotbar.BAR_WIDTH+0.01 and l.rect.size.y<=ControllerHotbar.BAR_HEIGHT+0.01, "compact rail never expands into tutorial cards")
		check(absf(l.rect.end.y-(area.end.y-12.0))<0.01,"safe bottom clearance preserved")
		var prev := Rect2()
		for slot in l.slots:
			check(l.rect.encloses(slot) and not prev.intersects(slot), "actual active slot fits without overlap")
			prev=slot
	var default_rect: Rect2 = ControllerHotbar.layout(Rect2(0,0,1180,820)).rect
	check(default_rect.get_area() < 1180.0*820.0*0.03, "rail occupies less than 3 percent of native viewport")
	check(ControllerHotbar.ACTIONS.size()==4,"only four real mapped actions shown (no pretend spell slots)")
	check(ControllerHotbar.family_for("Xbox Wireless Controller")=="xbox","Xbox glyph family")
	check(ControllerHotbar.family_for("DualSense Wireless Controller")=="playstation","PlayStation glyph family")
	check(ControllerHotbar.family_for("Nintendo Switch Pro Controller")=="nintendo","Nintendo positional glyph family")
	check(ControllerHotbar.family_for("Wireless Controller")=="standard","ambiguous device uses standard fallback")
	check(ControllerHotbar.face_labels("playstation").west=="square" and ControllerHotbar.face_labels("xbox").west=="X","charged cast glyph matches physical west face button")
	check(ControllerHotbar.face_labels("nintendo").west=="Y","Nintendo logical position translated")
	check(ControllerHotbar.back_label_for("playstation","DualSense Wireless Controller")=="Create","PS5 Character hint names the actual Create button")
	check(ControllerHotbar.back_label_for("playstation","DualShock Wireless Controller")=="Share","PS4 retains Share on the same physical back binding")
	check(ControllerHotbar.back_label_for("playstation","PlayStation Controller")=="Create / Share","ambiguous PlayStation generation uses honest combined hint")
	check(ControllerHotbar.back_label_for("xbox","Xbox Wireless Controller")=="View","Xbox Character hint remains View")
	check(ControllerHotbar.face_labels("playstation").south=="cross" and ControllerHotbar.face_labels("xbox").south=="A" and ControllerHotbar.face_labels("nintendo").south=="B","basic attack follows physical south")
	check(ControllerHotbar.face_labels("playstation").east=="circle" and ControllerHotbar.face_labels("xbox").east=="B" and ControllerHotbar.face_labels("nintendo").east=="A","evade follows physical east")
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
	check(is_equal_approx(float(ControllerHotbar.presentation_state(game.player).charge),game.player.charge),"real held cast populates charge indicator")
	hud.joy_family="xbox"
	await shot("compact_charge")
	button(JOY_BUTTON_X,false)
	await frame()
	check(not game.player.charging and not game.player.pending_action.is_empty(),"west/X release keeps existing cast animation event")
	check(ControllerHotbar.presentation_state(game.player).cast_cooldown>0.95,"actual cast cooldown fills the indicator")
	await shot("compact_cast_cooldown")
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
	# The face-button layout is now A attack/X cast/B evade/Y school.
	# Use actual Input events and Player attack count, not visual state alone.
	var before_blow: int = game.player.blow
	var before_dash: float = game.player.dash_cd
	button(JOY_BUTTON_A,true)
	await frame()
	check(hud.holding() and hud.controller_basic_held(),"south/A starts and holds basic attack")
	check(game.player.blow==before_blow+1 and game.player.dash_cd==before_dash,"south/A attacks once and never dodges")
	button(JOY_BUTTON_A,true)
	await frame()
	check(game.player.blow==before_blow+1,"duplicate down event does not create a double attack")
	# Exercise the normal non-pilot held attack path at the existing cadence.
	game.pilot=false
	advance(0.08)
	check(game.player.blow==before_blow+1,"held action does not double-trigger inside the attack recovery")
	advance(1.0)
	check(game.player.blow>before_blow+1,"holding south repeats through existing combat cadence")
	button(JOY_BUTTON_A,false)
	await frame()
	var release_blow: int = game.player.blow
	advance(0.8)
	check(not hud.holding() and game.player.blow==release_blow,"south release stops held attacks without a stuck state")
	game.pilot=true
	button(JOY_BUTTON_B,true)
	await frame()
	button(JOY_BUTTON_B,false)
	await frame()
	check(game.player.dash_cd>0 and game.player.blow==release_blow,"east/B evades, never attacks")
	check(ControllerHotbar.presentation_state(game.player).evade_cooldown>0.95,"real dodge cooldown populates evade indicator")
	await shot("compact_evade_cooldown")
	advance(1.9)
	button(JOY_BUTTON_RIGHT_SHOULDER,true)
	await frame()
	check(not hud.holding(),"right shoulder reserved, no hidden attack binding")
	button(JOY_BUTTON_RIGHT_SHOULDER,false)
	await frame()
	axis(JOY_AXIS_TRIGGER_RIGHT,0.8)
	await frame()
	check(not hud.holding(),"right trigger reserved, no hidden attack binding")
	axis(JOY_AXIS_TRIGGER_RIGHT,0.0)
	await frame()
	# Simultaneous attack and charge obey Player's existing priority guard.
	button(JOY_BUTTON_X,true)
	await frame()
	var charged_blow: int = game.player.blow
	button(JOY_BUTTON_A,true)
	await frame()
	check(game.player.charging and game.player.blow==charged_blow,"held charge prevents a simultaneous south attack")
	button(JOY_BUTTON_A,false)
	await frame()
	button(JOY_BUTTON_X,false)
	await frame()
	check(not game.player.charging and not hud.holding(),"simultaneous action releases do not leave a stuck input")
	advance(1.9)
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
	game.player.choose(2)
	hud.joy_family="nintendo"
	await shot("controller_nintendo")
	game.player.choose(3)
	hud.joy_family="standard"
	await shot("controller_standard")
	var previous_mana: float = game.player.mana
	game.player.mana = 24.0
	check(not ControllerHotbar.presentation_state(game.player).cast_ready,"low actual mana disables cast presentation")
	await shot("controller_low_mana")
	game.player.mana = previous_mana
	game.player.choose(1)
	var previous_hp: float = game.player.hp
	game.player.hp = 0.12*game.player.max_hp
	check(not ControllerHotbar.presentation_state(game.player).cast_ready,"actual Blood-health floor also disables the charged icon")
	game.player.hp = previous_hp
	game.player.choose(4)
	hud.joy_family="xbox"
	await shot("controller_celestial")
	touch(hud.home(),true)
	await frame()
	check(hud.touch and not hud.controller_visible() and hud.stick_id==0,"first real touch restores joystick and receives touch control immediately")
	touch(hud.home(),false)
	await frame()
	check(hud.stick_id<0,"touch release clears movement")
	await shot("controller_touch_fallback")
	var touch_blow: int = game.player.blow
	touch(hud.buttons()[0][1],true)
	await frame()
	check(game.player.blow==touch_blow+1 and hud.holding(),"actual touch attack remains responsive")
	touch(hud.buttons()[0][1],false)
	await frame()
	check(not hud.holding(),"touch attack release clears normally")
	# Reconnect/fallback are simulated lifecycle calls, no actual USB/Bluetooth.
	hud.joy_connection_changed(2,true)
	check(hud.controller_visible() and hud.joy_device==2,"connection signal selects controller mode")
	button(JOY_BUTTON_A,true)
	await frame()
	check(hud.controller_basic_held(),"basic attack holds before disconnect")
	hud.joy_connection_changed(2,false)
	check(hud.touch and not hud.controller_visible() and hud.joy_device==-1 and not hud.holding(),"disconnect clears held attack and restores touch fallback")
	button(JOY_BUTTON_A,false)
	await frame()
	hud.joy_connection_changed(2,true)
	check(not hud.holding(),"reconnect does not resume stale attack")
	button(JOY_BUTTON_A,true)
	await frame()
	button(JOY_BUTTON_B,true,3)
	await frame()
	check(hud.joy_device==3 and not hud.holding(),"new active controller does not inherit previous device's held attack")
	button(JOY_BUTTON_A,false,2)
	button(JOY_BUTTON_B,false,3)
	await frame()
	check(not hud.holding(),"old controller release cannot activate attack")
	hud.joy_connection_changed(3,false)
	hud.joy_connection_changed(2,true)
	advance(1.9)
	button(JOY_BUTTON_X,true)
	await frame()
	check(game.player.charging,"charge starts before disconnect")
	hud.joy_connection_changed(2,false)
	var disconnected_mana: float = game.player.mana
	check(not game.player.charging and hud.joy_charge_device<0,"disconnect releases charge exactly as before")
	button(JOY_BUTTON_X,false)
	await frame()
	check(is_equal_approx(game.player.mana,disconnected_mana),"late release from disconnected pad cannot cast twice")
	hud.joy_connection_changed(2,true)
	advance(1.9)
	button(JOY_BUTTON_A,true)
	await frame()
	button(JOY_BUTTON_X,true)
	await frame()
	check(game.player.charging and hud.controller_basic_held(),"actual controller charge and attack ownership active before menu capture")
	var before_menu_mana: float = game.player.mana
	var before_menu_cooldown: float = game.player.meteor_cd
	hud.cancel_controller_for_menu()
	check(not game.player.charging and not hud.holding() and hud.joy_charge_device<0,"menu capture cancels held controller actions")
	button(JOY_BUTTON_A,false)
	button(JOY_BUTTON_X,false)
	await frame()
	check(is_equal_approx(game.player.mana,before_menu_mana) and is_equal_approx(game.player.meteor_cd,before_menu_cooldown),"menu-cancel and later release never spend mana or cast")
	game.mode = "menu"
	game.combat_audio.sync_game()
	await create_timer(0.25).timeout
	game.combat_audio.shutdown()
	await create_timer(0.20).timeout
	game.queue_free()
	await process_frame
	print("CONTROLLER HOTBAR: %d checks, %d failures" % [checks,failures])
	quit(1 if failures else 0)
