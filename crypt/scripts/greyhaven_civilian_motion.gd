class_name GreyhavenCivilianMotion extends RefCounted
## Residents only: calm attention, body turn rate limits and distance-driven
## gait. The combat animation library and player/enemy movement stay unchanged.
const IDLE_A := "civilianIdleA"
const IDLE_B := "civilianIdleB"
const WALK := "walk"
const LOOK_LIMIT := 0.68 # head/torso, not an instant whole-body spin
var interested := false
var turn_velocity := 0.0
var glance := 0.0
var pivot_weight := 0.0
var pivot_phase := 0.0
var work_weight := 0.0
var legs_mask := PackedFloat32Array()

func _init() -> void:
	for bone in Moves.bones:
		# Pelvis root translation is kept in the actual neutral clip. On a
		# stationary pivot the legs may lift subtly instead of frozen soles
		# rotating around the body; never play an attack or strafe animation.
		legs_mask.append(1.0 if bone.begins_with("thigh") or bone.begins_with("calf") or bone.begins_with("foot") else 0.0)

func reset() -> void:
	interested = false
	turn_velocity = 0.0
	glance = 0.0
	pivot_weight = 0.0
	pivot_phase = 0.0
	work_weight = 0.0

func attention(distance: float, enter: float, leave: float) -> bool:
	interested = distance < (leave if interested else enter)
	return interested

func turn_to(yaw: float, target_yaw: float, dt: float, watching: bool, travelling: bool) -> float:
	var error := wrapf(target_yaw-yaw,-PI,PI)
	# A visitor first catches the resident's eye. Only large directions
	# require the feet and hips to turn, and the head smoothly leads.
	var residual := error
	if watching and not travelling:
		residual = signf(error)*maxf(0.0,absf(error)-0.50)
	var limit := 2.3 if travelling else 1.15
	var wanted := clampf(residual*4.0,-limit,limit)
	turn_velocity = move_toward(turn_velocity,wanted,dt*5.0)
	var step := turn_velocity*dt
	if absf(residual)<0.015 or signf(step)!=signf(residual):
		step=0.0
	elif absf(step)>absf(residual):
		step=residual
	if step==0.0 and absf(residual)<.015:
		turn_velocity=0.0
	var next_yaw := wrapf(yaw+step,-PI,PI)
	var gaze_target := clampf(wrapf(target_yaw-next_yaw,-PI,PI),-LOOK_LIMIT,LOOK_LIMIT) if watching and not travelling else 0.0
	glance = lerpf(glance,gaze_target,1.0-exp(-5.0*dt))
	var speed := absf(step)/maxf(dt,.0001)
	var turning_in_place := not travelling or absf(error)>1.15
	pivot_weight=lerpf(pivot_weight,clampf(speed/1.15,0,1)*.32 if turning_in_place else 0.0,1.0-exp(-8.0*dt))
	pivot_phase+=absf(step)*.19
	return next_yaw

func add_gaze(pose: Moves.Pose, fit: Moves.Fit, gait: float) -> void:
	var strength := 1.0-clampf(gait,0,1)
	var q := glance*strength
	pose.swing(fit.kids["spine_03"],Vector3.UP,q*.20)
	pose.swing(fit.kids["neck_01"],Vector3.UP,q*.32)
	pose.swing(fit.kids["head"],Vector3.UP,q*.48)

func add_pivot(pose: Moves.Pose, gait: float) -> void:
	var clip: Moves.Clip = Moves.clips[WALK]
	pose.mix(WALK,pivot_phase*clip.n,pivot_weight*(1.0-clampf(gait,0,1)),legs_mask)

func update_work(dt: float,wanted: bool) -> float:
	work_weight=lerpf(work_weight,1.0 if wanted else 0.0,1.0-exp(-4.5*dt))
	return work_weight
