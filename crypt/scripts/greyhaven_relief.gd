class_name GreyhavenRelief extends RefCounted
## Shared continuous height field. The existing gameplay is 2.5D and queries
## ground(x,z), not a physics navmesh. The SAME triangle lattice drives
## visible geometry and that query (including diagonal interpolation).
const ORIGIN := Vector2(-43.0, -51.0)
const SIZE := Vector2(86.0, 96.0)
const STEP := 0.5
const NX := 172
const NZ := 192
const CHUNK := 32
const VISUAL_OFFSET := -0.025
var heights := PackedFloat32Array()
var foundation := PackedFloat32Array()
var chunks: Array[MeshInstance3D] = []
var region_min := INF
var region_max := -INF

func index(x: int,z: int) -> int:
	return z*(NX+1)+x

## Foundations and original gate threshold stay at their verified datum.
## The broad shoulder grades transition around them instead of moving the
## authoritative building/collision transforms or burying doors.
func protect_rect(center: Vector2, half_extent: Vector2, feather: float) -> void:
	var extent := half_extent + Vector2.ONE*(feather+.65)
	var lo := (center - extent - ORIGIN)/STEP
	var hi := (center + extent - ORIGIN)/STEP
	for z in range(maxi(0,floori(lo.y)),mini(NZ,ceili(hi.y))+1):
		for x in range(maxi(0,floori(lo.x)),mini(NX,ceili(hi.x))+1):
			var p:Vector2=(center-(ORIGIN+Vector2(x,z)*STEP)).abs()-half_extent-Vector2.ONE*.65
			var d:=Vector2(maxf(p.x,0),maxf(p.y,0)).length()
			var i:=index(x,z)
			foundation[i]=minf(foundation[i],smoothstep(0.0,feather,d))

func prepare(data: Dictionary, context: Texture2D) -> void:
	heights.resize((NX+1)*(NZ+1))
	foundation.resize(heights.size()); foundation.fill(1.0)
	# Preserve both occupation and recovery layouts; the field is immutable.
	for rect in data.solid + data.occupation_solids + data.liberated_solids:
		if rect.k!="b": continue
		protect_rect(Vector2(rect.x,rect.z),Vector2(rect.w,rect.d)*.5,5.25 if rect.z>19 else 2.6)
	# Actual gate throat and north postern are accessible, not solids.
	protect_rect(Vector2(0,14.9),Vector2(3.4,1.4),3.2)
	protect_rect(Vector2(0,-39.8),Vector2(3.0,1.4),2.6)
	# All existing enclosed gardens stay level so benches/fences retain their
	# measured bases, including the mature communal tree and lantern.
	if not OS.get_cmdline_user_args().has("--lived-in-baseline"):
		var spec:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://art/greyhaven/lived_in/lived_in.json"))
		for yard in spec.yards:
			protect_rect(Vector2(yard.at[0],yard.at[1]),Vector2(yard.size[0],yard.size[1])*.5,2.4)
		if not OS.get_cmdline_user_args().has("--central-garden-baseline"):
			var garden:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://art/greyhaven/lived_in/central_garden.json"))
			protect_rect(Vector2(garden.at[0],garden.at[1]),Vector2(garden.size[0],garden.size[1])*.5,2.4)
	# The same original street mask guides land camber, never navigation.
	var mask:=context.get_image()
	if mask.is_compressed(): mask.decompress()
	region_min=INF;region_max=-INF
	for z in NZ+1:
		for x in NX+1:
			var p:=ORIGIN+Vector2(x,z)*STEP
			var uv:Vector2=(p-ORIGIN)/SIZE
			var tex:=mask.get_pixel(clampi(roundi(uv.x*(mask.get_width()-1)),0,mask.get_width()-1),clampi(roundi(uv.y*(mask.get_height()-1)),0,mask.get_height()-1))
			var south:float=-1.45*smoothstep(17.5,35.0,p.y)*(1.0-.38*smoothstep(3.0,13.0,absf(p.x)))
			var outer:float=smoothstep(19.0,31.0,p.y)*smoothstep(4.0,16.0,absf(p.x))*(.20*sin(p.x*.24+p.y*.19)+.16*cos(p.y*.21-p.x*.12))
			var town:float=(1.0-smoothstep(9.0,16.0,p.y))*smoothstep(-40.0,-30.0,p.y)*(1.0-smoothstep(27.0,34.0,absf(p.x)))
			# Broad, art-directed ridges around the square and two cottage
			# wings; safe gradual relief, not random noisy vertex bumps.
			var ridge:float=(.34*sin(p.y*.19+.62)+.22*cos(p.x*.16-p.y*.078)+.13*sin(p.x*.24+p.y*.17))
			var camber:float=.075*tex.r-.055*4.0*tex.r*(1.0-tex.r)
			var y:float=(south+outer+town*(ridge+camber))*foundation[index(x,z)]
			heights[index(x,z)]=y
			region_min=minf(region_min,y);region_max=maxf(region_max,y)

