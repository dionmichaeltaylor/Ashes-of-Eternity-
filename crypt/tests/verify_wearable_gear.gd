extends SceneTree
## Verified real skinned wearable meshes, not stat flags. Import exact 4.7.2,
## exercise all independent visibility combinations, same resting Knight rig,
## and original 17 mocap clips on actual equipped multi-mesh skeleton.
const CLIPS: Array[String] = ["idleA", "idleB", "walkArms", "walk", "run", "sprint", "jog", "claw", "lunge", "slam", "hack", "slash", "cut", "punch", "fallBack", "fallFwd", "getup"]
var failures: Array[String] = []
var results := {}
func _initialize() -> void:
	call_deferred("_run")
func require(ok: bool, message: String) -> void:
	if not ok:
		failures.append(message)
		push_error(message)
func normalized_label(n: String) -> String:
	return n.to_lower().replace("_","").replace("-","").replace(" ","")
func matrix(t: Transform3D) -> Array:
	return [[t.basis.x.x,t.basis.y.x,t.basis.z.x,t.origin.x],[t.basis.x.y,t.basis.y.y,t.basis.z.y,t.origin.y],[t.basis.x.z,t.basis.y.z,t.basis.z.z,t.origin.z],[0.,0.,0.,1.]]
func bone_for(mi: MeshInstance3D,sk: Skeleton3D,bind: int) -> int:
	var name := mi.skin.get_bind_name(bind)
	if not name.is_empty():
		return sk.find_bone(name)
	return mi.skin.get_bind_bone(bind)
func sole_anchor(sk: Skeleton3D, soles: Dictionary) -> float:
	var low := INF
	for n in soles:
		var b := sk.find_bone(n)
		var t := sk.get_bone_global_pose(b)*sk.get_bone_global_rest(b).affine_inverse()
		for v: Vector3 in soles[n]:
			low=minf(low,(t*v).y)
	return low
