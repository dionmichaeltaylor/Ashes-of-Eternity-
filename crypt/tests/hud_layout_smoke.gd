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
	hud.say("The Forsaken Valley", "You awaken in a field. Smoke rises over Greyhaven.", 4.0)
	var bounds: Rect2 = hud.announcement_layout().rect
	var safe: Rect2 = hud.safe_area()
	check(safe.encloses(bounds), "actual announcement glyph bounds fit iPad safe area")
	check(not bounds.intersects(game.character_sheet.button_rect), "title does not cover Character button")
	check(not bounds.intersects(game.mastery_menu.open_button.get_global_rect()), "title does not cover Mastery button")
	check(bounds.position.y >= safe.position.y + 185.0, "announcement top below all persistent buttons")
	check(hud.announcement_visible(), "quest announcement visible while panels closed")
	check(is_equal_approx(float(game.veil_material.get_shader_parameter("edge_strength")), 0.32), "native village uses soft outdoor vignette")
	for area in [Rect2(0,0,1024,768), Rect2(24,18,900,640), Rect2(0,0,768,600)]:
		hud.say("Through the Smoke at Greyhaven", "Clear every remaining attacker in the eastern cottages and secure the route.", 4.0)
		check(area.encloses(hud.announcement_layout(area).rect), "long headline and subtitle fit tested safe viewport %s" % str(area.size))
	game.character_sheet.open_sheet(true)
	var before := hud.say_t
	hud._process(0.4)
	check(not hud.announcement_visible() and game.character_sheet.opened, "Character remains open and transient title defers")
	check(is_equal_approx(before, hud.say_t), "deferred title preserves its remaining display time")
	var old_clock: float = game.clock
	game.advance(0.1, 0.1)
	check(game.clock > old_clock and game.character_sheet.opened, "world advances without closing Character")
	game.player.hp -= 5.0
	hud._process(0.1)
	check(game.character_sheet.opened and not hud.announcement_visible(), "damage does not close Character or paint title over it")
	game.character_sheet.open_sheet(false)
	check(hud.announcement_visible(), "explicit Character close reveals latest quest notice")
	game.mastery_menu.toggle()
	hud.say("Sector secured", "Search the next lane.", 3.0)
	before = hud.say_t
	hud._process(0.3)
	check(game.mastery_menu.is_open() and not hud.announcement_visible(), "Mastery stays open and defers fresh mission announcement")
	check(is_equal_approx(before, hud.say_t), "Mastery does not consume announcement time")
	game.player.hp -= 4.0
	check(game.mastery_menu.is_open(), "damage does not dismiss Mastery")
	game.mastery_menu.close()
	check(hud.announcement_visible() and hud.say_a == "Sector secured", "latest quest notice revealed after explicit Mastery close")
	hud._process(3.1)
	check(not hud.announcement_visible(), "ordinary title fades on its existing timer after panel closes")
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
