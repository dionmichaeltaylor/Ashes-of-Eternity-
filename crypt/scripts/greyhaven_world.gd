class_name GreyhavenWorld extends Node3D
## Native Greyhaven: original Packet 017 source architecture, converted to game-ready GLBs.
## Owner-approved building forms are unchanged; spacing adapted to native opening encounters.
## All level collisions and service points come from the same validated manifest as artwork.
const ROOT := "res://art/greyhaven/"
var env: Environment
var hub_points: Dictionary = {}
var review_points: Dictionary = {}
var room: Dictionary = {}
var material_cache: Dictionary = {}
var data: Dictionary = {}
var floor_material: ShaderMaterial
var occupation: Node3D
var liberated: Node3D
var fire_root: Node3D
var foliage: Array[MultiMeshInstance3D] = []
var sun: DirectionalLight3D
var landmark_lamps: Array[OmniLight3D] = []
var landmark_strengths: Array[Vector2] = []
var permanent_solids: Array = []
var structure_meshes: Array[MeshInstance3D] = []
var placed_structures: Array[Node3D] = []
var fortification_nodes: Array[Node3D] = []
var placement_by_asset: Dictionary = {}
var stage_placement_by_asset: Dictionary = {}
var occlusion_meshes: Array[MeshInstance3D] = []
var occlusion_values: Dictionary = {}
var occlusion_targets: Dictionary = {}
var fade_materials: Dictionary = {}
var fade_interval := 0.0
var is_liberated := false
var recovery_specs: Dictionary = {}
# Material-only R6 review. QA can request the exact retained R4 shader/material route.
var premium_pbr := not OS.get_cmdline_user_args().has("--pbr-baseline")
# Owner-reviewed R7 architectural style. QA can still load exact R6.1 art in matched views.
var architecture_r7 := premium_pbr and not OS.get_cmdline_user_args().has("--architecture-baseline")
var ground_art_requested := not OS.get_cmdline_user_args().has("--ground-art-baseline")
var ground_art_enabled:=false
var surface_relief_active:=false
var relief:GreyhavenRelief
var recovery_dressing: Array[Node3D] = []
var lived_in: GreyhavenLivedInDressing
var lived_in_collision_count := 0
var dense_street := architecture_r7 and not OS.get_cmdline_user_args().has("--dense-baseline")
var dense_collision_count := 0
var dense_overlay: Dictionary = {}
var dense_lamps: Array[OmniLight3D] = []
var cohesion_enabled := not OS.get_cmdline_user_args().has("--cohesion-baseline")
var cohesion_r91_enabled := not OS.get_cmdline_user_args().has("--cohesion-r91-baseline")
# Review-only R3; --lighting-r2, --lighting-r1 and --lighting-baseline retain the exact prior profiles.
var lighting_review_requested := not OS.get_cmdline_user_args().has("--lighting-baseline")
var lighting_r2_requested := not OS.get_cmdline_user_args().has("--lighting-r1")
var lighting_r3_requested := not OS.get_cmdline_user_args().has("--lighting-r2")
var lighting_review_active := false
var lighting_r2_active := false
var lighting_r3_active := false
var cutaway_drivers: Dictionary = {}
var cohesion_active := false
var cohesion_overlay: Dictionary = {}
var cohesion_prop_count := 0
var cohesion_door: Node3D
var cohesion_window: Node3D
var cohesion_window_material: StandardMaterial3D

func build(_game: Node3D) -> Dictionary:
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(ROOT + "greyhaven.json"))
	assert(parsed is Dictionary, "Invalid authored Greyhaven asset manifest")
	if not parsed is Dictionary:
		push_error("Greyhaven resource manifest missing or invalid")
		return {"bounds": [-42.0, -50.0, 42.0, 44.0], "solid": []}
	data = parsed
	if dense_street and architecture_r7:
		_apply_dense_overlay()
		if cohesion_enabled:
			_apply_cohesion_overlay()
	var recovery: Variant = JSON.parse_string(FileAccess.get_file_as_string(ROOT + "recovery/recovery.json"))
	if recovery is Dictionary:
		recovery_specs = recovery
	else:
		push_error("Greyhaven recovery presentation manifest invalid")
	for name in data["hub_points"]:
		var p: Array = data["hub_points"][name]
		hub_points[name] = Vector3(p[0], p[1], p[2])
	for name in data.get("review_points", {}):
		var p: Array = data["review_points"][name]
		review_points[name] = Vector3(p[0], p[1], p[2])
	permanent_solids = data["solid"].duplicate(true)
	room = {"bounds": data["bounds"], "solid": permanent_solids.duplicate(true)}
	lighting_review_active = architecture_r7 and lighting_review_requested
	lighting_r2_active = lighting_review_active and lighting_r2_requested
	lighting_r3_active = lighting_r2_active and lighting_r3_requested
	_create_environment()
	_create_ground()
	# Original GLB vertices and material cache are shared. The same placement
	# record supplies the scene transform and authoritative collision footprint.
	var town: Dictionary = data.get("town_r4", {})
	for item in town.get("homes", []) + town.get("props", []):
		var key := String(item.asset)
		if not placement_by_asset.has(key):
			placement_by_asset[key] = []
		placement_by_asset[key].append(item)
	for item in town.get("stage_moves", []):
		stage_placement_by_asset[String(item.asset)] = [item]
	var fort: Dictionary = data.get("town_r5", {})
	var fort_assets: Array = fort.get("module_triangles", {}).keys()
	for asset in data["assets"]:
		if asset in ["occupation", "liberated"] or asset in fort_assets or asset in data.get("foliage_kits", ["foliage"]):
			continue
		var entries: Array = placement_by_asset.get(asset, [])
		# A clone-only record does not remove the original permanent decoration.
		if entries.is_empty() or not entries.any(func(q): return String(q.id) == asset):
			_build_asset(String(asset))
		for item in entries:
			var root := _build_asset(String(asset), String(item.id))
			if is_instance_valid(root):
				root.transform = _placement_transform(item)
				placed_structures.append(root)
	# Shared authored curtain modules, towers and actual overhead gate arch.
	# Source dimensions were verified; only length is mildly adjusted to close
	# exact collision joins between tower footprints. No generated runtime boxes.
	for item in fort.get("fortifications", []):
		var section := _build_asset(String(item.asset),String(item.id),null,true)
		if is_instance_valid(section):
			var basis := Basis(Vector3.UP,deg_to_rad(float(item.yaw_deg))) * Basis.from_scale(Vector3(float(item.scale_x),1,1))
			section.transform = Transform3D(basis,Vector3(item.at[0],0,item.at[1]))
			fortification_nodes.append(section)
	occupation = _build_asset("occupation")
	liberated = _build_asset("liberated")
	_relocate_stage_dress(occupation)
	_relocate_stage_dress(liberated)
	# Burning cart shortcuts are physically solid only during occupation;
	# their actual meshes and flames disappear together on liberation.
	for item in town.get("blockers", []):
		var blocker := _build_asset(String(item.asset), String(item.id), occupation)
		if is_instance_valid(blocker):
			blocker.transform = _placement_transform(item)
	_build_foliage()
	# Independent authored yard art hook before existing occlusion initialization.
	if not OS.get_cmdline_user_args().has("--lived-in-baseline"):
		lived_in=GreyhavenLivedInDressing.new()
		lived_in.name="Greyhaven household gardens"
		add_child(lived_in)
		if lived_in.build(self):
			lived_in_collision_count=lived_in.collision_count
		else:
			push_error("Greyhaven lived-in source failed its build gate")
	_build_fires()
	_build_landmark_lights()
	_build_dense_lamps()
	_build_cohesion_door()
	for mi in structure_meshes:
		if is_instance_valid(mi) and (mi.get_aabb().size.y > 2.0 or (cohesion_active and cohesion_r91_enabled and mi.has_meta("cutaway_owner_id"))):
			var original: Array[Material] = []
			for i in mi.mesh.get_surface_count():
				original.append(mi.get_surface_override_material(i))
			mi.set_meta("opaque_materials", original)
			mi.set_meta("opaque_shadow", mi.cast_shadow)
			occlusion_meshes.append(mi)
	if cohesion_active and cohesion_r91_enabled:
		_link_house_cutaways()
	set_liberated(false)
	return room