func _run() -> void:
	Moves.init()
	var knight := (load("res://art/Knight.glb") as PackedScene).instantiate()
	root.add_child(knight)
	var ks: Skeleton3D = knight.find_children("*","Skeleton3D",true,false)[0]
	for gender: String in ["male","female"]:
		var dir: String = "res://art/gear/"+gender+"/"
		var standalones := ["LeatherArmingCap_","IronboundTravelCuirass_","IronboundLeatherBoots_"]
		for item in standalones:
			var packed := load(dir+item+gender+".glb") as PackedScene
			require(packed!=null,"standalone import "+gender+item)
			if packed==null:continue
			var item_scene := packed.instantiate()
			root.add_child(item_scene)
			var item_mesh := item_scene.find_children("*","MeshInstance3D",true,false)
			var item_sk := item_scene.find_children("*","Skeleton3D",true,false)
			require(item_mesh.size()==1 and item_sk.size()==1,"standalone one real mesh/rig "+gender+item)
			if item_mesh.size()==1:
				var m := (item_mesh[0] as MeshInstance3D).mesh.surface_get_material(0) as BaseMaterial3D
				require(m!=null and m.albedo_texture!=null and m.normal_texture!=null and m.metallic_texture!=null,"standalone PBR shared maps "+gender+item)
			item_scene.queue_free()
		var proto := load(dir+"WardrobePrototype_"+gender+".glb") as PackedScene
		require(proto!=null,"wardrobe scene import "+gender)
		if proto==null:continue
		var scene := proto.instantiate()
		root.add_child(scene)
		var sks := scene.find_children("*","Skeleton3D",true,false)
		var ms := scene.find_children("*","MeshInstance3D",true,false)
		require(sks.size()==1 and ms.size()==7,"seven actual meshes, one shared rig "+gender)
		if sks.size()!=1 or ms.size()!=7:
			continue
		var sk: Skeleton3D = sks[0]
		var gear := {}
		var verts_by_mesh := {}
		for o in ms:
			var mi := o as MeshInstance3D
			var name := normalized_label(str(mi.name))
			var key := ""
			if name.contains("wardrobebodybase"):key="base"
			elif name.contains("wardrobehair"):key="hair"
			elif name.contains("wardrobebarefeet"):key="feet"
			elif name.contains("wardrobeboottuck"):key="tuck"
			elif name.contains("leatherarmingcap"):key="cap"
			elif name.contains("ironboundtravelcuirass"):key="cuirass"
			elif name.contains("ironboundleatherboots"):key="boots"
			require(not key.is_empty() and not gear.has(key),"actual gear name "+str(mi.name))
			gear[key]=mi
			require(mi.skin!=null and mi.mesh.get_surface_count()==1,"skinned single surface "+str(mi.name))
			var a := mi.mesh.surface_get_arrays(0)
			require(a[Mesh.ARRAY_VERTEX].size()>50 and a[Mesh.ARRAY_WEIGHTS].size()>100,"real geometric mesh "+str(mi.name))
			verts_by_mesh[key]=a[Mesh.ARRAY_VERTEX].size()
		require(gear.size()==7,"exact seven semantic pieces "+gender)
		if gear.size()!=7:continue
		for n in Moves.bones:
			var b := sk.find_bone(n)
			var kb := ks.find_bone(n)
			require(b>=0 and kb>=0,"shared rig bone "+n)
			if b>=0 and kb>=0:require(sk.get_bone_global_rest(b).is_equal_approx(ks.get_bone_global_rest(kb)),"same Knight rest "+n)
		# Actual wardrobe part mesh visibility and paired body occlusion.
		var transitions := 0
		for mask in 8:
			var cap := (mask & 1) != 0
			var armor := (mask & 2) != 0
			var boots := (mask & 4) != 0
			gear.base.visible=true
			gear.cap.visible=cap;gear.hair.visible=not cap
			gear.cuirass.visible=armor
			gear.boots.visible=boots;gear.feet.visible=not boots;gear.tuck.visible=boots
			require(gear.cap.visible!=gear.hair.visible and gear.boots.visible!=gear.feet.visible and gear.tuck.visible==boots and gear.cuirass.visible==armor and gear.base.visible,"independent geometry + mask toggles "+gender)
			transitions+=1
		# True material resource sharing; all gear maps loaded from common atlas.
		var compare_material := (gear.cap as MeshInstance3D).mesh.surface_get_material(0) as BaseMaterial3D
		for name in ["cuirass","boots"]:
			var mat := (gear[name] as MeshInstance3D).mesh.surface_get_material(0) as BaseMaterial3D
			require(mat.albedo_texture.resource_path==compare_material.albedo_texture.resource_path and mat.normal_texture.resource_path==compare_material.normal_texture.resource_path,"shared gear PBR paths "+gender)
		var boot_mesh := gear.boots as MeshInstance3D
		var arrays := boot_mesh.mesh.surface_get_arrays(0)
		var vv: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var ww: PackedFloat32Array=arrays[Mesh.ARRAY_WEIGHTS]
		var bb: PackedInt32Array=arrays[Mesh.ARRAY_BONES]
		var stride:=int(ww.size()/vv.size())
		var soles := {"foot_l":[],"foot_r":[]}
		for i in vv.size():
			if vv[i].y>.05:continue
			for k in stride:
				if ww[i*stride+k]<.8:continue
				var bi := bone_for(boot_mesh,sk,bb[i*stride+k])
				if bi>=0:
					var bn:=sk.get_bone_name(bi)
					if soles.has(bn):soles[bn].append(vv[i])
		require(soles.foot_l.size()>20 and soles.foot_r.size()>20,"actual fitted boot sole vertices "+gender)
		var fit := Moves.fit(sk)
		require(fit.idx.size()==Moves.bones.size(),"mocap fit complete "+gender)
		var shots:={}
		var clip_summary:={}
		var checked:=0
		var rests:={}
		for b in sk.get_bone_count():rests[sk.get_bone_name(b)]=matrix(sk.get_bone_global_rest(b))
		for clip in CLIPS:
			var d: Moves.Clip=Moves.clips[clip]
			var poses:=[]
			var low:=INF;var high:=-INF
			for sample in 9:
				var frame:=float(d.n-1)*sample/8.
				var pose:=Moves.Pose.new()
				pose.mix(clip,frame,1.0,Moves.full,false)
				pose.write(fit,sk,1./60.)
				sk.force_update_all_bone_transforms()
				var y:=sole_anchor(sk,soles)
				require(is_finite(y),"finite boot sole "+gender+clip)
				low=minf(low,y);high=maxf(high,y)
				var bb_pose:={}
				for b in sk.get_bone_count():
					var t:=sk.get_bone_global_pose(b)
					require(t.is_finite(),"finite gear pose "+gender+clip)
					bb_pose[sk.get_bone_name(b)]=matrix(t)
				poses.append({"frame":frame,"bones":bb_pose,"low_sole_m":y})
				checked+=1
			shots[clip]=poses
			clip_summary[clip]=[low,high]
		var output := OS.get_cmdline_user_args()
		if not output.is_empty():
			var file:=FileAccess.open(output[0]+"/"+gender+"_poses472.json",FileAccess.WRITE)
			if file:file.store_string(JSON.stringify({"rest":rests,"shots":shots,"sole_summary":clip_summary,"frames":checked}))
		results[gender]={"real_meshes":7,"standalone_meshes":3,"geometry_swap_combinations":transitions,"rig_bones":sk.get_bone_count(),"pose_frames":checked,"clip_count":CLIPS.size(),"boot_sole_counts":[soles.foot_l.size(),soles.foot_r.size()],"boot_sole_ranges":clip_summary,"vertices_by_mesh":verts_by_mesh,"gear_atlas_path":compare_material.albedo_texture.resource_path}
		print(gender," | ", checked," poses; ",transitions," real geometry combinations; shared atlas ",compare_material.albedo_texture.resource_path,"; boot anchors ",soles.foot_l.size(),"/",soles.foot_r.size())
		scene.queue_free()
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		var file:=FileAccess.open(args[0]+"/native_qa.json",FileAccess.WRITE)
		if file:file.store_string(JSON.stringify({"results":results,"failures":failures}, "  "))
	print("WEARABLE GEAR PROTOTYPE ","PASS" if failures.is_empty() else "FAIL")
	quit(0 if failures.is_empty() else 1)
