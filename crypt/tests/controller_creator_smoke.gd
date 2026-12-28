extends SceneTree
## Actual application entry, synthetic standardized controller events and real runtime model swaps.
var game: Node3D
var checks := 0
var failures := 0
var out := ""
func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.trim_prefix("--out=")
	call_deferred("run")
func check(ok: bool, note: String) -> void:
	checks += 1
	if ok:
		print("PASS: ", note)
	else:
		failures += 1
		push_error("FAIL: " + note)
func button(which: int) -> void:
	var e := InputEventJoypadButton.new()
	e.device = 0
	e.button_index = which
	e.pressed = true
	Input.parse_input_event(e)
	await process_frame
	var up := e.duplicate() as InputEventJoypadButton
	up.pressed = false
	Input.parse_input_event(up)
	await process_frame
func tap(at: Vector2) -> void:
	var e := InputEventScreenTouch.new()
	e.index = 2
	e.position = at
	e.pressed = true
	root.push_input(e, true)
	await process_frame
	e = e.duplicate() as InputEventScreenTouch
	e.pressed = false
	root.push_input(e, true)
	await process_frame

func axis(which: int, value: float) -> void:
	var e := InputEventJoypadMotion.new()
	e.device = 0
	e.axis = which
	e.axis_value = value
	Input.parse_input_event(e)
	await process_frame
func shot(name: String) -> void:
	if out.is_empty():
		return
	DirAccess.make_dir_recursive_absolute(out)
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var im := root.get_texture().get_image()
	check(not im.is_empty() and im.save_jpg(out.path_join(name+".jpg"),0.94)==OK, "actual native framebuffer "+name)
func finish_game() -> void:
	game.combat_audio.shutdown()
	game.queue_free()
	await process_frame
