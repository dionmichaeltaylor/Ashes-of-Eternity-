extends SceneTree
## Actual geometry, exact shared interpolation, terrain grounding, navigation
## and asset budget. This gate does not mistake headless for visual evidence.
var n:=0
var failures:=0
var game:Node3D
func check(ok:bool,what:String)->void:
	n+=1
	if not ok:failures+=1;push_error("SURFACE RELIEF FAIL: "+what)
func _initialize()->void:call_deferred("run")
func run()->void:
	game=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true
	root.add_child(game);await process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false)
	game.begin_campaign(0,true);game.player.god=true
	var w:GreyhavenWorld=game.greyhaven_world
	var baseline:=OS.get_cmdline_user_args().has("--surface-relief-baseline")
	check(w.surface_relief_active!=baseline,"reversible exact R3 profile")
	if baseline:
		check(w.get_node("Ground") is MeshInstance3D and w.get_node("Ground").mesh is PlaneMesh,"exact flat R3 baseline")
		check(game.ground(0,34)==0.0,"baseline ground query")
	else:
		var r:GreyhavenRelief=w.relief
		check(r.chunks.size()==36,"bounded sixteen-metre chunks")
		check(r.heights.size()==(GreyhavenRelief.NX+1)*(GreyhavenRelief.NZ+1),"complete authoritative height field")
		check(r.region_min < -1.30 and r.region_max > .20,"actual outdoor and town relief")
		check(game.ground(0,34)<-1.20 and absf(game.ground(0,14.9))<.001,"real south approach climb and preserved gate threshold")
		var tris:=0
		var max_grade:=0.0
		for chunk in r.chunks:
			var arrays:Array=chunk.mesh.surface_get_arrays(0)
			var v:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var idx:PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
			var normals:PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
			var uv:PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
			var tangent:PackedFloat32Array=arrays[Mesh.ARRAY_TANGENT]
			check(v.size()==uv.size() and v.size()*4==tangent.size() and v.size()==normals.size(),"actual full surface normals and tangent UV basis")
			tris+=idx.size()/3
			check(idx.size()/3<=2048,"bounded chunk index count")
			for j in range(0,idx.size(),3):
				var a:Vector3=chunk.position+v[idx[j]]
				var b:Vector3=chunk.position+v[idx[j+1]]
				var c:Vector3=chunk.position+v[idx[j+2]]
				var cross:Vector3=(b-a).cross(c-a).normalized()
				var grade:=sqrt(cross.x*cross.x+cross.z*cross.z)/maxf(.01,absf(cross.y))
				max_grade=maxf(max_grade,grade)
				if j%123==0:
					var center:Vector3=(a+b+c)/3.0
					check(absf(game.ground(center.x,center.z)+GreyhavenRelief.VISUAL_OFFSET-center.y)<.0002,"shared triangle interpolation")
			for j in range(0,v.size(),31):
				var point:Vector3=chunk.position+v[j]
				check(absf(game.ground(point.x,point.z)+GreyhavenRelief.VISUAL_OFFSET-point.y)<.0002,"shared vertex exact ground")
				check(normals[j].y>0.0 and is_equal_approx(tangent[j*4+3],-1.0),"upward normal and correct tangent handedness")
		check(tris==GreyhavenRelief.NX*GreyhavenRelief.NZ*2,"full 86x96m continuous tessellation")
		check(max_grade<.55,"bounded walkable grade (incl. non-route shoulders)")
		for box in w.data.solid+w.data.occupation_solids+w.data.liberated_solids:
			if box.k!="b":continue
			for dx in [-.45,0.,.45]:
				for dz in [-.45,0.,.45]:
					check(absf(game.ground(box.x+dx*box.w,box.z+dz*box.d))<.001,"unchanged original structure foundation "+box.label)
		for key in ["mud_ar","mud_n","scrub_ar","scrub_n","setts_ar","setts_n","litter_ar","litter_n"]:
			var t:Texture2D=w.floor_material.get_shader_parameter(key)
			check(t!=null and t.get_size()==Vector2(1024,1024) and "surface_relief/" in t.resource_path,"actual benchmark source mobile map "+key)
		var real_count:=0
		var variants:={}
		for inst in w.foliage:
			var key:String=inst.get_meta("relief_model","")
			var records:PackedVector3Array=inst.get_meta("relief_positions",PackedVector3Array())
			check(records.size()==inst.multimesh.instance_count,"exact submitted foliage instance count")
			if key in ["GrassA","GrassB","GrassC","Fern","StoneA","StoneB","StoneC"]:
				real_count+=records.size();variants[key]=true
				var mat:StandardMaterial3D=inst.multimesh.mesh.surface_get_material(0)
				check(mat!=null and mat.albedo_texture!=null and mat.normal_enabled and mat.normal_texture!=null and mat.transparency==BaseMaterial3D.TRANSPARENCY_DISABLED,"actual licensed PBR, opaque vegetation or stone "+key)
			for local in records:
				var p:Vector3=inst.position+local
				check(absf(game.ground(p.x,p.z)-p.y)<.0002,"actual submitted foliage sits on shared geometry")
		check(real_count>700 and variants.size()==7,"all seven real scan dressing variants deployed throughout town")
		print("SURFACE RELIEF geometry chunks=",r.chunks.size()," triangles=",tris," min_m=",r.region_min," max_m=",r.region_max," max_grade=",max_grade," sampled_real_instances_lower_bound=",real_count)
	check(game.room.solid.size()==121,"occupied collision manifest unaltered")
	check(absf(game.player.position.y-game.ground(game.player.position.x,game.player.position.z))<.0001,"immediate awakening ground")
	var first:Vector2i=game.open_nav_cell(game.player.position)
	for stage in GreyhavenSiege.STAGES:
		for pos in stage.get("group_locations",[stage.entry]):
			var goal:Vector2i=game.open_nav_cell(pos)
			check(not game.nav_grid.get_point_path(first,goal,true).is_empty(),"actual encounter AStar route "+stage.id)
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	check(game.room.solid.size()==116 and game.kills==72,"liberated exact outcome")
	for actor in game.residents.values():
		check(absf(actor.position.y-game.ground(actor.position.x,actor.position.z))<.0001,"service resident exact initial grounding")
	for actor in game.recovery_residents.values():
		check(absf(actor.position.y-game.ground(actor.position.x,actor.position.z))<.0001,"recovery resident exact initial grounding")
	game.begin_crypt()
	check(game.ground(0,7)==0.0 and game.ground(0,-7)>.0,"crypt unaffected")
	print("GREYHAVEN SURFACE RELIEF: ",n," checks, ",failures," failures; baseline=",baseline)
	game.mode="menu";game.combat_audio.sync_game();game.combat_audio.shutdown();game.queue_free();await process_frame;quit(1 if failures else 0)
