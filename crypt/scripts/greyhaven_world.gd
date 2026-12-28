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
var is_liberated := false

func build(_game: Node3D) -> Dictionary:
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(ROOT + "greyhaven.json"))
	assert(parsed is Dictionary, "Invalid authored Greyhaven asset manifest")
	if not parsed is Dictionary:
		push_error("Greyhaven resource manifest missing or invalid")
		return {"bounds": [-42.0, -50.0, 42.0, 44.0], "solid": []}
	data = parsed
	for name in data["hub_points"]:
		var p: Array = data["hub_points"][name]
		hub_points[name] = Vector3(p[0], p[1], p[2])
	for name in data.get("review_points", {}):
		var p: Array = data["review_points"][name]
		review_points[name] = Vector3(p[0], p[1], p[2])
	permanent_solids = data["solid"].duplicate(true)
	room = {"bounds": data["bounds"], "solid": permanent_solids.duplicate(true)}
	_create_environment()
	_create_ground()
	# Resource paths are explicit and immutable; no dynamic generated primitives for buildings.
	for asset in data["assets"]:
		if asset in ["occupation", "liberated"] or asset in data.get("foliage_kits", ["foliage"]):
			continue
		_build_asset(String(asset))
	occupation = _build_asset("occupation")
	liberated = _build_asset("liberated")
	_build_foliage()
	_build_fires()
	_build_landmark_lights()
	set_liberated(false)
	return room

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
	sun.look_at_from_position(Vector3(-2.3, 9.7, 3.3), Vector3.ZERO)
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
	we.environment = env
	add_child(we)

func _create_ground() -> void:
	# Theatre of combat is flat: microdetail belongs to texture/normal, never navigation obstacles.
	var terrain := PlaneMesh.new()
	terrain.size = Vector2(86.0, 96.0)
	var floor_mesh := MeshInstance3D.new()
	floor_mesh.name = "Ground"
	floor_mesh.mesh = terrain
	floor_mesh.position = Vector3(0.0, -0.045, -3.0)
	floor_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	floor_material = ShaderMaterial.new()
	floor_material.shader = load("res://shaders/greyhaven_ground.gdshader")
	for pair in [
		["mud_ar", ROOT + "terrain_r3/Mud_Clay_Gravel_AR.webp"],
		["mud_n", ROOT + "terrain_r3/Mud_Clay_Gravel_N.webp"],
		["scrub_ar", ROOT + "terrain_r3/Scrub_Moss_Soil_AR.webp"],
		["scrub_n", ROOT + "terrain_r3/Scrub_Moss_Soil_N.webp"],
		["setts_ar", ROOT + "terrain_r3/Weathered_Fieldsetts_AR.webp"],
		["setts_n", ROOT + "terrain_r3/Weathered_Fieldsetts_N.webp"],
		["noise_tex", "res://art/noise.png"]
	]:
		floor_material.set_shader_parameter(pair[0], load(pair[1]))
	floor_mesh.material_override = floor_material
	add_child(floor_mesh)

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
	if key != null:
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

func _apply_mesh_materials(mi: MeshInstance3D) -> void:
	for i in mi.mesh.get_surface_count():
		var src: Material = mi.mesh.surface_get_material(i)
		if src == null:
			push_error("Missing original material on %s surface %d" % [mi.name, i])
			continue
		mi.set_surface_override_material(i, _surface_material(src.resource_name))

func _build_asset(asset: String) -> Node3D:
	var packed: PackedScene = load(ROOT + asset + ".glb")
	if packed == null:
		push_error("Missing authored Greyhaven model: " + asset)
		return null
	var root := packed.instantiate() as Node3D
	root.name = asset
	add_child(root)
	for mi in _mesh_instances(root):
		_apply_mesh_materials(mi)
		mi.lod_bias = 1.0
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	return root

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
	# Batch by model and 24m sector to avoid drawing distant grass across the entire level.
	var groups: Dictionary = {}
	for item in data.get("scatter", []):
		var p: Array = item
		var pos := Vector3(p[1], 0.0, p[2])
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
		for k in 3:
			var off := Vector3((k - 1) * 0.17, 0, (k % 2) * 0.14)
			var size := Vector3(0.48 if k == 1 else 0.28, 0.96 if k == 1 else 0.69, 1)
			mm.set_instance_transform(n, Transform3D(Basis.from_scale(size), p + off))
			n += 1
		var fire_light := OmniLight3D.new()
		fire_light.light_color = Color(1.0, 0.38, 0.09)
		fire_light.light_energy = 0.85
		fire_light.omni_range = 5.2
		fire_light.omni_attenuation = 1.7
		fire_light.shadow_enabled = false
		fire_root.add_child(fire_light)
		fire_light.position = p + Vector3.UP * 0.7
	var inst := MultiMeshInstance3D.new()
	inst.multimesh = mm
	inst.material_override = fm
	inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	inst.custom_aabb = AABB(Vector3(-19,-1,-34), Vector3(39,6,50))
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
		landmark_strengths.append(Vector2(float(mark["occupied"]), float(mark["liberated"])))

func set_liberated(value: bool) -> void:
	is_liberated = value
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
			mat.emission_energy_multiplier = float(e[3]) * (1.0 if value else 0.035)
	for i in landmark_lamps.size():
		landmark_lamps[i].light_energy = landmark_strengths[i].y if value else landmark_strengths[i].x
	if env:
		env.fog_density = 0.0044 if value else 0.0059
		env.ambient_light_energy = 0.54 if value else 0.46

func set_quality(value: int) -> void:
	# Larger quality changes belong to existing viewport scaling; only grass-range budget here.
	for inst in foliage:
		if not String(inst.name).contains("Tree"):
			var is_cover := "FieldGrassMat" in String(inst.name) or "DryWeedPatch" in String(inst.name) or "LeafLitter" in String(inst.name)
			inst.visibility_range_end = [12.0, 16.0, 20.0][clampi(value, 0, 2)] if is_cover else [16.0, 20.0, 25.0][clampi(value, 0, 2)]
	if sun:
		sun.directional_shadow_max_distance = [28.0, 37.0, 46.0][clampi(value, 0, 2)]