## Art overlay is intentionally separate from the authoritative R7 layout. Same records drive actual meshes and physical solids; original 0.3.5/R7 data remains available.
func _apply_dense_overlay() -> void:
	var spec: Variant = JSON.parse_string(FileAccess.get_file_as_string(ROOT + "dense_r8/dense_street.json"))
	assert(spec is Dictionary and spec.get("schema",0)==1 and spec.new_homes.size()==spec.new_solids.size(),"Invalid dense street review overlay")
	if not spec is Dictionary or spec.get("schema",0)!=1:
		dense_street=false
		return
	dense_overlay=spec
	var town:Dictionary=data.town_r4
	for item in spec.moves:
		var matched:=false
		for record in town.homes + town.props + town.stage_moves:
			if String(record.id)==String(item.id):
				assert(record.at==item.from,"Dense review move source drift")
				record.at=item.at
				matched=true
		assert(matched,"Dense review move missing visual source")
		var rects:Array=data.occupation_solids if item.phase=="occupied" else data.solid
		var physical:=false
		for record in rects:
			if String(record.label)==String(item.id):
				record.x=item.at[0];record.z=item.at[1];physical=true
		assert(physical,"Dense review move missing collider")
	for i in spec.new_homes.size():
		var p:Dictionary=spec.new_homes[i];var c:Dictionary=spec.new_solids[i]
		assert(p.id==c.label and p.at==[c.x,c.z],"Dense review visual/collider mismatch")
		town.homes.append(p);data.solid.append(c);dense_collision_count+=1
	assert(dense_collision_count==int(spec.added_colliders))
	data.town_r7_architecture.mask=spec.contact_mask
	# Do not retain grass, twigs or small stones inside a newly occupied structure footprint.
	# Original colliding trees are not removed (static audit ensures none intersects a new house).
	var boxes:Array=spec.new_solids.duplicate(true)
	for record in data.solid:
		if record.label in ["homeb","homed"]:boxes.append(record)
	var kept:Array=[]
	for q in data.scatter:
		var clear:=true
		if not String(q[0]).begins_with("Tree"):
			for box in boxes:
				if absf(float(q[1])-float(box.x))<float(box.w)*.5+.10 and absf(float(q[2])-float(box.z))<float(box.d)*.5+.10:
					clear=false;break
		if clear:kept.append(q)
	data.scatter=kept;data.scatter_count=kept.size()

## Optional R9 source overlay; keeps R8 and original source manifests entirely intact.
func _apply_cohesion_overlay() -> void:
	var spec:Variant=JSON.parse_string(FileAccess.get_file_as_string(ROOT+"cohesion_r9/town_cohesion.json"))
	assert(spec is Dictionary and spec.get("schema",0)==1,"Invalid town cohesion review overlay")
	if not spec is Dictionary or spec.get("schema",0)!=1:return
	cohesion_overlay=spec;cohesion_active=true
	var town:Dictionary=data.town_r4
	for item in spec.moves:
		var found:=false
		for record in town.props:
			if record.id==item.id:assert(record.at==item.from,"Cohesion source move changed");record.at=item.at;found=true
		assert(found,"Cohesion visual move missing")
		var collider:=false
		for record in data.solid:
			if record.label==item.id:record.x=item.at[0];record.z=item.at[1];collider=true
		assert(collider,"Cohesion move solid missing")
	var placements:Array=spec.new_homes+spec.new_props
	assert(placements.size()==spec.new_solids.size())
	for i in placements.size():
		var p:Dictionary=placements[i];var c:Dictionary=spec.new_solids[i]
		assert(p.id==c.label and p.at==[c.x,c.z],"Cohesion visual/collider source mismatch")
		if i<spec.new_homes.size():town.homes.append(p)
		else:town.props.append(p);cohesion_prop_count+=1
		data.solid.append(c);dense_collision_count+=1
	dense_overlay.asset_overrides.merge(spec.asset_overrides,true)
	data.town_r7_architecture.asset_variants.merge(spec.asset_variants,true)
	if cohesion_r91_enabled:
		data.town_r7_architecture.asset_variants["smithy"]="cohesion_r91/smithy_roof_r91"
	dense_overlay.sconce_lights.append_array(spec.sconce_lights)
	data.town_r7_architecture.mask=spec.contact_mask
	var kept:Array=[]
	for q in data.scatter:
		var clear:=true
		if not String(q[0]).begins_with("Tree"):
			for box in spec.new_solids:
				if absf(float(q[1])-float(box.x))<float(box.w)*.5+.10 and absf(float(q[2])-float(box.z))<float(box.d)*.5+.10:clear=false;break
		if clear:kept.append(q)
	data.scatter=kept;data.scatter_count=kept.size()

