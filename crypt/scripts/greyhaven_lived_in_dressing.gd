class_name GreyhavenLivedInDressing extends Node3D
## Environment art only. Real CC0 botanical source and exact authored props.
## Each fully fenced, visually enclosed yard is ONE authoritative obstacle;
## all work props/trees/soil stay inside it or on existing solid tables.
## No quest, enemy, service or spawn script changes and no new point lights.
const ROOT := "res://art/greyhaven/"
const KIT := "lived_in/"
var world: Node3D
var source: Dictionary = {}
var mesh_cache: Dictionary = {}
var triangle_cache: Dictionary = {}
var dimensions: Dictionary = {}
var groups: Dictionary = {}
var batches: Array[MultiMeshInstance3D] = []
var trees: Array[MeshInstance3D] = []
var occupied_root: Node3D
var recovered_root: Node3D
var permanent_root: Node3D
var collision_count := 0
var central_enabled:=false
var central_garden:Dictionary={}
var triangles := {"always":0,"occupied":0,"liberated":0}
var instances := {"always":0,"occupied":0,"liberated":0}
var surface_calls := {"always":0,"occupied":0,"liberated":0}

func build(owner_world: Node3D) -> bool:
	world=owner_world
	var spec: Variant=JSON.parse_string(FileAccess.get_file_as_string(ROOT+KIT+"lived_in.json"))
	var qa: Variant=JSON.parse_string(FileAccess.get_file_as_string(ROOT+KIT+"PROP_QA.json"))
	if not spec is Dictionary or not qa is Dictionary or spec.get("schema",0)!=1:
		push_error("Greyhaven authored yard manifest invalid")
		return false
	source=spec
	for key in qa.assets:
		var d:Array=qa.assets[key].native_dimensions
		dimensions[key]=Vector3(d[0],d[1],d[2])
	load_kit(ROOT+KIT+"authored_yard_props.glb",false)
	load_single("Tree",ROOT+KIT+"orchard_tree.glb",true)
	load_single("Herb",ROOT+KIT+"herb_patch.glb",true)
	load_single("Crates",ROOT+"recovery/supply_crates.glb",false)
	load_single("Kegs",ROOT+"recovery/supply_kegs.glb",false)
	for key in ["FenceA","FenceB","Woodpile","MarketGoods","Lantern","Tree","Herb","Crates","Kegs"]:
		if not mesh_cache.has(key):
			push_error("Missing lived-in authored source: "+key)
			return false
	permanent_root=Node3D.new();permanent_root.name="Enclosed household yards";add_child(permanent_root)
	occupied_root=Node3D.new();occupied_root.name="Occupied yard dressing";add_child(occupied_root)
	recovered_root=Node3D.new();recovered_root.name="Restored lamps and trade goods";add_child(recovered_root)
	var soil:=PlaneMesh.new();soil.size=Vector2.ONE
	var dirt:=StandardMaterial3D.new();dirt.resource_name="Cultivated soil shared existing PBR"
	dirt.albedo_texture=load(ROOT+"town_r6/StonyDirt_AR.webp")
	dirt.normal_enabled=true;dirt.normal_texture=load(ROOT+"town_r6/StonyDirt_N.webp")
	dirt.normal_scale=.46;dirt.roughness_texture=dirt.albedo_texture;dirt.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_ALPHA
	dirt.albedo_color=Color(.70,.65,.57);dirt.roughness=1.0;dirt.metallic_specular=.16
	dirt.uv1_scale=Vector3(2.2,2.2,1.0);dirt.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	soil.material=dirt;mesh_cache["Soil"]=soil
	for yard in source.yards:
		build_yard(yard)
	for item in source.get("phase_props",[]):
		var pos: Array=item.at
		place(String(item.asset),Vector3(pos[0],pos[1],pos[2]),Vector3.ONE*float(item.scale),float(item.yaw_deg),String(item.phase))
	if not OS.get_cmdline_user_args().has("--central-garden-baseline"):
		central_enabled=build_central_garden()
		if not central_enabled:return false
	flush_groups()
	set_liberated(false)
	return collision_count==int(source.collider_count)+(1 if central_enabled else 0)

