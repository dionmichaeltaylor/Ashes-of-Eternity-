class_name CreatorSanctuary extends RefCounted
## Deterministic hand-authored architectural layout. Real batched beveled ashlar,
## voussoir arches, column profiles and worn flagstone geometry, not image cards.
class Batch:
	var s := SurfaceTool.new()
	var material: Material
	var tint := Color.WHITE
	func _init(m: Material) -> void:
		material=m
		s.begin(Mesh.PRIMITIVE_TRIANGLES)
	func vertex(v:Vector3,n:Vector3) -> void:
		var uv:Vector2
		var a:=n.abs()
		if a.y>=a.x and a.y>=a.z: uv=Vector2(v.x,v.z)
		elif a.x>=a.z: uv=Vector2(v.z,-v.y)
		else: uv=Vector2(v.x,-v.y)
		s.set_uv(uv*0.84)
		s.set_normal(n)
		s.set_color(tint)
		s.add_vertex(v)
	func tri(a:Vector3,b:Vector3,c:Vector3,n:Vector3) -> void:
		# Godot front faces are clockwise. Normals are explicitly outward.
		if (b-a).cross(c-a).dot(n)>0.0:
			vertex(a,n);vertex(c,n);vertex(b,n)
		else:
			vertex(a,n);vertex(b,n);vertex(c,n)
	func face(p:Array[Vector3],out:Vector3) -> void:
		if p.size()<3:return
		var n:Vector3=(p[1]-p[0]).cross(p[2]-p[0]).normalized()
		if n.dot(out)<0:n=-n
		for i in range(1,p.size()-1):tri(p[0],p[i],p[i+1],n)
	func box(c:Vector3,d:Vector3,bevel:=0.028,rotation:=0.0) -> void:
		var hx:=d.x*0.5;var hy:=d.y*0.5;var hz:=d.z*0.5
		var b:=minf(bevel,minf(hx,hz)*0.25);var by:=minf(b,hy*0.45)
		var rings:Array=[]
		for row in 4:
			var inset:=b if row==0 or row==3 else 0.0
			var x:=hx-inset;var z:=hz-inset
			var y:float=[-hy,-hy+by,hy-by,hy][row]
			var k:=minf(b,minf(x,z)*0.25)
			var points: Array[Vector3]=[Vector3(-x+k,y,-z),Vector3(x-k,y,-z),Vector3(x,y,-z+k),Vector3(x,y,z-k),Vector3(x-k,y,z),Vector3(-x+k,y,z),Vector3(-x,y,z-k),Vector3(-x,y,-z+k)]
			for i in points.size():
				# Shared corner-specific irregularity (continuous through all
				# bevel rings), subtle chipped masonry rather than plastic cubes.
				var jitter:=Vector3(sin(c.x*13.1+c.z*11.4+i*2.7),sin(c.y*9.6+c.x*8.8+i*1.9)*0.35,cos(c.z*14.2+c.x*5.8+i*2.3))*b*0.22
				points[i]=c+(points[i]+jitter).rotated(Vector3.UP,rotation)
			rings.append(points)
		face(rings[0],Vector3.DOWN)
		face(rings[3],Vector3.UP)
		for row in 3:
			for i in 8:
				var j:=(i+1)%8
				var p:Array[Vector3]=[rings[row][i],rings[row][j],rings[row+1][j],rings[row+1][i]]
				face(p,(p[0]+p[1]+p[2]+p[3])*0.25-c)
	func wedge(c:Vector3,inner:float,outer:float,a:float,b:float,depth:float) -> void:
		var p:=func(r:float,t:float,z:float)->Vector3:return c+Vector3(cos(t)*r,sin(t)*r,z)
		var f:Array[Vector3]=[p.call(inner,a,depth*0.5),p.call(outer,a,depth*0.5),p.call(outer,b,depth*0.5),p.call(inner,b,depth*0.5)]
		var g:Array[Vector3]=[p.call(inner,a,-depth*0.5),p.call(outer,a,-depth*0.5),p.call(outer,b,-depth*0.5),p.call(inner,b,-depth*0.5)]
		face(f,Vector3.BACK);face(g,Vector3.FORWARD)
		var mid:Vector3=(f[0]+f[1]+f[2]+f[3]+g[0]+g[1]+g[2]+g[3])*0.125
		for i in 4:
			var j:=(i+1)%4
			face([f[i],g[i],g[j],f[j]],(f[i]+g[i]+g[j]+f[j])*0.25-mid)
	func lathe(c:Vector3,profile:Array,sides:=12) -> void:
		for i in range(profile.size()-1):
			var a:Vector2=profile[i];var b:Vector2=profile[i+1]
			for k in sides:
				var t:=TAU*float(k)/sides;var u:=TAU*float(k+1)/sides
				var p:Array[Vector3]=[c+Vector3(a.x*cos(t),a.y,a.x*sin(t)),c+Vector3(a.x*cos(u),a.y,a.x*sin(u)),c+Vector3(b.x*cos(u),b.y,b.x*sin(u)),c+Vector3(b.x*cos(t),b.y,b.x*sin(t))]
				var mid:Vector3=(p[0]+p[1]+p[2]+p[3])*0.25
				face(p,Vector3(mid.x-c.x,(a.x-b.x)*0.25,mid.z-c.z))
	func finish(parent:Node3D,name_:String) -> MeshInstance3D:
		s.generate_tangents()
		var mesh:=s.commit()
		var node:=MeshInstance3D.new()
		node.name=name_;node.mesh=mesh;node.material_override=material
		parent.add_child(node)
		return node

