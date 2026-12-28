extends SceneTree
## Matched, genuine native game review. Same script works on original and new
## source. Samples actual rendered resident rig poses through game.advance.
var game:Node3D
var destination:=""
var summary:=""
var only:=""
var strict:=false
var checks:=0
var failures:=0
var result:Dictionary={}
const NAMES:Array[String]=["pelvis","head","hand_l","hand_r","foot_l","foot_r"]
func _initialize()->void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):destination=arg.trim_prefix("--out=")
		if arg.begins_with("--summary="):summary=arg.trim_prefix("--summary=")
		if arg.begins_with("--only="):only=arg.trim_prefix("--only=")
		if arg=="--strict":strict=true
	call_deferred("run")

func check(ok:bool,message:String)->void:
	checks+=1
	if not ok:
		failures+=1
		push_error("CIVILIAN REVIEW FAIL "+message)

func visitor_point(actor:Node3D)->Vector3:
	# Choose same collision-free spot at the resident's existing service/route.
	# Facing toward camera where possible makes the hands and torso readable.
	for angle in [0.0,PI/4,PI/2,-PI/4,-PI/2,PI]:
		var p:=actor.position+Vector3(sin(angle),0,cos(angle))*.95
		if not game.point_blocked(p,.40):return p
	return actor.position

func measure(actor:Node3D)->Dictionary:
	var sk:Skeleton3D=actor.sk
	sk.force_update_all_bone_transforms()
	var row:Dictionary={}
	for key in NAMES:
		var b:=sk.find_bone(key)
		var t:=sk.global_transform*sk.get_bone_global_pose(b)
		row[key]=t.origin
	return row