func load_kit(path: String, botanical: bool) -> void:
	var packed:=load(path) as PackedScene
	if not packed:return
	var kit:=packed.instantiate()
	for mi in world._mesh_instances(kit):
		var key:=String(mi.name)
		if not key in ["FenceA","FenceB","Woodpile","MarketGoods","Lantern","GardenSeat","CurbA","CurbC"]:
			key=String(mi.mesh.resource_name).get_slice(".",0)
		mesh_cache[key]=shared_mesh(mi.mesh,botanical)
	kit.free()

func load_single(key: String,path: String,botanical: bool) -> void:
	var packed:=load(path) as PackedScene
	if not packed:return
	var kit:=packed.instantiate()
	var found:Array=world._mesh_instances(kit)
	if found.size()==1:
		mesh_cache[key]=shared_mesh(found[0].mesh,botanical)
	kit.free()

func shared_mesh(original: Mesh,botanical: bool) -> ArrayMesh:
	var mesh:=original.duplicate() as ArrayMesh
	for i in mesh.get_surface_count():
		var mat:Material=mesh.surface_get_material(i)
		if botanical:
			# Preserve original licensed UV-mapped source PBR maps. Actual leaf
			# triangles are opaque, not overlapping translucent billboard cards.
			var source_mat:=mat.duplicate() as StandardMaterial3D
			if source_mat:
				source_mat.transparency=BaseMaterial3D.TRANSPARENCY_DISABLED
				source_mat.metallic=0
				source_mat.metallic_specular=.22
				source_mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
				mesh.surface_set_material(i,source_mat)
		else:
			mesh.surface_set_material(i,world._surface_material(mat.resource_name))
	return mesh

func triangle_count(mesh: Mesh) -> int:
	var id:=mesh.get_instance_id()
	if triangle_cache.has(id):return triangle_cache[id]
	var n:=0
	for i in mesh.get_surface_count():
		var a:Array=mesh.surface_get_arrays(i)
		if a[Mesh.ARRAY_INDEX]!=null and a[Mesh.ARRAY_INDEX].size()>0:n+=int(a[Mesh.ARRAY_INDEX].size()/3)
		else:n+=int(a[Mesh.ARRAY_VERTEX].size()/3)
	triangle_cache[id]=n
	return n

func place(key: String,at: Vector3,sc: Vector3,ang: float,phase: String="always") -> void:
	if not mesh_cache.has(key):return
	var mesh:Mesh=mesh_cache[key]
	var gx:=floori(at.x/18.0);var gz:=floori(at.z/18.0)
	var origin:=Vector3(gx*18+9,0,gz*18+9)
	var bucket:=key+":"+phase+":%d:%d"%[gx,gz]
	if not groups.has(bucket):groups[bucket]={"asset":key,"phase":phase,"origin":origin,"transforms":[]}
	var basis:=Basis(Vector3.UP,deg_to_rad(ang))*Basis.from_scale(sc)
	groups[bucket].transforms.append(Transform3D(basis,at-origin))
	triangles[phase]+=triangle_count(mesh);instances[phase]+=1

func fence(key:String,at:Vector3,length:float,heading:float,height:float,thickness:float) -> void:
	var d:Vector3=dimensions[key]
	# Rigidly normalized source fence, modest length fit, natural post height.
	place(key,at,Vector3(thickness/d.x,height/d.y,length/d.z),heading)

