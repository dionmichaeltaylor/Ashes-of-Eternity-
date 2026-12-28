extends SceneTree
## Actual imported low-cost residents: one skin/one PBR surface, exact Knight rest and recorded motion.
const MODELS: Array[String] = ["GreyhavenInnkeeper", "GreyhavenBlacksmith", "GreyhavenMerchant"]
const CLIPS: Array[String] = ["idleA", "idleB", "civilianIdleA", "civilianIdleB", "walk", "walkArms", "jog", "hack", "punch", "slash", "throw", "getup"]
var failures: Array[String] = []
func _initialize() -> void:
	call_deferred("_run")
func require(ok: bool, reason: String) -> void:
	if not ok:failures.append(reason);push_error(reason)
func matrix(t: Transform3D) -> Array:
	return [[t.basis.x.x,t.basis.y.x,t.basis.z.x,t.origin.x],[t.basis.x.y,t.basis.y.y,t.basis.z.y,t.origin.y],[t.basis.x.z,t.basis.y.z,t.basis.z.z,t.origin.z],[0.0,0.0,0.0,1.0]]
func _run() -> void:
	Moves.init()
	var knight := (load("res://art/Knight.glb") as PackedScene).instantiate();root.add_child(knight)
	var ks: Skeleton3D = knight.find_children("*","Skeleton3D",true,false)[0]
	var output := {}
	for kind in MODELS:
		var packed := load("res://art/"+kind+".glb") as PackedScene
		require(packed!=null,kind+": missing imported scene")
		if packed==null:continue
		var model := packed.instantiate();root.add_child(model)
		var sks := model.find_children("*","Skeleton3D",true,false);var ms := model.find_children("*","MeshInstance3D",true,false)
		require(sks.size()==1 and ms.size()==1,kind+": expected exactly one skeleton and mesh")
		if sks.size()!=1 or ms.size()!=1:continue
		var sk: Skeleton3D=sks[0];var mi: MeshInstance3D=ms[0]
		require(mi.mesh.get_surface_count()==1,kind+": expected one PBR surface")
		var mat:=mi.mesh.surface_get_material(0) as BaseMaterial3D
		require(mat!=null and mat.albedo_texture!=null and mat.normal_texture!=null and (mat.roughness_texture!=null or mat.metallic_texture!=null),kind+": missing PBR map")
		if mat and mat.albedo_texture:require(mat.albedo_texture.get_width()<=1024 and mat.albedo_texture.get_height()<=1024,kind+": oversized mobile texture")
		for n in Moves.bones:
			var b:=sk.find_bone(n);var kb:=ks.find_bone(n)
			require(b>=0 and kb>=0,kind+": missing "+n)
			if b>=0 and kb>=0:require(sk.get_bone_global_rest(b).is_equal_approx(ks.get_bone_global_rest(kb)),kind+": rest mismatch "+n)
		var fit:=Moves.fit(sk);require(fit.idx.size()==Moves.bones.size(),kind+": motion fit incomplete")
		var arrays:=mi.mesh.surface_get_arrays(0);var vv: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX];var ww: PackedFloat32Array=arrays[Mesh.ARRAY_WEIGHTS];var bb: PackedInt32Array=arrays[Mesh.ARRAY_BONES];var stride:=int(ww.size()/vv.size());var indices: PackedInt32Array=arrays[Mesh.ARRAY_INDEX];require(indices.size()/3<30000,kind+": excessive triangle count")
		var soles: Dictionary={"foot_l":[],"foot_r":[]}
		for j in vv.size():
			if vv[j].y>0.075:continue
			for k in stride:
				if ww[j*stride+k]<0.70:continue
				var bind:=bb[j*stride+k];var n:=mi.skin.get_bind_name(bind)
				if n.is_empty():
					var bi:=mi.skin.get_bind_bone(bind)
					if bi>=0:n=sk.get_bone_name(bi)
				if soles.has(n):soles[n].append(vv[j])
		require(soles.foot_l.size()>10 and soles.foot_r.size()>10,kind+": insufficient real shoe sole anchors")
		var rest: Dictionary={};var shots: Dictionary={};var frame_count:=0;var sole_summary: Dictionary={}
		for b in sk.get_bone_count():rest[sk.get_bone_name(b)]=matrix(sk.get_bone_global_rest(b))
		for clip in CLIPS:
			var d: Moves.Clip=Moves.clips[clip];var frames: Array=[];var low:=INF;var high:=-INF
			for sample in 7:
				var at:=float(d.n-1)*sample/6.;var p:=Moves.Pose.new();p.mix(clip,at,1.,Moves.full,false);p.write(fit,sk,1./60.);sk.force_update_all_bone_transforms();var t: Dictionary={};var sy:=INF
				for n in soles:
					var bone:=sk.find_bone(n);var delta:=sk.get_bone_global_pose(bone)*sk.get_bone_global_rest(bone).affine_inverse()
					for v: Vector3 in soles[n]:sy=minf(sy,(delta*v).y)
				low=minf(low,sy);high=maxf(high,sy);require(is_finite(sy),kind+"/"+clip+": nonfinite sole")
				for b in sk.get_bone_count():
					var n:=sk.get_bone_name(b);var g:=sk.get_bone_global_pose(b);require(g.is_finite(),kind+"/"+clip+": nonfinite pose "+n)
					var par:=sk.get_bone_parent(b)
					if par>=0 and n!="pelvis":
						var length0:=(sk.get_bone_global_rest(b).origin-sk.get_bone_global_rest(par).origin).length();var length1:=(g.origin-sk.get_bone_global_pose(par).origin).length();require(absf(length1-length0)<.008,kind+"/"+clip+": bone length changed "+n)
					t[n]=matrix(g)
				frames.append({"frame":at,"bones":t,"low_sole_m":sy});frame_count+=1
			shots[clip]=frames;sole_summary[clip]=[low,high]
		output[kind]={"rest":rest,"shots":shots,"sole_summary":sole_summary,"sole_counts":[soles.foot_l.size(),soles.foot_r.size()],"frames":frame_count,"triangles":indices.size()/3}
		print(kind," | ",frame_count," actual pose checks | ",indices.size()/3," triangles | ",soles.foot_l.size(),"/",soles.foot_r.size()," shoe sole points | ",mat.albedo_texture.get_width(),"px atlas | grounded ranges ",sole_summary["walk"])
		model.queue_free()
	# Real nonskeletal hand-held workshop prop; must remain independent of the resident collision/skin rig.
	var hammer:=load("res://art/GreyhavenSmithHammer.glb") as PackedScene;require(hammer!=null,"Smith hammer missing")
	if hammer:
		var n:=hammer.instantiate();root.add_child(n);require(n.find_children("*","MeshInstance3D",true,false).size()==1,"Smith hammer requires one mesh object");require(n.find_children("*","Skeleton3D",true,false).is_empty(),"Smith hammer should be independent rigid prop");n.queue_free()
	var args:=OS.get_cmdline_user_args()
	if not args.is_empty():
		var f:=FileAccess.open(args[0],FileAccess.WRITE)
		if f:f.store_string(JSON.stringify({"models":output,"failures":failures}))
	print("GREYHAVEN RESIDENT ART ","PASS" if failures.is_empty() else "FAIL",": ",output.size()," residents and rigid hammer; ",failures.size()," failures")
	quit(0 if failures.is_empty() else 1)