## One actual high-to-low sculpt/baked door, aligned to the existing HomeA leaf.
## Import preserves baked atlas and does not route through named generic project PBR.
func _build_cohesion_door() -> void:
	if not cohesion_active:return
	var spec:Dictionary=cohesion_overlay.fitted_door
	var house:=get_node_or_null(NodePath(String(spec.building))) as Node3D
	assert(is_instance_valid(house),"Fitted doorway parent missing")
	var packed:=load(ROOT+String(spec.asset)) as PackedScene
	assert(packed!=null,"Baked doorway import missing")
	cohesion_door=packed.instantiate() as Node3D;cohesion_door.name="Sculpted arched gate-quarter entrance";house.add_child(cohesion_door)
	cohesion_door.position=Vector3(spec.native_position[0],spec.native_position[1],spec.native_position[2]);cohesion_door.scale=Vector3.ONE*float(spec.scale)
	for mi in _mesh_instances(cohesion_door):
		if cohesion_r91_enabled:mi.set_meta("cutaway_owner_id",String(spec.building))
		for i in mi.mesh.get_surface_count():
			var material:Material=mi.mesh.surface_get_material(i)
			assert(material is StandardMaterial3D,"Baked doorway must preserve actual PBR material")
			mi.set_surface_override_material(i,material)
		mi.lod_bias=1.0;mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON;mi.visibility_range_end=54.0;mi.visibility_range_end_margin=5.0;structure_meshes.append(mi)

	# One matching sculpt-baked Gothic window on the same approved measured facade.
	var win_spec:Dictionary=cohesion_overlay.fitted_window
	var win_packed:=load(ROOT+String(win_spec.asset)) as PackedScene
	assert(win_packed!=null,"Baked Gothic window import missing")
	cohesion_window=win_packed.instantiate() as Node3D;cohesion_window.name="Sculpted leaded Gothic window";house.add_child(cohesion_window)
	cohesion_window.position=Vector3(win_spec.native_position[0],win_spec.native_position[1],win_spec.native_position[2]);cohesion_window.scale=Vector3.ONE*float(win_spec.scale)
	for mi in _mesh_instances(cohesion_window):
		if cohesion_r91_enabled:mi.set_meta("cutaway_owner_id",String(win_spec.building))
		for i in mi.mesh.get_surface_count():
			cohesion_window_material=mi.mesh.surface_get_material(i).duplicate() as StandardMaterial3D
			assert(cohesion_window_material!=null and cohesion_window_material.emission_texture!=null,"Actual baked glass emission preserved")
			mi.set_surface_override_material(i,cohesion_window_material)
		mi.lod_bias=1.0;mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON;mi.visibility_range_end=54.0;mi.visibility_range_end_margin=5.0;structure_meshes.append(mi)

func _build_dense_lamps() -> void:
	if not dense_street or dense_overlay.is_empty():return
	# Two visible, actually modeled wall-mounted lanterns have bounded, unshadowed practical pools in recovery.
	# No light for every window/house; all others use the existing shared phased emission material.
	for record in dense_overlay.get("sconce_lights",[]):
		var lamp:=OmniLight3D.new()
		lamp.name=String(record.id);lamp.light_color=Color(1.0,.57,.27) if lighting_review_active else Color(.99,.53,.21);lamp.omni_range=float(record.range);lamp.omni_attenuation=1.65;lamp.shadow_enabled=false;lamp.light_energy=0.0
		add_child(lamp);lamp.position=Vector3(record.at[0],record.at[1],record.at[2]);lamp.set_meta("recovery_energy",float(record.liberated_energy)*(1.25 if lighting_review_active else 1.0));dense_lamps.append(lamp)

func _create_environment() -> void:
	sun = DirectionalLight3D.new()
	sun.name = "Muted overhead dusk light"
	sun.light_color = Color(0.78, 0.85, 0.97)
	sun.light_energy = 1.82
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 46.0
	sun.shadow_bias = 0.045
	sun.shadow_normal_bias = 1.0
	sun.shadow_blur = 1.1
	add_child(sun)
	sun.look_at_from_position(Vector3(-5.2, 8.5, 4.2) if architecture_r7 else Vector3(-2.3, 9.7, 3.3), Vector3.ZERO)
	var we := WorldEnvironment.new()
	we.name = "Greyhaven dusk environment"
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.04, 0.055, 0.071)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.64, 0.70, 0.79)
	env.ambient_light_energy = 0.46
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.15
	env.tonemap_white = 5.0
	env.glow_enabled = true
	env.glow_intensity = 0.45
	env.glow_strength = 0.65
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.35
	env.fog_enabled = true
	env.fog_light_color = Color(0.067, 0.089, 0.117)
	env.fog_light_energy = 0.48
	env.fog_density = 0.0059
	env.fog_sky_affect = 0.20
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.91
	env.adjustment_contrast = 1.02
	if architecture_r7:
		# More directional moonlight, but retain combat contrast/readability rather than dimming everything.
		env.ambient_light_color = Color(.57,.64,.75)
		env.tonemap_exposure = 1.12
	if lighting_review_active:
		# Supported Mobile features only: no SSAO/SSIL, SSR, or volumetric fog.
		# The fill is indirect-sky ambience, not an extra shadow-casting light.
		# A/B preserves camera, source PBR maps and existing 1.12 exposure.
		sun.name = "Greyhaven cool moon key"
		sun.light_color = Color(.69,.79,1.0)
		sun.look_at_from_position(Vector3(-4.8,10.5,4.0),Vector3.ZERO)
		sun.shadow_blur=1.35
		env.ambient_light_color=Color(.69,.75,.88)
		env.tonemap_mode=Environment.TONE_MAPPER_ACES
		env.tonemap_white=5.0
		env.adjustment_saturation=.90
		env.adjustment_contrast=1.0
		env.glow_intensity=.34
		env.glow_strength=.48
		env.glow_hdr_threshold=1.75
		env.glow_bloom=0.0
		env.fog_light_color=Color(.12,.15,.20)
		env.fog_light_energy=.52
		env.fog_height=.25
		env.fog_height_density=.018
		env.fog_sky_affect=.12
	if lighting_r2_active:
		# Match retained R9.1 camera/key direction and AgX response rather than
		# doubling blue wet stone with a colder key and harsher ACES shoulder.
		sun.name = "Greyhaven neutral dusk key"
		sun.light_color=Color(.91,.90,.87)
		sun.look_at_from_position(Vector3(-5.2,8.5,4.2),Vector3.ZERO)
		sun.shadow_blur=1.22
		env.ambient_light_color=Color(.76,.78,.81)
		env.tonemap_mode=Environment.TONE_MAPPER_AGX
		env.adjustment_saturation=.93
		env.adjustment_contrast=1.01
		env.glow_intensity=.38
		env.glow_strength=.54
		env.glow_hdr_threshold=1.55
		env.fog_light_color=Color(.095,.108,.125)
		env.fog_light_energy=.49
		env.fog_height_density=.010
	if lighting_r3_active:
		# Keep recovered R2 roof brightness and AgX, but remove sepia from the key.
		# Warmth remains localized to the existing practicals.
		sun.name = "Greyhaven R3 neutral-cool dusk key"
		sun.light_color=Color(.90,.91,.92)
	we.environment = env
	add_child(we)

