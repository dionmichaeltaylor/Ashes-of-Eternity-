extends SceneTree
## Real scene, actual weighted geometry, captured pose and lifecycle inputs.
## Optional native captures use real framebuffer and deterministic rendered
## animated frames; no mock image, compositing or panning a still.
var stage:VesselCreatorStage
var tests:=0
var failures:=0
var output:=""
var motion:=false

func _initialize()->void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):output=a.trim_prefix("--out=")
		if a=="--motion":motion=true
	call_deferred("run")

func check(ok:bool,msg:String)->void:
	tests+=1
	if ok:print("PASS: ",msg)
	else:failures+=1;push_error("FAIL: "+msg)

func frame()->void:
	Input.flush_buffered_events()
	await process_frame

func touch(at:Vector2,pressed:bool,idx:=0)->void:
	var e:=InputEventScreenTouch.new()
	e.index=idx;e.pressed=pressed
	e.position=root.get_final_transform()*at
	Input.parse_input_event(e)

func drag(at:Vector2,delta:Vector2,idx:=0)->void:
	var e:=InputEventScreenDrag.new()
	e.index=idx;e.position=root.get_final_transform()*at
	e.relative=root.get_final_transform().basis_xform(delta)
	Input.parse_input_event(e)

func joy_button(index:int)->void:
	var e:=InputEventJoypadButton.new();e.device=2;e.button_index=index;e.pressed=true
	Input.parse_input_event(e)

func joy_axis(index:int,val:float)->void:
	var e:=InputEventJoypadMotion.new();e.device=2;e.axis=index;e.axis_value=val
	Input.parse_input_event(e)

func bone(n:String)->Transform3D:
	return stage.sk.get_bone_global_pose(stage.sk.find_bone(n))

func shot(name:String)->void:
	if output.is_empty():return
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var im:=root.get_texture().get_image()
	check(not im.is_empty(),"actual Mobile framebuffer for "+name)
	check(im.save_jpg(output.path_join(name+".jpg"),0.95)==OK,"saved actual "+name)

