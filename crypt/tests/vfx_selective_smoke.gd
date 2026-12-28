extends SceneTree
var failures := 0
func check(ok: bool,label: String) -> void:
	if ok: print("PASS: "+label)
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
	check(Magic.NAMES==["Fire","Blood","Earth","Lightning","Celestial"],"five schools unchanged")
	m.clear()
	p.reset_combat()
	p.choose(2)
	p.attack()
	p.move_t = minf(0.12,float(p.pending_action.hit)*0.55)
	m.charge(p,0.02)
	check(m.earth_gather.visible and m.shots.is_empty(),"Earth anticipation precedes launch")
	p.pending_action.clear()
	m.clear()
	m.basic(p,Vector3.FORWARD,"thrust")
	check(m.shots.size()==3 and m.shots[0].k=="stone" and m.shots[0].dmg==15.0 and m.shots[0].life==0.7 and is_equal_approx(m.shots[0].v.length(),19),"Earth projectile count damage speed and life unchanged")
	check(m.shots[0].m.material_override.shader.resource_path.ends_with("earth_shard.gdshader"),"Earth projectile dark shale")
	m.line(4,PackedVector3Array([Vector3(0,0.1,0),Vector3(0.3,0.1,0.3)]),Color.BROWN,0.1,0.6,true)
	m.draw_ribbons(0.01)
	check(m.earth_am.get_surface_count()>0 and m.earth_ribbon_mesh.material_override.shader.resource_path.ends_with("earth_fracture.gdshader"),"Earth fractures separate bounded batch")
	m.clear()
	p.choose(3)
	m.basic(p,Vector3.FORWARD,"thrust")
	check(m.shots.is_empty() and m.ribbons.any(func(r):return r.k==2),"Lightning still hitscan")
	var before: int = g.fx.grown.size()
	m.storm(p.position,1.0)
	check(g.fx.grown.size()==before+1 and g.fx.grown[-1].kind=="sigil","original Stormfall radius marker retained")
	m.clear()
	p.choose(4)
	m.star_fall(p.position,1.0)
	check(m.wells.size()==1 and m.wells[0].m.material_override.shader.resource_path.ends_with("well.gdshader"),"Celestial unchanged original effect")
	m.clear()
	check(m.earth_am.get_surface_count()==0 and not m.earth_gather.visible and m.wells.is_empty(),"added state cleared")
	g.queue_free()
	await process_frame
	quit(failures)
