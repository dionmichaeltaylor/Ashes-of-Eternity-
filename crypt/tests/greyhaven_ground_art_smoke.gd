extends SceneTree
var checks:=0
var failures:=0
func _initialize()->void:call_deferred("run")
func check(ok:bool,what:String)->void:
	checks+=1
	if not ok:failures+=1;push_error("GROUND ART FAIL: "+what)
func run()->void:
	var w:=GreyhavenWorld.new();root.add_child(w);var room=w.build(w)
	var baseline:=OS.get_cmdline_user_args().has("--ground-art-baseline")
	var central_removed:=OS.get_cmdline_user_args().has("--central-garden-baseline")
	var gardens:=10 if central_removed else 11
	check(w.ground_art_enabled!=baseline,"independent reversible art flag")
	check(room.solid.size()==95+gardens+w.dense_collision_count,"actual original 95 + eleven intentional garden enclosures")
	check(w.lived_in.trees.size()==(8 if central_removed else 9),"existing actual tree instances maintained")
	check(w.get_node_or_null("Ground")!=null,"actual single authored ground")
	check(w.floor_material.shader.resource_path.ends_with(("greyhaven_ground_r7_review.gdshader" if w.architecture_r7 else "greyhaven_ground_r6.gdshader") if baseline else "greyhaven_ground_art.gdshader"),"exact shader branch")
	var soil_count:=0
	for inst in w.lived_in.batches:
		if inst.get_meta("yard_asset")=="Soil":soil_count+=inst.multimesh.instance_count
	check(soil_count==(gardens if baseline else 0),"no separate rectangular soil plane in improved art")
	for key in ["mud_ar","mud_n","setts_ar","setts_n","scrub_ar","scrub_n"]:
		var t=w.floor_material.get_shader_parameter(key)
		check(t!=null and t.get_width()==1024 and t.get_height()==1024,"actual source size "+key)
	if not baseline:
		for key in ["litter_ar","litter_n","ground_context","cobble_height_ao"]:
			var t=w.floor_material.get_shader_parameter(key)
			check(t!=null and t.get_width()==(512 if key=="cobble_height_ao" else 1024),"actual extra bounded data "+key)
		var expected_context := "GroundContext" if w.cohesion_active else ("GroundContextR8" if w.dense_collision_count>0 else "GroundContextPreDense")
		if central_removed:expected_context+="NoCentral"
		expected_context+=".png"
		check(w.floor_material.get_shader_parameter("ground_context").resource_path.ends_with(expected_context),"exact central context mask")
		var expected_street := "CohesiveTownContactMask.png" if w.cohesion_active else ("DenseStreetContactMask.png" if w.dense_collision_count>0 else ("GreyhavenContactMaskTown.png" if w.architecture_r7 else "TownStreetMask.png"))
		check(w.floor_material.get_shader_parameter("street_mask").resource_path.ends_with(expected_street),"authoritative R/G/B mask survived R2 shader assignment")
		check(is_equal_approx(w.floor_material.get_shader_parameter("architecture_contact"),1.0 if w.architecture_r7 else 0.0),"actual R7/R8 packed contact channel enabled only when present")
	var light:=w.lived_in.recovered_root.get_node_or_null("Restored well garden lantern") as OmniLight3D
	check((light==null) == (baseline or central_removed),"only actual additional local amber light in ground-art candidate")
	if light:
		check(not light.shadow_enabled and light.omni_range<=3.0 and not light.is_visible_in_tree(),"bounded inactive liberation-only point light")
	w.set_liberated(true)
	check(room.solid.size()==90+gardens+w.dense_collision_count,"liberated route count unchanged")
	if light:check(light.is_visible_in_tree(),"existing curb lantern lights ground only after liberation")
	w.set_liberated(false)
	check(room.solid.size()==95+gardens+w.dense_collision_count,"occupation restoration unchanged")
	if light:check(not light.is_visible_in_tree(),"occupied local lamp disabled")
	print("GREYHAVEN GROUND ART: ",checks," checks, ",failures," failures; baseline=",baseline)
	w.queue_free();await process_frame;quit(1 if failures else 0)
