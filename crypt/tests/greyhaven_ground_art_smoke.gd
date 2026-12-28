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
	check(w.ground_art_enabled!=baseline,"independent reversible art flag")
	check(room.solid.size()==106,"actual original 95 + eleven intentional garden enclosures")
	check(w.lived_in.trees.size()==9,"existing actual tree instances maintained")
	check(w.get_node_or_null("Ground")!=null,"actual single authored ground")
	check(w.floor_material.shader.resource_path.ends_with("greyhaven_ground_r6.gdshader" if baseline else "greyhaven_ground_art.gdshader"),"exact shader branch")
	var soil_count:=0
	for inst in w.lived_in.batches:
		if inst.get_meta("yard_asset")=="Soil":soil_count+=inst.multimesh.instance_count
	check(soil_count==(11 if baseline else 0),"no separate rectangular soil plane in improved art")
	for key in ["mud_ar","mud_n","setts_ar","setts_n","scrub_ar","scrub_n"]:
		var t=w.floor_material.get_shader_parameter(key)
		check(t!=null and t.get_width()==1024 and t.get_height()==1024,"actual source size "+key)
	if not baseline:
		for key in ["litter_ar","litter_n","ground_context","cobble_height_ao"]:
			var t=w.floor_material.get_shader_parameter(key)
			check(t!=null and t.get_width()==(512 if key=="cobble_height_ao" else 1024),"actual extra bounded data "+key)
		check(w.floor_material.get_shader_parameter("ground_context").resource_path.ends_with("GroundContext.png"),"exact central context mask")
	var light:=w.lived_in.recovered_root.get_node_or_null("Restored well garden lantern") as OmniLight3D
	check((light==null) == baseline,"only actual additional local amber light in ground-art candidate")
	if light:
		check(not light.shadow_enabled and light.omni_range<=3.0 and not light.is_visible_in_tree(),"bounded inactive liberation-only point light")
	w.set_liberated(true)
	check(room.solid.size()==101,"liberated route count unchanged")
	if light:check(light.is_visible_in_tree(),"existing curb lantern lights ground only after liberation")
	w.set_liberated(false)
	check(room.solid.size()==106,"occupation restoration unchanged")
	if light:check(not light.is_visible_in_tree(),"occupied local lamp disabled")
	print("GREYHAVEN GROUND ART: ",checks," checks, ",failures," failures; baseline=",baseline)
	w.queue_free();await process_frame;quit(1 if failures else 0)
