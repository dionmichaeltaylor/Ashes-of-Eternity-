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
	assert(room["solid"].size() == 58)
	assert(world.data["terrain_r3"]["cover_instances"] == 598)
	for key in ["mud_ar","mud_n","scrub_ar","scrub_n","setts_ar","setts_n"]:
		assert(world.floor_material.get_shader_parameter(key) != null, "missing PBR texture: " + key)
	assert(world.material_cache.size() >= 20)
	assert(is_instance_valid(world.sun) and world.env != null)
	assert(world.foliage.size() > 10)
	var occupied_solids: int = room["solid"].size()
	assert(world.occupation.visible and not world.liberated.visible and world.fire_root.visible)
	world.set_liberated(true)
	assert(not world.occupation.visible and world.liberated.visible and not world.fire_root.visible)
	assert(room["solid"].size() < occupied_solids)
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
