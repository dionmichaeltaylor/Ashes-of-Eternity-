class_name Magic extends Node3D
## What comes out of the staff. Fire, water, earth, lightning and the stars each move, sound and hurt in their own way.
const NAMES := ["Fire", "Water", "Earth", "Lightning", "Celestial"]
const CALLS := ["Meteor", "Drowning Frost", "Earthrend", "Stormfall", "Falling Star"]
const TINT := [Color(1.0, 0.40, 0.11), Color(0.28, 0.66, 1.0), Color(0.72, 0.66, 0.22), Color(0.52, 0.60, 1.0), Color(0.66, 0.46, 1.0)]
const HOT := [[0.0, Color(1, 0.85, 0.6)], [0.4, Color(1, 0.45, 0.15)], [1.0, Color(0.8, 0.08, 0.0, 0.0)]]
var g: Node3D
var fx: Fx
var am := ArrayMesh.new()
var ribbons: Array = []
var shots: Array = []
var wells: Array = []
var bits: Array[MeshInstance3D] = []   # what hangs round the head of the staff
var orb: MeshInstance3D
var sign_: MeshInstance3D
var sign_k := 0.0
var wait := 0.0
var sprout := 0.0
var life := 0.0
var gather: Array = []
var mats := {}
func make(game: Node3D) -> Magic:
	g = game
	fx = game.fx
	var m := MeshInstance3D.new()
	m.mesh = am
	m.material_override = fx.sh("trail")
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.custom_aabb = AABB(Vector3(-20, -3, -20), Vector3(40, 24, 40))
	add_child(m)
	mats.crystal = fx.sh("crystal")
	mats.orb = fx.sh("orb")
	mats.sigil = fx.sh("sigil")
	mats.well = fx.sh("well")
	orb = ball(0.16)
	add_child(orb)
	sign_ = plane(3.6, mats.sigil)
	add_child(sign_)
	return self
func ball(r: float) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2
	s.radial_segments = 20
	s.rings = 12
	m.mesh = s
	m.material_override = mats.orb
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m
func plane(size: float, mt: Material) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(size, size)
	m.mesh = q
	m.material_override = mt
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m
func bit(kind: String, s: float, c: Color, glow := 0.4) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = fx.gore["rock"][0] if kind == "rock" else fx.crystal_mesh() if kind == "crystal" else fx.drop_mesh()
	m.material_override = fx.mats.stone if kind == "rock" else mats.crystal if kind == "crystal" else fx.mats.drop
	m.scale = Vector3.ONE * s
	if kind == "crystal":
		m.set_instance_shader_parameter("tint", Color(c, 1.0))
		m.set_instance_shader_parameter("heat", glow)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m

# ---------------------------------------------------------------- ribbons of light
## kind: 0 flame, 1 water, 2 lightning, 3 starlight, 4 roots
func ribbon(kind: int, c: Color, w: float, keep: int, last := 0.35) -> Dictionary:
	var r := {k = kind, c = c, w = w, n = keep, p = PackedVector3Array(), t = 0.0, last = last, live = true, s = randf(), fade = 1.0, flat = false}
	ribbons.append(r)
	return r
func line(kind: int, pts: PackedVector3Array, c: Color, w: float, last: float, flat := false) -> void:
	ribbons.append({k = kind, c = c, w = w, n = pts.size(), p = pts, t = 0.0, last = last, live = false, s = randf(), fade = 1.0, flat = flat})
