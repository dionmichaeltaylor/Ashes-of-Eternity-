class_name HollowEntrance extends Node3D
## Fixed-cap physical emergence presentation. No damage, no global random
## draws, no extra attack. Only actual Ashen Hollow siege candidates own it.
var crack: MeshInstance3D
var clumps: MultiMeshInstance3D
var dust: GPUParticles3D
var active := false
var tail := 0.0
var progress := 0.0

func make(game: Node3D) -> HollowEntrance:
	name = "HollowGroundEmergence"
	crack = MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(2.5, 2.5)
	crack.mesh = plane
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/hollow_emergence.gdshader")
	mat.set_shader_parameter("noise_tex",load("res://art/noise.png"))
	crack.material_override = mat
	crack.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(crack)
	crack.position.y = .035
	if game.fx is Fx and game.fx.gore.has("rock"):
		clumps = MultiMeshInstance3D.new()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = game.fx.gore.rock[0]
		mm.instance_count = 10
		clumps.multimesh = mm
		clumps.material_override = game.fx.mats.stone
		clumps.set_instance_shader_parameter("outdoor",true)
		clumps.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		clumps.custom_aabb = AABB(Vector3(-2,-.3,-2),Vector3(4,2.5,4))
		add_child(clumps)
		# Use the existing smoke material/flipbook; fixed GPU seed avoids touching
		# GDScript's gameplay RNG stream. Reused emitter, never one allocation per tick.
		dust = game.fx.brew("smoke",16,{speed = 2.4, damp = 2.8, size = .38, life = 1.45, rad = .35,
			spread = 75.0, gravity = -.65, grow = [[0.0,.4],[1.0,1.4]], offset = .18,
			color = [[0.0,Color(.22,.19,.15,0)],[.12,Color(.22,.19,.15,.52)],[1.0,Color(.17,.15,.12,0)]]})
		dust.use_fixed_seed = true
		dust.seed = 193017
		dust.emitting = false
		add_child(dust)
	visible = false
	return self

func start(at: Vector3) -> void:
	top_level = true
	global_position = at
	global_rotation = Vector3.ZERO
	visible = true
	active = true
	tail = 0.0
	progress = 0.0
	animate(0.0)
	if is_instance_valid(dust):
		dust.position = Vector3(0,.20,0)
		dust.restart()
		dust.emitting = true

func animate(t: float) -> void:
	progress = clampf(t,0.0,1.0)
	crack.set_instance_shader_parameter("phase",progress)
	crack.set_instance_shader_parameter("fade_out",0.0)
	if is_instance_valid(clumps):
		for i in clumps.multimesh.instance_count:
			var angle := float(i) * 2.39996323 + .2
			var u := clampf((progress-.12-float(i%3)*.04)/.88,0.0,1.0)
			var dist := .13 + (.75+.29*float(i%4)/3.0)*u
			var h := maxf(.027,sin(PI*u)*(.42+.33*float(i%3)/2.0))
			var scale := (.65+.38*float(i%5)/4.)*smoothstep(0.0,.12,u)
			var axis := Vector3(.3+sin(angle),.5,.2+cos(angle)).normalized()
			var basis := Basis(axis,angle+u*4.2).scaled(Vector3.ONE*maxf(.001,scale))
			clumps.multimesh.set_instance_transform(i,Transform3D(basis,Vector3(cos(angle)*dist,h,sin(angle)*dist)))

func release() -> void:
	if active:
		animate(1.0)
		tail = 1.8
		active = false

func tick_tail(dt: float) -> void:
	if active or tail <= 0.0:
		return
	tail = maxf(0.0,tail-dt)
	crack.set_instance_shader_parameter("fade_out",1.0-smoothstep(0.0,.9,tail))
	if tail <= .35 and is_instance_valid(clumps):
		clumps.visible = false
	if tail <= 0.0:
		visible = false

func reset() -> void:
	active = false
	tail = 0.0
	visible = false
	if is_instance_valid(dust):
		dust.emitting = false
	if is_instance_valid(clumps):
		clumps.visible = true
