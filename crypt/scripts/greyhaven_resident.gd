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
var shown := false

func make(game: Node3D, id: String, model: String, point: Vector3, offset: Vector3, facing: float) -> GreyhavenResident:
	role = id
	setup(game,model)
	mesh.set_instance_shader_parameter("outdoor",true)
	anchor = point + offset
	if g.point_blocked(anchor,.42):
		anchor = point
	position = anchor
	base_yaw = facing
	yaw = facing
	idle_n = "idleA" if id == "innkeeper" else "idleB"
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
		yaw = base_yaw
		pose.last = [] as Array[Quaternion]
	shown = value
	visible = value
	last_walked = 0.0

func tick_resident(dt: float) -> void:
	if not shown:
		return
	routine += dt
	begin(dt)
	var near: bool = g.player.position.distance_to(position)<3.1
	var goal := anchor
	# Innkeeper paces a short traversable porch/approach during recovery and
	# stops naturally when the player comes to speak. Other residents stay
	# close to their actual stall/forge service location.
	if role == "innkeeper" and not near:
		var phase := fposmod(routine,12.0)
		goal = waypoint if phase>2.0 and phase<7.0 else anchor
	var delta := goal-position
	delta.y=0.0
	var distance := delta.length()
	var walked := 0.0
	if distance>.08 and not near:
		var d := delta.normalized()
		yaw += wr(atan2(d.x,d.z)-yaw)*smooth_weight(dt,7.0)
		walked = move_floor(d*minf(distance,1.25*dt),.35)
	elif near:
		var d: Vector3 = g.player.position-position
		yaw += wr(atan2(d.x,d.z)-yaw)*smooth_weight(dt,4.0)
	else:
		yaw += wr(base_yaw-yaw)*smooth_weight(dt,3.0)
	last_walked = walked
	var velocity := walked/maxf(dt,.0001)
	gait = lerpf(gait,ease2(velocity/.7),smooth_weight(dt,9.0))
	var W: Moves.Clip = Moves.clips.walk
	walk_phase += walked/maxf(.25,W.dist*fit.hip)
	pose.mix("walk",walk_phase*W.n,gait)
	if gait<.1 and not near:
		if role == "blacksmith":
			if is_instance_valid(tool_prop):
				# Actual tool is attached to the right hand, never an empty-handed
				# mock strike. Low-energy work loop from existing actor capture.
				var clip: Moves.Clip = Moves.clips.hack
				pose.mix("hack",fposmod(routine,1.7)/1.7*(clip.n-1),.37,Moves.upper)
			else:
				# Inspect/arrange the authored forge station, no fictional hammer.
				turn("spine_02",Vector3.RIGHT,.16+.05*sin(routine*1.6))
				turn("upperarm_r",Vector3.RIGHT,-.30+.12*sin(routine*1.8))
				turn("lowerarm_r",Vector3.RIGHT,.22)
		elif role == "merchant":
			# Small counter-side hand gestures and weight shift.
			var work := .5+.5*sin(routine*1.45)
			turn("spine_02",Vector3.RIGHT,.06*work)
			turn("upperarm_l",Vector3.RIGHT,-.18*work)
			turn("lowerarm_l",Vector3.RIGHT,.22*work)
	position.y = g.ground(position.x,position.z)
	finish(dt)