func draw_ribbons(dt: float) -> void:
	am.clear_surfaces()
	var total := 0
	var idx := 0
	for i in range(ribbons.size() - 1, -1, -1):
		var r: Dictionary = ribbons[i]
		if not r.live:
			r.t += dt
			r.fade = 1.0 - r.t / r.last
			if r.fade <= 0.0:
				ribbons.remove_at(i)
				continue
		var n: int = r.p.size()
		if n > 1:
			total += n * 2
			idx += (n - 1) * 6
	if total == 0:
		return
	var V := PackedVector3Array()
	var C := PackedColorArray()
	var U := PackedVector2Array()
	var W := PackedVector2Array()
	var I := PackedInt32Array()
	V.resize(total)
	C.resize(total)
	U.resize(total)
	W.resize(total)
	I.resize(idx)
	var v := 0
	var q := 0
	var eye: Vector3 = g.cam.global_position
	for r in ribbons:
		var P: PackedVector3Array = r.p
		var n := P.size()
		if n < 2:
			continue
		var L := 0.0
		var kind: int = r.k
		var even := kind == 2 or kind == 4
		var c: Color = r.c
		var two := Vector2(kind, r.s)
		for j in n:
			var here := P[j]
			var s: Vector3 = (P[mini(j + 1, n - 1)] - P[maxi(j - 1, 0)]).cross(Vector3.UP if r.flat else eye - here).normalized()
			var t := j / float(n - 1)
			var w: float = r.w
			if not even:
				w *= sqrt(t)
			if kind == 1:
				w *= sin(minf(1.0, (1.0 - t) * 5.0) * PI * 0.5)
			if j > 0:
				L += here.distance_to(P[j - 1])
				I[q] = v - 2
				I[q + 1] = v - 1
				I[q + 2] = v + 1
				I[q + 3] = v - 2
				I[q + 4] = v + 1
				I[q + 5] = v
				q += 6
			c.a = r.fade * (1.0 if even else t)
			V[v] = here - s * w
			V[v + 1] = here + s * w
			C[v] = c
			C[v + 1] = c
			U[v] = Vector2(L, 0)
			U[v + 1] = Vector2(L, 1)
			W[v] = two
			W[v + 1] = two
			v += 2
	var A := []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = V
	A[Mesh.ARRAY_COLOR] = C
	A[Mesh.ARRAY_TEX_UV] = U
	A[Mesh.ARRAY_TEX_UV2] = W
	A[Mesh.ARRAY_INDEX] = I
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
func push(r: Dictionary, p: Vector3) -> void:
	var P: PackedVector3Array = r.p
	P.append(p)
	if P.size() > r.n:
		P.remove_at(0)
	r.p = P
func bolt(a: Vector3, b: Vector3, c: Color, w := 0.10, rough := 0.16, forks := 2, last := 0.22) -> void:
	var P := PackedVector3Array([a, b])
	var amp := a.distance_to(b) * rough
	for k in (5 if forks > 0 else 4):
		var Q := PackedVector3Array()
		for i in P.size() - 1:
			Q.append(P[i])
			Q.append((P[i] + P[i + 1]) * 0.5 + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * amp)
		Q.append(P[-1])
		P = Q
		amp *= 0.52
	line(2, P, c, w, last * randf_range(0.8, 1.3))
	for i in forks:
		var s := P[randi_range(3, P.size() - 6)]
		bolt(s, s + (b - a) * randf_range(0.12, 0.30) + Vector3(randf_range(-1, 1), randf_range(-0.7, 0.4), randf_range(-1, 1)) * a.distance_to(b) * 0.16, c, w * 0.5, rough, 0, last * 0.7)

# ---------------------------------------------------------------- the ordinary attack
func hurt(e: Enemy, d: float, dir: Vector3, o := {}) -> void:
	e.hurt(d, dir, o)
func near(at: Vector3, r: float) -> Array:
	return g.enemies.filter(func(e): return e.alive and not (e.state == "rise" and e.time < 0) and Vector2(e.position.x - at.x, e.position.z - at.z).length() < r + e.rad())
func basic(P: Player, a: Vector3, combo: String) -> void:
	if P.dead:
		return
	var at := P.tip()
	var fan := combo == "sweep"
	var c: Color = TINT[P.el]
	fx.flash(at, c, 2.6, 5.5, 0.22)
	g.kick(a, 0.05)
	match P.el:
		0:
			fx.burst("fire", at, 8, {dir = a, spread = 24.0, speed = 4.5, damp = 5.0, size = 0.24, life = 0.32, rad = 0.05, offset = 0.2})
			fx.burst("spark", at, 16, {dir = a, spread = 34.0, speed = 8.0, damp = 2.0, gravity = -3.0, size = 0.030, life = 0.45, swirl = 1.0, color = HOT})
			if fan:
				for i in 5:
					fire(at, a.rotated(Vector3.UP, (i - 2) * 0.24), 12.0, 0.38, 0.0, i)
			else:
				for i in 2: # two flames winding round each other
					fire(at, a, 15.0, 0.85, 0.34, i)
		1:
			fx.burst("drop", at, 16, {dir = a, spread = 30.0, speed = 6.0, gravity = -9.0, size = 0.045, life = 0.5, rad = 0.05})
			for i in (3 if fan else 2):
				var q := {k = "water", p = at, v = a.rotated(Vector3.UP, (i - 1) * 0.30 if fan else 0.0) * 13.0, t = 0.0, life = 0.62 if fan else 0.85, dmg = 15.0, amp = 0.40, ph = i * PI + randf(), w = 8.0, pierce = true, hit = {}}
				q.rib = ribbon(1, c, 0.17, 20, 0.45)
				q.rib2 = ribbon(1, Color(0.55, 0.85, 1.0), 0.07, 14, 0.4)
				shots.append(q)
		2:
			for i in (4 if fan else 3): # stones lift, hang for a moment, and go
				var s := bit("rock" if i % 3 else "crystal", randf_range(1.2, 1.9) if i % 3 else 0.16, c, 2.0)
				add_child(s)
				var d := a.rotated(Vector3.UP, (i - 1.5) * 0.26 if fan else (i - 1) * 0.05)
				var side := a.cross(Vector3.UP) * (i - 1) * 0.42
				shots.append({k = "stone", p = at + side, v = d * 19.0, t = -0.05 - 0.07 * i, life = 0.7, dmg = 15.0, m = s, hit = {}, spin = Vector3(randf(), randf(), randf()).normalized()})
				fx.dust(P.position + side * 1.5 + a * 0.6, 3, 0.5)
		3:
			var used := {}
			for i in (3 if fan else 1):
				chain(at, a.rotated(Vector3.UP, (i - 1) * 0.45 if fan else 0.0), 4 if not fan else 2, 19.0 if not fan else 13.0, used)
		4:
			for i in (4 if fan else 3):
				var d := a.rotated(Vector3.UP, (i - 1.5) * 0.7 if fan else (i - 1) * 0.55) + Vector3(0, 0.25, 0)
				var q := {k = "star", p = at, v = d * 9.0, t = 0.0, life = 1.3, dmg = 13.0, hit = {}, home = true}
				q.rib = ribbon(3, c.lerp(Color(1, 0.88, 0.6), 0.5 * (i % 2)), 0.075, 22, 0.4)
				q.m = ball(0.13)
				q.m.set_instance_shader_parameter("tint", Color(1.0, 0.88, 0.75, 1.0))
				add_child(q.m)
				shots.append(q)
			fx.burst("star", at, 8, {dir = a, spread = 60.0, speed = 3.0, damp = 3.0, size = 0.06, life = 0.6})
