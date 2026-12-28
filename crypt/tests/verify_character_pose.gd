extends SceneTree
## Headless execution test: import actual GLBs and drive the project's Mocap
## retargeter across idle, walk and strike sample frames.
const MODELS: Array[String] = ["Knight.glb", "AshenHollow.glb", "VesselRags.glb"]
const CLIPS: Array[String] = ["idleA", "walkHunch", "run", "claw", "lunge", "fallBack"]
var failures: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func _check(ok: bool, reason: String) -> void:
	if not ok:
		failures.append(reason)
		push_error(reason)

func _mat(t: Transform3D) -> Array:
	return [[t.basis.x.x, t.basis.y.x, t.basis.z.x, t.origin.x], [t.basis.x.y, t.basis.y.y, t.basis.z.y, t.origin.y], [t.basis.x.z, t.basis.y.z, t.basis.z.z, t.origin.z], [0.0, 0.0, 0.0, 1.0]]

func _run() -> void:
	Moves.init()
	var result := {}
	for file in MODELS:
		var asset := load("res://art/" + file) as PackedScene
		if asset == null:
			_check(false, "Missing model " + file)
			continue
		var model := asset.instantiate()
		root.add_child(model)
		var skeletons := model.find_children("*", "Skeleton3D", true, false)
		var meshes := model.find_children("*", "MeshInstance3D", true, false)
		if skeletons.size() != 1 or meshes.size() != 1:
			_check(false, "Expected one skeleton / one mesh in " + file)
			model.queue_free()
			continue
		var sk := skeletons[0] as Skeleton3D
		var mesh := meshes[0] as MeshInstance3D
		_check(mesh.mesh.get_surface_count() == 1, file + ": Body cache expects one surface")
		for n in Moves.bones:
			_check(sk.find_bone(n) >= 0, file + ": missing " + n)
		var fit := Moves.fit(sk)
		_check(fit.idx.size() == Moves.bones.size(), file + ": incomplete mocap fit")
		var rests := {}
		for b in sk.get_bone_count():
			rests[sk.get_bone_name(b)] = _mat(sk.get_bone_global_rest(b))
		var shots := {}
		var checked := 0
		var grounding_checked := 0
		for clip in CLIPS:
			var d: Moves.Clip = Moves.clips[clip]
			var poses := []
			for sample in 5:
				var at := minf(float(d.n - 1), float(d.n - 1) * sample / 4.0)
				var pose := Moves.Pose.new()
				pose.mix(clip, at, 1.0, Moves.full, false)
				pose.write(fit, sk, 1.0 / 60.0)
				sk.force_update_all_bone_transforms()
				if file == "AshenHollow.glb" and clip != "fallBack":
					var before := CharacterGrounding.hollow_low_sole(sk)
					var target := CharacterGrounding.hollow_delta(sk)
					CharacterGrounding.apply_hollow(sk, fit, target, 1.0 / 60.0)
					sk.force_update_all_bone_transforms()
					var after := CharacterGrounding.hollow_low_sole(sk)
					_check(absf(after) < 0.009, "%s sole %.3f -> %.3f" % [clip, before, after])
					grounding_checked += 1
				var t := {}
				for b in sk.get_bone_count():
					var nm := sk.get_bone_name(b)
					var v := sk.get_bone_global_pose(b)
					_check(v.is_finite(), file + "/" + clip + ": non-finite bone " + nm)
					var parent := sk.get_bone_parent(b)
					if parent >= 0 and nm != "pelvis":
						var a := (sk.get_bone_global_rest(b).origin - sk.get_bone_global_rest(parent).origin).length()
						var e := (v.origin - sk.get_bone_global_pose(parent).origin).length()
						_check(absf(e - a) < 0.008, file + "/" + clip + ": changed bone length " + nm)
					t[nm] = _mat(v)
				poses.append({"frame": at, "bones": t})
				checked += 1
			shots[clip] = poses
		result[file] = {"bone_count": sk.get_bone_count(), "samples": checked, "grounding_samples": grounding_checked, "rest": rests, "shots": shots}
		print("CHARACTER POSE PASS ", file, " | ", sk.get_bone_count(), " bones | ", checked, " sample frames | ", grounding_checked, " sole-contact checks")
		model.queue_free()
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		var fh := FileAccess.open(args[0], FileAccess.WRITE)
		if fh:
			fh.store_string(JSON.stringify(result))
		else:
			_check(false, "Unable to write optional pose evidence")
	if failures.is_empty():
		print("CHARACTER ASSET CHECK PASS")
		quit(0)
	else:
		print("CHARACTER ASSET CHECK FAIL: ", failures.size())
		quit(1)
