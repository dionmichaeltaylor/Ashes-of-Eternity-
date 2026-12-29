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
	assert(room["solid"].size() == (int(qa.occupied_colliders)+world.lived_in_collision_count+world.dense_collision_count))
	assert(world.fortification_nodes.size()==41 and fort.fortifications.size()==41)
	var mortar: StandardMaterial3D = world.material_cache["GH_FortressMortar"]
	assert(mortar.albedo_color.r < .50 and mortar.albedo_texture != null and mortar.normal_enabled and mortar.normal_texture != null and mortar.roughness_texture != null and mortar.ao_enabled, "fortress mortar/caps need real dark PBR instead of white")
	assert(mortar != world.material_cache.get("GH_Soot"), "fortress core may not alter original soot dressing")
	var mortar_surfaces := 0
	for section in world.fortification_nodes:
		for mesh in section.find_children("*","MeshInstance3D",true,false):
			for si in mesh.mesh.get_surface_count():
				if mesh.mesh.surface_get_material(si).resource_name.begins_with("GH_Soot"):
					assert(mesh.get_surface_override_material(si)==mortar,"every fortress mortar cap/face uses corrected material")
					mortar_surfaces += 1
	assert(mortar_surfaces>10,"all real wall/tower core surfaces audited")
	for item in fort.fortifications:
		var actual := world.get_node_or_null(NodePath(String(item.id))) as Node3D
		assert(is_instance_valid(actual) and actual.find_children("*", "MeshInstance3D", true, false).size()>=1, "missing actual masonry module")
		assert(actual.position.distance_to(Vector3(item.at[0],0,item.at[1]))<.001,"fortification module/collider transform mismatch")
		assert(room["solid"].any(func(r): return r.get("label","")==item.id) == bool(item.collision), "fortification collision differs from actual gate/tower/wall")
	assert(town.homes.size() == 12+world.dense_collision_count-world.cohesion_prop_count and town.streets.size() == 9 and town.blockers.size() == 2)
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
	# Actual tall built geometry triggers a bounded smooth cutaway, never
	# removes a collider or permanently changes the shared opaque material.
	var first: MeshInstance3D = world.occlusion_meshes[0]
	var middle := first.global_transform * first.get_aabb().get_center()
	world.update_camera_occlusion(middle+Vector3(0,8,6),middle-Vector3(0,1.1,3),.8)
	assert(world.occlusion_values.values().any(func(v): return v.y == 4.0), "actual foreground structure cutaway never activated")
	for mi in world.occlusion_meshes:
		if world.occlusion_values[mi].y > 0.0:
			assert(mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,"faded geometry must not stipple a shadow across the road")
			for si in mi.mesh.get_surface_count():
				var mat: StandardMaterial3D = mi.get_surface_override_material(si)
				assert(mat.transparency==BaseMaterial3D.TRANSPARENCY_ALPHA and mat.depth_draw_mode==BaseMaterial3D.DEPTH_DRAW_DISABLED,"actual cutaway must blend, not hash")
				if world.occlusion_values[mi].y==4.0:
					assert(is_zero_approx(mat.albedo_color.a),"terminal cutaway fully clears player sightline")
	assert(room["solid"].size()==(int(qa.liberated_colliders)+world.lived_in_collision_count+world.dense_collision_count) if world.is_liberated else room["solid"].size()==(int(qa.occupied_colliders)+world.lived_in_collision_count+world.dense_collision_count))
	world.update_camera_occlusion(Vector3(0,90,90),Vector3(0,90,95),.8)
	assert(not world.occlusion_values.values().any(func(v): return v.y>0.0), "clear camera restores original opaque PBR")
	for mi in world.occlusion_meshes:
		assert(mi.cast_shadow==int(mi.get_meta("opaque_shadow")),"original opaque shadow restored")
		for si in mi.mesh.get_surface_count():
			assert(mi.get_surface_override_material(si)==mi.get_meta("opaque_materials")[si],"original opaque PBR restored")
	assert(world.material_cache.size() >= 20)
	assert(is_instance_valid(world.sun) and world.env != null)
	assert(world.foliage.size() > 10)
	var occupied_solids: int = room["solid"].size()
	assert(world.occupation.visible and not world.liberated.visible and world.fire_root.visible)
	world.set_liberated(true)
	assert(not world.occupation.visible and world.liberated.visible and not world.fire_root.visible)
	assert(room["solid"].size() == (int(qa.liberated_colliders)+world.lived_in_collision_count+world.dense_collision_count) and room["solid"].size() < occupied_solids)
	for item in town.blockers:
		assert(not room["solid"].any(func(r): return r.get("label", "") == item.id), "cleared wreck remains physically blocking")
	for name in ["GH_Stone", "GH_Slate", "GH_Board"]:
		var mat: StandardMaterial3D = world.material_cache[name]
		assert(mat.normal_enabled and mat.normal_texture != null and mat.roughness_texture != null and mat.ao_enabled, "actual 1K PBR upgrade incomplete " + name)
	assert(world.landmark_lamps[3].light_energy > .8)
	world.set_quality(1)
	world.set_liberated(false)
	assert(world.occupation.visible and not world.liberated.visible and room["solid"].size() == occupied_solids)
	# R1/R2/R3 already set occupied porch practical to the authored .43.
	# Exact old <=.4 cap only applies to original unlit R7, not R3.
	assert(is_equal_approx(world.landmark_lamps[3].light_energy,world.landmark_strengths[3].x))
	assert(world.landmark_lamps[3].light_energy <= (.43 if world.lighting_review_active else .40)+.0001)
	for mi in world.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			if mi.name != "Ground":
				assert(mi.get_surface_override_material(i) != null, "missing material " + str(mi.name))
	print("GREYHAVEN_VISUAL_SMOKE_PASS: ",world.material_cache.size()," materials, ",world.foliage.size()," foliage batches, ",occupied_solids," occupation colliders, ",room["solid"].size()," reset colliders.")
	await process_frame
	quit(0)