func run()->void:
	seed(928721)
	game=load("res://main.tscn").instantiate()
	game.save_write_enabled=false
	game.pilot=true
	root.add_child(game)
	await process_frame
	game.menu.visible=false
	game.menu.set_process(false)
	game.set_process(false)
	game.begin_campaign(GreyhavenSiege.STAGES.size())
	game.player.god=true
	assert(game.siege.phase=="liberated" and game.residents.size()==3 and game.recovery_residents.size()==3)
	if not destination.is_empty():DirAccess.make_dir_recursive_absolute(destination)
	for key in ["innkeeper","blacksmith","merchant","townswoman","recovery_helper","rubble_worker"]:
		if not only.is_empty() and key!=only:continue
		var actor:Node3D=game.residents.get(key,game.recovery_residents.get(key))
		actor.set_active(false)
		actor.set_active(true)
		# Reset idle phase so identical clips/sample times are reproducible.
		actor.idle_t=0.0
		var point:=visitor_point(actor)
		game.player.position=point
		game.player.vel=Vector3.ZERO
		game.view=point
		game.dist=18.0
		game.hud.say_t=0.0
		game.go(3.0)
		var pos:Vector3=actor.position
		var minima:Dictionary={}
		var maxima:Dictionary={}
		var travel:Dictionary={}
		var last:Dictionary={}
		var rate:=0.0
		var peak_look_error:=0.0
		var peak_head_tilt:=0.0
		var previous_yaw:float=actor.yaw
		for frame in 180:
			game.advance(1.0/60.0,.016)
			var row:=measure(actor)
			for b in NAMES:
				var v:Vector3=row[b]
				if not minima.has(b):
					minima[b]=v
					maxima[b]=v
					travel[b]=0.0
				else:
					minima[b]=(minima[b] as Vector3).min(v)
					maxima[b]=(maxima[b] as Vector3).max(v)
					travel[b]=float(travel[b])+v.distance_to(last[b])
			last=row
			rate=maxf(rate,absf(wrapf(actor.yaw-previous_yaw,-PI,PI))*60.0)
			previous_yaw=actor.yaw
			var look:Vector3=actor.pose.last[Moves.ix["head"]]*Vector3.BACK
			var up:Vector3=actor.pose.last[Moves.ix["head"]]*Vector3.UP
			peak_head_tilt=maxf(peak_head_tilt,acos(clampf(up.dot(Vector3.UP),-1,1)))
			var to_visitor:=point-actor.position
			var target_angle:=atan2(to_visitor.x,to_visitor.z)
			peak_look_error=maxf(peak_look_error,absf(wrapf(target_angle-actor.yaw-atan2(look.x,look.z),-PI,PI)))
			if not destination.is_empty() and frame in [0,60,120]:
				# One normal camera and two clearly diagnostic close views of the
				# very same live rig. Never a hand-created image or photo overlay.
				game.dist=18.0 if frame==0 else 7.0
				game.view=point if frame==0 else pos
				game.camera(0.0)
				await game.snap(destination.path_join("%s_%03d"%[key,frame]))
				game.dist=18.0
				game.view=point
		var spans:Dictionary={}
		for b in NAMES:
			var d:Vector3=maxima[b]-minima[b]
			spans[b]=[d.x,d.y,d.z]
		result[key]={"idle_span_m":spans,"idle_bone_travel_m":travel,"max_yaw_rate_rad_s":rate,"max_near_visitor_head_yaw_error_rad":peak_look_error,"max_near_head_tilt_rad":peak_head_tilt,"position_drift_m":pos.distance_to(actor.position),"visitor_distance_m":point.distance_to(actor.position),"actual_bones":actor.sk.get_bone_count()}
		print("CIVILIAN REVIEW ",key," ",JSON.stringify(result[key]))
		if strict:
			check(actor.sk.get_bone_count()==28,key+" exact rig")
			check(pos.distance_to(actor.position)<.002,key+" stationary when approached")
			check(is_equal_approx(actor.position.y,game.ground(actor.position.x,actor.position.z)),key+" on live ground")
			check(rate<=1.18,key+" bounded settled turn rate")
			check(peak_look_error<=.65,key+" head actually looks toward initial visitor")
			check(peak_head_tilt<.35,key+" neutral head remains level, not awkwardly tilted")
			check((maxima.head-minima.head).length()<.24,key+" head remains calm")
			check((maxima.hand_l-minima.hand_l).length()<.30 and (maxima.hand_r-minima.hand_r).length()<.30,key+" hands remain relaxed")
			check((maxima.foot_l-minima.foot_l).length()<.08 and (maxima.foot_r-minima.foot_r).length()<.08,key+" planted idle foot bones")
			# Exact encounter, no new interaction or reward while attending.
			check(game.kills==72 and game.siege.phase=="liberated" and game.residents.size()==3 and game.recovery_residents.size()==3,key+" existing liberation preserved")
			# Real visitor now crosses to the other side of the resident. Do
			# not force their animation; the actual encounter tick handles it.
			var new_point:=point
			for deg in [140.0,-140.0,110.0,-110.0,90.0,-90.0]:
				var a:float=actor.yaw+deg_to_rad(deg)
				var q:Vector3=actor.position+Vector3(sin(a),0,cos(a))*.95
				if not game.point_blocked(q,.40):
					new_point=q
					break
			game.player.position=new_point
			var peak:=0.0
			var prev:float=actor.yaw
			var start:float=actor.yaw
			for frame in 180:
				game.advance(1.0/60.0,.016)
				peak=maxf(peak,absf(wrapf(actor.yaw-prev,-PI,PI))*60.0)
				prev=actor.yaw
			check(peak<=1.16,key+" no rapid near-player body snap")
			check(actor.position.distance_to(pos)<.002,key+" yields to relocated visitor")
			if not new_point.is_equal_approx(point):
				var d:=new_point-actor.position
				var target:=atan2(d.x,d.z)
				check(absf(wrapf(target-actor.yaw,-PI,PI))<=.56,key+" body settles toward relocated visitor")
				var h:Vector3=actor.pose.last[Moves.ix["head"]]*Vector3.BACK
				check(absf(wrapf(target-actor.yaw-atan2(h.x,h.z),-PI,PI))<=.65,key+" head actually looks toward relocated visitor")
				check(absf(wrapf(target-start,-PI,PI))>.55 and absf(wrapf(actor.yaw-start,-PI,PI))>.04,key+" real deliberate turn")
	if not summary.is_empty():
		var f:=FileAccess.open(summary,FileAccess.WRITE)
		f.store_string(JSON.stringify(result,"  "))
	game.mode="menu"
	game.combat_audio.sync_game()
	await create_timer(.25).timeout
	game.combat_audio.shutdown()
	game.queue_free()
	await process_frame
	print("CIVILIAN REVIEW CHECKS ",checks," failures=",failures)
	quit(1 if failures else 0)