func _create_ground(force_old_art:bool=false) -> void:
	# Theatre of combat is flat: microdetail belongs to texture/normal, never navigation obstacles.
	var terrain := PlaneMesh.new()
	terrain.size = Vector2(86.0, 96.0)
	var floor_mesh := MeshInstance3D.new()
	floor_mesh.name = "Ground"
	floor_mesh.mesh = terrain
	floor_mesh.position = Vector3(0.0, -0.045, -3.0)
	floor_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	floor_material = ShaderMaterial.new()
	floor_material.shader = load("res://shaders/greyhaven_ground_r7_review.gdshader" if architecture_r7 else ("res://shaders/greyhaven_ground_r6.gdshader" if premium_pbr else "res://shaders/greyhaven_ground.gdshader"))
	var ground_maps := [
		["mud_ar", ROOT + "terrain_r3/Mud_Clay_Gravel_AR.webp"],
		["mud_n", ROOT + "terrain_r3/Mud_Clay_Gravel_N.webp"],
		["scrub_ar", ROOT + "terrain_r3/Scrub_Moss_Soil_AR.webp"],
		["scrub_n", ROOT + "terrain_r3/Scrub_Moss_Soil_N.webp"],
		["setts_ar", ROOT + "town_r4/Cobblestone_AR.webp"],
		["setts_n", ROOT + "town_r4/Cobblestone_N.webp"],
		["street_mask", ROOT + "town_r4/TownStreetMask.png"],
		["noise_tex", "res://art/noise.png"]
	]
	if premium_pbr:
		ground_maps = [
			["mud_ar", ROOT + "town_r6/StonyDirt_AR.webp"],
			["mud_n", ROOT + "town_r6/StonyDirt_N.webp"],
			["scrub_ar", ROOT + "town_r6/SparseGround_AR.webp"],
			["scrub_n", ROOT + "town_r6/SparseGround_N.webp"],
			["setts_ar", ROOT + "town_r6/IrregularSetts_AR.webp"],
			["setts_n", ROOT + "town_r6/IrregularSetts_N.webp"],
			["street_mask", ROOT + (String(data.get("town_r7_architecture", {}).get("mask", "town_r4/TownStreetMask.png")) if architecture_r7 else "town_r4/TownStreetMask.png")],
			["noise_tex", "res://art/noise.png"]
		]
	for pair in ground_maps:
		floor_material.set_shader_parameter(pair[0], load(pair[1]))
	# Isolated art capability, keeping the existing street mask parameter (R7
	# and later dense-district placement can supply their own authoritative mask).
	ground_art_enabled=premium_pbr and ground_art_requested and not force_old_art and not OS.get_cmdline_user_args().has("--lived-in-baseline")
	if ground_art_enabled:
		floor_material.shader=load("res://shaders/greyhaven_ground_art.gdshader")
		for pair in ground_maps:floor_material.set_shader_parameter(pair[0],load(pair[1]))
		var folder:=ROOT+"ground_art/"
		for pair in [["mud_ar","DampEarth_AR.webp"],["mud_n","DampEarth_N.webp"],["setts_ar","WeatheredCobble_AR.webp"],["setts_n","WeatheredCobble_N.webp"],["litter_ar","MossLitter_AR.webp"],["litter_n","MossLitter_N.webp"],["cobble_height_ao","CobbleHeightAO.png"]]:
			floor_material.set_shader_parameter(pair[0],load(folder+pair[1]))
		# R9/R8 mask overrides the original R7 R/G/B texture before shader assignment.
		floor_material.set_shader_parameter("architecture_contact",1.0 if architecture_r7 else 0.0)
		# Existing authored contact footprint mask and scan AO, no additional sampler.
		floor_material.set_shader_parameter("contact_darkness",.23 if lighting_r2_active else (.27 if lighting_review_active else .18))
		floor_material.set_shader_parameter("ground_style_r2",1.0 if lighting_r2_active else 0.0)
		floor_material.set_shader_parameter("ground_style_r3",1.0 if lighting_r3_active else 0.0)
		var context_name := "GroundContext" if cohesion_active else ("GroundContextR8" if dense_collision_count>0 else "GroundContextPreDense")
		if OS.get_cmdline_user_args().has("--central-garden-baseline"):context_name+="NoCentral"
		floor_material.set_shader_parameter("ground_context",load(folder+context_name+".png"))
	surface_relief_active=ground_art_enabled and lighting_r3_active and cohesion_active and cohesion_r91_enabled and not OS.get_cmdline_user_args().has("--surface-relief-baseline")
	if surface_relief_active:
		# Same bounded Mobile sampler budget; use matching R2 benchmark sources.
		var folder:=ROOT+"surface_relief/"
		for pair in [["mud_ar","Mud_AR.webp"],["mud_n","Mud_N.webp"],["scrub_ar","Grass_AR.webp"],["scrub_n","Grass_N.webp"],["setts_ar","Stone_AR.webp"],["setts_n","Stone_N.webp"],["litter_ar","MossStone_AR.webp"],["litter_n","MossStone_N.webp"],["cobble_height_ao","StoneHeightAO.png"]]:
			floor_material.set_shader_parameter(pair[0],load(folder+pair[1]))
		floor_material.set_shader_parameter("surface_relief_style",1.0)
		relief=GreyhavenRelief.new()
		relief.prepare(data,floor_material.get_shader_parameter("street_mask"))
		# Ground root preserved for existing tooling; one opaque chunk pass.
		var terrain_root:=Node3D.new();terrain_root.name="Ground";add_child(terrain_root)
		relief.build_chunks(terrain_root,floor_material)
		if not OS.get_cmdline_user_args().has("--paving-baseline"):
			preload("res://scripts/greyhaven_paving.gd").new().build(terrain_root, relief, _surface_material("GH_Slate"))
		floor_mesh.free()
		for key in hub_points:hub_points[key].y=ground_height(hub_points[key].x,hub_points[key].z)
		for key in review_points:review_points[key].y=ground_height(review_points[key].x,review_points[key].z)
	else:
		floor_mesh.material_override = floor_material
		add_child(floor_mesh)

