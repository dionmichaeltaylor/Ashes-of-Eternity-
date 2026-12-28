class_name VesselCreatorStage extends Node3D
## Separate native preview world. The parent campaign owns confirmation/save; preview alone never changes gameplay.
signal begin_requested(index: int)
signal back_requested
var navigation := ControllerMenuNav.new()
const MALE_PATH:="res://art/VesselRagsHeroR7.glb"
const FEMALE_PATH:="res://art/VesselFemaleRags.glb"
const FLOOR_Y:=0.018
const IDLE_REFERENCE:=46.0
var architecture:=CreatorSanctuary.new()
var scenery:=Node3D.new()
var turntable:=Node3D.new()
var camera:=Camera3D.new()
var avatar:Node3D
var sk:Skeleton3D
var mi:MeshInstance3D
var fit:Moves.Fit
var pose:Moves.Pose
var soles:Dictionary={}
var stage_time:=0.0
var yaw_target:=-0.12
var initial_yaw:=-0.12
var inspection_axis:=0.0
var drag_id:=-1
var mouse_drag:=false
var last_drag:=Vector2.ZERO
var ui:CreatorReviewUI
var canvas:=CanvasLayer.new()
var active_appearance:=0
var female_ready:=false
var class_review_index:=2
var exit_requested:=false
var candles:Array[Dictionary]=[]
var ash:MultiMeshInstance3D
var ash_mm:MultiMesh
var ash_data:Array[Vector4]=[]
var ash_positions:PackedVector3Array
var idle_mask:PackedFloat32Array
var grounded:=false
var relaxed_arm_deltas:Dictionary={}
var rng:=RandomNumberGenerator.new()
var atmosphere:WorldEnvironment
var focus_light:SpotLight3D
var key_light:DirectionalLight3D

func _ready()->void:
	Moves.init()
	idle_mask=Moves.upper.duplicate()
	idle_mask[Moves.ix.head]=0.35
	idle_mask[Moves.ix.neck_01]=0.45
	rng.seed=124716
	scenery.name="Sanctuary real geometry";add_child(scenery)
	architecture.build(scenery)
	make_environment()
	make_banners()
	make_exterior_ruins()
	make_candles()
	make_ash()
	turntable.name="Rigged Vessel turntable"
	turntable.position=Vector3(0.46,FLOOR_Y,0.0)
	turntable.rotation.y=initial_yaw
	add_child(turntable)
	female_ready=ResourceLoader.exists(FEMALE_PATH)
	if not set_model(0):push_error("Actual male Vessel import failed");return
	add_child(camera)
	camera.name="Creator perspective camera"
	camera.position=Vector3(0.48,1.16,4.70)
	camera.fov=33.0;camera.near=0.08;camera.far=24.0
	camera.look_at_from_position(camera.position,Vector3(-0.12,0.94,-0.22),Vector3.UP)
	camera.make_current()
	canvas.layer=2;add_child(canvas)
	ui=CreatorReviewUI.new()
	canvas.add_child(ui)
	ui.class_reviewed.connect(func(index:int):class_review_index=index)
	ui.appearance_requested.connect(_appearance)
	ui.exit_requested.connect(func(): exit_requested=true; back_requested.emit())
	ui.begin_requested.connect(func(): begin_requested.emit(active_appearance))
	ui.set_appearance(active_appearance,female_ready)
	tick(0.0)

func make_environment()->void:
	atmosphere=WorldEnvironment.new()
	var e:=Environment.new()
	# True procedural sky seen through actual open windows, with layered
	# stone and tree silhouettes beyond. No painted/static backdrop.
	e.background_mode=Environment.BG_SKY
	var sky:=Sky.new()
	var sky_mat:=ProceduralSkyMaterial.new()
	sky_mat.sky_top_color=Color(0.40,0.48,0.57)
	sky_mat.sky_horizon_color=Color(0.81,0.85,0.86)
	sky_mat.ground_bottom_color=Color(0.15,0.18,0.22)
	sky_mat.ground_horizon_color=Color(0.56,0.61,0.65)
	sky_mat.sun_angle_max=12.0
	sky.sky_material=sky_mat
	e.sky=sky
	e.background_energy_multiplier=0.70
	e.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color=Color(0.52,0.57,0.65)
	e.ambient_light_energy=0.24
	e.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	e.tonemap_exposure=0.93
	e.fog_enabled=true
	e.fog_light_color=Color(0.27,0.31,0.38)
	e.fog_light_energy=0.45
	e.fog_density=0.027
	e.fog_sky_affect=0.6
	atmosphere.environment=e
	add_child(atmosphere)
	# Primary cool window light; its real shadows articulate robe folds and stone.
	key_light=DirectionalLight3D.new()
	add_child(key_light)
	key_light.light_color=Color(0.73,0.84,1.0)
	key_light.light_energy=0.72
	key_light.shadow_enabled=true
	key_light.directional_shadow_max_distance=12.0
	key_light.rotation_degrees=Vector3(-43,-35,0)
	focus_light=SpotLight3D.new()
	add_child(focus_light)
	focus_light.position=Vector3(-1.15,2.6,2.0)
	focus_light.light_color=Color(1.0,0.86,0.70)
	focus_light.light_energy=1.90
	focus_light.spot_range=6.0
	focus_light.spot_angle=43
	focus_light.spot_attenuation=1.1
	focus_light.shadow_enabled=true
	focus_light.look_at(Vector3(0.43,1.1,0),Vector3.UP)
	var rim:=OmniLight3D.new()
	add_child(rim);rim.position=Vector3(1.8,2.3,-1.1)
	rim.light_color=Color(0.67,0.79,1.0);rim.light_energy=1.65;rim.omni_range=4.1
	rim.shadow_enabled=false