func fire(at: Vector3, d: Vector3, v: float, life_: float, amp: float, i: int) -> void:
	var q := {k = "fire", p = at, v = d * v, t = 0.0, life = life_, dmg = 20.0, amp = amp, ph = i * PI, w = 13.0, hit = {}}
	q.rib = ribbon(0, TINT[0], 0.15, 12, 0.25)
	q.m = ball(0.15)
	q.m.set_instance_shader_parameter("tint", Color(1.0, 0.42, 0.10, 1.0))
	add_child(q.m)
	shots.append(q)
func chain(at: Vector3, a: Vector3, jumps: int, dmg: float, used: Dictionary) -> void:
	var p := at
	for j in jumps:
		var best: Enemy = null
		var bd := 99.0
		for e in near(p, 9.0 if j == 0 else 4.2):
			if used.has(e):
				continue
			var d: Vector3 = e.position - p
			d.y = 0
			var l := d.length() * (1.0 if j > 0 else 2.0 - d.normalized().dot(a))
			if (j > 0 or d.normalized().dot(a) > 0.45) and l < bd:
				bd = l
				best = e
		if best == null:
			if j == 0:
				var q := at + a * 5.0 - Vector3(0, at.y - 0.1, 0)
				bolt(at, q, TINT[3], 0.09, 0.14, 3)
				zap(q, 0.6)
			return
		used[best] = true
		var c := best.chest()
		bolt(p, c, TINT[3], 0.11 if j == 0 else 0.08, 0.13, 2 if j == 0 else 1)
		zap(c, 1.0)
		best.shock = 0.5
		hurt(best, dmg * pow(0.82, j), (best.position - p).normalized(), {push = 2.0})
		p = c
func zap(at: Vector3, k: float) -> void:
	fx.flash(at, Color(0.60, 0.70, 1.0), 9.0 * k, 7.0, 0.16)
	fx.burst("mote", at, int(16 * k), {speed = 7.0 * k, gravity = -9.0, damp = 1.0, size = 0.026, life = 0.4, color = [[0.0, Color(0.85, 0.92, 1)], [0.5, Color(0.45, 0.6, 1)], [1.0, Color(0.2, 0.2, 1.0, 0)]]})