func ground_height(x:float,z:float)->float:
	return relief.height(x,z) if surface_relief_active and relief!=null else 0.0

func _surface_material(source_name: String) -> StandardMaterial3D:
	var name_key: String = source_name
	if not data["material"].has(name_key):
		# glTF import names can acquire a numeric suffix after duplicate slots; match the exact
		# known name before its suffix, never invent or substitute a visual.
		for m in data["material"]:
			if name_key.begins_with(String(m) + "."):
				name_key = m
				break
	if material_cache.has(name_key):
		return material_cache[name_key]
	var mat := StandardMaterial3D.new()
	mat.resource_name = name_key
	mat.vertex_color_use_as_albedo = true
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	var d: Dictionary = data["material"].get(name_key, {})
	if d.is_empty():
		push_error("Unknown authored Greyhaven material slot: " + source_name)
		mat.albedo_color = Color(0.45, 0.30, 0.20)
		return mat
	mat.roughness = float(d["roughness"])
	mat.metallic = float(d["metallic"])
	var key = d["texture"]
	var selected: Dictionary = data.get("town_r4", {}).get("material_slots", {}).get(name_key, {})
	var material_folder := "town_r4/"
	if premium_pbr:
		var new_slots: Dictionary = data.get("town_r6", {}).get("material_slots", {})
		if new_slots.has(name_key):
			selected = new_slots[name_key]
			material_folder = "town_r6/"
	if cohesion_active and name_key=="GH_Plaster":
		selected={"stem":"HistoricLimeWall","scale":.5,"normal_strength":.83}
		material_folder="cohesion_r9/"
	if not selected.is_empty():
		# UV density was audited at roughly one UV unit per metre on these
		# original modeled stone/slate/board surfaces. Scale each physical map
		# independently; no blanket replacement of every authored material.
		var stem := ROOT + material_folder + String(selected.stem)
		mat.albedo_texture = load(stem + "_A.jpg")
		mat.normal_texture = load(stem + "_N.webp")
		mat.roughness_texture = load(stem + "_ORM.webp")
		mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
		mat.roughness = 1.0
		mat.ao_enabled = true
		mat.ao_texture = mat.roughness_texture
		mat.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
		mat.normal_enabled = true
		mat.normal_scale = float(selected.normal_strength)
		if material_folder == "town_r6/" and name_key in ["GH_Slate", "GH_Board", "GH_Timber", "GH_Shake", "GH_Willow"]:
			# R6 native material lab exposed glossy plastic highlights, so matte dry timber/slate only.
			mat.metallic_specular = .29
		mat.uv1_scale = Vector3.ONE * float(selected.scale)
	elif key != null:
		if key == "rock":
			mat.albedo_texture = load("res://art/rock.webp")
			mat.normal_texture = load("res://art/rock_n.webp")
		else:
			mat.albedo_texture = load(ROOT + "textures/" + String(key) + "_BaseColor.png")
			mat.normal_texture = load(ROOT + "textures/" + String(key) + "_NormalGL.png")
			mat.roughness_texture = load(ROOT + "textures/" + String(key) + "_ORM.png")
			mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
			mat.roughness = 1.0
		mat.normal_enabled = true
		mat.normal_scale = float(d["normal_strength"])
	var e = d["emission"]
	if e is Array:
		mat.emission_enabled = true
		mat.emission = Color(e[0], e[1], e[2])
		mat.emission_energy_multiplier = float(e[3])
	if architecture_r7 and name_key == "GH_Pane":
		# Actual pane geometry/mullions remain; subtle mottled amber obscured glass.
		mat.emission = Color(.85,.53,.20)
		mat.emission_energy_multiplier = .85
		mat.emission_texture = load(ROOT + String(data.get("town_r7_architecture", {}).get("glass", "architecture_r7/ObscuredGlassEmission.png")))
		mat.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
		mat.albedo_color = Color(.86,.66,.44)
	elif architecture_r7 and name_key == "GH_Glow":
		mat.emission_energy_multiplier = 1.25
	if name_key in ["GH_Grass", "GH_Fern", "GH_Herb", "GH_Leaf", "GH_Canvas", "GH_Red", "GH_Cloth", "GH_FieldGrass", "GH_DryGrass", "GH_LeafLitter"]:
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	if name_key in ["GH_Grass", "GH_Fern"]:
		mat.albedo_color = Color(0.89, 0.91, 0.83)
	material_cache[name_key] = mat
	return mat

func _mesh_instances(root: Node) -> Array[MeshInstance3D]:
	var found: Array[MeshInstance3D] = []
	if root is MeshInstance3D:
		found.append(root)
	for child in root.find_children("*", "MeshInstance3D", true, false):
		found.append(child as MeshInstance3D)
	return found

## The fortress kit's recessed mortar/cap GH_Soot surface is not
## the original black soot dressing. Preserve its dedicated authored dark
## base colour and add the same real stone maps; otherwise overriding the
## glTF material discards its baseColorFactor and exposes a white core.
func _fortress_mortar(_source: StandardMaterial3D) -> StandardMaterial3D:
	if not material_cache.has("GH_FortressMortar"):
		var mat := _surface_material("GH_Stone").duplicate() as StandardMaterial3D
		mat.resource_name = "GH_FortressMortar"
		# Slightly warm grey, deliberately not black polished concrete.
		mat.albedo_color = Color(.49,.47,.43)
		mat.normal_scale = .38
		mat.uv1_scale = Vector3.ONE * .65
		mat.roughness = 1.0
		material_cache["GH_FortressMortar"] = mat
	return material_cache["GH_FortressMortar"]

func _apply_mesh_materials(mi: MeshInstance3D, fortress := false) -> void:
	for i in mi.mesh.get_surface_count():
		var src: Material = mi.mesh.surface_get_material(i)
		if src == null:
			push_error("Missing original material on %s surface %d" % [mi.name, i])
			continue
		if fortress and src.resource_name.begins_with("GH_Soot") and src is StandardMaterial3D:
			mi.set_surface_override_material(i, _fortress_mortar(src))
		else:
			mi.set_surface_override_material(i, _surface_material(src.resource_name))

func _placement_transform(item: Dictionary) -> Transform3D:
	var source := Vector3(item.from[0], 0.0, item.from[1])
	var target := Vector3(item.at[0], 0.0, item.at[1])
	var basis := Basis(Vector3.UP, deg_to_rad(float(item.yaw_deg))).scaled(Vector3.ONE * float(item.scale))
	return Transform3D(basis, target - basis * source)

