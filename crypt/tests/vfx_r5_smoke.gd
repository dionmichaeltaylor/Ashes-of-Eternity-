extends SceneTree
var failures := 0
func check(ok: bool, label: String) -> void:
	if ok:
		print("PASS: "+label)
	else:
		failures += 1
		push_error("FAIL: "+label)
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
	p.choose(2)
	m.basic(p,Vector3.FORWARD,"thrust")
	var shale: String = m.shots[0].m.material_override.shader.code
	check(shale.contains("stratum") and shale.contains("seams") and not shale.contains("EMISSION ="), "earth material has grain, strata and no emission")
	m.clear()
	p.choose(3)
	var before: int = g.fx.grown.size()
	m.storm(p.position,1.0)
	check(g.fx.grown.size()==before+1 and g.fx.grown[-1].kind=="sigil", "storm retains full radius sigil telegraph")
	m.clear()
	p.choose(4)
	m.star_fall(p.position,1.0)
	var arms: Array = m.wells[0].arms
	check(arms.size()==3 and arms.all(func(a):return a.mesh is ArrayMesh and a.material_override.shader.resource_path.ends_with("celestial_orbit.gdshader")), "actual three world-space astral armatures")
	var v: PackedVector3Array = arms[0].mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	check(v.size()>500 and arms[0].mesh.get_aabb().size.y>0.1, "armature has genuine thickness and segment geometry")
	check(not m.wells[0].m.material_override.shader.code.contains("hint_screen_texture"), "open corona does not require screen-copy blur")
	m.tick(0.30)
	check(arms[0].basis.get_scale().x>1.0 and arms[0].get_instance_shader_parameter("reveal")>0.0, "real animation reveals and scales orbit geometry")
	m.clear()
	check(m.wells.is_empty(), "well and child armatures cleared together")
	g.queue_free()
	await process_frame
	print("R5 VFX smoke: ","PASS" if failures==0 else "FAIL")
	quit(failures)