func land(q: Dictionary, e: Enemy) -> void:
	var d: Vector3 = q.v
	d.y = 0
	d = d.normalized()
	match q.k:
		"fire":
			fx.flash(q.p, TINT[0], 6.0, 6.5, 0.25)
			fx.burst("fire", q.p, 10, {speed = 4.0, damp = 5.0, size = 0.42, life = 0.45, rad = 0.12, offset = 0.12, grow = [[0.0, 0.5], [1.0, 1.2]]})
			fx.burst("spark", q.p, 24, {dir = -d + Vector3(0, 0.8, 0), spread = 75.0, speed = 8.0, gravity = -10.0, size = 0.035, life = 0.55, color = HOT})
			fx.burst("smoke", q.p, 4, {speed = 1.2, gravity = 1.0, damp = 1.5, size = 0.45, life = 0.9, rad = 0.1, offset = 0.2, color = [[0.0, Color(0.10, 0.05, 0.03, 0.0)], [0.2, Color(0.06, 0.05, 0.045, 0.45)], [1.0, Color(0.03, 0.03, 0.03, 0.0)]]})
			for o in near(q.p, 1.0):
				o.burn = maxf(o.burn, 2.0)
				hurt(o, q.dmg * (1.0 if o == e else 0.55), d, {push = 2.6})
		"water":
			fx.burst("drop", q.p, 16, {dir = d + Vector3(0, 0.7, 0), spread = 45.0, speed = 5.0, gravity = -10.0, size = 0.05, life = 0.5, rad = 0.15})
			fx.burst("smoke", q.p, 4, {speed = 1.4, damp = 2.0, size = 0.38, life = 0.55, offset = 0.3, color = [[0.0, Color(0.35, 0.5, 0.62, 0.30)], [1.0, Color(0.3, 0.45, 0.6, 0.0)]]})
			e.chill = 2.0
			hurt(e, q.dmg, d, {push = 3.4})
		"stone":
			fx.dust(q.p - Vector3(0, 0.15, 0), 6, 0.7)
			fx.rocks(q.p, 3, 2.6, false, 0.5)
			fx.burst("spark", q.p, 8, {speed = 4.0, gravity = -9.0, size = 0.022, life = 0.35})
			g.shake(0.10)
			if e:
				hurt(e, q.dmg, d, {push = 5.0, stagger = true})
		"star":
			fx.flash(q.p, TINT[4], 5.0, 5.0, 0.25)
			fx.burst("star", q.p, 10, {speed = 3.2, damp = 2.5, size = 0.075, life = 0.6})
			if e:
				hurt(e, q.dmg, d, {push = 1.6})

# ---------------------------------------------------------------- the great ones, stronger the longer they were held
func special(P: Player, at: Vector3, a: Vector3, c: float) -> void:
	if P.dead:
		return
	var k := 1.0 + 0.8 * c
	at.y = g.ground(at.x, at.z)
	fx.flash(P.tip(), TINT[P.el], 9.0, 9.0, 0.45)
	match P.el:
		0:
			fx.meteor(at, k)
			if c > 0.6:
				for i in 2:
					fx.after(0.35 + 0.28 * i, func(): fx.meteor(at + Vector3(randf_range(-3, 3), 0, randf_range(-2.4, 2.4)), 0.7))
		1: drown(at, k)
		2: rend(P.position + a * 1.0, a, k)
		3: storm(at, k)
		4: star_fall(at, k)
func circle(at: Vector3, r: float, c: Color, last: float) -> void:
	var m := plane(r * 2, mats.sigil)
	add_child(m)
	m.global_position = at + Vector3(0, 0.03, 0)
	m.set_instance_shader_parameter("tint", Color(c, 1))
	fx.grown.append({m = m, t = 0.0, kind = "sigil", last = last, c = c})
func grow(at: Vector3, tall: float, wide: float, lean: Vector3, c: Color, last: float, delay := 0.0, glow := 1.0) -> void:
	var m := bit("crystal", 1.0, c, glow)
	if glow <= 0.0: # plain stone
		m.material_override = fx.mats.stone
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(m)
	var y := (Vector3.UP + lean).normalized()
	var x := y.cross(Vector3(0.3, 0, 1)).normalized().rotated(y, randf() * TAU)
	m.global_transform = Transform3D(Basis(x, y, x.cross(y)), at)
	m.visible = false
	fx.grown.append({m = m, t = -delay, kind = "crystal", last = last, s = Vector3(wide, tall, wide), b = m.basis, at = at, c = c})