func _build_asset(asset: String, id := "", parent: Node3D = null, fortress := false) -> Node3D:
	# Only routing the visual asset; source IDs and exact placement/collision manifest remain authoritative.
	var variant := asset
	if architecture_r7:
		var variants: Dictionary = data.get("town_r7_architecture", {}).get("asset_variants", {})
		variant = String(variants.get(asset, asset))
		if dense_street and not dense_overlay.is_empty():
			variant=String(dense_overlay.asset_overrides.get(id,variant))
	var packed: PackedScene = load(ROOT + variant + ".glb")
	if packed == null:
		push_error("Missing authored Greyhaven model: " + asset)
		return null
	var root := packed.instantiate() as Node3D
	root.name = asset if id.is_empty() else id
	root.set_meta("architecture_source_asset", asset)
	root.set_meta("architecture_variant_asset", variant)
	if is_instance_valid(parent):
		parent.add_child(root)
	else:
		add_child(root)
	for mi in _mesh_instances(root):
		if asset == "well" and surface_relief_active and not OS.get_cmdline_user_args().has("--paving-baseline"):
			# The bucket frame can obscure the Vessel. Its low masonry and water
			# never reach the camera target and must still mark the solid.
			mi.set_meta("well_rim", true)
		_apply_mesh_materials(mi, fortress)
		mi.lod_bias = 1.0
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		mi.visibility_range_end = 54.0
		mi.visibility_range_end_margin = 5.0
		structure_meshes.append(mi)
	return root

func _relocate_stage_dress(stage_root: Node3D) -> void:
	if not is_instance_valid(stage_root):
		return
	# Stage-specific window boards, recovered props etc are real authored
	# mesh nodes. Move them with their primary structure and duplicate only
	# the matching source dressing for that structure's extra placements.
	for mi in _mesh_instances(stage_root):
		var label := String(mi.name).trim_prefix("Taken_").trim_prefix("Back_")
		if label == "CottageTaken":
			label = "Cottage"
		var entries: Array = stage_placement_by_asset.get(label.to_lower(), placement_by_asset.get(label.to_lower(), []))
		if entries.is_empty():
			continue
		var original_transform := stage_root.global_transform.affine_inverse() * mi.global_transform
		for i in entries.size():
			var child := mi if i == 0 else mi.duplicate(0) as MeshInstance3D
			if i > 0:
				child.name = String(mi.name) + "_" + String(entries[i].id)
				stage_root.add_child(child)
				structure_meshes.append(child)
			elif child.get_parent() != stage_root:
				child.reparent(stage_root)
			child.transform = _placement_transform(entries[i]) * original_transform
			if cohesion_active and cohesion_r91_enabled and label.to_lower() in ["homea","homeb","homec","homed","homee","cottage"]:
				child.set_meta("cutaway_owner_id",String(entries[i].id))

func _build_foliage() -> void:
	# Two authored kits, shared named PBR materials; all new low cover is noncolliding.
	var models: Dictionary = {}
	var valid := ["TreeA","TreeB","TreeC","GrassA","GrassB","GrassC","Fern","StoneA","StoneB","StoneC","Twigs","FieldGrassMat","DryWeedPatch","LeafLitter"]
	for kit_name in data.get("foliage_kits", ["foliage"]):
		var packed: PackedScene = load(ROOT + String(kit_name) + ".glb")
		if packed == null:
			push_error("Missing authored Greyhaven vegetation kit: " + String(kit_name))
			continue
		var kit := packed.instantiate() as Node3D
		for mi in _mesh_instances(kit):
			var mesh := mi.mesh.duplicate() as ArrayMesh
			if mesh == null:
				continue
			for i in mesh.get_surface_count():
				var src := mesh.surface_get_material(i)
				if src:
					mesh.surface_set_material(i, _surface_material(src.resource_name))
			var name_key := String(mi.name)
			if not name_key in valid:
				name_key = String(mi.mesh.resource_name).get_slice(".", 0)
			models[name_key] = mesh
		kit.free()
	# Replace low procedural blades/pebbles with compact, source-faithful
	# UV-mapped CC0 models used in the approved offline lookdev. Preserve the
	# authored scatter layout, physical scale and actual material channels.
	if surface_relief_active:
		var packed:=load(ROOT+"surface_relief/real_verge_kit.glb") as PackedScene
		if packed:
			var kit:=packed.instantiate()
			for mi in _mesh_instances(kit):
				var key:=String(mi.name)
				if key in ["GrassA","GrassB","GrassC","Fern","StoneA","StoneB","StoneC"]:
					var mesh:=mi.mesh.duplicate() as ArrayMesh
					for i in mesh.get_surface_count():
						var mat:=mesh.surface_get_material(i).duplicate() as StandardMaterial3D
						if mat:
							mat.metallic=0.0;mat.metallic_specular=.24
							mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
							if key.begins_with("Grass") or key=="Fern":
								# Actual source base textures have RGB/no alpha; leaves are
								# true mesh shapes, so do not route through translucent overdraw.
								mat.cull_mode=BaseMaterial3D.CULL_DISABLED
								mat.transparency=BaseMaterial3D.TRANSPARENCY_DISABLED
							mesh.surface_set_material(i,mat)
					models[key]=mesh
			kit.free()
	# Batch by model and 24m sector to avoid drawing distant grass across the entire level.
	var groups: Dictionary = {}
	for item in data.get("scatter", []):
		var p: Array = item
		var pos := Vector3(p[1], ground_height(p[1],p[2]), p[2])
		var key := String(p[0])
		var gx := floori(pos.x / 24.0)
		var gz := floori(pos.z / 24.0)
		var origin := Vector3(gx * 24 + 12, 0, gz * 24 + 12)
		var bucket := key + ":%d:%d" % [gx, gz]
		if not groups.has(bucket):
			groups[bucket] = {"mesh": key, "positions": [], "origin": origin}
		groups[bucket]["positions"].append(Transform3D(Basis(Vector3.UP, p[4]).scaled(Vector3.ONE * float(p[3])), pos - origin))
		if key.begins_with("Tree"):
			permanent_solids.append({"k": "c", "x": pos.x, "z": pos.z, "r": float(p[3]) * 0.32})
	for group in groups.values():
		var model_key := String(group["mesh"])
		if not models.has(model_key):
			push_error("Missing foliage kit source mesh: " + model_key)
			continue
		var entries: Array = group["positions"]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = models[model_key]
		mm.instance_count = entries.size()
		for i in entries.size():
			mm.set_instance_transform(i, entries[i])
		var inst := MultiMeshInstance3D.new()
		inst.name = "Greyhaven_" + model_key
		inst.multimesh = mm
		if surface_relief_active:
			# Keep the exact submitted records for headless validation; the dummy
			# renderer does not support reading actual MultiMesh transforms back.
			var source_positions:=PackedVector3Array()
			for tr in entries:source_positions.append(tr.origin)
			inst.set_meta("relief_positions",source_positions)
			inst.set_meta("relief_model",model_key)
		inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if model_key.begins_with("Tree") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		inst.visibility_range_end = 45.0 if model_key.begins_with("Tree") else (20.0 if model_key in ["FieldGrassMat", "DryWeedPatch", "LeafLitter"] else 25.0)
		inst.visibility_range_end_margin = 2.0
		add_child(inst)
		inst.position = group["origin"]
		foliage.append(inst)