func make_banners()->void:
	# The banners are authored actual folded cloth strips, no flat image panel.
	var cloth:=StandardMaterial3D.new()
	cloth.albedo_color=Color(0.26,0.075,0.060)
	cloth.albedo_texture=load("res://art/greyhaven/textures/Burlap_BaseColor.png")
	cloth.normal_enabled=true;cloth.normal_texture=load("res://art/greyhaven/textures/Burlap_NormalGL.png")
	cloth.roughness=0.96;cloth.cull_mode=BaseMaterial3D.CULL_DISABLED
	var stitch:=StandardMaterial3D.new()
	stitch.albedo_color=Color(0.54,0.40,0.24);stitch.roughness=0.9;stitch.cull_mode=BaseMaterial3D.CULL_DISABLED
	for px in [-2.20,2.48]:
		var surf:=SurfaceTool.new();surf.begin(Mesh.PRIMITIVE_TRIANGLES)
		var p:=func(u:float,v:float)->Vector3:
			var edge:=1.0-v
			return Vector3(px+u*0.67-0.335,3.60-v*1.48+0.04*sin(u*20)*pow(v,7.0),-1.34+0.045*sin(u*PI*7.0+v*2.0)*sin(PI*edge*0.5)+0.04*sin(v*PI))
		for row in 20:
			for col in 14:
				var u:=float(col)/14.0;var v:=float(row)/20.0
				var u1:=float(col+1)/14.0;var v1:=float(row+1)/20.0
				for uv in [Vector2(u,v),Vector2(u1,v),Vector2(u1,v1),Vector2(u,v),Vector2(u1,v1),Vector2(u,v1)]:
					surf.set_uv(uv);surf.add_vertex(p.call(uv.x,uv.y))
		surf.generate_normals();surf.generate_tangents()
		var m:=MeshInstance3D.new();m.mesh=surf.commit();m.material_override=cloth;scenery.add_child(m)
		# A central embroidered abstract ash-tree device created with real thin
		# raised thread geometry, not an image copied from another game.
		var origin:=Vector3(px,2.89,-1.285)
		for seg in [[Vector3(0,-0.38,0),Vector3(0,0.30,0)],[Vector3(0,0.05,0),Vector3(-0.18,0.23,0)],[Vector3(0,0.04,0),Vector3(0.16,0.25,0)],[Vector3(0,-0.10,0),Vector3(-0.24,0.08,0)],[Vector3(0,-0.14,0),Vector3(0.23,0.02,0)]]:
			link(origin+seg[0],origin+seg[1],0.008,stitch,scenery)

func make_exterior_ruins()->void:
	# Actual twisted leafless silhouettes visible through the deep windows;
	# thin tapered linked geometry, dark aged bark and no imported illustration.
	var bark:=StandardMaterial3D.new()
	bark.albedo_color=Color(0.13,0.105,0.09);bark.roughness=0.95
	for x in [-2.15,0.78,2.90]:
		var base:=Vector3(x,-0.2,-5.90)
		var a:=base+Vector3(-0.12,1.1,0.10)
		var b:=base+Vector3(0.10,2.2,-0.02)
		var c:=base+Vector3(-0.04,3.20,0.03)
		link(base,a,0.10,bark,scenery)
		link(a,b,0.074,bark,scenery)
		link(b,c,0.045,bark,scenery)
		for sign in [-1.0,1.0]:
			var end:=b+Vector3(sign*0.68,0.67,0.08)
			link(b,end,0.032,bark,scenery)
			link(end,end+Vector3(sign*0.26,0.42,-0.13),0.017,bark,scenery)
			link(end,end+Vector3(-sign*0.17,0.29,0.13),0.014,bark,scenery)