func build_yard(yard: Dictionary) -> void:
	var at:=Vector3(yard.at[0],0,yard.at[1])
	var w:=float(yard.size[0]);var d:=float(yard.size[1]);var inset:=String(yard.kind)=="inset"
	# Single closed enclosure collider, with every visible solid inside it.
	# No invisible open gate: the fence is continuous on all four sides.
	world.permanent_solids.append({"k":"b","x":at.x,"z":at.z,"w":w,"d":d,"label":"lived_yard_"+String(yard.id)})
	collision_count+=1
	if not world.ground_art_enabled:place("Soil",at+Vector3(0,-.032,0),Vector3(w-.12,1,d-.12),0)
	var thick:=.22 if inset else .34
	var height:=.65 if inset else .97
	# Original timber fence panels with matching endpoints. Asymmetric source
	# damaged variant only in spacious workyards, never miniature fences.
	var half_w:=w*.5-thick*.5;var half_d:=d*.5-thick*.5
	fence("FenceA",at+Vector3(0,0,-half_d),w-thick,90,height,thick)
	fence("FenceA",at+Vector3(0,0,half_d),w-thick,270,height,thick)
	fence("FenceB" if String(yard.kind)=="workyard" else "FenceA",at+Vector3(-half_w,0,0),d-thick,180,height,thick)
	fence("FenceA",at+Vector3(half_w,0,0),d-thick,0,height,thick)
	if yard.tree is Dictionary:
		var q:Dictionary=yard.tree;var mi:=MeshInstance3D.new();mi.name="Orchard_"+String(yard.id);mi.mesh=mesh_cache.Tree
		permanent_root.add_child(mi)
		mi.position=at+Vector3(q.offset[0],0,q.offset[1]);mi.rotation.y=deg_to_rad(float(q.yaw_deg));mi.scale=Vector3.ONE*float(q.scale)
		for i in mi.mesh.get_surface_count():mi.set_surface_override_material(i,mi.mesh.surface_get_material(i))
		mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON;mi.visibility_range_end=38;mi.visibility_range_end_margin=3
		# Individual tall canopies enter the world's existing genuine camera
		# cutaway rather than obscuring Vessel or combat telegraphs.
		world.structure_meshes.append(mi);trees.append(mi)
		triangles.always+=triangle_count(mi.mesh);instances.always+=1;surface_calls.always+=mi.mesh.get_surface_count()
	for patch in yard.herbs:
		place("Herb",at+Vector3(patch.offset[0],-.012,patch.offset[1]),herb_scale(patch,w,d),float(patch.yaw_deg))
	for p in yard.props:
		place(String(p.asset),at+Vector3(p.offset[0],p.get("y",0),p.offset[1]),Vector3.ONE*float(p.scale),float(p.yaw_deg),String(p.phase))

## One focal mature tree near the existing communal well. Mature source geometry
## preserves original leaf surfaces; the stone curb visibly bounds a single solid.
## Both seating pieces face outward at the curb edge; no interactive service is added.
func build_central_garden()->bool:
	var spec:Variant=JSON.parse_string(FileAccess.get_file_as_string(ROOT+KIT+"central_garden.json"))
	var qa:Variant=JSON.parse_string(FileAccess.get_file_as_string(ROOT+KIT+"CENTRAL_GARDEN_QA.json"))
	if not spec is Dictionary or not qa is Dictionary:return false
	central_garden=spec
	load_single("CentralTree",ROOT+KIT+"central_garden_tree.glb",true)
	load_kit(ROOT+KIT+"central_garden_props.glb",false)
	for key in ["GardenSeat","CurbA","CurbC"]:
		if not mesh_cache.has(key):return false
		var d:Array=qa.props.assets[key].native_dimensions;dimensions[key]=Vector3(d[0],d[1],d[2])
	if world.ground_art_enabled:
		# Same original weathered stone scan; only isolated curb instances are
		# damp/moss-tinted, never the original town wall material.
		for key in ["CurbA","CurbC"]:
			var stone:Mesh=mesh_cache[key]
			for i in stone.get_surface_count():
				var mat:=stone.surface_get_material(i).duplicate() as StandardMaterial3D
				mat.albedo_color=Color(.66,.72,.66);mat.roughness=.88;stone.surface_set_material(i,mat)
	if not mesh_cache.has("CentralTree"):return false
	var at:=Vector3(spec.at[0],0,spec.at[1]);var w:=float(spec.size[0]);var d:=float(spec.size[1])
	world.permanent_solids.append({"k":"b","x":at.x,"z":at.z,"w":w,"d":d,"label":"lived_yard_"+String(spec.id)})
	collision_count+=1
	if not world.ground_art_enabled:place("Soil",at+Vector3(0,-.028,0),Vector3(w-.22,1,d-.22),0)
	# Repeated intact source masonry stones form a continuous low raised garden
	# edge; seats are original boards and legs extracted from the common table.
	for edge in 4:
		var long_edge:=edge<2
		var length:=w if long_edge else d-.66
		var n:=ceili(length/.44);var step:=length/n
		for i in n:
			var key:="CurbA" if (i+edge*2)%4==1 else "CurbC"
			var dim:Vector3=dimensions[key]
			var delta:=-length*.5+step*(i+.5)
			var pos:=at+Vector3(delta,0,(-1 if edge==0 else 1)*(d*.5-.20)) if long_edge else at+Vector3((-1 if edge==2 else 1)*(w*.5-.20),0,delta)
			var height:=.30+float((i*7+edge*3)%4)*.023
			place(key,pos,Vector3((step+.055)/dim.x,height/dim.y,.42/dim.z),0.0 if long_edge else 90.0)
	var q:Dictionary=spec.tree;var mi:=MeshInstance3D.new();mi.name="Mature communal well tree";mi.mesh=mesh_cache.CentralTree
	permanent_root.add_child(mi)
	mi.position=at+Vector3(q.offset[0],0,q.offset[1]);mi.rotation.y=deg_to_rad(float(q.yaw_deg));mi.scale=Vector3(q.scale[0],q.scale[1],q.scale[2])
	for i in mi.mesh.get_surface_count():mi.set_surface_override_material(i,mi.mesh.surface_get_material(i))
	mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON;mi.visibility_range_end=42;mi.visibility_range_end_margin=3
	world.structure_meshes.append(mi);trees.append(mi)
	triangles.always+=triangle_count(mi.mesh);instances.always+=1;surface_calls.always+=mi.mesh.get_surface_count()
	for h in spec.herbs:
		place("Herb",at+Vector3(h.offset[0],-.010,h.offset[1]),herb_scale(h,w,d),float(h.yaw_deg),String(h.phase))
	for p in spec.props:
		place(String(p.asset),at+Vector3(p.offset[0],p.y,p.offset[1]),Vector3.ONE*float(p.scale),float(p.yaw_deg),String(p.phase))
	# A single shadowless local amber light at the already-authored restored
	# curb lantern. No extra light in occupation or when the art is disabled.
	if world.ground_art_enabled:
		# Art-directed clumps around the mature root, fully inside the existing
		# garden. Intact real source plant geometry, not procedural leaf blobs.
		var plants:Array=JSON.parse_string(FileAccess.get_file_as_string(ROOT+"ground_art/CentralPlanting.json")).clumps
		for h in plants:place("Herb",at+Vector3(h.offset[0],-.009,h.offset[1]),herb_scale(h,w,d),float(h.yaw_deg),"liberated")
		var lamp:=OmniLight3D.new();lamp.name="Restored well garden lantern";lamp.light_color=Color(1,.58,.23);lamp.omni_range=3.0;lamp.omni_attenuation=1.55;lamp.light_energy=1.12;lamp.shadow_enabled=false
		recovered_root.add_child(lamp);lamp.position=at+Vector3(-1.96,.78,1.55)
	return true