func _build_fires() -> void:
	fire_root = Node3D.new()
	fire_root.name = "Occupation embers"
	add_child(fire_root)
	var fm := ShaderMaterial.new()
	fm.shader = load("res://shaders/flame.gdshader")
	fm.set_shader_parameter("noise_tex", load("res://art/noise.png"))
	fm.set_shader_parameter("power", 0.55)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = QuadMesh.new()
	mm.instance_count = data["fires"].size() * 3
	var n := 0
	for f in data["fires"]:
		var p := Vector3(f[0], f[1], f[2])
		var intensity := float(f[3]) if f.size() > 3 else 1.0
		for k in 3:
			var off := Vector3((k - 1) * 0.27, 0, (k % 2) * 0.14) * intensity
			var size := Vector3(0.65 if k == 1 else 0.42, 1.25 if k == 1 else 0.9, 1) * intensity
			mm.set_instance_transform(n, Transform3D(Basis.from_scale(size), p + off))
			n += 1
		var fire_light := OmniLight3D.new()
		fire_light.light_color = Color(1.0, 0.38, 0.09)
		fire_light.light_energy = 0.85 * minf(intensity, 1.45)
		fire_light.omni_range = 5.2
		fire_light.omni_attenuation = 1.7
		fire_light.shadow_enabled = false
		fire_root.add_child(fire_light)
		fire_light.position = p + Vector3.UP * 0.7
	var inst := MultiMeshInstance3D.new()
	inst.multimesh = mm
	inst.material_override = fm
	inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	inst.custom_aabb = AABB(Vector3(-31,-1,-35), Vector3(62,6,60))
	fire_root.add_child(inst)

func _build_landmark_lights() -> void:
	# Four non-shadow-casting local lamps, at real authored gate/cross/porch geometry.
	# The three existing occupation fires remain separate. No global fill point lights.
	for item in data.get("landmark_lights", []):
		var mark: Dictionary = item
		var p: Array = mark["p"]
		var lamp := OmniLight3D.new()
		lamp.name = String(mark["name"])
		lamp.light_color = Color(1.0, 0.63, 0.30)
		lamp.light_energy = float(mark["occupied"])
		lamp.omni_range = float(mark["range"])
		lamp.omni_attenuation = 2.0
		lamp.shadow_enabled = false
		add_child(lamp)
		lamp.position = Vector3(p[0], p[1], p[2])
		landmark_lamps.append(lamp)
		if lighting_review_active:
			# Existing lantern fixtures only; warm practicals illuminate their own vicinity.
			lamp.light_color=Color(1.0,.57,.27)
			lamp.omni_attenuation=1.70
		if architecture_r7 and String(mark["name"]) == "TavernPorchLamp":
			lamp.light_color = Color(1.0,.57,.27) if lighting_review_active else Color(.99,.48,.18)
			lamp.omni_range = 5.2
			landmark_strengths.append(Vector2(.43,2.05) if lighting_review_active else Vector2(.32,1.65))
		else:
			var energy_scale:=1.22 if lighting_review_active else 1.0
			landmark_strengths.append(Vector2(float(mark["occupied"]), float(mark["liberated"]))*energy_scale)

## Camera cutaway for a dense settlement. Only tall actual geometry between
## the existing fixed camera and player is transparently faded; its collision
## remains intact. Alpha blend (not alpha hash) removes the noisy speckle in
## actual mobile renderer. The cutaway does not cast a stippled shadow; the
## original opaque shadow state and materials return when sight is clear.
## At most four alpha-blend opacity steps are cached per authored material.
## R9.1: stage-specific phase boards and actual baked facade fittings are attached
## to a placed structure's visibility, not independent floating opaque meshes.
## Resolve once after all imported meshes exist. Driver is the largest real primary mesh.
func _link_house_cutaways() -> void:
	cutaway_drivers.clear()
	for part in occlusion_meshes:
		if not part.has_meta("cutaway_owner_id"):continue
		var owner:=get_node_or_null(NodePath(String(part.get_meta("cutaway_owner_id")))) as Node3D
		assert(is_instance_valid(owner),"Cutaway attachment owner missing")
		var driver:MeshInstance3D
		var volume:=0.0
		for candidate in _mesh_instances(owner):
			if candidate==part or candidate.has_meta("cutaway_owner_id") or candidate not in occlusion_meshes:continue
			var v:Vector3=candidate.get_aabb().size
			if v.x*v.y*v.z>volume:driver=candidate;volume=v.x*v.y*v.z
		assert(is_instance_valid(driver),"Cutaway attachment real primary mesh missing")
		if is_instance_valid(driver):cutaway_drivers[part]=driver