func link(a:Vector3,b:Vector3,r:float,m:Material,parent:Node3D)->MeshInstance3D:
	var cyl:=CylinderMesh.new();cyl.top_radius=r;cyl.bottom_radius=r;cyl.height=a.distance_to(b);cyl.radial_segments=6;cyl.rings=1
	var node:=MeshInstance3D.new();node.mesh=cyl;node.material_override=m;parent.add_child(node);node.position=(a+b)*0.5
	var d:=(b-a).normalized()
	node.quaternion=Quaternion(Vector3.UP,d)
	return node

func make_candles()->void:
	var wax:=StandardMaterial3D.new();wax.albedo_color=Color(0.70,0.57,0.39);wax.roughness=0.78
	var wick:=StandardMaterial3D.new();wick.albedo_color=Color(0.035,0.019,0.012)
	var outer:=StandardMaterial3D.new();outer.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	outer.albedo_color=Color(1.0,0.46,0.09);outer.emission_enabled=true;outer.emission=Color(1.0,0.36,0.055);outer.emission_energy_multiplier=1.5
	var inner:=StandardMaterial3D.new();inner.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	inner.albedo_color=Color(1.0,0.91,0.56);inner.emission_enabled=true;inner.emission=Color(1.0,0.81,0.34);inner.emission_energy_multiplier=1.0
	var flame_mesh:=SphereMesh.new();flame_mesh.radial_segments=10;flame_mesh.rings=6;flame_mesh.radius=1;flame_mesh.height=2
	for i in architecture.candle_points.size():
		var point:Vector3=architecture.candle_points[i]
		var radius:=rng.randf_range(0.028,0.043);var h:=rng.randf_range(0.10,0.19)
		var stand:=MeshInstance3D.new();var cylinder:=CylinderMesh.new();cylinder.top_radius=radius*0.9;cylinder.bottom_radius=radius;cylinder.height=h;cylinder.radial_segments=12
		stand.mesh=cylinder;stand.material_override=wax;scenery.add_child(stand);stand.position=point+Vector3.UP*h*0.5
		link(point+Vector3.UP*h,point+Vector3.UP*(h+0.024),0.0035,wick,scenery)
		var pivot:=Node3D.new();scenery.add_child(pivot);pivot.position=point+Vector3.UP*(h+0.042)
		var outer_node:=MeshInstance3D.new();outer_node.mesh=flame_mesh;outer_node.material_override=outer;outer_node.scale=Vector3(0.014,0.044,0.014);pivot.add_child(outer_node)
		var inner_node:=MeshInstance3D.new();inner_node.mesh=flame_mesh;inner_node.material_override=inner;inner_node.scale=Vector3(0.009,0.027,0.010);inner_node.position.y=-0.012;inner_node.position.z=0.004;pivot.add_child(inner_node)
		var l:OmniLight3D=null
		# One bounded light per cluster, rather than one per flame.
		if i%4==0:
			l=OmniLight3D.new();scenery.add_child(l);l.position=pivot.position+Vector3.UP*0.06
			l.light_color=Color(1.0,0.49,0.20);l.light_energy=1.25;l.omni_range=2.25;l.omni_attenuation=1.25;l.shadow_enabled=false
		candles.append({pivot=pivot,light=l,phase=rng.randf_range(0,TAU)})

func make_ash()->void:
	ash=MultiMeshInstance3D.new();ash_mm=MultiMesh.new()
	ash_mm.transform_format=MultiMesh.TRANSFORM_3D;ash_mm.use_colors=true
	var m:=SphereMesh.new();m.radius=1.0;m.height=2.0;m.radial_segments=6;m.rings=3
	var mat:=StandardMaterial3D.new();mat.albedo_color=Color.WHITE;mat.vertex_color_use_as_albedo=true
	mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED;mat.emission_enabled=true;mat.emission=Color(0.11,0.065,0.035)
	m.material=mat;ash_mm.mesh=m;ash_mm.instance_count=44
	ash_positions.resize(ash_mm.instance_count)
	for i in ash_mm.instance_count:
		ash_data.append(Vector4(rng.randf_range(-2.9,2.9),rng.randf_range(0.25,3.5),rng.randf_range(-3.4,1.9),rng.randf_range(0.0,TAU)))
		ash_mm.set_instance_color(i,Color(0.47,0.28,0.15) if i%4==0 else Color(0.41,0.39,0.35))
	ash.multimesh=ash_mm;ash.custom_aabb=AABB(Vector3(-4,0,-4),Vector3(8,5,7))
	add_child(ash)

