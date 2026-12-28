extends SceneTree
## Combined hotbar + controller-menu ownership test. Real main scene,
## standardized events, actual Player state; the physical pad is simulated.
var game: Node3D
var checks := 0
var failures := 0

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	checks += 1
	if ok:
		print("PASS: " + label)
	else:
		failures += 1
		push_error("FAIL: " + label)

func event_button(index: int, pressed: bool) -> void:
	var e := InputEventJoypadButton.new()
	e.device=2
	e.button_index=index
	e.pressed=pressed
	e.pressure=1.0 if pressed else 0.0
	Input.parse_input_event(e)
	Input.flush_buffered_events()
	await process_frame

func tap(index: int) -> void:
	await event_button(index,true)
	await event_button(index,false)

func axis(value: float) -> void:
	var e:=InputEventJoypadMotion.new()
	e.device=2
	e.axis=JOY_AXIS_LEFT_X
	e.axis_value=value
	Input.parse_input_event(e)
	Input.flush_buffered_events()
	await process_frame

func advance(seconds: float) -> void:
	for _i in ceili(seconds*60.0):
		game.advance(1.0/60.0,1.0/60.0)

func combat_state() -> Dictionary:
	var player: Player=game.player
	return {blow=player.blow,element=player.el,mana=player.mana,
		charging=player.charging,charge=player.charge,cast_cd=player.meteor_cd,
		evade_cd=player.dash_cd,pending=player.pending_action.duplicate(true)}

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
	game.pilot=false
	game.advance(1.0/60.0,1.0/60.0)
	await process_frame
	check(not game.controller_ui_captures(),"normal Greyhaven combat has no controller menu capture")
	var before: int=game.player.blow
	await event_button(JOY_BUTTON_A,true)
	check(game.player.blow==before+1 and game.hud.controller_basic_held(),"actual A attacks and holds before opening mastery")
	await tap(JOY_BUTTON_START)
	check(game.mastery_menu.opened and game.controller_ui_captures(),"Start opens actual mastery and captures controller")
	check(not game.hud.controller_basic_held() and not game.hud.holding(),"opening mastery clears previously held attack")
	await event_button(JOY_BUTTON_A,false)
	var prior:=combat_state()
	for i in [JOY_BUTTON_DPAD_RIGHT,JOY_BUTTON_DPAD_LEFT,JOY_BUTTON_A,JOY_BUTTON_X,JOY_BUTTON_Y]:
		await tap(i)
	check(combat_state()==prior,"mastery navigation/select/other buttons never modify actual combat state")
	await axis(0.84)
	check(game.hud.move()==Vector2.ZERO,"controller movement cannot leak through opened mastery")
	await axis(0.0)
	await tap(JOY_BUTTON_B)
	check(not game.mastery_menu.opened and game.controller_ui_captures(),"B closes mastery but grace owns its combat button")
	check(combat_state()==prior,"B closing mastery neither evades nor issues a spell")
	await tap(JOY_BUTTON_A)
	check(combat_state()==prior and not game.hud.holding(),"a press during close grace is ignored, not queued")
	advance(1.1)
	check(not game.controller_ui_captures() and not game.hud.holding(),"neutral elapsed grace restores gameplay without stale held attack")
	var after: int=game.player.blow
	await tap(JOY_BUTTON_A)
	check(game.player.blow==after+1,"fresh A tap attacks after menu is closed")
	advance(1.0)
	await tap(JOY_BUTTON_BACK)
	check(game.character_sheet.opened and game.controller_ui_captures(),"View opens actual Character information panel")
	prior=combat_state()
	for i in [JOY_BUTTON_DPAD_LEFT,JOY_BUTTON_DPAD_RIGHT,JOY_BUTTON_A,JOY_BUTTON_X,JOY_BUTTON_Y]:
		await tap(i)
	check(combat_state()==prior,"Character panel does not leak attack/cast/school events")
	await tap(JOY_BUTTON_B)
	check(not game.character_sheet.opened and game.controller_ui_captures(),"B closes Character safely")
	check(combat_state()==prior,"B closing Character does not evade")
	advance(1.0)
	await event_button(JOY_BUTTON_X,true)
	check(game.player.charging,"actual charged spell held before menu")
	var mana:float=game.player.mana
	var cast_cd:float=game.player.meteor_cd
	await tap(JOY_BUTTON_START)
	check(game.mastery_menu.opened and not game.player.charging and game.hud.joy_charge_device<0,"menu capture cancels unfinished controller-owned charge")
	await event_button(JOY_BUTTON_X,false)
	check(is_equal_approx(game.player.mana,mana) and is_equal_approx(game.player.meteor_cd,cast_cd),"opening menu and late X release do not cast or spend Aether")
	await tap(JOY_BUTTON_B)
	advance(1.0)
	check(not game.controller_ui_captures(),"fresh combat input is available after second menu exit")
	var d:float=game.player.dash_cd
	await tap(JOY_BUTTON_B)
	check(game.player.dash_cd>d,"fresh B evades only after menu ownership is released")
	game.mode="menu"
	game.combat_audio.sync_game()
	await create_timer(0.25).timeout
	game.combat_audio.shutdown()
	await create_timer(0.20).timeout
	game.queue_free()
	await process_frame
	print("CONTROLLER INTEGRATION: %d checks, %d failures" % [checks,failures])
	quit(1 if failures else 0)