func run() -> void:
	game=load("res://main.tscn").instantiate()
	game.save_write_enabled=false
	game.pilot=true
	root.add_child(game)
	await process_frame
	var m: Menu=game.menu
	m.fade=1.0
	m._process(0.0)
	check(game.player.appearance_id == Player.STARTING_APPEARANCE, "old/absent save defaults to actual male starting rags")
	check(ControllerMenuNav.current(m.box).text=="New Game","initial title focus")
	await tap(ControllerMenuNav.buttons_in(m.box)[1].get_global_rect().get_center())
	check(m.page=="settings","touch title settings still works without mouse emulation")
	await button(JOY_BUTTON_B)
	check(m.page=="first","controller B restores title after touch")
	await button(JOY_BUTTON_DPAD_DOWN)
	check(ControllerMenuNav.current(m.box).text=="Settings","D-pad moves title focus")
	await button(JOY_BUTTON_A)
	check(m.page=="settings","A opens actual settings")
	await axis(JOY_AXIS_LEFT_Y,0.82)
	check(ControllerMenuNav.current(m.box).text.begins_with("Camera Shake"),"left stick moves settings focus")
	await axis(JOY_AXIS_LEFT_Y,0.82)
	check(ControllerMenuNav.current(m.box).text.begins_with("Camera Shake"),"held left stick doesn't duplicate navigation events")
	await axis(JOY_AXIS_LEFT_Y,0.0)
	var old:bool=game.shaking
	await button(JOY_BUTTON_A)
	check(game.shaking != old,"A changes live setting")
	check(ControllerMenuNav.current(m.box).text.begins_with("Camera Shake"),"setting refresh retains focus")
	await button(JOY_BUTTON_DPAD_DOWN)
	await button(JOY_BUTTON_DPAD_DOWN)
	await button(JOY_BUTTON_DPAD_DOWN)
	check(ControllerMenuNav.current(m.box).text=="Sound settings","D-pad selects sound")
	await button(JOY_BUTTON_A)
	check(m.page=="sound","sound settings open without touch")
	await button(JOY_BUTTON_DPAD_DOWN)
	check(ControllerMenuNav.current(m.box).text.begins_with("SFX"),"sound control receives focus")
	await button(JOY_BUTTON_B)
	check(m.page=="settings","B returns from sound to settings")
	await button(JOY_BUTTON_B)
	check(m.page=="first","B returns to title")
	# Confirm actual glyph variants (device identity synthetic, not hardware claim).
	check(ControllerMenuNav.glyph_hint("xbox").contains("A Select") and ControllerMenuNav.glyph_hint("xbox").contains("B Back"),"Xbox labels")
	check(ControllerMenuNav.glyph_hint("playstation").contains("✕ Select") and ControllerMenuNav.glyph_hint("playstation").contains("○ Back"),"PS labels")
	game.hud.joy_family="xbox";m._process(0.0)
	await shot("title_controller")
	await button(JOY_BUTTON_A)
	await process_frame
	check(m.page=="creator" and is_instance_valid(m.creator_stage),"New Game opens actual creator; no immediate campaign")
	check(root.disable_3d,"hidden root 3D disabled during separate preview")
	var stage: VesselCreatorStage=m.creator_stage
	var ui:CreatorReviewUI=stage.ui
	check(is_instance_valid(stage.sk) and stage.active_appearance==0,"actual rigged male creator model present")
	check(ui.begin.disabled==false and ui.selected_class==2,"actual staff beta playable")
	# Use root event delivery and explicit focus on the path controls.
	ui.class_buttons[2].grab_focus()
	await button(JOY_BUTTON_DPAD_UP)
	check(ControllerMenuNav.current(ui)==ui.class_buttons[1],"creator D-pad focus")
	await button(JOY_BUTTON_A)
	check(ui.selected_class==1 and ui.begin.disabled,"unimplemented archer class locked")
	await button(JOY_BUTTON_DPAD_DOWN)
	await button(JOY_BUTTON_A)
	check(ui.selected_class==2 and not ui.begin.disabled,"staff beta restored")
	ui.set_controller_family("playstation")
	await shot("creator_male")
	ui.class_buttons[2].grab_focus()
	await button(JOY_BUTTON_DPAD_RIGHT)
	var choose:=ControllerMenuNav.current(ui)
	check(choose==ui.male or choose==ui.female,"creator controller navigates to appearance")
	if choose==ui.male:
		await button(JOY_BUTTON_DPAD_RIGHT)
	check(ControllerMenuNav.current(ui)==ui.female,"female appearance focus")
	await button(JOY_BUTTON_A)
	check(stage.active_appearance==1 and stage.sk.get_bone_count()>20,"A switches actual female model")
	check(stage.avatar.scene_file_path.ends_with("VesselFemaleRags.glb"),"female actual imported scene")
	await tap(ui.male.get_global_rect().get_center())
	check(stage.active_appearance==0,"touch creator button selects real male")
	await tap(ui.female.get_global_rect().get_center())
	check(stage.active_appearance==1,"touch creator button selects real female")
	ui.set_controller_family("xbox")
	await shot("creator_female")
	# B cancels without changing equipped appearance.
	await button(JOY_BUTTON_B)
	check(m.page=="first" and game.player.appearance_id==Player.STARTING_APPEARANCE,"B cancels creation without changing player")
	check(not root.disable_3d,"root renderer restored after preview cancel")
	await button(JOY_BUTTON_A)
	await process_frame
	stage=m.creator_stage
	ui=stage.ui
	ui.female.grab_focus()
	await button(JOY_BUTTON_A)
	check(stage.active_appearance==1,"female selected again")
	ui.begin.grab_focus()
	await button(JOY_BUTTON_A)
	check(m.out,"A confirms actual creator")
	m.fade=0.0
	m._process(0.0)
	await process_frame
	check(game.mode=="play" and game.campaign and game.siege.stage==0,"confirmed creation starts Greyhaven")
	check(game.player.appearance_id=="VesselFemaleRags" and not game.player.is_armoured(),"actual female equipped rags in campaign")
	check(game.player.mesh != null and game.player.sk.get_bone_count()>20,"female real runtime rig")
	check(ResourceLoader.exists(game.player.equipped_portrait_path()),"female actual native-rendered portrait present")
	var hp:float=game.player.hp
	var p:Vector3=game.player.position
	await button(JOY_BUTTON_BACK)
	check(game.character_sheet.opened and game.controller_ui_captures(),"View/Share opens character panel; controller isolated")
	await button(JOY_BUTTON_B)
	check(not game.character_sheet.opened and game.controller_ui_captures(),"B closes sheet; release grace isolates gameplay")
	await button(JOY_BUTTON_START)
	check(game.mastery_menu.opened and game.controller_ui_captures(),"Menu/Options opens mastery without touch")
	var first:Button=ControllerMenuNav.current(game.mastery_menu.panel)
	await button(JOY_BUTTON_DPAD_RIGHT)
	check(ControllerMenuNav.current(game.mastery_menu.panel)!=first,"D-pad moves mastery focus")
	await button(JOY_BUTTON_A)
	check(game.mastery_menu.school==1,"A selects actual mastery school")
	await shot("mastery_controller")
	await button(JOY_BUTTON_B)
	check(not game.mastery_menu.opened,"B returns from mastery")
	check(game.player.hp==hp and game.player.position==p,"menu-only event test didn't modify gameplay state")
	# Save restoration uses a private test file only, never normal user://save.json.
	game.save_path="user://controller_creator_qa.json"
	game.pilot=false
	game.save_write_enabled=true
	game.checkpoint_campaign()
	game.pilot=true
	game.save_write_enabled=false
	check(game.save.get("vessel_appearance")=="VesselFemaleRags","confirmed female written to isolated save")
	game.player.apply_starting_appearance(Player.STARTING_APPEARANCE)
	game.save={}
	game.load_save()
	check(game.player.appearance_id=="VesselFemaleRags","actual reload restores appearance")
	check(game.save.get("greyhaven",{}).get("schema")==GreyhavenSiege.SCHEMA,"existing checkpoint retained")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(game.save_path))
	await finish_game()
	print("CONTROLLER CREATOR: ",checks," checks, ",failures," failures")
	quit(1 if failures else 0)
