extends SceneTree
## Exercise real Magic + actual game actors using Godot's headless scene tree.
var failures := 0
func check(ok: bool, title: String) -> void:
	if not ok:
		failures += 1
		push_error("FAIL: " + title)
	else:
		print("PASS: " + title)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var g: Node3D = load("res://main.tscn").instantiate()
	g.process_mode = Node.PROCESS_MODE_DISABLED
	root.add_child(g)
	await process_frame
	var m: Magic = g.magic
	var p: Player = g.player
	check(Magic.NAMES == ["Fire", "Blood", "Earth", "Lightning", "Celestial"], "five canonical school names/order; no Water")
	p.el = 1
	m.wake(p)
	m.clear()
	p.hp = p.max_hp
	check(m.can_pay_blood(p), "healthy player can sacrifice")
	var full: float = p.hp
	check(m.pay_blood(p) and is_equal_approx(p.hp, full - m.blood_cost(p)), "charged sacrifice consumes prototype max-health fraction once")
	p.hp = p.max_hp * (Magic.BLOOD_HP_FLOOR + Magic.BLOOD_SACRIFICE_FRACTION)
	check(m.pay_blood(p) and is_equal_approx(p.hp, p.max_hp * 0.10), "exact health floor is permitted")
	var floor_hp: float = p.hp
	check(not m.can_pay_blood(p) and not m.pay_blood(p) and is_equal_approx(p.hp, floor_hp), "below-floor sacrifice refused, health unchanged")
	p.hp = p.max_hp
	g.save.gore = false
	m.clear()
	m.basic(p, Vector3.FORWARD, "thrust")
	check(m.shots.size() == 2 and m.shots[0].k == "blood", "actual Blood basic release creates Blood projectiles")
	check(is_equal_approx(p.hp, p.max_hp), "basic attack does not sacrifice health")
	check(not m.mats.blood_liquid.emission_enabled and m.blood_ribbon_mesh.material_override.shader.resource_path.ends_with("blood_trail.gdshader"), "native Blood spear and ribbon use separate non-emissive materials")
	check(m.blood_drops.size() <= 2, "gore-off leaves core projectiles but reduces secondary droplets")
	var e: Enemy = g.enemies[0]
	e.spawn(Vector3(0, 0, 0))
	e.position = Vector3.ZERO
	e.state = "idle"
	e.time = 1
	e.hp = 1000.0
	e.max_hp = 1000.0
	var q: Dictionary = m.shots[0]
	q.p = e.chest()
	var before: float = e.hp
	m.land(q, e)
	check(e.hp < before and is_zero_approx(e.chill) and is_zero_approx(e.frozen), "Blood hits actual enemy without legacy frost/freeze")
	m.clear()
	g.save.gore = true
	e.on = false
	m.update_floor_bounds([-42.0, -50.0, 42.0, 44.0])
	check(m.inside_floor(Vector3(35, 0, 25)) and not m.inside_floor(Vector3(43, 0, 0)), "dynamic outdoor projectile bounds")
	# Explicitly use a safe empty point; charged result should still spend health.
	var target := p.position
	p.hp = p.max_hp
	m.special(p, target, Vector3.FORWARD, 0.5)
	check(is_equal_approx(p.hp, p.max_hp - m.blood_cost(p)), "actual charged Blood release spends once")
	check(m.ribbons.any(func(r): return r.k == 1), "charged native radial Blood tendrils created")
	m.draw_ribbons(0.01)
	check(m.blood_am.get_surface_count() == 1, "real batched blood ribbon surface created")
	m.clear()
	check(m.shots.is_empty() and m.blood_drops.is_empty() and m.ribbons.is_empty() and m.blood_am.get_surface_count() == 0, "reset clears spell visuals and recycled drops")
	p.hp = p.max_hp * 0.11
	m.special(p, target, Vector3.FORWARD, 0.5)
	check(is_equal_approx(p.hp, p.max_hp * 0.11) and m.ribbons.is_empty(), "low-health charged release has no effect or sacrifice")
	g.queue_free()
	await process_frame
	print("Blood magic test: ", "PASS" if failures == 0 else "FAIL")
	quit(failures)
