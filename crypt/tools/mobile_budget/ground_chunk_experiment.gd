extends RefCounted
## Benchmark-only experiment. Original plane remains in tree, hidden only
## while the optional experiment is active. Shared material and world-position
## shader coordinates, exact area, no collision nodes, no runtime default.
static func attach(original:MeshInstance3D,tile:=16.0)->Node3D:
	assert(original.mesh is PlaneMesh and tile>0.0)
	assert(original.transform.basis.is_equal_approx(Basis.IDENTITY),"Review exact flat axis-aligned production plane only")
	var size:Vector2=original.mesh.size
	var parent:=Node3D.new();parent.name="GroundChunkReviewOnly"
	original.get_parent().add_child(parent);parent.position=original.position
	var xmin:=-size.x*.5;var zmin:=-size.y*.5
	var x:=0.0
	while x<size.x-.00001:
		var sx:=minf(tile,size.x-x);var z:=0.0
		while z<size.y-.00001:
			var sz:=minf(tile,size.y-z)
			var p:=PlaneMesh.new();p.size=Vector2(sx,sz)
			var node:=MeshInstance3D.new();node.name="GroundChunk";node.mesh=p;node.material_override=original.material_override
			node.layers=original.layers;node.cast_shadow=original.cast_shadow
			parent.add_child(node);node.position=Vector3(xmin+x+sx*.5,0,zmin+z+sz*.5)
			z+=sz
		x+=sx
	parent.set_meta("original_visible",original.visible);original.visible=false
	return parent
static func restore(original:MeshInstance3D,experimental:Node3D)->void:
	if is_instance_valid(experimental):
		original.visible=bool(experimental.get_meta("original_visible",true));experimental.queue_free()