func _appearance(index:int)->void:
	if index==active_appearance:return
	if index==1 and not female_ready:return
	if set_model(index):
		active_appearance=index
	else:
		if index==1:female_ready=false
	ui.set_appearance(active_appearance,female_ready)

func set_model(index:int)->bool:
	var path:=MALE_PATH if index==0 else FEMALE_PATH
	if not ResourceLoader.exists(path):return false
	var packed:=load(path) as PackedScene
	if not packed:return false
	var candidate:=packed.instantiate() as Node3D
	turntable.add_child(candidate)
	var skeletons:=candidate.find_children("*","Skeleton3D",true,false)
	var meshes:=candidate.find_children("*","MeshInstance3D",true,false)
	if skeletons.size()!=1 or meshes.size()!=1:
		candidate.queue_free();return false
	var sk0:Skeleton3D=skeletons[0]
	var mi0:MeshInstance3D=meshes[0]
	var fit0:=Moves.fit(sk0)
	if fit0.idx.size()!=Moves.bones.size():
		candidate.queue_free();return false
	var candidate_soles:=collect_soles(mi0,sk0)
	if candidate_soles.foot_l.is_empty() or candidate_soles.foot_r.is_empty():
		candidate.queue_free();return false
	if is_instance_valid(avatar):avatar.queue_free()
	avatar=candidate;sk=sk0;mi=mi0;fit=fit0
	mi.extra_cull_margin=1.0
	pose=Moves.Pose.new()
	soles=candidate_soles
	grounded=false
	calibrate_relaxed_arms()
	pose_idle(0.0)
	return true

static func collect_soles(m:MeshInstance3D,s:Skeleton3D)->Dictionary:
	var arrays:=m.mesh.surface_get_arrays(0)
	var vv:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
	var ww:PackedFloat32Array=arrays[Mesh.ARRAY_WEIGHTS]
	var bb:PackedInt32Array=arrays[Mesh.ARRAY_BONES]
	var stride:=int(ww.size()/vv.size())
	var result:={"foot_l":[],"foot_r":[]}
	for i in vv.size():
		if vv[i].y>0.055:continue
		for j in stride:
			if ww[i*stride+j]<0.90:continue
			var bind:=bb[i*stride+j]
			var name:=m.skin.get_bind_name(bind)
			if name.is_empty():
				var bi:=m.skin.get_bind_bone(bind)
				if bi>=0:name=s.get_bone_name(bi)
			if result.has(name):result[name].append(vv[i])
	return result

func low_sole()->float:
	var y:=INF
	for n in soles:
		var b:=sk.find_bone(n)
		var p:=sk.get_bone_global_pose(b)*sk.get_bone_global_rest(b).affine_inverse()
		for v:Vector3 in soles[n]:y=minf(y,(p*v).y)
	return y+avatar.position.y

func arm_delta(bone_name:String,next_name:String,desired:Vector3,weight:float)->Quaternion:
	var a:=sk.get_bone_global_pose(sk.find_bone(bone_name)).origin
	var b:=sk.get_bone_global_pose(sk.find_bone(next_name)).origin
	var from:=(b-a).normalized()
	return Quaternion.IDENTITY.slerp(Quaternion(from,desired.normalized()),weight)

func apply_arm_delta(name:String,q:Quaternion)->void:
	for index in fit.kids[name]:
		pose.q[index]=q*pose.q[index]

func calibrate_relaxed_arms()->void:
	# Creator stance only. Fit a modest anatomical relaxation correction to
	# the authentic capture's bent combat arms. Joint lengths/feet/rig remain
	# unchanged; cache corrections so render ticks retain real upper-body motion.
	relaxed_arm_deltas.clear()
	pose.mix("idleA",IDLE_REFERENCE,1.0,Moves.full,false)
	pose.write(fit,sk,0.0);sk.force_update_all_bone_transforms()
	for side in ["_l","_r"]:
		var sign:=1.0 if side=="_l" else -1.0
		var n:String="upperarm"+side
		var q:=arm_delta(n,"lowerarm"+side,Vector3(sign*0.16,-0.98,0.015),0.46)
		relaxed_arm_deltas[n]=q;apply_arm_delta(n,q)
	pose.write(fit,sk,0.0);sk.force_update_all_bone_transforms()
	for side in ["_l","_r"]:
		var sign:=1.0 if side=="_l" else -1.0
		var n:String="lowerarm"+side
		var q:=arm_delta(n,"hand"+side,Vector3(sign*0.05,-0.99,0.12),0.70)
		relaxed_arm_deltas[n]=q;apply_arm_delta(n,q)