var rng:=RandomNumberGenerator.new()
var wall:Batch
var trim:Batch
var floor_:Batch
var timber:Batch
var debris:Batch
var masonry_pieces:=0
var triangle_count:=0
var meshes:Array[MeshInstance3D]=[]
var candle_points:Array[Vector3]=[]

static func stone_material(base:Color,rough:float,rock:=true) -> StandardMaterial3D:
	var m:=StandardMaterial3D.new()
	m.albedo_color=base
	m.albedo_texture=load("res://creator/materials/aged_stone_albedo.webp")
	m.normal_enabled=true
	m.normal_texture=load("res://creator/materials/aged_stone_normal.png")
	m.normal_scale=0.95
	m.roughness_texture=load("res://creator/materials/aged_stone_roughness.png")
	m.roughness=rough
	m.metallic_specular=0.55
	m.vertex_color_use_as_albedo=true
	m.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

func vary(batch:Batch,lo:=0.72,hi:=1.12) -> void:
	var k:=rng.randf_range(lo,hi)
	batch.tint=Color(k,k*rng.randf_range(0.95,1.02),k*rng.randf_range(0.91,1.04))

func block(batch:Batch,c:Vector3,d:Vector3,bevel:=0.024,rot:=0.0) -> void:
	vary(batch)
	batch.box(c,d,bevel,rot)
	masonry_pieces+=1

func wall_field(x0:float,x1:float,y0:float,y1:float,z:float,d:=0.34) -> void:
	# Staggered, physically separated stone courses. Opening voids are actual
	# empty geometry, not transparent or textured images.
	var y:=y0;var row:=0
	while y<y1-0.03:
		var h:=minf(rng.randf_range(0.27,0.41),y1-y)
		var x:=x0
		while x<x1-0.025:
			var w:=minf(rng.randf_range(0.44,0.82) if x>x0+0.01 or row%2==0 else rng.randf_range(0.22,0.36),x1-x)
			block(wall,Vector3(x+w*0.5,y+h*0.5,z+rng.randf_range(-0.015,0.015)),Vector3(maxf(0.028,w-0.014),maxf(0.025,h-0.018),d),0.025)
			x+=w
		y+=h;row+=1

func pointed_arch(x:float,y:float,z:float,w:float,band:float,depth:float,n:=9) -> void:
	# Equilateral pointed arch: each half is a circular arc of radius w,
	# centered at the opposite spring. Cut stone wedge blocks make joints.
	for side in [-1.0,1.0]:
		var cx:float=x+side*w*0.5
		for i in n:
			var t0:=float(i)/n;var t1:=float(i+1)/n
			var a:=lerpf(PI,TAU/3.0,t0) if side>0 else lerpf(0.0,PI/3.0,t0)
			var b:=lerpf(PI,TAU/3.0,t1) if side>0 else lerpf(0.0,PI/3.0,t1)
			var lo:=minf(a,b)+0.004;var hi:=maxf(a,b)-0.004
			vary(trim,0.75,1.1)
			trim.wedge(Vector3(cx,y,z),w,w+band,lo,hi,depth)
			masonry_pieces+=1