func drown(at: Vector3, k: float) -> void:
	circle(at, 3.4, TINT[1], 1.5)
	for i in 5: # streams wind upward and close in
		var R := ribbon(1, TINT[1] if i % 2 else Color(0.5, 0.85, 1.0), 0.26, 26, 0.5)
		shots.append({k = "spout", p = at, v = Vector3.ZERO, t = 0.0, life = 0.62, rib = R, ph = i * TAU / 5, hit = {}, dmg = 0.0})
	fx.burst("drop", at + Vector3(0, 0.3, 0), 48, {spread = 40.0, speed = 9.0, gravity = -11.0, size = 0.06, life = 1.0, rad = 1.6, explode = 0.3})
	fx.after(0.62, func():
		g.shake(0.55)
		g.stop(0.04)
		fx.flash(at + Vector3(0, 1.4, 0), Color(0.45, 0.78, 1.0), 13.0, 13.0, 0.6)
		fx.ring(at, 0.55, 11.0)
		fx.burst("smoke", at + Vector3(0, 0.3, 0), 24, {speed = 5.5, damp = 3.2, size = 1.0, life = 1.7, rad = 1.0, spread = 88.0, offset = 0.2, grow = [[0.0, 0.5], [1.0, 1.7]], color = [[0.0, Color(0.42, 0.56, 0.66, 0.0)], [0.12, Color(0.34, 0.47, 0.58, 0.34)], [1.0, Color(0.25, 0.36, 0.46, 0.0)]]})
		fx.burst("mote", at + Vector3(0, 0.6, 0), 64, {speed = 9.0, gravity = -5.0, damp = 2.0, size = 0.030, life = 1.1, rad = 0.8, color = [[0.0, Color(0.8, 0.95, 1)], [1.0, Color(0.2, 0.5, 1.0, 0)]]})
		for i in 5: # clusters that burst from one root, leaning away from the middle
			var t := i * TAU / 5 + randf_range(-0.3, 0.3)
			var r := 0.0 if i == 0 else randf_range(1.5, 2.6)
			var root := at + Vector3(cos(t), 0, sin(t)) * r
			root.y = g.ground(root.x, root.z)
			for j in 7:
				var q := j * TAU / 7 + randf()
				var o := Vector3(cos(q), 0, sin(q))
				var mid := j == 0
				grow(root + o * (0.0 if mid else randf_range(0.10, 0.34)), randf_range(1.2, 1.7) * (1.2 if i == 0 else 0.8) if mid else randf_range(0.4, 0.95), randf_range(0.24, 0.34) if mid else randf_range(0.13, 0.24), o * (0.08 if mid else randf_range(0.35, 0.95)), Color(0.24, 0.46, 0.66), randf_range(2.2, 2.8), r * 0.05 + randf() * 0.05, 0.16)
		fx.frost(at, 3.6)
		for e in near(at, 3.9):
			e.frozen = 2.4 if not e.k.has("slam") else 1.0
			e.chill = 4.5
			hurt(e, 44.0 * k, (e.position - at).normalized(), {}))
func rend(from: Vector3, a: Vector3, k: float) -> void:
	var side := a.cross(Vector3.UP)
	g.shake(0.4)
	for i in 3: # glowing roots run ahead of the stone
		var P := PackedVector3Array()
		var w := randf() * 9.0
		for j in 26:
			var t := j / 25.0
			var q := from + a * t * 9.5 + side * ((i - 1) * 0.55 * t + sin(t * 9.0 + w) * 0.35 + sin(t * 23.0 + w) * 0.10)
			P.append(Vector3(q.x, g.ground(q.x, q.z) + 0.12, q.z))
		line(4, P, Color(0.95, 0.62, 0.14), 0.10, 1.6, true)
	var hit := {}
	for i in 11:
		var p := from + a * (0.6 + i * 0.84)
		if g.blocked(p):
			break
		fx.after(i * 0.042, func():
			p.y = g.ground(p.x, p.z)
			var big := 0.8 + 0.07 * i
			for j in 4: # mostly the floor itself, split open round a few lit crystals
				var o := side * randf_range(-0.75, 0.75) + a * randf_range(-0.45, 0.45)
				var lit := j == 0
				grow(p + o, randf_range(0.7, 1.7) * big * (1.0 if lit else 0.8), randf_range(0.20, 0.34) * big * (0.8 if lit else 1.5), o * randf_range(0.2, 0.9) + a * randf_range(0.0, 0.30), Color(0.72, 0.36, 0.08) if lit else Color(0.17, 0.145, 0.125), randf_range(1.4, 2.0) + i * 0.05, randf() * 0.06, 0.9 if lit else 0.0)
			fx.dust(p, 6, 1.1)
			fx.rocks(p + Vector3(0, 0.2, 0), 3, 4.6, false, 0.8)
			g.shake(0.16)
			for e in near(p, 1.25):
				if not hit.has(e):
					hit[e] = true
					hurt(e, 60.0 * k, (a + side * randf_range(-0.3, 0.3) + Vector3(0, 0.4, 0)).normalized(), {push = 4.0, lift = 5.4, burst = true, limb = 1.3}))