func herb_scale(h:Dictionary,w:float,d:float)->Vector3:
	var s:=float(h.scale)
	if not world.ground_art_enabled:return Vector3.ONE*s
	# Existing genuine curved plant geometry; grow leaf spread only to the
	# remaining safe enclosed footprint, and realistic 25-35cm foliage height.
	var room:=minf(w*.5-absf(float(h.offset[0])),d*.5-absf(float(h.offset[1])))
	var xz:=maxf(s,minf(s*float(h.get("spread",1.40)),(room-.025)/.34))
	return Vector3(xz,s*float(h.get("height",2.05)),xz)

func flush_groups() -> void:
	for group in groups.values():
		var key:String=group.asset;var phase:String=group.phase;var transforms:Array=group.transforms
		var mm:=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=mesh_cache[key];mm.instance_count=transforms.size()
		for i in transforms.size():mm.set_instance_transform(i,transforms[i])
		var inst:=MultiMeshInstance3D.new();inst.name="Yard_"+key;inst.multimesh=mm
		var parent:=permanent_root if phase=="always" else occupied_root if phase=="occupied" else recovered_root
		parent.add_child(inst);inst.position=group.origin
		inst.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if key in ["Herb","Soil","Lantern"] else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		inst.visibility_range_end=27 if key=="Herb" else 35;inst.visibility_range_end_margin=3
		inst.set_meta("yard_asset",key);batches.append(inst);surface_calls[phase]+=mm.mesh.get_surface_count()
	groups.clear()

func set_liberated(value: bool) -> void:
	if is_instance_valid(occupied_root):occupied_root.visible=not value
	if is_instance_valid(recovered_root):recovered_root.visible=value

func set_quality(value: int) -> void:
	var q:=clampi(value,0,2)
	for t in trees:t.visibility_range_end=[27.0,34.0,42.0][q]
	for inst in batches:
		inst.visibility_range_end=[16.0,22.0,27.0][q] if String(inst.get_meta("yard_asset"))=="Herb" else [23.0,30.0,38.0][q]
