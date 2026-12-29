extends SceneTree

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var game: Node3D = load("res://main.tscn").instantiate()
	game.save_write_enabled = false
	game.pilot = true
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.menu.visible = false
	game.menu.set_process(false)
	game.begin_campaign(0,true)
	var world: GreyhavenWorld = game.greyhaven_world
	var cells := world.get_node("Ground").find_children("Paving_*","MeshInstance3D",false,false)
	var tris := 0
	var bad := 0
	for cell in cells:
		var arrays: Array = cell.mesh.surface_get_arrays(0)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var ids: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		tris += ids.size()/3
		for p in points:
			var gap := p.y-world.ground_height(p.x,p.z)-GreyhavenRelief.VISUAL_OFFSET
			if gap < -.029 or gap > .042 or not p.is_finite():
				bad += 1
		for i in range(0, ids.size(), 3):
			var a := points[ids[i]]
			var b := points[ids[i+1]]
			var c := points[ids[i+2]]
			if (c-a).cross(b-a).y <= 0:
				bad += 1
	var baseline := OS.get_cmdline_user_args().has("--paving-baseline")
	var ok := cells.is_empty() if baseline else (cells.size()<=16 and tris>4000 and tris<7000 and bad==0)
	if not baseline:
		game.begin_campaign(GreyhavenSiege.STAGES.size())
		await game.review_at(Vector3(8.1,0,-28.2))
		var rim := false
		var frame := false
		for mi in world.occlusion_meshes:
			if not mi.has_meta("well_rim"):
				continue
			var originals: Array = mi.get_meta("opaque_materials")
			for i in originals.size():
				var mat: Material = mi.get_surface_override_material(i)
				if originals[i].resource_name == "GH_Stone":
					rim = mat == originals[i]
				if originals[i].resource_name == "GH_Timber":
					frame = mat != originals[i]
		print("WELL square camera retained rim=",rim," cut away frame=",frame)
		ok = ok and rim and frame
	print("PAVING cells=",cells.size()," triangles=",tris," bad=",bad," success=",ok)
	game.mode="menu"
	game.combat_audio.sync_game()
	game.combat_audio.shutdown()
	game.queue_free()
	await process_frame
	quit(0 if ok else 1)