func storm(at: Vector3, k: float) -> void:
	circle(at, 3.6, TINT[3], 1.7)
	fx.burst("smoke", at + Vector3(0, 6.5, 0), 16, {speed = 2.0, damp = 1.0, size = 1.7, life = 1.9, rad = 2.6, offset = 0.3, color = [[0.0, Color(0.05, 0.055, 0.09, 0.0)], [0.3, Color(0.04, 0.045, 0.075, 0.55)], [1.0, Color(0.03, 0.03, 0.05, 0.0)]]})
	for i in int(9 * k):
		fx.after(0.18 + i * 0.105 + randf() * 0.05, func():
			var l := near(at, 5.0)
			var p := at + Vector3(randf_range(-3.4, 3.4), 0, randf_range(-3.0, 3.0))
			if not l.is_empty() and randf() < 0.85:
				p = l.pick_random().position
			p.y = g.ground(p.x, p.z)
			bolt(p + Vector3(randf_range(-1.6, 1.6), 9.5, randf_range(-1.6, 0.4)), p, TINT[3], 0.17, 0.09, 4, 0.28)
			bolt(p + Vector3(0, 0.15, 0), p + Vector3(randf_range(-2, 2), 0.1, randf_range(-2, 2)), TINT[3], 0.05, 0.2, 1, 0.3)
			zap(p + Vector3(0, 0.6, 0), 1.8)
			fx.scorch(p, 1.5, Color(0.5, 0.6, 1.0))
			g.shake(0.22)
			for e in near(p, 1.2):
				e.shock = 0.9
				hurt(e, 36.0, (e.position - p).normalized() + Vector3(0, 0.3, 0), {push = 3.0, burst = randf() < 0.4}))
func star_fall(at: Vector3, k: float) -> void:
	circle(at, 3.9, TINT[4], 2.2)
	var m := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(6.4, 6.4)
	m.mesh = q
	m.material_override = mats.well
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	m.global_position = at + Vector3(0, 1.5, 0)
	m.set_instance_shader_parameter("k", 0.0)
	var R := []
	for i in 6:
		R.append(ribbon(3, TINT[4] if i % 2 else Color(1.0, 0.82, 0.5), 0.055, 26, 0.4))
	wells.append({m = m, at = at, t = 0.0, k = k, r = R})
func collapse(w: Dictionary) -> void:
	var at: Vector3 = w.at + Vector3(0, 1.3, 0)
	g.shake(0.9)
	g.stop(0.05)
	fx.flash(at, Color(0.80, 0.62, 1.0), 13.0, 15.0, 0.6)
	fx.ring(w.at, 0.6, 14.0)
	fx.burst("star", at, 40, {speed = 9.0, damp = 3.5, size = 0.13, life = 1.3, rad = 0.4, swirl = 1.0})
	fx.burst("mote", at, 96, {speed = 14.0, damp = 2.0, gravity = -2.0, size = 0.036, life = 1.0, color = [[0.0, Color(1, 0.95, 0.85)], [0.4, Color(0.8, 0.65, 1)], [1.0, Color(0.35, 0.15, 1.0, 0)]]})
	for i in 14:
		var d := Vector3(randf_range(-1, 1), randf_range(-0.1, 0.9), randf_range(-1, 1)).normalized()
		line(3, PackedVector3Array([at + d * 0.4, at + d * 1.8, at + d * randf_range(3.0, 5.4)]), Color(1.0, 0.88, 0.75), 0.05, 0.4)
	for e in near(w.at, 4.0):
		var v: Vector3 = (e.position - w.at)
		v.y = 0
		var f := 1.0 - 0.45 * minf(1.0, v.length() / 4.0)
		v = (v.normalized() if v.length() > 0.1 else Vector3.RIGHT) + Vector3(0, 0.4, 0)
		hurt(e, 82.0 * w.k * f, v.normalized(), {push = 8.0 * f, lift = 5.8 * f, burst = true, limb = 1.6})

# ---------------------------------------------------------------- the staff's own temper
func wake(P: Player) -> void:
	for b in bits:
		b.queue_free()
	bits.clear()
	var c: Color = TINT[P.el]
	for i in [0, 5, 4, 0, 6][P.el]:
		var b := bit(["", "drop", "rock", "", "crystal"][P.el], [0.0, 0.055, 0.42, 0.0, 0.030][P.el] * randf_range(0.7, 1.3), Color(1.0, 0.9, 0.75), 4.0)
		add_child(b)
		b.global_position = P.tip()
		bits.append(b)
	orb.set_instance_shader_parameter("tint", Color(c, 1))
	fx.flash(P.tip(), c, 5.0, 6.0, 0.4)
	fx.burst(["spark", "drop", "mote", "mote", "star"][P.el], P.tip(), 16, {speed = 2.8, damp = 2.0, size = [0.03, 0.04, 0.03, 0.025, 0.07][P.el], life = 0.6, color = HOT if P.el == 0 else [[0.0, Color(c.lerp(Color.WHITE, 0.5), 1.0)], [1.0, Color(c, 0.0)]]})