func height(x:float,z:float) -> float:
	if heights.is_empty():return 0.0
	var p:Vector2=((Vector2(x,z)-ORIGIN)/STEP).clamp(Vector2.ZERO,Vector2(NX,NZ))
	var ix:=mini(floori(p.x),NX-1);var iz:=mini(floori(p.y),NZ-1)
	var a:=p.x-ix;var b:=p.y-iz
	var v00:=heights[index(ix,iz)]
	var v11:=heights[index(ix+1,iz+1)]
	# Shared diagonal NW-SE, exact same planar triangles as mesh.
	return v00+(v11-v00)*b+(heights[index(ix+1,iz)]-v00)*(a-b) if a>=b else v00+(v11-v00)*a+(heights[index(ix,iz+1)]-v00)*(b-a)

func build_chunks(root: Node3D,material:Material) -> void:
	for z0 in range(0,NZ,CHUNK):
		for x0 in range(0,NX,CHUNK):
			var sx:=mini(CHUNK,NX-x0);var sz:=mini(CHUNK,NZ-z0)
			var vertices:=PackedVector3Array();var normals:=PackedVector3Array();var uv:=PackedVector2Array();var tangent:=PackedFloat32Array();var indices:=PackedInt32Array()
			for z in sz+1:
				for x in sx+1:
					var gx:=x+x0;var gz:=z+z0
					var px:=ORIGIN.x+gx*STEP;var pz:=ORIGIN.y+gz*STEP
					vertices.append(Vector3(x*STEP,heights[index(gx,gz)],z*STEP))
					var dx:float=(height(px+STEP,pz)-height(px-STEP,pz))/(2.0*STEP)
					var dz:float=(height(px,pz+STEP)-height(px,pz-STEP))/(2.0*STEP)
					normals.append(Vector3(-dx,1.0,-dz).normalized())
					var t:=Vector3(1.0,dx,0.0).normalized()
					tangent.append_array(PackedFloat32Array([t.x,t.y,t.z,-1.0]))
					uv.append(Vector2(px,pz))
			for z in sz:
				for x in sx:
					var a:=z*(sx+1)+x;var b:=a+1;var d:=a+sx+1;var c:=d+1
					indices.append_array(PackedInt32Array([a,b,c,a,c,d]))
			var arrays:=[];arrays.resize(Mesh.ARRAY_MAX)
			arrays[Mesh.ARRAY_VERTEX]=vertices;arrays[Mesh.ARRAY_NORMAL]=normals
			arrays[Mesh.ARRAY_TANGENT]=tangent;arrays[Mesh.ARRAY_TEX_UV]=uv;arrays[Mesh.ARRAY_INDEX]=indices
			var mesh:=ArrayMesh.new();mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
			var chunk:=MeshInstance3D.new();chunk.name="Grade_%d_%d"%[x0,z0];chunk.mesh=mesh
			chunk.set_surface_override_material(0,material);chunk.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(chunk);chunk.position=Vector3(ORIGIN.x+x0*STEP,VISUAL_OFFSET,ORIGIN.y+z0*STEP)
			chunks.append(chunk)
