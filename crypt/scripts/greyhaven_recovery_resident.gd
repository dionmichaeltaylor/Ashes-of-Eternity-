class_name GreyhavenRecoveryResident extends Node3D
## Decorative recovery actors: no gameplay RNG, physics, loot, attacks or trading.
## Same exact recorded human motion / outdoor PBR shader as existing residents.
const RADIUS := .44
const POSE_DISTANCE := 24.0
var game: Node3D
var sk: Skeleton3D
var mesh: MeshInstance3D
var fit: Moves.Fit
var pose: Moves.Pose
var route: Array[Vector3] = []
var dwell: Array[float] = []
var role := ""
var idle_clip := GreyhavenCivilianMotion.IDLE_A
var motion := GreyhavenCivilianMotion.new()
var idle_phase := 0.0
var idle_t := 0.0
var look_at_point := Vector3.ZERO
var speed := 1.0
var inspection := 0.0
var initial_wait := 0.0
var remaining_wait := 0.0
var next_point := 0
var walked_total := 0.0
var last_walked := 0.0
var visited := 0
var yaw := 0.0
var gait := 0.0
var pace := 0.0
var walk_phase := 0.0
var active := false
func make(owner_game: Node3D,spec: Dictionary) -> bool:
	game=owner_game
	role=String(spec.id)
	speed=clampf(float(spec.speed),.5,1.25)
	initial_wait=maxf(float(spec.initial_wait),0)
	idle_phase=float(spec.idle_phase)
	idle_clip=String(spec.idle)
	if idle_clip not in [GreyhavenCivilianMotion.IDLE_A,GreyhavenCivilianMotion.IDLE_B]:
		return false
	inspection=clampf(float(spec.inspection),0,.16)
	var l: Array=spec.look
	look_at_point=Vector3(l[0],l[1],l[2])
	for p in spec.route:
		var point:=Vector3(p[0],p[1],p[2])
		if game.point_blocked(point,RADIUS):
			push_error("Recovery route point obstructed: "+role)
			return false
		route.append(point)
	for seconds in spec.dwell:
		dwell.append(maxf(float(seconds),.5))
	if route.size()<2 or dwell.size()!=route.size() or not Moves.clips.has(idle_clip):
		return false
	for i in route.size():
		if not game.clear_attack_line(route[i],route[(i+1)%route.size()],RADIUS):
			push_error("Recovery route segment obstructed: "+role)
			return false
	var packed:=load("res://art/%s.glb"%String(spec.model)) as PackedScene
	if packed==null:
		return false
	var model:=packed.instantiate() as Node3D
	add_child(model)
	var skeletons:=model.find_children("*","Skeleton3D",true,false)
	var meshes:=model.find_children("*","MeshInstance3D",true,false)
	if skeletons.size()!=1 or meshes.size()!=1:
		return false
	sk=skeletons[0]
	mesh=meshes[0]
	var source:=mesh.mesh.surface_get_material(0) as BaseMaterial3D
	if source==null or mesh.mesh.get_surface_count()!=1:
		return false
	var material:=ShaderMaterial.new()
	material.shader=load("res://shaders/body.gdshader")
	material.set_shader_parameter("albedo_tex",source.albedo_texture)
	material.set_shader_parameter("normal_tex",source.normal_texture)
	material.set_shader_parameter("rough_tex",source.roughness_texture if source.roughness_texture else source.metallic_texture)
	for k in ["probe_moon","probe_fire","probe_dir"]:
		material.set_shader_parameter(k,load("res://art/%s.png"%k))
	mesh.material_override=material
	mesh.set_instance_shader_parameter("outdoor",true)
	if game.has_method("greyhaven_r2_readability"):mesh.set_instance_shader_parameter("greyhaven_readability",float(game.call("greyhaven_r2_readability")))
	mesh.extra_cull_margin=1.5
	mesh.visibility_range_end=31.0
	mesh.visibility_range_end_margin=3.0
	fit=Moves.fit(sk)
	pose=Moves.Pose.new()
	set_active(false)
	return true