func temper(P: Player, dt: float) -> void:
	var t := P.tip()
	var c: Color = TINT[P.el]
	var quick := 1.0 + 3.0 * P.charge if P.charging else 1.0
	wait -= dt * quick
	for i in bits.size():
		var a := life * (1.5 + 0.21 * i) * (1.0 if i % 2 else -1.0) + i * 2.4
		var r := 0.21 + 0.05 * sin(life * 1.7 + i)
		var to := t + Vector3(cos(a) * r, sin(life * 2.1 + i * 1.9) * 0.13, sin(a) * r)
		bits[i].global_position = bits[i].global_position.lerp(to, minf(1, dt * 14))
		bits[i].rotate(Vector3(0.4, 0.8, 0.3).normalized(), dt * 2.5)
		bits[i].visible = P.visible
	if wait > 0 or not P.visible or P.dead:
		return
	match P.el:
		0:
			wait = 0.16
			fx.burst("fire", t - Vector3(0, 0.05, 0), 2, {dir = Vector3.UP, spread = 18.0, speed = 0.7, size = 0.15, life = 0.5, rad = 0.04, offset = 0.35, grow = [[0.0, 0.8], [1.0, 0.6]]})
			fx.burst("spark", t, 2, {dir = Vector3.UP, spread = 40.0, speed = 1.1, gravity = 0.8, size = 0.014, life = 1.1, swirl = 1.4, color = HOT})
			for b in g.room.braziers: # nearby fires lean towards it
				var q := Vector3(b[0], b[1] + 0.2, b[2])
				if q.distance_to(t) < 4.5:
					fx.burst("spark", q, 4, {dir = t - q + Vector3(0, 0.6, 0), spread = 9.0, speed = 4.2, damp = 0.4, size = 0.018, life = 0.9, rad = 0.12, swirl = 0.5, color = HOT})
		1:
			wait = 0.5
			fx.burst("drop", t - Vector3(0, 0.1, 0), 1, {dir = Vector3.DOWN, spread = 8.0, speed = 0.3, gravity = -7.0, size = 0.03, life = 0.6, rad = 0.05})
		2:
			wait = 0.9
			if P.gait < 0.1 and P.move == "": # things grow where he stands still
				var a := randf() * TAU
				var o := Vector3(cos(a), 0, sin(a))
				var q := P.position + o * randf_range(0.45, 0.95)
				grow(q, randf_range(0.10, 0.24), randf_range(0.03, 0.06), o * 0.5, Color(0.85, 0.66, 0.22), 3.0, 0.0, 1.4)
				line(4, PackedVector3Array([P.position + o * 0.2 + Vector3(0, 0.05, 0), P.position + o * 0.4 + o.cross(Vector3.UP) * 0.1 + Vector3(0, 0.05, 0), q + Vector3(0, 0.05, 0)]), Color(0.9, 0.6, 0.15), 0.030, 2.2, true)
		3:
			wait = randf_range(0.05, 0.38)
			var a := Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized()
			bolt(t - a * 0.12, t + a * randf_range(0.12, 0.42), c, 0.020, 0.26, 0, 0.12)
		4:
			wait = 0.22
			fx.burst("star", t, 2, {speed = 0.5, damp = 0.4, size = 0.035, life = 1.2, rad = 0.22})
func charge(P: Player, dt: float) -> void:
	var k := P.charge if P.charging else 0.0
	var t := P.tip()
	orb.visible = k > 0.02
	orb.global_position = t
	orb.scale = Vector3.ONE * (0.4 + 1.5 * k + 0.12 * sin(life * 24) * k)
	sign_k = move_toward(sign_k, 1.0 if P.charging else 0.0, dt * (2.4 if P.charging else 4.0))
	sign_.visible = sign_k > 0.01
	sign_.global_position = P.position + Vector3(0, 0.03, 0)
	sign_.set_instance_shader_parameter("open", 0.3 + 0.7 * sign_k)
	sign_.set_instance_shader_parameter("tint", Color(TINT[P.el] * 0.8, sign_k))
	if P.charging and gather.is_empty():
		for i in 4:
			gather.append(ribbon([0, 1, 4, 2, 3][P.el], TINT[P.el], [0.07, 0.07, 0.035, 0.03, 0.045][P.el], 18, 0.25))
	elif not P.charging and not gather.is_empty():
		for r in gather:
			r.live = false
		gather.clear()
	for i in gather.size(): # power winding in from the dark
		var u := fposmod(life * 1.15 + i * 0.25, 1.0)
		var a := i * 1.57 + life * 5.0 + u * 5.0
		var r := (1.0 - u) * 1.35 + 0.06
		if u < 0.05:
			gather[i].p = PackedVector3Array()
		push(gather[i], t + Vector3(cos(a) * r, (1.0 - u) * (0.7 if i % 2 else -0.6), sin(a) * r))
