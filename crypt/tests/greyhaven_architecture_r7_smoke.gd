extends SceneTree
## Actual in-game world resource routes, imported new meshes, stage lighting and exact unchanged collision/placement records.
var checks := 0
func _initialize() -> void:
	call_deferred("run")
func check(ok:bool,label:String)->void:
	assert(ok,label)
	checks += 1
func view_transforms(world:GreyhavenWorld)->Dictionary:
	var found:Dictionary={}
	for id in ["tavern"] + Array(world.data.town_r4.homes.map(func(q):return String(q.id))):
		var n := world.get_node_or_null(NodePath(String(id))) as Node3D
		check(is_instance_valid(n),"real placed building "+id)
		found[id] = n.transform
	return found
func run()->void:
	var world := GreyhavenWorld.new()
	world.architecture_r7 = true
	world.dense_street = false
	world.ground_art_requested = false
	root.add_child(world)
	var room:Dictionary=world.build(world)
	var initial: Array = room.solid.duplicate(true)
	check(initial.size()==95+world.lived_in_collision_count,"occupied colliders exact")
	check(world.fortification_nodes.size()==41 and world.data.town_r4.homes.size()==12,"fortress/homes unchanged")
	var routed:Dictionary={}
	var variants:Dictionary = world.data.town_r7_architecture.asset_variants
	for id in ["tavern"] + Array(world.data.town_r4.homes.map(func(q):return String(q.id))):
		var n:=world.get_node_or_null(NodePath(String(id))) as Node3D
		check(is_instance_valid(n),"actual visible building "+id)
		var src:=String(n.get_meta("architecture_source_asset"));var actual:=String(n.get_meta("architecture_variant_asset"))
		check(variants.has(src) and actual == String(variants[src]),"actual resource route "+id+" "+actual)
		var found: Array= n.find_children("*","MeshInstance3D",true,false)
		check(found.size()>0,"imported actual meshes "+id)
		for node:MeshInstance3D in found:
			for i in node.mesh.get_surface_count():
				check(node.get_surface_override_material(i)!=null,"production materials assigned "+id)
		routed[actual]=true
	check(routed.size()==7,"7 actual authored families at 13 placements")
	var before_xform := view_transforms(world)
	check(world.floor_material.shader.resource_path.ends_with("greyhaven_ground_r7_review.gdshader"),"actual R7 ground shader")
	var mask:Texture2D = world.floor_material.get_shader_parameter("street_mask")
	check(mask.resource_path.ends_with("GreyhavenContactMaskTown.png") and mask.get_width()==768 and mask.get_height()==768,"same mask dimensions and R/G plus contact B")
	var pane:StandardMaterial3D = world.material_cache["GH_Pane"]
	check(pane.emission_texture != null and pane.emission_texture.get_width()==256 and pane.emission_operator==BaseMaterial3D.EMISSION_OP_MULTIPLY,"actual obscured glass map")
	check(world.landmark_lamps.size()==4 and world.landmark_lamps[3].light_energy<.4 and not world.landmark_lamps[3].shadow_enabled,"same four light sources occupied")
	check(world.sun.shadow_enabled and is_equal_approx(world.sun.light_energy,1.37) and is_equal_approx(world.env.ambient_light_energy,.40),"bright enough directional occupied setup")
	check(is_equal_approx(pane.emission_energy_multiplier,.85*.035),"occupied windows suppressed")
	world.set_liberated(true)
	var freed:Array=room.solid.duplicate(true)
	check(freed.size()==90+world.lived_in_collision_count,"liberated colliders exact")
	check(is_equal_approx(pane.emission_energy_multiplier,.85) and is_equal_approx(world.landmark_lamps[3].light_energy,1.65),"liberated warm glass/porch lamp")
	check(is_equal_approx(world.sun.light_energy,1.25) and is_equal_approx(world.env.ambient_light_energy,.37),"phase-appropriate liberated atmosphere")
	world.set_liberated(false)
	check(room.solid==initial and is_equal_approx(pane.emission_energy_multiplier,.85*.035),"reset restores original occupancy and window phase")
	world.queue_free()
	await process_frame
	var baseline:=GreyhavenWorld.new()
	baseline.architecture_r7=false
	baseline.dense_street=false
	baseline.ground_art_requested=false
	root.add_child(baseline)
	var baseline_room:Dictionary=baseline.build(baseline)
	check(baseline_room.solid==initial,"candidate and baseline occupied collision arrays exact")
	check(view_transforms(baseline)==before_xform,"candidate and baseline all placed transforms exact")
	for id in ["tavern"] + Array(baseline.data.town_r4.homes.map(func(q):return String(q.id))):
		var n:=baseline.get_node(NodePath(String(id)))
		check(n.get_meta("architecture_source_asset")==n.get_meta("architecture_variant_asset"),"exact retained baseline asset "+id)
	baseline.set_liberated(true)
	check(baseline_room.solid==freed,"candidate and baseline liberated collision arrays exact")
	check(baseline.floor_material.shader.resource_path.ends_with("greyhaven_ground_r6.gdshader"),"exact prior shader fallback")
	print("GREYHAVEN ARCHITECTURE R7 SMOKE PASS; ",checks," assertions; 13 buildings/7 families, exact baseline + deliberate yard collisions and transforms, original phase/lighting fallback")
	baseline.queue_free()
	await process_frame
	quit(0)
