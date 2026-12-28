extends RefCounted
## Imported scene resource inventory. Visible phase source upper bounds before
## renderer culling/LOD/batching; NOT observed frame draws. Shared mesh/material
## resources counted by identity. Actual frame probe supplies observed counters.
static func inspect(root_node:Node)->Dictionary:
	var meshes:Dictionary={};var materials:Dictionary={};var textures:Dictionary={};var rows:Array=[]
	var result={"mesh_nodes":0,"multimesh_batches":0,"multimesh_instances":0,"unculled_source_triangles":0,"surface_submission_upper":0,"shadow_cast_surface_upper":0,"transparent_standard_surface_upper":0,"visibility_range_limited_nodes":0,"omni_lights":0,"spot_lights":0,"directional_lights":0,"shadowed_lights":0,"native_decals":0}
	for node in root_node.find_children("*","GeometryInstance3D",true,false):
		if not node.is_visible_in_tree():continue
		var mesh:Mesh=null;var n:=1;var multi:=false
		if node is MeshInstance3D:mesh=node.mesh;result.mesh_nodes+=1
		elif node is MultiMeshInstance3D and node.multimesh:
			mesh=node.multimesh.mesh;multi=true;n=node.multimesh.instance_count if node.multimesh.visible_instance_count<0 else node.multimesh.visible_instance_count
			result.multimesh_batches+=1;result.multimesh_instances+=n
		else:continue
		if not mesh:continue
		var id:=mesh.get_instance_id()
		if not meshes.has(id):
			var tri:=0;var lod_known:=0;var lod_surfaces:=0
			for s in mesh.get_surface_count():
				var a:=mesh.surface_get_arrays(s)
				if a.size()<Mesh.ARRAY_MAX or a[Mesh.ARRAY_VERTEX]==null:continue
				var count:int=a[Mesh.ARRAY_VERTEX].size()
				if a[Mesh.ARRAY_INDEX]!=null and a[Mesh.ARRAY_INDEX].size()>0:count=a[Mesh.ARRAY_INDEX].size()
				if not mesh is ArrayMesh or mesh.surface_get_primitive_type(s)==Mesh.PRIMITIVE_TRIANGLES:tri+=int(count/3)
				var d:Dictionary={}
				if mesh is ArrayMesh:
					for prop in mesh.get_property_list():
						if prop.name=="surfaces/"+str(s):
							var v=mesh.get(prop.name)
							if v is Dictionary:d=v
				if d.is_empty() and RenderingServer.get_rendering_device()!=null:d=RenderingServer.mesh_get_surface(mesh.get_rid(),s)
				if not d.is_empty():
					lod_known+=1
					if d.get("lods",[]).size()>0:lod_surfaces+=1
			meshes[id]={"tris":tri,"surfaces":mesh.get_surface_count(),"lod_known":lod_known,"lod_surfaces":lod_surfaces}
		var m:Dictionary=meshes[id]
		result.unculled_source_triangles+=int(m.tris)*n;result.surface_submission_upper+=int(m.surfaces)
		if node.cast_shadow!=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:result.shadow_cast_surface_upper+=int(m.surfaces)
		if node.visibility_range_end>0:result.visibility_range_limited_nodes+=1
		for s in mesh.get_surface_count():
			var mat:Material=node.material_override
			if not mat and node is MeshInstance3D:mat=node.get_surface_override_material(s)
			if not mat:mat=mesh.surface_get_material(s)
			if not mat:continue
			materials[mat.get_instance_id()]=true
			if mat is BaseMaterial3D:
				if mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:result.transparent_standard_surface_upper+=1
				for key in ["albedo_texture","normal_texture","roughness_texture","ao_texture","metallic_texture","emission_texture"]:
					var tex=mat.get(key)
					if tex is Texture2D:textures[tex.get_instance_id()]=true
			elif mat is ShaderMaterial and mat.shader:
				for prop in mat.shader.get_shader_uniform_list():
					var tex=mat.get_shader_parameter(prop.name)
					if tex is Texture2D:textures[tex.get_instance_id()]=true
		rows.append({"node":String(node.name),"mesh":mesh.resource_name,"instances":n,"source_triangles_upper":int(m.tris)*n,"surface_upper":m.surfaces,"multi":multi})
	for light in root_node.find_children("*","Light3D",true,false):
		if not light.is_visible_in_tree() or light.light_energy<=.001:continue
		if light is OmniLight3D:result.omni_lights+=1
		elif light is SpotLight3D:result.spot_lights+=1
		elif light is DirectionalLight3D:result.directional_lights+=1
		if light.shadow_enabled:result.shadowed_lights+=1
	for d in root_node.find_children("*","Decal",true,false):
		if d.is_visible_in_tree():result.native_decals+=1
	result["unique_mesh_resources"]=meshes.size();result["unique_material_resources"]=materials.size();result["unique_referenced_textures"]=textures.size();result["unique_surface_lod_metadata_available"]=0;result["unique_surfaces_with_lods"]=0
	for m in meshes.values():result.unique_surface_lod_metadata_available+=m.lod_known;result.unique_surfaces_with_lods+=m.lod_surfaces
	rows.sort_custom(func(a,b):return a.source_triangles_upper>b.source_triangles_upper);result["largest_unculled_submissions"]=rows.slice(0,25)
	return result