func tick(dt: float) -> void:
	life += dt
	var P: Player = g.player
	temper(P, dt)
	charge(P, dt)
	for i in range(shots.size() - 1, -1, -1):
		var q: Dictionary = shots[i]
		q.t += dt
		if q.k == "stone" and q.t < 0:
			q.p.y += dt * 2.2
			q.m.global_position = q.p
			q.m.rotate(q.spin, dt * 9)
			continue
		if q.k == "spout":
			var u: float = q.t / q.life
			var a: float = q.ph + u * 8.5
			var r := 2.9 * (1.0 - u * u) + 0.25
			push(q.rib, q.p + Vector3(cos(a) * r, 0.2 + u * u * 3.4, sin(a) * r))
			if u >= 1:
				q.rib.live = false
				shots.remove_at(i)
			continue
		if q.has("home"):
			var best: Enemy = null
			var bd := 8.0
			for e in near(q.p, 8.0):
				var l: float = e.chest().distance_to(q.p) + (4.0 if (absi(e.get_instance_id()) + i) % 3 else 0.0)
				if l < bd:
					bd = l
					best = e
			if best:
				q.v = q.v.slerp((best.chest() - q.p).normalized() * q.v.length(), minf(1, dt * (3.0 + q.t * 14.0)))
			q.v *= 1.0 + dt * 1.2
			q.v.y = maxf(q.v.y, -4.0)
		q.p += q.v * dt
		var at: Vector3 = q.p
		if q.has("amp") and q.amp > 0:
			var d: Vector3 = q.v.normalized()
			var s := d.cross(Vector3.UP).normalized()
			var e2 := s.cross(d)
			var o := minf(1.0, q.t * 6.0) * float(q.amp)
			at += s * cos(q.ph + q.t * q.w) * o + e2 * sin(q.ph + q.t * q.w) * o * 0.7
		if q.has("m"):
			q.m.global_position = at
			if q.k == "stone":
				q.m.rotate(q.spin, dt * 13)
		if q.has("rib"):
			push(q.rib, at)
		if q.has("rib2"):
			push(q.rib2, at + Vector3(sin(life * 31), cos(life * 27), sin(life * 23)) * 0.14)
			if randf() < dt * 14:
				fx.burst("drop", at, 2, {speed = 1.0, gravity = -8.0, size = 0.035, life = 0.45})
		var gone: bool = q.t > q.life or g.blocked(q.p) or absf(q.p.x) > 11.6 or q.p.z < -9.6 or q.p.z > 8.8
		var got: Enemy = null
		for e in near(q.p, 0.34):
			if not q.hit.has(e) and absf(e.chest().y - q.p.y) < 1.5:
				q.hit[e] = true
				got = e
				land(q, e)
				if not q.has("pierce"):
					break
		if gone or (got and not q.has("pierce")):
			if got == null and q.k != "water" and q.t <= q.life:
				land(q, null)
			if q.has("m"):
				q.m.queue_free()
			for n in ["rib", "rib2"]:
				if q.has(n):
					q[n].live = false
			shots.remove_at(i)
	for i in range(wells.size() - 1, -1, -1):
		var w: Dictionary = wells[i]
		w.t += dt
		var u: float = w.t / 1.55
		w.m.set_instance_shader_parameter("k", smoothstep(0.0, 0.25, u) * (1.0 - smoothstep(0.93, 1.0, u)))
		for j in w.r.size():
			var a: float = j * TAU / 6 - w.t * (4.0 + 3.0 * u)
			var r := 2.9 * (1.0 - u * 0.75)
			push(w.r[j], w.at + Vector3(cos(a) * r, 1.5 + sin(a * 2.0 + j) * 0.4, sin(a) * r))
		for e in near(w.at, 6.0):
			var d: Vector3 = w.at - e.position
			d.y = 0
			if d.length() > 0.5:
				e.vel += d.normalized() * dt * (26.0 if not e.k.has("slam") else 10.0)
				e.stun = maxf(e.stun, 0.12)
		if u >= 1.0:
			collapse(w)
			for r in w.r:
				r.live = false
			w.m.queue_free()
			wells.remove_at(i)
	draw_ribbons(dt)
func clear() -> void:
	for q in shots:
		if q.has("m"):
			q.m.queue_free()
	for w in wells:
		w.m.queue_free()
	shots.clear()
	wells.clear()
	ribbons.clear()
	gather.clear()
func shard(at: Vector3, v: Vector3) -> void:
	if fx.gibs.size() > 90:
		return
	var m := bit("crystal", 1.0, Color(0.40, 0.72, 1.0), 0.2)
	fx.add_child(m)
	m.global_position = at
	m.basis = Basis(Vector3(randf(), randf(), randf()).normalized(), randf() * TAU).scaled(Vector3(0.12, 0.26, 0.12) * randf_range(0.6, 1.3))
	fx.gibs.append({m = m, v = v, w = Vector3(randf_range(-9, 9), randf_range(-9, 9), randf_range(-9, 9)), t = 9.0, r = 0.07, rest = false, wet = false})