func pose_idle(dt:float)->void:
	if not is_instance_valid(sk):return
	# Preserve a real captured grounded stance at a single reference frame.
	# Only the upper-body mask is animated, so pelvis and both leg chains remain
	# anchored. Slow real idle variation + tiny anatomical breathing: no shape
	# interpolation or fake still-image pan.
	pose.mix("idleA",IDLE_REFERENCE,1.0,Moves.full,false)
	pose.mix("idleA",IDLE_REFERENCE+stage_time*15.0,0.25,idle_mask,false)
	var breath:=sin(stage_time*TAU/4.1)
	pose.swing(fit.kids["spine_02"],Vector3.RIGHT,0.011*breath)
	pose.swing(fit.kids["spine_03"],Vector3.RIGHT,0.010*breath)
	pose.swing(fit.kids["head"],Vector3.RIGHT,-0.008*breath)
	pose.swing(fit.kids["spine_01"],Vector3.FORWARD,0.012*sin(stage_time*0.82))
	for n in relaxed_arm_deltas:apply_arm_delta(n,relaxed_arm_deltas[n])
	pose.write(fit,sk,dt)
	sk.force_update_all_bone_transforms()
	# Sample actual sole geometry; correct only the static grounded pose.
	if not grounded:
		avatar.position.y=0.0
		avatar.position.y=-low_sole()
		grounded=true

func tick(dt:float)->void:
	stage_time+=dt
	yaw_target+=inspection_axis*dt*1.40
	turntable.rotation.y=lerp_angle(turntable.rotation.y,yaw_target,1.0-exp(-maxf(dt,0.0)*12.0))
	pose_idle(dt)
	for c in candles:
		var p:float=c.phase
		var f:=0.89+0.11*sin(stage_time*9.3+p)+0.055*sin(stage_time*17.1+p*1.7)
		c.pivot.scale=Vector3(1.0+0.05*sin(stage_time*6+p),f,1.0)
		c.pivot.rotation.z=0.08*sin(stage_time*7+p)
		if is_instance_valid(c.light):c.light.light_energy=1.25*f
	for i in ash_data.size():
		var d:=ash_data[i];var x:=d.x+0.14*sin(stage_time*0.31+d.w);var y:=fposmod(d.y+stage_time*(0.055+0.018*(i%5)),3.45)+0.10
		var z:=d.z+0.11*cos(stage_time*0.23+d.w)
		var radius:=0.006+0.003*(i%3)
		ash_positions[i]=Vector3(x,y,z)
		ash_mm.set_instance_transform(i,Transform3D(Basis().scaled(Vector3.ONE*radius),ash_positions[i]))

func _process(dt:float)->void:
	tick(minf(dt,0.08))

func controller_input(event: InputEvent, family: String) -> bool:
	if not is_instance_valid(ui):
		return false
	ui.set_controller_family(family)
	if event is InputEventJoypadMotion and event.axis == JOY_AXIS_RIGHT_X:
		inspection_axis = event.axis_value if absf(event.axis_value) > 0.18 else 0.0
		return true
	return navigation.handle(ui, event, func(): back_requested.emit())

func _input(event:InputEvent)->void:
	if not is_instance_valid(ui):return
	if event is InputEventScreenTouch:
		if event.pressed:
			if ui.touch_button(event.position):
				get_viewport().set_input_as_handled()
				return
			if ui.preview_bounds().has_point(event.position):
				drag_id=event.index;last_drag=event.position
				get_viewport().set_input_as_handled()
		elif event.index==drag_id:
			drag_id=-1;get_viewport().set_input_as_handled()
	elif event is InputEventScreenDrag and event.index==drag_id:
		yaw_target=wrapf(yaw_target+event.relative.x*0.012,-PI,PI)
		get_viewport().set_input_as_handled()
	elif event is InputEventJoypadButton or event is InputEventJoypadMotion:
		if controller_input(event, ControllerHotbar.family_for(Input.get_joy_name(event.device))):
			get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT:
		mouse_drag=event.pressed and ui.preview_bounds().has_point(event.position)
		if mouse_drag:get_viewport().set_input_as_handled()
	elif event is InputEventMouseMotion and mouse_drag:
		yaw_target=wrapf(yaw_target+event.relative.x*0.012,-PI,PI)
		get_viewport().set_input_as_handled()