func pier(x:float,z:float,h:float,r:float) -> void:
	for i in 3:
		block(trim,Vector3(x,0.06+0.10*i,z),Vector3(r*2.6-i*0.045,0.10,r*2.6-i*0.045),0.018)
	var profile:Array=[Vector2(r*1.23,0.30),Vector2(r*1.23,0.37),Vector2(r*1.04,0.44),Vector2(r,0.55)]
	vary(trim);trim.lathe(Vector3(x,0,z),profile,16)
	var y:=0.55
	while y<h-0.28:
		var h0:=minf(0.40,h-0.28-y)
		vary(trim)
		trim.lathe(Vector3(x,0,z),[Vector2(r*0.99,y),Vector2(r,y+0.018),Vector2(r,y+h0-0.018),Vector2(r*0.99,y+h0-0.005)],16)
		y+=h0
	for k in 6:
		var a:=TAU*k/6.0
		var c:=Vector3(x+cos(a)*r*0.92,h*0.53,z+sin(a)*r*0.92)
		block(trim,c,Vector3(r*0.40,h-0.8,r*0.36),0.024,a)
	vary(trim)
	trim.lathe(Vector3(x,0,z),[Vector2(r,h-0.30),Vector2(r*1.05,h-0.24),Vector2(r*1.20,h-0.15),Vector2(r*1.39,h-0.08),Vector2(r*1.39,h)],16)
	block(trim,Vector3(x,h+0.035,z),Vector3(r*2.70,0.09,r*2.70),0.02)

func window(x:float,z:float,w:float) -> void:
	var sill:=1.12;var spring:=2.72
	block(trim,Vector3(x,sill-0.07,z+0.12),Vector3(w+0.32,0.15,0.72),0.035)
	for side in [-1.0,1.0]:
		var px:float=x+side*(w*0.5+0.09)
		for i in 4:
			block(trim,Vector3(px,sill+(spring-sill)*(i+0.5)/4,z),Vector3(0.18,(spring-sill)/4-0.012,0.48),0.017)
	pointed_arch(x,spring,z,w,0.18,0.48,8)
	# Slender stone tracery divides light into two actual lancets.
	for px in [x-w*0.16,x+w*0.16]:
		var small:=w*0.27
		block(trim,Vector3(px-small*0.5,(sill+spring)*0.5,z+0.13),Vector3(0.041,spring-sill,0.17),0.010)
		block(trim,Vector3(px+small*0.5,(sill+spring)*0.5,z+0.13),Vector3(0.041,spring-sill,0.17),0.010)
		pointed_arch(px,spring-0.15,z+0.13,small,0.041,0.18,5)
	block(trim,Vector3(x,(sill+spring)*0.5,z+0.18),Vector3(0.058,spring-sill,0.20),0.008)

