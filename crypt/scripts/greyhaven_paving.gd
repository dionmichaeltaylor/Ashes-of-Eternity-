extends RefCounted
## Dressed edge stones and well apron. Local seed never consumes combat RNG.
const CELL := 10.0
var cells := {}
var rng := RandomNumberGenerator.new()
var grade: GreyhavenRelief

func build(root: Node3D, terrain: GreyhavenRelief, granite: Material) -> void:
	grade = terrain
	rng.seed = 728917
	# Two drains open onto the tavern common, interrupted at crossings.
	for side in [-1.0, 1.0]:
		var s := float(side)
		course([Vector2(s*2.1,15.6),Vector2(s*2.7,8),Vector2(s*2.85,3)],.34)
		course([Vector2(s*2.85,-2),Vector2(s*2.65,-7),Vector2(s*3.2,-10),Vector2(s*4.9,-12)],.34)
		course([Vector2(s*4.8,-17),Vector2(s*3.2,-19),Vector2(s*2.9,-23),Vector2(s*2.7,-30.8)],.36)
	# East cottage lane. Broken ends at the main road leave the intersection open.
	course([Vector2(4,2),Vector2(10,2.6),Vector2(17,2.5),Vector2(21,2)],.29)
	arc(Vector2(7.3,-26),1.46,.40,PI*.18,PI*1.82)
	arc(Vector2(7.3,-26),1.90,.46,PI*.42,PI*1.60)
	# Repaired fan of broader flags outside the inn.
	for i in 3:
		arc(Vector2(-7.5,-15),3.0+i*.5,.48,-.68,.76)
	for key in cells:
		var st: SurfaceTool = cells[key]
		st.generate_normals()
		st.generate_tangents()
		st.index()
		var batch := MeshInstance3D.new()
		batch.name = "Paving_%d_%d" % [key.x,key.y]
		batch.mesh = st.commit()
		batch.set_surface_override_material(0, granite)
		batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(batch)

func course(points: Array, width: float) -> void:
	for i in range(1,points.size()):
		var a: Vector2 = points[i-1]
		var b: Vector2 = points[i]
		var n := roundi(a.distance_to(b)/.58)
		var last := a
		for j in range(1,n+1):
			var end := a.lerp(b,(j+rng.randf_range(-.13,.13))/n) if j<n else b
			if rng.randf() > .065:
				block(last,end,width+rng.randf_range(-.05,.05))
			last = end

func arc(center: Vector2, radius: float, width: float, start: float, end: float) -> void:
	var n := roundi(radius*(end-start)/.55)
	for j in n:
		var a := Vector2.from_angle(lerpf(start,end,float(j)/n))
		var b := Vector2.from_angle(lerpf(start,end,float(j+1)/n))
		block(center+a*radius,center+b*radius,width,width/(2.0*radius))

func block(a: Vector2, b: Vector2, width: float, taper := 0.0) -> void:
	var center := (a+b)*.5
	var key := Vector2i((center/CELL).floor())
	if not cells.has(key):
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		tool.set_smooth_group(-1)
		cells[key] = tool
	var st: SurfaceTool = cells[key]
	var axis := (b-a).normalized()
	var across := Vector2(-axis.y,axis.x)
	var x := a.distance_to(b)*.5-.006
	var z := width*.5
	var chip := rng.randf_range(.024,.092)
	var outline := [Vector2(-x+chip,-z),Vector2(x-.035,-z),Vector2(x,-z+.035),
		Vector2(x,z-chip),Vector2(x-chip,z),Vector2(-x+.035,z),Vector2(-x,z-.035),Vector2(-x,-z+chip)]
	var tint := rng.randf_range(.43,.73)
	var rise := rng.randf_range(.017,.039)
	var offset := Vector2(rng.randf(),rng.randf())
	var verts := PackedVector3Array()
	for layer in 2:
		for v: Vector2 in outline:
			var p := center+(axis*v.x*(1.0-taper*v.y/z)+across*v.y)*(1.0 if layer==0 else .91)
			var y := grade.height(p.x,p.y)+grade.VISUAL_OFFSET
			verts.append(Vector3(p.x,y+(rise if layer==1 else -.028),p.y))
	for j in 8:
		var k := (j+1)%8
		var ids := [j,k,k+8,j,k+8,j+8]
		if j>0 and j<7:
			ids.append_array([8,j+8,k+8])
		for id in ids:
			var v := verts[id]
			var c := tint if id>=8 else tint*.16
			st.set_color(Color(c,c*.96,c*.89))
			st.set_uv(Vector2(v.x,v.z)+offset)
			st.add_vertex(v)
