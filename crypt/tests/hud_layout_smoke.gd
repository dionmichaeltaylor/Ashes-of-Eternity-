extends SceneTree
## Actual game HUD and independent non-pausing Character/Mastery panels.
var game: Node3D
var checks := 0
var failures := 0

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error("FAIL: " + message)
	else:
		print("PASS: " + message)

func run() -> void:
	game = load("res://main.tscn").instantiate()
	game.save_write_enabled = false
	game.pilot = true
	root.add_child(game)
	await process_frame
	game.menu.visible = false
	game.menu.set_process(false)
	game.set_process(false)
	game.begin_campaign(0, true)
	game.advance(1.0/60.0, 1.0/60.0)
	await process_frame
	var hud: Hud = game.hud
	var safe: Rect2 = hud.safe_area()
	var layout := hud.quest_tracker_layout()
	var bounds: Rect2 = layout.rect
	check(safe.encloses(bounds), "persistent tracker fits the actual iPad safe area")
	check(bounds.position.x > safe.get_center().x and bounds.size.x < safe.size.x * .38, "quest tracker stays compact in upper right, never center-screen")
	check(not bounds.intersects(game.character_sheet.button_rect), "tracker does not cover Character button")
	check(not bounds.intersects(game.mastery_menu.open_button.get_global_rect()), "tracker does not cover Mastery button")
	check(layout.section == game.siege.title().to_upper(), "tracker shows authoritative current objective title")
	check(not hud.has_method("announcement_layout") and not hud.has_method("announcement_visible"), "former center announcement rendering route removed")
	check(is_equal_approx(float(game.veil_material.get_shader_parameter("edge_strength")), 0.32), "native village uses soft outdoor vignette")
	for i in GreyhavenSiege.STAGES.size():
		game.siege.start(i)
		for area in [Rect2(0,0,1180,820), Rect2(0,0,1024,768), Rect2(24,18,900,640), Rect2(0,0,768,600)]:
			var l := hud.quest_tracker_layout(area)
			check(area.encloses(l.rect) and l.rect.position.x > area.get_center().x, "stage %d compact safe-area tracker %s" % [i,str(area.size)])
			for row in l.objective:
				check(hud.font.get_string_size(row,HORIZONTAL_ALIGNMENT_LEFT,-1,16).x <= l.rect.size.x-22.0+.1,"actual objective word wrap fits tracker")
	game.begin_campaign(0,true)
	hud.say("Sector secured", "This ordinary update must never appear as a pop-up.", 4.0)
	check(hud.quest_tracker_layout().note_title.is_empty(), "ordinary quest event only highlights existing tracker")
	game.character_sheet.open_sheet(true)
	var before := hud.say_t
	hud._process(0.4)
	check(game.character_sheet.opened and hud.say_t < before, "ordinary notice expires without pausing or queuing a deferred popup")
	var old_clock: float = game.clock
	game.advance(0.1, 0.1)
	check(game.clock > old_clock and game.character_sheet.opened, "world advances without closing Character")
	game.player.hp -= 5.0
	hud._process(0.1)
	check(game.character_sheet.opened, "damage does not close Character")
	game.character_sheet.open_sheet(false)
	check(hud.quest_tracker_layout().note_title.is_empty(), "closing Character never triggers a delayed quest popup")
	game.mastery_menu.toggle()
	hud.say("More attackers", game.siege.objective(), 3.0)
	hud._process(0.3)
	check(game.mastery_menu.is_open() and hud.quest_tracker_layout().note_title.is_empty(), "Mastery stays open, ordinary quest update stays inline")
	game.player.hp -= 4.0
	check(game.mastery_menu.is_open(), "damage does not dismiss Mastery")
	game.mastery_menu.close()
	hud._process(3.1)
	check(hud.say_t == 0.0 and hud.quest_tracker_layout().section == game.siege.title().to_upper(), "persistent objective remains after inline highlight expires")
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	game.player.position = game.hub_points.innkeeper
	game.interact_contact()
	var contact_layout := hud.quest_tracker_layout()
	check(contact_layout.note_title == "Innkeeper" and not contact_layout.note.is_empty(), "real resident dialogue is small inline message, not center popup")
	check(safe.encloses(contact_layout.rect) and contact_layout.rect.position.x > safe.get_center().x, "resident dialogue stays inside corner")
	hud.activate_controller(2)
	var hotbar := ControllerHotbar.layout(safe).rect as Rect2
	check(not hotbar.intersects(contact_layout.rect) and not hotbar.intersects(hud.contact_button()), "controller bar, quest tracker and talk prompt do not overlap")
	hud.activate_touch()
	check(not hud.controller_visible() and not hud.contact_button().intersects(contact_layout.rect), "touch fallback keeps compact tracker safe")
	game.begin_campaign(0,true)
	game.fallen()
	check(hud.quest_tracker_layout().note_title == "You have fallen", "death recovery notice is subtle inline text")
	game.begin_crypt()
	check(is_equal_approx(float(game.veil_material.get_shader_parameter("edge_strength")), 0.86), "crypt preserves original tighter vignette")
	game.mode = "menu"
	game.combat_audio.sync_game()
	await create_timer(0.25).timeout
	game.combat_audio.shutdown()
	await create_timer(0.20).timeout
	game.queue_free()
	await process_frame
	print("HUD LAYOUT: %d checks, %d failures" % [checks, failures])
	quit(1 if failures else 0)
