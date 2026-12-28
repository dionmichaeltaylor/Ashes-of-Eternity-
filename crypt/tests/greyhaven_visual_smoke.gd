extends SceneTree
var world: Node3D
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	world = load("res://scripts/greyhaven_world.gd").new()
	root.add_child(world)
	var room: Dictionary = world.build(world)
	assert(room["bounds"] == [-42.0,-50.0,42.0,44.0])
	assert(world.hub_points.size() == 4)
	assert(world.review_points.size() >= 5)
	assert(world.landmark_lamps.size() == 4)
	assert(world.material_cache.has("GH_GateLantern"))
	assert(world.material_cache.has("GH_FieldGrass"))
	assert(world.material_cache.has("GH_DryGrass"))
	assert(world.material_cache.has("GH_LeafLitter"))
	var town: Dictionary = world.data["town_r4"]
	var fort: Dictionary = world.data["town_r5"]
	var qa: Dictionary = fort.qa
	assert(room["solid"].size() == int(qa.occupied_colliders))
	assert(world.fortification_nodes.size()==41 and fort.fortifications.size()==41)
	for item in fort.fortifications:
		var actual := world.get_node_or_null(NodePath(String(item.id))) as Node3D
		assert(is_instance_valid(actual) and actual.find_children("*", "MeshInstance3D", true, false).size()>=1, "missing actual masonry module")
		assert(actual.position.distance_to(Vector3(item.at[0],0,item.at[1]))<.001,"fortification module/collider transform mismatch")
		assert(room["solid"].any(func(r): return r.get("label","")==item.id) == bool(item.collision), "fortification collision differs from actual gate/tower/wall")
	assert(town.homes.size() == 12 and town.streets.size() == 9 and town.blockers.size() == 2)
	assert(world.data["scatter_count"] == world.data["scatter"].size())
	for item in town.homes:
		var actual := world.get_node_or_null(NodePath(String(item.id))) as Node3D
		assert(is_instance_valid(actual) and actual.find_children("*", "MeshInstance3D", true, false).size() >= 1, "missing actual placed home " + String(item.id))
		var source := Vector3(item.from[0],0,item.from[1])
		var target := Vector3(item.at[0],0,item.at[1])
		assert((actual.transform * source).distance_to(target)<.001, "actual home geometry transform and collider center diverged")
	for item in town.blockers:
		assert(is_instance_valid(world.occupation.get_node_or_null(NodePath(String(item.id)))), "occupied shortcut wreck must visibly exist")
	for key in ["mud_ar","mud_n","scrub_ar","scrub_n","setts_ar","setts_n","street_mask"]:
		assert(world.floor_material.get_shader_parameter(key) != null, "missing PBR texture: " + key)
	# Actual tall built geometry triggers a bounded alpha-hash cutaway, never
	# removes a collider or permanently changes the shared opaque material.
	var first: MeshInstance3D = world.occlusion_meshes[0]
	var middle := first.global_transform * first.get_aabb().get_center()
	world.update_camera_occlusion(middle+Vector3(0,8,6),middle-Vector3(0,1.1,3),.8)
	assert(world.occlusion_values.values().any(func(v): return v.y == 4.0), "actual foreground structure cutaway never activated")
	assert(room["solid"].size()==int(qa.liberated_colliders) if world.is_liberated else room["solid"].size()==int(qa.occupied_colliders))
	world.update_camera_occlusion(Vector3(0,90,90),Vector3(0,90,95),.8)
	assert(not world.occlusion_values.values().any(func(v): return v.y>0.0), "clear camera restores original opaque PBR")
	assert(world.material_cache.size() >= 20)
	assert(is_instance_valid(world.sun) and world.env != null)
	assert(world.foliage.size() > 10)
	var occupied_solids: int = room["solid"].size()
	assert(world.occupation.visible and not world.liberated.visible and world.fire_root.visible)
	world.set_liberated(true)
	assert(not world.occupation.visible and world.liberated.visible and not world.fire_root.visible)
	assert(room["solid"].size() == int(qa.liberated_colliders) and room["solid"].size() < occupied_solids)
	for item in town.blockers:
		assert(not room["solid"].any(func(r): return r.get("label", "") == item.id), "cleared wreck remains physically blocking")
	for name in ["GH_Stone", "GH_Slate", "GH_Board"]:
		var mat: StandardMaterial3D = world.material_cache[name]
		assert(mat.normal_enabled and mat.normal_texture != null and mat.roughness_texture != null and mat.ao_enabled, "actual 1K PBR upgrade incomplete " + name)
	assert(world.landmark_lamps[3].light_energy > .8)
	world.set_quality(1)
	world.set_liberated(false)
	assert(world.occupation.visible and not world.liberated.visible and room["solid"].size() == occupied_solids)
	assert(world.landmark_lamps[3].light_energy < .4)
	for mi in world.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			if mi.name != "Ground":
				assert(mi.get_surface_override_material(i) != null, "missing material " + str(mi.name))
	print("GREYHAVEN_VISUAL_SMOKE_PASS: ",world.material_cache.size()," materials, ",world.foliage.size()," foliage batches, ",occupied_solids," occupation colliders, ",room["solid"].size()," reset colliders.")
	await process_frame
	quit(0)