func update_camera_occlusion(camera_position: Vector3, player_position: Vector3, dt: float) -> void:
	fade_interval -= dt
	if fade_interval <= 0.0:
		fade_interval = 0.05
		for mi in occlusion_meshes:
			var hit := false
			if mi.is_visible_in_tree() and camera_position.distance_to(mi.global_position) < 65.0:
				var inv := mi.global_transform.affine_inverse()
				var a := inv * camera_position
				var b := inv * (player_position + Vector3.UP * 1.1)
				var box := mi.get_aabb().grow(0.11)
				hit = box.intersects_segment(a, b) != null
			occlusion_targets[mi] = 1.0 if hit else 0.0
		# A visible attachment hit fades its primary structure too. Then every attached
		# board/fitting inherits the same target, eliminating floating opaque leftovers.
		for part in cutaway_drivers:
			var driver:MeshInstance3D=cutaway_drivers[part]
			occlusion_targets[driver]=maxf(float(occlusion_targets.get(driver,0.0)),float(occlusion_targets.get(part,0.0)))
		for part in cutaway_drivers:occlusion_targets[part]=occlusion_targets.get(cutaway_drivers[part],0.0)
	# Calculate all next values before applying material state: order-independent exact group sync.
	var next_values:Dictionary={}
	for mi in occlusion_meshes:
		var state:Vector2=occlusion_values.get(mi,Vector2.ZERO)
		var target:float=occlusion_targets.get(mi,0.0)
		next_values[mi]=move_toward(state.x,target,maxf(dt,0.0)*6.5)
	for part in cutaway_drivers:next_values[part]=next_values.get(cutaway_drivers[part],0.0)
	for mi in occlusion_meshes:
		var state: Vector2 = occlusion_values.get(mi, Vector2.ZERO)
		var value:float=next_values[mi]
		var level := roundi(value * 4.0)
		if int(state.y) != level:
			var originals: Array = mi.get_meta("opaque_materials")
			mi.cast_shadow = int(mi.get_meta("opaque_shadow")) if level == 0 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			for i in originals.size():
				var original := originals[i] as StandardMaterial3D
				if not is_instance_valid(original):
					continue
				var low_rim := mi.has_meta("well_rim") and original.resource_name in ["GH_Stone", "GH_Water", "GH_Board", "GH_EndGrain"]
				mi.set_surface_override_material(i, original if level == 0 or low_rim else _cutaway_material(original, level))
		occlusion_values[mi] = Vector2(value, float(level))

func _cutaway_material(original: StandardMaterial3D, level: int) -> StandardMaterial3D:
	var id := "%s:%d" % [original.get_instance_id(),level]
	if not fade_materials.has(id):
		var mat := original.duplicate() as StandardMaterial3D
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		var colour := mat.albedo_color
		colour.a *= [1.0,.70,.42,.16,.00][clampi(level,0,4)]
		mat.albedo_color = colour
		fade_materials[id] = mat
	return fade_materials[id]

## Real source-derived tabletop supplies; no new solid or navigation entry.
func _build_recovery_dressing() -> void:
	for item in recovery_specs.get("supplies", []):
		var root := _build_asset("recovery/" + String(item.asset), String(item.id), liberated)
		if not is_instance_valid(root):
			continue
		root.position = Vector3(item.at[0],item.at[1],item.at[2])
		root.rotation.y = deg_to_rad(float(item.yaw_deg))
		root.scale = Vector3.ONE * float(item.scale)
		for mi in _mesh_instances(root):
			mi.visibility_range_end = 30.0
		recovery_dressing.append(root)

func set_liberated(value: bool) -> void:
	is_liberated = value
	if is_instance_valid(lived_in):lived_in.set_liberated(value)
	if value and recovery_dressing.is_empty() and is_instance_valid(liberated):
		_build_recovery_dressing()
	if is_instance_valid(occupation):
		occupation.visible = not value
	if is_instance_valid(liberated):
		liberated.visible = value
	if is_instance_valid(fire_root):
		fire_root.visible = not value
	room["solid"] = permanent_solids.duplicate(true)
	room["solid"].append_array(data.get("liberated_solids" if value else "occupation_solids", []))
	room["braziers"] = [] if value else data.get("fires", [])
	# Previously boarded windows come alive. This changes shared material energy, not duplicate
	# materials per window, and keeps the same settlement silhouette.
	for name_key in ["GH_Pane", "GH_Glow", "GH_Coal"]:
		if material_cache.has(name_key):
			var mat: StandardMaterial3D = material_cache[name_key]
			var e: Array = data["material"][name_key]["emission"]
			var strength := float(e[3])
			if architecture_r7 and name_key == "GH_Pane":
				strength = .85
			elif architecture_r7 and name_key == "GH_Glow":
				strength = 1.25
			mat.emission_energy_multiplier = strength * (1.0 if value else 0.035)
			for level in range(1,5):
				var id := "%s:%d" % [mat.get_instance_id(),level]
				if fade_materials.has(id):
					fade_materials[id].emission_energy_multiplier = mat.emission_energy_multiplier
	for i in landmark_lamps.size():
		landmark_lamps[i].light_energy = landmark_strengths[i].y if value else landmark_strengths[i].x
	for lamp in dense_lamps:
		lamp.light_energy=float(lamp.get_meta("recovery_energy")) if value else 0.0
	if cohesion_window_material!=null:
		cohesion_window_material.emission_energy_multiplier=.85 if value else .035
		if cohesion_r91_enabled:
			for level in range(1,5):
				var id:="%s:%d"%[cohesion_window_material.get_instance_id(),level]
				if fade_materials.has(id):fade_materials[id].emission_energy_multiplier=cohesion_window_material.emission_energy_multiplier
	if env:
		if lighting_r2_active:
			# Partial ambient lift preserves roof relief; direct key stays at least
			# as strong as the retained R9.1 actor-lighting baseline.
			env.fog_density=.0044 if value else .0054
			env.ambient_light_energy=.54 if value else .51
			sun.light_energy=1.32 if value else 1.45
		elif lighting_review_active:
			# Keep a readable blue-gray sky fill in both phases. The occupied phase
			# has more haze/direct contrast; liberated warmth comes from the restored lamps.
			env.fog_density=.0037 if value else .0050
			env.ambient_light_energy=.65 if value else .62
			sun.light_energy=1.08 if value else 1.19
		elif architecture_r7:
			# Occupied combat stays slightly brighter than liberated atmosphere. One existing directional light.
			env.fog_density = .0055 if value else .0065
			env.ambient_light_energy = .37 if value else .40
			if sun:
				sun.light_energy = 1.25 if value else 1.37
		else:
			env.fog_density = 0.0044 if value else 0.0059
			env.ambient_light_energy = 0.54 if value else 0.46

func set_quality(value: int) -> void:
	for mi in structure_meshes:
		if is_instance_valid(mi):
			mi.visibility_range_end = [38.0, 46.0, 54.0][clampi(value, 0, 2)]
	# Larger quality changes belong to existing viewport scaling; only grass-range budget here.
	for inst in foliage:
		if not String(inst.name).contains("Tree"):
			var is_cover := "FieldGrassMat" in String(inst.name) or "DryWeedPatch" in String(inst.name) or "LeafLitter" in String(inst.name)
			inst.visibility_range_end = [12.0, 16.0, 20.0][clampi(value, 0, 2)] if is_cover else [16.0, 20.0, 25.0][clampi(value, 0, 2)]
	if sun:
		sun.directional_shadow_max_distance = [28.0, 37.0, 46.0][clampi(value, 0, 2)]
	if is_instance_valid(lived_in):lived_in.set_quality(value)
