extends SceneTree
## Deterministic presentation checks; actual rendered review uses vfx_review_r3.gd.
var failures := 0
func check(ok: bool, label: String) -> void:
	if ok:
		print("PASS: " + label)
	else:
		failures += 1
		push_error("FAIL: " + label)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var g: Node3D = load("res://main.tscn").instantiate()
	g.process_mode = Node.PROCESS_MODE_DISABLED
	root.add_child(g)
	await process_frame
	var m: Magic = g.magic
	var p: Player = g.player
	m.clear()
	p.reset_combat()
	p.choose(0)
	p.attack()
	p.move_t = minf(0.12, float(p.pending_action.hit) * 0.55)
	m.charge(p, 0.02)
	check(m.fire_gather.visible and m.shots.is_empty(), "Fire glow follows queued anticipation before launch")
	p.pending_action.clear()
	m.charge(p, 0.02)
	check(not m.fire_gather.visible, "no abandoned Fire charge after action cancellation")
	m.clear()
	m.basic(p, Vector3.FORWARD, "thrust")
	check(m.shots.size() == 2 and m.shots[0].dmg == 20.0 and m.shots[0].life == 0.85 and m.shots[0].v.length() > 14.9, "Fire projectile speed, damage, lifetime and count unchanged")
	check(m.shots[0].m.mesh == m.fire_quad and m.shots[0].m.material_override.shader.resource_path.ends_with("fire_bolt_body.gdshader"), "Fire uses actual new alpha-composited core mesh")
	var at := p.position + Vector3(0, 1.0, 0)
	for i in 12:
		m.fire_impact_lobes(at, Vector3.FORWARD)
	check(m.fire_lobes.size() == Magic.FIRE_LOBE_CAP, "impact lobe pool bounded under repeated bursts")
	m.tick_fire_lobes(0.7)
	check(m.fire_lobes.is_empty() and m.fire_lobe_pool.size() == Magic.FIRE_LOBE_CAP, "finished Fire tongues recycled")
	m.fire_impact_lobes(at, Vector3.UP)
	check(m.fire_lobe_pool.size() + m.fire_lobes.size() == Magic.FIRE_LOBE_CAP, "Fire tongues reuse native meshes")
	m.clear()
	check(m.fire_lobes.is_empty() and not m.fire_gather.visible and m.shots.is_empty(), "Fire clear removes all added live state")
	p.choose(1)
	m.clear()
	g.save.gore = false
	var hp: float = p.hp
	m.basic(p, Vector3.FORWARD, "thrust")
	check(m.shots.size() == 2 and m.shots[0].dmg == Magic.BLOOD_PROJECTILE_DAMAGE and is_equal_approx(p.hp, hp), "Blood basic projectile count/damage/health unchanged")
	check(not m.mats.blood_liquid.emission_enabled and m.blood_drops.size() <= 2, "gore-off optional droplets bounded and spear non-emissive")
	m.clear()
	var points := PackedVector3Array([Vector3(0,1,0),Vector3(0.5,1.4,0.5),Vector3(0.8,1.1,1.0)])
	m.line(1, points, Magic.BLOOD_EDGE, 0.19, 0.6)
	m.draw_ribbons(0.01)
	var arrays: Array = m.blood_am.surface_get_arrays(0)
	check(arrays[Mesh.ARRAY_VERTEX].size() == points.size() * Magic.BLOOD_TUBE_SIDES and arrays[Mesh.ARRAY_NORMAL].size() == arrays[Mesh.ARRAY_VERTEX].size(), "Blood tendril actually contains six-sided cross sections and smooth normals")
	check(arrays[Mesh.ARRAY_INDEX].size() == (points.size()-1) * Magic.BLOOD_TUBE_SIDES * 6, "tube segments contain real depth geometry")
	var shader_code: String = m.blood_ribbon_mesh.material_override.shader.code
	check(not shader_code.contains("ALPHA =") and not shader_code.contains("EMISSION =") and not shader_code.contains("blend_add"), "Blood tube is opaque scene-lit geometry without additive glow")
	m.draw_ribbons(0.8)
	check(m.blood_am.get_surface_count() == 0, "Blood tube expires rather than lingering")
	m.clear()
	p.hp = p.max_hp * 0.11
	m.special(p, p.position, Vector3.FORWARD, 1.0)
	check(is_equal_approx(p.hp, p.max_hp * 0.11) and m.ribbons.is_empty(), "low-HP Blood cast refused exactly as before")
	g.queue_free()
	await process_frame
	print("R3 VFX smoke: ", "PASS" if failures == 0 else "FAIL")
	quit(failures)
