extends SceneTree
var w:GreyhavenWorld
var cam:Camera3D
var out:=""
func _initialize()->void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):out=arg.trim_prefix("--out=")
	call_deferred("run")
func capture(label:String)->void:
	w.set_liberated(true)
	# Same original game camera distance, lens, angle and point in both cases.
	var p:=Vector3(7.65,0,-26.0);cam.position=p+Vector3(0,.9,0)+Vector3(0,sin(.96),cos(.96))*18.
	cam.rotation=Vector3(-.96,0,0)
	await process_frame;await process_frame;await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join(label+".png"));print("CAPTURE ",label)
func rebuild_dressing()->void:
	w.permanent_solids=w.data.solid.duplicate(true)
	w.lived_in=GreyhavenLivedInDressing.new();w.add_child(w.lived_in);assert(w.lived_in.build(w))
func run()->void:
	assert(not out.is_empty());root.size=Vector2i(1180,820);DirAccess.make_dir_recursive_absolute(out)
	w=GreyhavenWorld.new();root.add_child(w)
	w.data=JSON.parse_string(FileAccess.get_file_as_string("res://art/greyhaven/greyhaven.json"))
	w.recovery_specs=JSON.parse_string(FileAccess.get_file_as_string("res://art/greyhaven/recovery/recovery.json"))
	w.permanent_solids=w.data.solid.duplicate(true);w.room={"bounds":w.data.bounds,"solid":w.permanent_solids.duplicate(true)}
	w._create_environment();w._create_ground(true)
	var town:Dictionary=w.data.town_r4
	for item in town.homes+town.props:
		if not w.placement_by_asset.has(item.asset):w.placement_by_asset[item.asset]=[]
		w.placement_by_asset[item.asset].append(item)
		if item.id in ["homed_smithy_row","homee_north_row","homee_east_lane","homed_tavern_row"]:
			var n=w._build_asset(item.asset,item.id);n.transform=w._placement_transform(item)
	for item in town.stage_moves:w.stage_placement_by_asset[item.asset]=[item]
	for asset in ["tavern","well","smithy","merchant"]:w._build_asset(asset)
	w.occupation=w._build_asset("occupation");w.liberated=w._build_asset("liberated")
	w._relocate_stage_dress(w.occupation);w._relocate_stage_dress(w.liberated)
	rebuild_dressing();w._build_landmark_lights()
	cam=Camera3D.new();root.add_child(cam);cam.current=true;cam.fov=36.;cam.near=.5;cam.far=70.
	await capture("01_original_ground")
	# Change actual production material routing/dressing only; exact original
	# buildings, well, camera, phase, sun and lighting remain. Artist new curb
	# lamp is the only added lighting, not a global exposure change.
	w.get_node("Ground").queue_free();w.lived_in.queue_free();await process_frame
	w._create_ground();rebuild_dressing()
	await capture("02_ground_art")
	quit(0)
