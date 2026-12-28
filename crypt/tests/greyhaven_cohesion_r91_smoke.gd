extends SceneTree
## Regression for actual detached phase-board artifacts seen in R9 camera capture.
## Same world, actor, stage and camera; verify exact grouped cutaway and phase restore.
var checks:=0
func _initialize()->void:call_deferred("run")
func check(ok:bool,label:String)->void:
	assert(ok,label);checks+=1
func run()->void:
	var game:Node3D=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false);game.begin_campaign(0,true)
	var w:GreyhavenWorld=game.greyhaven_world;var active:=not OS.get_cmdline_user_args().has("--cohesion-r91-baseline")
	check(w.cohesion_active and game.room.solid.size()==95+w.lived_in_collision_count+15,"same R9 actual world/collision")
	var baseline:Array=game.room.solid.duplicate(true);var smith:Node3D=w.get_node("smithy")
	check(smith.get_meta("architecture_variant_asset")==("cohesion_r91/smithy_roof_r91" if active else "smithy"),"actual corrected thin slate smithy route")
	var count:=0;var slate:=false;var shake:=false
	for mesh:MeshInstance3D in smith.find_children("*","MeshInstance3D",true,false):
		for i in mesh.mesh.get_surface_count():
			var m:Material=mesh.get_surface_override_material(i);slate=slate or m.resource_name.begins_with("GH_Slate");shake=shake or m.resource_name.begins_with("GH_Shake")
			var a:Array=mesh.mesh.surface_get_arrays(i)
			count+=int(a[Mesh.ARRAY_INDEX].size()/3)
	check(slate==active and shake!=active,"actual smithy slate replacing only inherited shake roof")
	check(count==(14124 if active else 14494),"exact actual source triangle delta -370")
	if not active:
		check(w.cutaway_drivers.is_empty(),"exact R9 legacy flag");print("R9.1 BASELINE PASS ",checks," smith triangles=",count);game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame;quit();return
	check(w.cutaway_drivers.size()>20,"all actual phase/facade attachments registered")
	var phase_count:=0;var attached_door:=false;var attached_window:=false
	for part:MeshInstance3D in w.cutaway_drivers:
		var driver:MeshInstance3D=w.cutaway_drivers[part];check(is_instance_valid(driver) and driver in w.occlusion_meshes and part in w.occlusion_meshes,"actual attached/driver meshes both tracked")
		check(String(part.get_meta("cutaway_owner_id"))==String(driver.get_parent().name) or is_instance_valid(w.get_node_or_null(NodePath(String(part.get_meta("cutaway_owner_id"))))),"actual stable owner identity")
		if w.cohesion_door.is_ancestor_of(part):attached_door=true
		elif w.cohesion_window.is_ancestor_of(part):attached_window=true
		else:phase_count+=1
	check(attached_door and attached_window and phase_count>20,"actual baked door/window and phase boards linked; ordinary non-house props untouched")
	var total_faded:=0;var visible_phase_fades:=0
	for freed in [false,true]:
		if freed:game.begin_campaign(GreyhavenSiege.STAGES.size())
		# Real play camera at exact R9 native defect approach and neighboring accessible locations.
		for pt in [Vector3(-22,0,-29.2),Vector3(-24,0,-12),Vector3(-8.15,0,12.1),Vector3(21.5,0,-27.7),Vector3(0,0,-1.5)]:
			check(not game.point_blocked(pt,.44),"actual actor approach traversable")
			game.player.position=pt;game.view=pt;game.dist=18.0;game.camera(0.0);w.update_camera_occlusion(game.cam.global_position,pt,.8)
			for part:MeshInstance3D in w.cutaway_drivers:
				var driver:MeshInstance3D=w.cutaway_drivers[part];var a:Vector2=w.occlusion_values.get(part,Vector2.ZERO);var b:Vector2=w.occlusion_values.get(driver,Vector2.ZERO)
				check(a==b,"attachment and parent exact grouped fade amount/level")
				if a.y>0.0:
					check(part.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,"no detached shadow from faded part")
					if a.y==4.0:
						for i in part.mesh.get_surface_count():
							var mat:StandardMaterial3D=part.get_surface_override_material(i);check(is_zero_approx(mat.albedo_color.a),"all faded attached parts fully transparent")
					total_faded+=1
					if part.is_visible_in_tree() and not w.cohesion_door.is_ancestor_of(part) and not w.cohesion_window.is_ancestor_of(part):visible_phase_fades+=1
			w.update_camera_occlusion(Vector3(0,90,90),Vector3(0,90,95),.8)
			for part:MeshInstance3D in w.cutaway_drivers:
				check(is_zero_approx(w.occlusion_values.get(part,Vector2.ZERO).y) and part.cast_shadow==int(part.get_meta("opaque_shadow")),"exact attachment visibility/shadow restore")
				for i in part.mesh.get_surface_count():check(part.get_surface_override_material(i)==part.get_meta("opaque_materials")[i],"exact original source PBR restore")
		check(game.room.solid.size()==(90 if freed else 95)+w.lived_in_collision_count+15,"no collider changes during cutaway")
	check(total_faded>0 and visible_phase_fades>0,"actual visible phase pieces fade on real approaches")
	# Force primary HomeA cutaway and confirm its two real high-low attached fixtures fade together,
	# independent of which particular normal camera path puts the gate in the foreground.
	var drv:MeshInstance3D
	for part:MeshInstance3D in w.cutaway_drivers:
		if w.cohesion_door.is_ancestor_of(part):drv=w.cutaway_drivers[part];break
	check(is_instance_valid(drv),"actual baked door primary driver")
	var center:Vector3=drv.global_transform*drv.get_aabb().get_center();w.update_camera_occlusion(center+Vector3(0,6,7),center-Vector3(0,1.1,5),.8)
	check(w.occlusion_values.get(drv,Vector2.ZERO).y==4,"force actual primary roof wall cutaway")
	for part:MeshInstance3D in w.cutaway_drivers:
		if w.cutaway_drivers[part]==drv:check(w.occlusion_values.get(part,Vector2.ZERO).y==4 and part.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,"actual door/window/phase board linked to same driver")
	w.set_liberated(false)
	for part:MeshInstance3D in w.cutaway_drivers:
		if w.cohesion_window.is_ancestor_of(part):
			var mat:StandardMaterial3D=part.get_surface_override_material(0);check(is_equal_approx(mat.emission_energy_multiplier,.035),"faded baked glass phase follows occupied emission")
	w.update_camera_occlusion(Vector3(0,90,90),Vector3(0,90,95),.8)
	game.begin_campaign(0,true);check(game.room.solid==baseline,"exact occupied reset original colliders")
	print("R9.1 CUTAWAY / SMITHY PASS ",checks," assertions; linked=",w.cutaway_drivers.size()," phase=",phase_count," actual approach group fades=",total_faded," visible phase fades=",visible_phase_fades," smith triangles=",count)
	game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame;quit(0)