func run()->void:
	stage=load("res://creator/creator_stage.tscn").instantiate()
	root.add_child(stage)
	await process_frame
	stage.set_process(false)
	check(is_instance_valid(stage.sk) and is_instance_valid(stage.mi),"real imported skinned Vessel mesh")
	if not is_instance_valid(stage.sk):
		quit(1);return
	check(stage.fit.idx.size()==Moves.bones.size(),"all 20 recorded capture bones fitted")
	check(stage.mi.mesh.get_surface_count()==1,"one genuine PBR character surface")
	var mat:BaseMaterial3D=stage.mi.mesh.surface_get_material(0)
	check(mat.albedo_texture!=null and mat.normal_texture!=null and (mat.roughness_texture!=null or mat.metallic_texture!=null),"actual source PBR albedo/normal/roughness")
	check(stage.soles.foot_l.size()>100 and stage.soles.foot_r.size()>100,"sampled actual weighted boot-sole vertices")
	check(stage.architecture.meshes.size()==5 and stage.architecture.masonry_pieces>300,"batched 3D ashlar, real arch, floor, rubble and timber geometry")
	check(stage.architecture.triangle_count>8000,"nontrivial real architectural triangles")
	check(stage.candles.size()==16 and stage.ash_mm.instance_count==44,"bounded true 3D candle/ash populations")
	check(stage.key_light.shadow_enabled and stage.focus_light.shadow_enabled,"real shadow-casting window/key light")
	check(stage.ui.begin.disabled and stage.class_review_index==2,"no false playable class or campaign entry")
	check(stage.ui.female.disabled==not stage.female_ready,"appearance reflects actual asset availability")
	check(stage.ui.panel_bounds().end.x<stage.ui.preview_bounds().position.x,"class panel leaves avatar inspection region clear")
	var foot_l:=bone("foot_l");var foot_r:=bone("foot_r");var pelvis:=bone("pelvis")
	var spine:=bone("spine_03");var head:=bone("head")
	var candle:Dictionary=stage.candles[0]
	var energy:float=candle.light.light_energy
	var ash_before:=stage.ash_positions[0]
	var max_foot_drift:=0.0;var max_pelvis_drift:=0.0;var max_low_sole:=0.0;var max_spine:=0.0;var max_head:=0.0;var max_candle:=0.0;var max_ash:=0.0
	for i in 180:
		stage.tick(1.0/60.0)
		max_foot_drift=maxf(max_foot_drift,maxf(foot_l.origin.distance_to(bone("foot_l").origin),foot_r.origin.distance_to(bone("foot_r").origin)))
		max_pelvis_drift=maxf(max_pelvis_drift,pelvis.origin.distance_to(bone("pelvis").origin))
		max_low_sole=maxf(max_low_sole,absf(stage.low_sole()))
		max_spine=maxf(max_spine,spine.basis.get_rotation_quaternion().angle_to(bone("spine_03").basis.get_rotation_quaternion()))
		max_head=maxf(max_head,head.basis.get_rotation_quaternion().angle_to(bone("head").basis.get_rotation_quaternion()))
		max_candle=maxf(max_candle,absf(energy-float(candle.light.light_energy)))
		max_ash=maxf(max_ash,ash_before.distance_to(stage.ash_positions[0]))
	check(max_foot_drift<0.001,"both local foot joints stay planted over 180 actual pose samples")
	check(max_pelvis_drift<0.001,"pelvis translation remains fixed, no bobbing whole model")
	check(max_low_sole<0.001,"actual weighted sole ground correction <1mm")
	check(max_spine>0.015 and max_head>0.015,"captured upper-body motion + breathing alters bones measurably")
	check(max_candle>0.035,"real candle light changes over time")
	check(max_ash>0.05,"real ash geometry transform source moves independently")
	if DisplayServer.get_name()!="headless":
		await process_frame
		check(stage.ash_mm.get_instance_transform(0).origin.distance_to(stage.ash_positions[0])<0.001,"native renderer receives actual moving ash transform")
	print("CREATOR MOTION drift=",max_foot_drift," pelvis=",max_pelvis_drift," sole=",max_low_sole," spine_rad=",max_spine," head_rad=",max_head," candle_delta=",max_candle," ash_m=",max_ash)
	print("CREATOR GEOMETRY pieces=",stage.architecture.masonry_pieces," triangles=",stage.architecture.triangle_count," batches=",stage.architecture.meshes.size())
	# Actual touch selection only reviews class text.
	var at:=stage.ui.class_buttons[0].get_global_rect().get_center()
	touch(at,true);await frame();touch(at,false);await frame()
	check(stage.class_review_index==0 and stage.ui.selected_class==0 and stage.ui.lore.text==CreatorReviewUI.DESCRIPTIONS[0],"real synthetic tap changes Warrior text only")
	joy_button(JOY_BUTTON_DPAD_DOWN);await frame()
	check(stage.class_review_index==1 and stage.ui.selected_class==1,"real controller D-pad moves class review focus")
	var current:=stage.turntable.rotation.y
	var center:=stage.ui.preview_bounds().get_center()
	touch(center,true,1);await frame()
	drag(center+Vector2(110,0),Vector2(110,0),1);await frame()
	touch(center+Vector2(110,0),false,1);await frame()
	for i in 30:stage.tick(1.0/60.0)
	check(absf(angle_difference(current,stage.turntable.rotation.y))>0.80,"real touch drag rotates 3D avatar")
	current=stage.turntable.rotation.y
	joy_axis(JOY_AXIS_RIGHT_X,-0.8);await frame()
	for i in 45:stage.tick(1.0/60.0)
	joy_axis(JOY_AXIS_RIGHT_X,0.0);await frame()
	check(absf(angle_difference(current,stage.turntable.rotation.y))>0.55,"real right-stick input rotates mesh, not image")
	check(is_zero_approx(stage.inspection_axis),"controller dead zone releases inspection rotation")
	if stage.female_ready:
		touch(stage.ui.female.get_global_rect().get_center(),true);await frame()
		touch(stage.ui.female.get_global_rect().get_center(),false);await frame()
		check(stage.active_appearance==1 and stage.sk.get_bone_count()>20 and stage.soles.foot_l.size()>100,"actual rigged female appearance replaces male atomically")
		stage.yaw_target=stage.initial_yaw;stage.turntable.rotation.y=stage.initial_yaw
		stage.tick(0.0)
		await shot("creator_female")
		stage._appearance(0)
	else:
		var prev:Node3D=stage.avatar
		touch(stage.ui.female.get_global_rect().get_center(),true);await frame()
		touch(stage.ui.female.get_global_rect().get_center(),false);await frame()
		check(stage.avatar==prev and stage.active_appearance==0,"unavailable female does not fake model swap")
	stage.ui.select_class(2)
	stage.yaw_target=stage.initial_yaw;stage.turntable.rotation.y=stage.initial_yaw
	stage.stage_time=0.6;stage.tick(0.0)
	var bottom:=0.0
	for n in stage.soles:
		var bi:=stage.sk.find_bone(n)
		var correction:=stage.sk.get_bone_global_pose(bi)*stage.sk.get_bone_global_rest(bi).affine_inverse()
		for local:Vector3 in stage.soles[n]:
			bottom=maxf(bottom,stage.camera.unproject_position(stage.sk.global_transform*correction*local).y)
	check(bottom+4.0<stage.ui.inspect.get_global_rect().position.y,"actual projected boot soles clear inspection/footer controls")
	if not output.is_empty():DirAccess.make_dir_recursive_absolute(output)
	await shot("creator_front")
	stage.tick(1.40)
	await shot("creator_breath_second")
	stage.yaw_target=0.91;stage.turntable.rotation.y=0.91;stage.tick(0)
	await shot("creator_rotated")
	if motion and not output.is_empty():
		DirAccess.make_dir_recursive_absolute(output.path_join("frames"))
		stage.yaw_target=stage.initial_yaw;stage.turntable.rotation.y=stage.initial_yaw
		stage.stage_time=0.0;stage.tick(0.0)
		root.scaling_3d_scale=0.70
		for i in 36:
			stage.tick(1.0/12.0)
			await process_frame
			await RenderingServer.frame_post_draw
			var im:=root.get_texture().get_image();im.resize(720,500,Image.INTERPOLATE_LANCZOS)
			if im.save_jpg(output.path_join("frames/%04d.jpg"%i),0.90)!=OK:
				failures+=1
		print("CREATOR NATIVE MOTION: 36 independently rendered 3D frames, 12 samples/sec")
	print("CREATOR STAGE: ",tests," checks, ",failures," failures")
	stage.queue_free()
	await process_frame
	quit(0 if failures==0 else 1)
