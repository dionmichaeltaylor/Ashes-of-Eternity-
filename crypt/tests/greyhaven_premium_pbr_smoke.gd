extends SceneTree
## Material-only review fixture: actual world resource routing, packing and unchanged progression/collisions.
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var world := GreyhavenWorld.new()
	# This regression isolates the R6.1 material families; R7 routing has its own world smoke.
	world.architecture_r7 = false
	world.ground_art_requested = false
	root.add_child(world)
	var room: Dictionary = world.build(world)
	var baseline := OS.get_cmdline_user_args().has("--pbr-baseline")
	assert(world.premium_pbr != baseline, "exact legacy fallback selector")
	var expected_shader := "greyhaven_ground.gdshader" if baseline else ("greyhaven_ground_art.gdshader" if world.ground_art_enabled else "greyhaven_ground_r6.gdshader")
	assert(world.floor_material.shader.resource_path.ends_with(expected_shader))
	for key in ["mud_ar","mud_n","scrub_ar","scrub_n","setts_ar","setts_n"]:
		var tex: Texture2D = world.floor_material.get_shader_parameter(key)
		assert(tex != null and tex.get_width() == 1024 and tex.get_height() == 1024, "actual imported ground map size: " + key)
		assert((tex.resource_path.contains("town_r6/") or tex.resource_path.contains("ground_art/")) != baseline, "expected material branch: " + key)
	var slots: Dictionary = world.data["town_r4" if baseline else "town_r6"]["material_slots"]
	var map_ids: Dictionary = {}
	for slot in slots:
		var mat: StandardMaterial3D = world.material_cache[slot]
		assert(mat.vertex_color_use_as_albedo and mat.normal_enabled and mat.ao_enabled, "authored tint and PBR remain active: " + slot)
		assert(mat.normal_texture != null and mat.roughness_texture != null and mat.ao_texture == mat.roughness_texture)
		for tex: Texture2D in [mat.albedo_texture,mat.normal_texture,mat.roughness_texture]:
			assert(tex.get_width() == 1024 and tex.get_height() == 1024)
			assert(tex.resource_path.contains("town_r6/") != baseline)
			map_ids[tex.resource_path] = true
	assert(map_ids.size() == 9, "shared PBR maps stay at 9, even with additional material slots")
	assert(world.fortification_nodes.size() == 41 and world.data.town_r4.homes.size() == 12)
	assert(room.solid.size() == 95+world.lived_in_collision_count+world.dense_collision_count and not world.is_liberated)
	world.set_liberated(true)
	assert(room.solid.size() == 90+world.lived_in_collision_count+world.dense_collision_count and world.is_liberated)
	print("GREYHAVEN PREMIUM PBR SMOKE PASS: baseline=",baseline,"; nine unique structural maps; six ground maps; actual original 95->90 plus intentional enclosed yards; all maps 1K")
	await process_frame
	quit(0)