func set_active(value: bool) -> void:
	if value and not active:
		position=route[0]
		position.y=game.ground(position.x,position.z)
		var d:=look_at_point-position
		yaw=atan2(d.x,d.z)
		rotation.y=yaw
		idle_t=idle_phase
		walk_phase=0
		gait=0
		pace=0
		motion.reset()
		remaining_wait=initial_wait
		next_point=1
		walked_total=0
		visited=0
		pose.last=[] as Array[Quaternion]
		pose.mix(idle_clip,idle_t,1.0,Moves.full)
		pose.write(fit,sk,1.0/60.0)
		sk.force_update_all_bone_transforms()
	active=value
	visible=value
	last_walked=0
func tick_recovery(dt:float) -> void:
	if not active or not visible or not is_instance_valid(sk):
		return
	dt=clampf(dt,0,.05)
	idle_t+=dt*30.0
	remaining_wait=maxf(remaining_wait-dt,0)
	var goal:=route[next_point]
	var delta:=goal-position
	delta.y=0
	var distance:=delta.length()
	var walked:=0.0
	var visitor:Vector3=game.player.position-position
	visitor.y=0.0
	var near:=motion.attention(visitor.length(),1.60,1.95)
	var travelling:=remaining_wait<=0 and not near and distance>.06
	var facing:=yaw
	if travelling:
		facing=atan2(delta.x,delta.z)
	elif near:
		if visitor.length_squared()>.0225:
			facing=atan2(visitor.x,visitor.z)
	else:
		var d:=look_at_point-position
		if d.length_squared()>.0225:
			facing=atan2(d.x,d.z)
	yaw=motion.turn_to(yaw,facing,dt,near,travelling)
	if travelling and absf(wrapf(facing-yaw,-PI,PI))<1.15:
		var direction:=delta/distance
		var desired:=minf(speed,sqrt(2.0*2.6*distance))
		desired=minf(desired,sqrt(2.0*2.6*maxf(0.0,visitor.length()-1.60)))
		pace=move_toward(pace,desired,dt*2.6)
		var step:=minf(distance,pace*dt)
		var candidate:=position+direction*step
		if game.player.position.distance_to(candidate)>=1.05 and not game.point_blocked(candidate,RADIUS):
			position=candidate
			walked=step
	elif remaining_wait<=0 and not near and distance<=.06:
		remaining_wait=dwell[next_point]
		next_point=(next_point+1)%route.size()
		visited+=1
		pace=0
	else:
		pace=move_toward(pace,0,dt*3.5)
	last_walked=walked
	walked_total+=walked
	gait=lerpf(gait,clampf(walked/maxf(dt,.0001)/.84,0,1),1.0-exp(-dt*7.5))
	var clip:Moves.Clip=Moves.clips[GreyhavenCivilianMotion.WALK]
	walk_phase+=walked/maxf(.25,clip.dist*fit.hip)
	pose.mix(idle_clip,idle_t,1.0,Moves.full)
	pose.mix(GreyhavenCivilianMotion.WALK,walk_phase*clip.n,gait)
	motion.add_pivot(pose,gait)
	# A small genuine inspection of the supplies or wall fades when a
	# visitor approaches; there is no abrupt torso lurch or combat stance.
	var work:=motion.update_work(dt,gait<.15 and not near and not travelling)
	if inspection>0:
		var k:=inspection*(.68+.32*sin(idle_t*.045))*work
		pose.swing(fit.kids["spine_02"],Vector3.RIGHT,k)
		pose.swing(fit.kids["head"],Vector3.RIGHT,k*.6)
	motion.add_gaze(pose,fit,gait)
	pose.write(fit,sk,dt)
	position.y=game.ground(position.x,position.z)
	rotation.y=yaw
