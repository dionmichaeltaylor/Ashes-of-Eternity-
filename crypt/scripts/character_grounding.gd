class_name CharacterGrounding
extends RefCounted
## Sole contact anchors sampled from the actual Hollow GLB: points within 5.5cm
## of the rest ground plane and >90% weighted to their corresponding foot.
## Retargeting the human capture onto the longer Hollow legs otherwise clips
## the weighted soles below ground by roughly 6–13cm in grounded clips.
## The caller must only apply these in a grounded state (not rise/air/death).
const LEFT: Array[Vector3] = [
	Vector3(0.3919, 0.0202, -0.0474), Vector3(0.4647, 0.0081, -0.0467),
	Vector3(0.4985, 0.0285, 0.0237), Vector3(0.5154, 0.0110, -0.0218),
	Vector3(0.4210, 0.0135, 0.1094), Vector3(0.5155, 0.0086, 0.0978),
	Vector3(0.3368, 0.0010, 0.1387), Vector3(0.4405, 0.0010, 0.1873)]
const RIGHT: Array[Vector3] = [
	Vector3(-0.3519, -0.0014, -0.0388), Vector3(-0.3149, 0.0060, -0.0446),
	Vector3(-0.4535, 0.0035, -0.0263), Vector3(-0.4138, -0.0014, -0.0218),
	Vector3(-0.4708, 0.0062, 0.0857), Vector3(-0.3322, 0.0090, 0.1036),
	Vector3(-0.4113, 0.0010, 0.1878), Vector3(-0.3167, 0.0017, 0.1558)]

static func hollow_low_sole(sk: Skeleton3D) -> float:
	var l := sk.find_bone("foot_l")
	var r := sk.find_bone("foot_r")
	if l < 0 or r < 0:
		return 0.0
	var a := sk.get_bone_global_pose(l) * sk.get_bone_global_rest(l).affine_inverse()
	var b := sk.get_bone_global_pose(r) * sk.get_bone_global_rest(r).affine_inverse()
	var low := INF
	for p in LEFT:
		low = minf(low, (a * p).y)
	for p in RIGHT:
		low = minf(low, (b * p).y)
	return low if is_finite(low) else 0.0

static func hollow_delta(sk: Skeleton3D) -> float:
	return clampf(-hollow_low_sole(sk), -0.06, 0.16)

static func apply_hollow(sk: Skeleton3D, fit: Moves.Fit, previous: float, dt: float) -> float:
	# Pose.write has reset the pelvis to the capture result for this frame.
	# Smooth separately across frames; the time constant won't change combat timing.
	var target := hollow_delta(sk)
	var correction := lerpf(previous, target, 1.0 - exp(-maxf(dt, 0.0) * 18.0))
	sk.set_bone_pose_position(fit.pelvis, sk.get_bone_pose_position(fit.pelvis) + fit.pinv * Vector3(0.0, correction, 0.0))
	return correction
