extends SceneTree
## Actual import, exact Knight rest rig agreement, three PBR maps, mocap retarget and sole contact.
## Run: godot --headless --path crypt --script res://tests/verify_vessel_hero_r7.gd -- /tmp/vessel_poses.json
const CLIPS: Array[String] = ["idleA", "idleB", "walkArms", "walk", "run", "sprint", "jog", "claw", "lunge", "slam", "hack", "slash", "cut", "punch", "fallBack", "fallFwd", "getup"]
var failed: Array[String] = []
func _initialize() -> void:
	call_deferred("_run")
func require(ok: bool, message: String) -> void:
	if not ok:
		failed.append(message)
		push_error(message)
func matrix(t: Transform3D) -> Array:
	return [[t.basis.x.x, t.basis.y.x, t.basis.z.x, t.origin.x], [t.basis.x.y, t.basis.y.y, t.basis.z.y, t.origin.y], [t.basis.x.z, t.basis.y.z, t.basis.z.z, t.origin.z], [0.0, 0.0, 0.0, 1.0]]
func low_sole(sk: Skeleton3D, soles: Dictionary) -> float:
	var y := INF
	for n in soles:
		var b := sk.find_bone(n)
		var p := sk.get_bone_global_pose(b) * sk.get_bone_global_rest(b).affine_inverse()
		for v: Vector3 in soles[n]:
			y = minf(y,(p*v).y)
	return y
func _run() -> void:
	Moves.init()
	var model := (load("res://art/VesselRagsHeroR7.glb") as PackedScene).instantiate()
	var knight := (load("res://art/Knight.glb") as PackedScene).instantiate()
	root.add_child(model);root.add_child(knight)
	var sks := model.find_children("*", "Skeleton3D", true, false)
	var ms := model.find_children("*", "MeshInstance3D", true, false)
	require(sks.size()==1 and ms.size()==1,"single skeleton and mesh required")
	if sks.size()!=1 or ms.size()!=1:
		quit(1);return
	var sk: Skeleton3D = sks[0]
	var mi: MeshInstance3D = ms[0]
	var ks: Skeleton3D = knight.find_children("*", "Skeleton3D", true, false)[0]
	require(mi.mesh.get_surface_count()==1,"single surface")
	var mat := mi.mesh.surface_get_material(0) as BaseMaterial3D
	require(mat!=null and mat.albedo_texture!=null and mat.normal_texture!=null and (mat.roughness_texture!=null or mat.metallic_texture!=null),"PBR texture contract")
	for n in Moves.bones:
		var b := sk.find_bone(n)
		var kb := ks.find_bone(n)
		require(b>=0 and kb>=0,"missing bone " + n)
		if b>=0 and kb>=0:
			var t := sk.get_bone_global_rest(b)
			var a := ks.get_bone_global_rest(kb)
			require(t.is_equal_approx(a),"Knight rest mismatch " + n)
	var fit := Moves.fit(sk)
	require(fit.idx.size()==Moves.bones.size(),"mocap fit incomplete")
	# Sample actual imported geometry, not guessed foot offsets. Skin bone bind order matches Mesh arrays.
	var arrays := mi.mesh.surface_get_arrays(0)
	var vv: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var tangents: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT]
	require(tangents.size()==vv.size()*4,"explicit imported tangent basis")
	var ww: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var bb: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var stride := int(ww.size()/vv.size())
	var soles := {"foot_l":[],"foot_r":[]}
	for j in vv.size():
		if vv[j].y>0.055:continue
		for k in stride:
			if ww[j*stride+k]<0.9:continue
			var bind := bb[j*stride+k]
			var bone_name := mi.skin.get_bind_name(bind)
			if bone_name.is_empty():
				var bi := mi.skin.get_bind_bone(bind)
				if bi>=0:bone_name=sk.get_bone_name(bi)
			if soles.has(bone_name):soles[bone_name].append(vv[j])
	require(soles.foot_l.size()>100 and soles.foot_r.size()>100,"actual sole anchor geometry missing")
	var rests := {}
	for b in sk.get_bone_count():rests[sk.get_bone_name(b)] = matrix(sk.get_bone_global_rest(b))
	var shots := {};var summary := {};var checked := 0
	for clip in CLIPS:
		var d: Moves.Clip = Moves.clips[clip];var poses := [];var low := INF;var high := -INF
		for sample in 9:
			var f := float(d.n-1)*sample/8.0;var pose := Moves.Pose.new()
			pose.mix(clip,f,1.0,Moves.full,false);pose.write(fit,sk,1.0/60.0);sk.force_update_all_bone_transforms()
			var y := low_sole(sk,soles);low=minf(low,y);high=maxf(high,y)
			require(is_finite(y),clip+": sole y not finite")
			var t := {}
			for b in sk.get_bone_count():
				var n := sk.get_bone_name(b);var g := sk.get_bone_global_pose(b)
				require(g.is_finite(),clip+": invalid pose for "+n)
				var par := sk.get_bone_parent(b)
				if par>=0 and n!="pelvis":
					var a := (sk.get_bone_global_rest(b).origin-sk.get_bone_global_rest(par).origin).length()
					var e := (g.origin-sk.get_bone_global_pose(par).origin).length()
					require(absf(e-a)<0.008,clip+": changed bone length for "+n)
				t[n]=matrix(g)
			poses.append({"frame":f,"bones":t,"low_sole_m":y});checked+=1
		shots[clip]=poses;summary[clip]=[low,high]
		print(clip," sole range ", snappedf(low,0.001),"m to ",snappedf(high,0.001),"m")
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		var file := FileAccess.open(args[0],FileAccess.WRITE)
		if file:file.store_string(JSON.stringify({"rest":rests,"shots":shots,"sole_summary":summary,"sole_counts":[soles.foot_l.size(),soles.foot_r.size()],"frames":checked,"failures":failed}))
	print("VESSEL HERO R7 ","PASS" if failed.is_empty() else "FAIL"," | ",checked," poses; ",soles.foot_l.size(),"/",soles.foot_r.size()," actual sole vertices; exact Knight rest; one PBR surface")
	quit(0 if failed.is_empty() else 1)