func build(parent:Node3D) -> void:
	rng.seed=781323
	wall=Batch.new(stone_material(Color(0.76,0.73,0.69),0.91))
	trim=Batch.new(stone_material(Color(0.90,0.87,0.80),0.79))
	floor_=Batch.new(stone_material(Color(0.75,0.72,0.67),0.48,false))
	debris=Batch.new(stone_material(Color(0.62,0.63,0.59),0.88))
	var wood:=StandardMaterial3D.new()
	wood.albedo_texture=load("res://art/greyhaven/textures/Timber_BaseColor.png")
	wood.normal_enabled=true;wood.normal_texture=load("res://art/greyhaven/textures/Timber_NormalGL.png")
	wood.albedo_color=Color(0.42,0.34,0.26);wood.roughness=0.9;wood.vertex_color_use_as_albedo=true
	timber=Batch.new(wood)
	# Flagstone pavement, solid uneven top surfaces with inlaid joints.
	block(debris,Vector3(0,-0.22,0),Vector3(11,0.16,12),0.013)
	var z0:=-4.7
	for zidx in 16:
		var h:=rng.randf_range(0.47,0.73)
		var x0:=-4.5+(0.27 if zidx%2 else 0.0)
		while x0<4.6:
			var w:=rng.randf_range(0.44,0.80)
			var top:=rng.randf_range(-0.017,0.002)
			block(floor_,Vector3(x0+w*0.5,top-0.072,z0+h*0.5),Vector3(w-0.015,0.144,h-0.018),0.028,rng.randf_range(-0.013,0.013))
			x0+=w
		z0+=h
	# Deep cloister back with actual window apertures.
	var bz:=-3.5
	wall_field(-5.1,5.1,0.0,1.05,bz)
	wall_field(-5.1,-2.99,1.05,4.85,bz)
	wall_field(-1.57,-0.66,1.05,4.85,bz)
	wall_field(0.66,1.57,1.05,4.85,bz)
	wall_field(2.99,5.1,1.05,4.85,bz)
	for x in [-2.25,0.0,2.25]:
		window(x,bz,1.18)
		wall_field(x-0.68,x+0.68,3.9,4.85,bz)
	for x in [-3.52,-1.30,1.30,3.52]:
		pier(x,bz+0.44,3.2,0.17)
	# Dramatic larger nave arch framing the living avatar and real scene.
	for x in [-2.05,2.05]:pier(x,-1.85,2.6,0.25)
	pointed_arch(0.0,2.64,-1.85,3.60,0.23,0.45,15)
	# Near piers create layered depth, pillars at screen edges and side walls.
	for x in [-2.75,2.75]:
		pier(x,0.15,3.3,0.28)
		wall_field(x-0.26,x+0.26,0,2.9,-0.85,1.30)
	# Ruined side wall fragments and broken masonry. Real geometry, not a backdrop.
	for i in 3:
		var z:=-2.72+0.62*i
		block(trim,Vector3(0.0,0.055+0.055*(2-i),z),Vector3(3.1,0.11,0.58),0.025)
	for side in [-1.0,1.0]:
		var x:float=side*2.15
		block(trim,Vector3(x,0.15,-0.60),Vector3(0.84,0.30,0.68),0.04)
		block(wall,Vector3(x,0.52,-0.60),Vector3(0.53,0.49,0.46),0.035)
		block(trim,Vector3(x,0.83,-0.60),Vector3(0.82,0.15,0.66),0.03)
		for i in 4:
			candle_points.append(Vector3(x+rng.randf_range(-0.24,0.24),0.91,-0.60+rng.randf_range(-0.20,0.20)))
		for i in 4:
			candle_points.append(Vector3(side*1.35+rng.randf_range(-0.22,0.22),0.23,-2.72+rng.randf_range(-0.12,0.12)))
	for i in 80:
		var side:float=-1.0 if i%2==0 else 1.0
		var x:=side*rng.randf_range(1.5,4.0)
		var z:=rng.randf_range(-3.4,2.5)
		var size:=Vector3(rng.randf_range(0.07,0.33),rng.randf_range(0.04,0.16),rng.randf_range(0.10,0.35))
		block(debris,Vector3(x,size.y*0.5,z),size,0.025,rng.randf_range(-PI,PI))
	for i in 12:
		block(timber,Vector3(rng.randf_range(2.25,3.75),0.04,rng.randf_range(-2.6,0.2)),Vector3(rng.randf_range(0.3,0.7),0.06,0.09),0.007,rng.randf_range(-PI,PI))
	for x in [-1.9,1.7]:
		# Irregular ruined structures beyond the open windows.
		for i in 6:
			block(wall,Vector3(x+rng.randf_range(-0.35,0.35),0.3+i*0.36,-5.7),Vector3(0.7,0.35,0.48),0.028)
	for pair in [[wall,"Ashlar walls"],[trim,"Gothic arches and mouldings"],[floor_,"Worn flagstone"],[debris,"Scattered ruins"],[timber,"Broken timbers"]]:
		var m:MeshInstance3D=pair[0].finish(parent,pair[1]);meshes.append(m)
		triangle_count+=m.mesh.surface_get_array_len(0)/3
