class_name GreyhavenResident extends Body
## Provisional living service residents. Existing authoritative roles only;
## no new canonical names, merchant economy or quest revelations. Real rigged
## meshes, recorded human idles/locomotion and light purposeful work overlays.
var role := ""
var anchor := Vector3.ZERO
var waypoint := Vector3.ZERO
var base_yaw := 0.0
var routine := 0.0
var last_walked := 0.0
var tool_prop: Node3D
var walk_phase := 0.0
var pace := 0.0
var motion := GreyhavenCivilianMotion.new()
var shown := false

func make(game: Node3D, id: String, model: String, point: Vector3, offset: Vector3, facing: float) -> GreyhavenResident:
	role = id
	setup(game,model)
	mesh.set_instance_shader_parameter("outdoor",true)
	anchor = point + offset
	if g.point_blocked(anchor,.42):
		anchor = point
	anchor.y=g.ground(anchor.x,anchor.z)
	position = anchor
	base_yaw = facing
	yaw = facing
	idle_n = GreyhavenCivilianMotion.IDLE_A if id == "innkeeper" else GreyhavenCivilianMotion.IDLE_B
	mir = id == "merchant"
	waypoint = anchor + Vector3(-1.1,0,.9)
	if g.point_blocked(waypoint,.42) or not g.clear_attack_line(anchor,waypoint,.42):
		waypoint = anchor + Vector3(.9,0,.65)
	if g.point_blocked(waypoint,.42) or not g.clear_attack_line(anchor,waypoint,.42):
		waypoint = anchor
	if role == "blacksmith" and ResourceLoader.exists("res://art/GreyhavenSmithHammer.glb"):
		var attach := BoneAttachment3D.new()
		attach.bone_name = "hand_r"
		sk.add_child(attach)
		tool_prop = load("res://art/GreyhavenSmithHammer.glb").instantiate()
		attach.add_child(tool_prop)
		# Actual anatomical palm center, measured from the resident body rig.
		tool_prop.position = Vector3(-.033,-.084,.033)
		tool_prop.basis = Basis(Quaternion(Vector3.UP,Vector3(.093,0,.996).normalized()))
	mesh.visibility_range_end = 42.0
	mesh.visibility_range_end_margin = 5.0
	return self

func set_active(value: bool) -> void:
	if value and not shown:
		position = anchor
		routine = 0.0
		walk_phase = 0.0
		pace = 0.0
		gait = 0.0
		motion.reset()
		yaw = base_yaw
		pose.last = [] as Array[Quaternion]
		pose.mix(idle_n,idle_t,1.0,Moves.full,mir)
		finish(1.0/60.0)
	shown = value
	visible = value
	last_walked = 0.0

func tick_resident(dt: float) -> void:
	if not shown:
		return
	dt=clampf(dt,0.0,.05)
	routine += dt
	begin(dt)
	var visitor: Vector3 = g.player.position-position
	visitor.y=0.0
	var near := motion.attention(visitor.length(),3.10,3.50)
	var goal := anchor
	# The same short traversable innkeeper route and stationary service
	# locations; no new contacts, quest state or collision rules.
	if role == "innkeeper" and not near:
		var phase := fposmod(routine,12.0)
		goal = waypoint if phase>2.0 and phase<7.0 else anchor
	var delta := goal-position
	delta.y=0.0
	var distance := delta.length()
	var walked := 0.0
	var travelling := distance>.08 and not near
	var facing := base_yaw
	if travelling:
		facing=atan2(delta.x,delta.z)
	elif near:
		facing=atan2(visitor.x,visitor.z) if visitor.length_squared()>.0225 else yaw
	yaw=motion.turn_to(yaw,facing,dt,near,travelling)
	if travelling and absf(wr(facing-yaw))<1.15:
		# Braking before a waypoint and before conversation distance.
		var desired:=minf(1.15,sqrt(2.0*2.1*distance))
		desired=minf(desired,sqrt(2.0*2.1*maxf(0.0,visitor.length()-3.10)))
		pace=move_toward(pace,desired,dt*2.1)
		walked=move_floor(delta/distance*minf(distance,pace*dt),.35)
	else:
		pace=move_toward(pace,0,dt*3.2)
	last_walked = walked
	var velocity := walked/maxf(dt,.0001)
	gait = lerpf(gait,ease2(velocity/.84),smooth_weight(dt,7.5))
	var W: Moves.Clip = Moves.clips[GreyhavenCivilianMotion.WALK]
	walk_phase += walked/maxf(.25,W.dist*fit.hip)
	pose.mix(GreyhavenCivilianMotion.WALK,walk_phase*W.n,gait)
	motion.add_pivot(pose,gait)
	# A smith's real hammer is retained. No combat “hack” animation: a small
	# inspection/tap and relaxed counter gestures fade out before watching.
	var work := motion.update_work(dt,not near and not travelling and gait<.10)
	if role == "blacksmith":
		var lift:=.5+.5*cos(routine*TAU/2.4)
		turn("spine_02",Vector3.RIGHT,(.035+.04*lift)*work)
		turn("upperarm_r",Vector3.RIGHT,(-.12-.22*lift)*work)
		turn("lowerarm_r",Vector3.RIGHT,(-.08-.18*lift)*work)
	elif role == "merchant":
		var gesture := .5+.5*sin(routine*1.05)
		turn("spine_02",Vector3.RIGHT,.04*gesture*work)
		turn("upperarm_l",Vector3.RIGHT,-.12*gesture*work)
		turn("lowerarm_l",Vector3.RIGHT,-.17*gesture*work)
	motion.add_gaze(pose,fit,gait)
	position.y = g.ground(position.x,position.z)
	finish(dt)
