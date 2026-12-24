class_name Stock extends Node3D
## A grazing animal, moved in loose parts.
var g: Node3D
var kind := ""
var head: Node3D
var legs: Array[Node3D] = []
var tail: Node3D
var box := Rect2()
var goal := Vector3.INF
var wait := 0.0
var yaw := 0.0
var ph := 0.0
var walk := 0.0
var graze := 1.0
var t := randf() * 50.0
var panic := 0.0
var call_t := randf_range(4, 30)
func make(game: Node3D, kd: String, at: Vector3, r: Rect2) -> Stock:
	g = game
	kind = kd
	box = r
	var m: Node3D = load("res://art/%s.glb" % kd).instantiate()
	add_child(m)
	for q: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		q.material_override = Body.scrap_mat()
		var n := String(q.name)
		if n.begins_with("Head"):
			head = q
		elif n.begins_with("Leg"):
			legs.append(q)
		elif n.begins_with("Tail"):
			tail = q
	position = Vector3(at.x, g.ground(at.x, at.z), at.z)
	yaw = randf() * TAU
	wait = randf_range(2, 12)
	scale = Vector3.ONE * randf_range(0.93, 1.07)
	return self
func tick(dt: float) -> void:
	t += dt
	panic -= dt
	wait -= dt
	call_t -= dt
	if call_t < 0:
		call_t = randf_range(14, 40)
		if kind == "Sheep":
			g.sfx.play("sheep", position, -10.0, randf_range(0.85, 1.1), 3.0)
		elif kind == "Cow":
			g.sfx.play("sheep", position, -9.0, 0.42, 5.0)
	if wait < 0 and goal == Vector3.INF or panic > 0 and goal == Vector3.INF:
		goal = Vector3(randf_range(box.position.x, box.end.x), 0, randf_range(box.position.y, box.end.y))
	var v := 0.0
	if goal != Vector3.INF:
		var d := goal - position
		d.y = 0
		if d.length() < 0.7:
			goal = Vector3.INF
			wait = randf_range(6, 20)
		else:
			yaw += clampf(Body.wr(atan2(d.x, d.z) - yaw), -1.4 * dt, 1.4 * dt) * (3.0 if panic > 0 else 1.0)
			v = 0.55 if panic <= 0 else 3.4
	walk = lerpf(walk, v, minf(1, dt * 3))
	position += Vector3(sin(yaw), 0, cos(yaw)) * walk * dt
	g.keep_in(self, 0.6)
	position.y = lerpf(position.y, g.ground(position.x, position.z), minf(1, dt * 8))
	ph += dt * walk * (1.5 if kind in ["Sheep", "Pig"] else 0.95)
	graze = lerpf(graze, 1.0 if walk < 0.1 and panic <= 0 and sin(t * 0.21) > -0.35 else 0.0, minf(1, dt * 1.3))
	var amp := minf(1.0, walk * 1.6) * (0.30 if panic <= 0 else 0.62)
	for i in legs.size():
		var o: float = [0.0, 0.5, 0.75, 0.25][i % 4] if panic <= 0 else [0.0, 0.1, 0.5, 0.6][i % 4]
		legs[i].rotation.x = sin((ph + o) * TAU) * amp
	if head:
		head.rotation = Vector3(graze * (0.85 if kind != "Horse" else 0.98) + sin(t * 2.4) * 0.035 * graze - 0.05 * sin(ph * TAU * 2.0) * amp, sin(t * 0.37) * 0.35 * (1.0 - graze * 0.7), 0)
	if tail:
		tail.rotation = Vector3(0.15, 0, pow(maxf(0.0, sin(t * 0.9)), 6.0) * 0.8 * sin(t * 9.0))
	rotation.y = yaw
