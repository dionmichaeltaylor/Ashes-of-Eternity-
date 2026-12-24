class_name Magic extends Node3D
## What comes out of the staff. Fire, water, earth, lightning and the stars each move, sound and hurt in their own way.
const NAMES := ["Fire", "Water", "Earth", "Lightning", "Celestial"]
const CALLS := ["Meteor", "Drowning Frost", "Earthrend", "Stormfall", "Falling Star"]
const TINT := [Color(1.0, 0.40, 0.11), Color(0.28, 0.66, 1.0), Color(0.72, 0.66, 0.22), Color(0.52, 0.60, 1.0), Color(0.66, 0.46, 1.0)]
const HOT := [[0.0, Color(1, 0.85, 0.6)], [0.4, Color(1, 0.45, 0.15)], [1.0, Color(0.8, 0.08, 0.0, 0.0)]]
## Four spells to a school: the plain attack, two on their own buttons, and the great one that is held and let go.
## move: which way the staff goes. pace: how quickly this school casts.
const PACE := [1.10, 0.95, 0.85, 1.30, 1.0]
const SPELLS := [
	[{id = "ember_bolt", n = "Ember Bolt", cost = 0, cd = 0.0, move = ""}, {id = "flame_arc", n = "Flame Arc", cost = 14, cd = 3.0, move = "rake"}, {id = "burning_ground", n = "Burning Ground", cost = 22, cd = 8.0, move = "cast_down"}, {id = "inferno", n = "Inferno", cost = 25, cd = 2.2, move = "call"}],
	[{id = "tidal_shot", n = "Tidal Shot", cost = 0, cd = 0.0, move = ""}, {id = "water_veil", n = "Water Veil", cost = 18, cd = 11.0, move = "ward"}, {id = "rushing_tide", n = "Rushing Tide", cost = 20, cd = 6.0, move = "pour"}, {id = "frost_bind", n = "Frost Bind", cost = 25, cd = 2.6, move = "call"}],
	[{id = "stone_lance", n = "Stone Lance", cost = 0, cd = 0.0, move = ""}, {id = "earthen_wall", n = "Earthen Wall", cost = 16, cd = 9.0, move = "heave"}, {id = "root_snare", n = "Root Snare", cost = 18, cd = 7.0, move = "plant"}, {id = "shatterquake", n = "Shatterquake", cost = 25, cd = 2.4, move = "plant"}],
	[{id = "arc_bolt", n = "Arc Bolt", cost = 0, cd = 0.0, move = ""}, {id = "chain_spark", n = "Chain Spark", cost = 14, cd = 3.5, move = "jab"}, {id = "stormstep", n = "Stormstep", cost = 12, cd = 4.0, move = "jab"}, {id = "thunderclap", n = "Thunderclap", cost = 25, cd = 2.4, move = "plant"}],
	[{id = "astral_lance", n = "Astral Lance", cost = 0, cd = 0.0, move = ""}, {id = "astral_shield", n = "Astral Shield", cost = 20, cd = 13.0, move = "ward"}, {id = "gravity_well", n = "Gravity Well", cost = 24, cd = 9.0, move = "lift"}, {id = "starfall", n = "Starfall", cost = 25, cd = 2.8, move = "call"}]]
const VOICE := ["fire", "water", "earth", "zap", "star"]
var zones: Array = []      # ground that burns
var hexes: Array = []      # what the enemy throws
var veil: Array = []       # what turns round the knight while he is guarded
var bubble: MeshInstance3D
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
	m.custom_aabb = AABB(Vector3(-60, -10, -60), Vector3(120, 50, 120))
	add_child(m)
	mats.crystal = fx.sh("crystal")
	mats.orb = fx.sh("orb")
	mats.sigil = fx.sh("sigil")
	mats.well = fx.sh("well")
	bubble = ball(1.0)
	bubble.scale = Vector3(0.95, 1.25, 0.95)
	bubble.material_override = fx.sh("bubble")
	bubble.visible = false
	add_child(bubble)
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
	return g.enemies.filter(func(e): return e.alive and not e.hidden_away() and Vector2(e.position.x - at.x, e.position.z - at.z).length() < r + e.rad())
func basic(P: Player, a: Vector3, combo: String) -> void:
	if P.dead:
		return
	var at := P.tip()
	var by := near(P.position, 1.0) # someone right on top of him: it goes into them, wherever they have got to
	if not by.is_empty():
		by.sort_custom(func(x, y): return x.position.distance_squared_to(P.position) < y.position.distance_squared_to(P.position))
		var d: Vector3 = by[0].position - P.position
		d.y = 0
		if d.length() > 0.05:
			a = d.normalized()
			at = P.position + a * 0.45 + Vector3(0, 1.25, 0)
			P.turn_to(a, 0.25)
	var fan := combo in ["sweep", "pour", "rake"]
	g.sfx.play(VOICE[P.el], at, -5.0, 1.0)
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
			for i in (4 if fan else 3): # a lance of rock with broken stone round it. they lift, hang for a moment, and go
				var big := i == 1 and not fan
				var s := bit("crystal" if big or i % 3 == 0 else "rock", 0.16 if i % 3 == 0 else randf_range(1.2, 1.9), c, 1.2 if big else 2.0)
				if big:
					s.material_override = fx.mats.stone
				add_child(s)
				var d := a.rotated(Vector3.UP, (i - 1.5) * 0.26 if fan else (i - 1) * 0.07)
				if big: # it flies point first
					var x := d.cross(Vector3.UP).normalized()
					s.basis = Basis(x * 0.26, d * 1.05, x.cross(d) * 0.26)
				var side := a.cross(Vector3.UP) * (i - 1) * 0.42
				var q := {k = "stone", p = at + side, v = d * (22.0 if big else 19.0), t = -0.05 - 0.05 * i, life = 0.75, dmg = 30.0 if big else 10.0, m = s, hit = {}, spin = Vector3(randf(), randf(), randf()).normalized()}
				if big:
					q.pierce = true
					q.lance = true
				shots.append(q)
				fx.dust(P.position + side * 1.5 + a * 0.6, 3, 0.5)
		3:
			var used := {}
			for i in (3 if fan else 1):
				chain(at, a.rotated(Vector3.UP, (i - 1) * 0.45 if fan else 0.0), 1, 25.0 if not fan else 15.0, used)
		4:
			lance(P, at, a, 24.0 if not fan else 14.0)
			for i in (4 if fan else 0): # every third one also lets the stars go looking
				var d := a.rotated(Vector3.UP, (i - 1.5) * 0.7) + Vector3(0, 0.25, 0)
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
		1:
			drown(at, k)
		2:
			rend(P.position + a * 1.0, a, k)
			quake(P.position, k)
		3:
			clap(P.position, k)
			if c > 0.5: # held long enough, the sky answers
				storm(P.position + a * 2.0, 0.55 * k)
		4:
			starfall(at, k)

# ---------------------------------------------------------------- the spells on their own buttons
func cast(P: Player, el: int, slot: int, at: Vector3, a: Vector3, _c: float) -> void:
	if P.dead:
		return
	at.y = g.ground(at.x, at.z)
	var t := P.tip()
	fx.flash(t, TINT[el], 5.0, 7.0, 0.3)
	match SPELLS[el][slot].id:
		"flame_arc": flame_arc(P, a)
		"burning_ground": burning_ground(at)
		"water_veil":
			P.veil = 5.0
			g.sfx.play("water", t, -3.0, 0.8)
			fx.burst("drop", P.chest(), 40, {speed = 4.5, gravity = -8.0, size = 0.05, life = 0.7, rad = 0.5})
			fx.ring(P.position, 0.4, 5.0)
		"rushing_tide": tide(P, a)
		"earthen_wall": wall(P, a)
		"root_snare": snare(at)
		"chain_spark":
			g.sfx.play("zap", t, -2.0, 0.85)
			chain(t, a, 6, 26.0, {})
		"stormstep": pass # the knight does this one himself
		"astral_shield":
			P.ward = 70.0
			P.ward_t = 9.0
			g.sfx.play("star", t, -3.0, 0.9)
			fx.burst("star", P.chest(), 24, {speed = 2.4, damp = 2.0, size = 0.09, life = 0.9, rad = 0.9})
			circle(P.position, 1.5, TINT[4], 1.2)
		"gravity_well":
			g.sfx.play("void", at, 0.0, 1.0)
			star_fall(at, 0.8)
## A sheet of flame swung across everything in front of him. Close is better.
func flame_arc(P: Player, a: Vector3) -> void:
	g.sfx.play("fire", P.chest(), 0.0, 0.8)
	g.shake(0.18)
	var o := P.position + Vector3(0, 1.0, 0)
	for j in 3:
		var pts := PackedVector3Array()
		for i in 15:
			var d := a.rotated(Vector3.UP, lerpf(0.95, -0.95, i / 14.0))
			pts.append(o + d * (1.6 + j * 1.15) + Vector3(0, 0.25 * sin(i * 0.9 + j) - 0.2 * j, 0))
		fx.after(j * 0.05, line.bind(0, pts, TINT[0], 0.42 - 0.06 * j, 0.42))
	for i in 7:
		var d := a.rotated(Vector3.UP, lerpf(0.9, -0.9, i / 6.0))
		fx.after(i * 0.022, func():
			fx.burst("fire", o + d * 1.1, 8, {dir = d, spread = 11.0, speed = 9.5, damp = 7.0, size = 0.55, life = 0.55, rad = 0.12, offset = 0.12, grow = [[0.0, 0.5], [1.0, 1.4]]})
			fx.burst("spark", o + d * 1.1, 16, {dir = d + Vector3(0, 0.15, 0), spread = 16.0, speed = 12.0, damp = 2.5, gravity = -4.0, size = 0.034, life = 0.6, color = HOT}))
	for e in near(P.position, 4.7):
		var d: Vector3 = e.position - P.position
		d.y = 0
		var l := d.length()
		if l < 0.6 or d.normalized().dot(a) > 0.52:
			e.burn = maxf(e.burn, 3.0)
			hurt(e, lerpf(40.0, 20.0, clampf(l / 4.7, 0, 1)), d.normalized() if l > 0.05 else a, {push = 3.6})
## Ground that stays alight for a while. At most three at once.
func burning_ground(at: Vector3) -> void:
	g.sfx.play("fire", at, 1.0, 0.65)
	fx.scorch(at, 6.0, Color(1.0, 0.45, 0.12))
	fx.burst("fire", at + Vector3(0, 0.2, 0), 24, {speed = 5.0, damp = 6.0, size = 0.7, life = 0.7, rad = 0.6, spread = 86.0, offset = 0.1, grow = [[0.0, 0.5], [1.0, 1.2]]})
	var l := []
	for i in 22:
		var w := randf() * TAU
		var r := sqrt(randf()) * 2.4
		var h := randf_range(0.7, 1.5) * (1.15 - r * 0.18)
		var p := at + Vector3(cos(w) * r, 0, sin(w) * r)
		l.append([Vector3(p.x, g.ground(p.x, p.z) + h * 0.38, p.z), h * 0.62, h])
	var m := fx.flames(l, 0.0)
	add_child(m)
	zones.append({at = at, t = 0.0, r = 2.6, n = 0.0, f = 0.0, last = 5.5, m = m, l = l})
	if zones.size() > 3:
		zones.pop_front().m.queue_free()
## A wave from one side of him to the other, that carries off whatever it meets.
func tide(P: Player, a: Vector3) -> void:
	g.sfx.play("water", P.chest(), 2.0, 0.7)
	g.shake(0.25)
	shots.append({k = "tide", p = P.position + a * 0.8, v = a * 11.5, t = 0.0, life = 0.95, hit = {}, dmg = 26.0, n = 0.0})
## Slabs of the ground stood on end. Whatever tries to come through has to go round.
func wall(P: Player, a: Vector3) -> void:
	var c := P.position + a * 2.3
	var side := a.cross(Vector3.UP).normalized()
	g.sfx.play("earth", c, 2.0, 0.9)
	g.shake(0.35)
	for i in 9:
		var p := c + side * (i - 4) * 0.52 + a * randf_range(-0.12, 0.12)
		p.y = g.ground(p.x, p.z) - 0.1
		grow(p, randf_range(1.9, 2.6) * (1.0 - 0.05 * absf(i - 4)), randf_range(0.85, 1.10), side * randf_range(-0.10, 0.10) + a * randf_range(-0.08, 0.14), Color(0.17, 0.145, 0.125), 6.0, absf(i - 4) * 0.03, 0.0)
		if i % 2 == 0:
			fx.dust(p, 6, 1.0)
	fx.rocks(c, 8, 3.6, false, 0.7)
	g.walls.append({k = "o", x = c.x, z = c.z, w = 4.7, d = 0.75, a = atan2(-side.z, side.x), t = 6.0})
	if g.walls.size() > 2:
		g.walls.pop_front()
	for e in near(c, 2.6):
		var d: Vector3 = e.position - c
		if absf(d.dot(a)) < 1.0:
			hurt(e, 20.0, a, {push = 4.0, stagger = true})
## A warning in the soil, and then it takes hold.
func snare(at: Vector3) -> void:
	circle(at, 2.6, Color(0.62, 0.70, 0.20), 0.9)
	g.sfx.play("earth", at, -4.0, 1.4)
	for i in 5:
		var w := i * TAU / 5
		line(4, PackedVector3Array([at + Vector3(cos(w), 0.02, sin(w)) * 2.7, at + Vector3(cos(w + 0.35), 0.02, sin(w + 0.35)) * 1.6, at + Vector3(cos(w + 0.9), 0.02, sin(w + 0.9)) * 0.5]), Color(0.75, 0.62, 0.15), 0.08, 1.2, true)
	fx.after(0.5, func():
		g.shake(0.2)
		g.sfx.play("earth", at, 0.0, 1.15)
		for i in 9:
			var w := randf() * TAU
			var q := at + Vector3(cos(w), 0, sin(w)) * randf_range(0.4, 2.4)
			q.y = g.ground(q.x, q.z)
			grow(q, randf_range(0.5, 1.1), randf_range(0.06, 0.11), Vector3(cos(w), 0, sin(w)) * randf_range(-0.7, -0.2), Color(0.42, 0.34, 0.08), 2.4, 0.0, 0.15)
		for e in near(at, 2.7):
			e.snared = 3.2 if not e.k.has("boss") else 1.0
			hurt(e, 16.0, Vector3.DOWN, {})
			for j in 3:
				var pts := PackedVector3Array()
				var w := randf() * TAU
				for u in 14:
					var f := u / 13.0
					pts.append(e.position + Vector3(cos(w + f * 7.0) * (0.55 - 0.18 * f), 0.05 + f * 1.25, sin(w + f * 7.0) * (0.55 - 0.18 * f)))
				line(4, pts, Color(0.50, 0.44, 0.12), 0.07, e.snared))
## The floor jumps in rings.
func quake(at: Vector3, k: float) -> void:
	g.sfx.play("earth", at, 3.0, 0.7)
	fx.ring(at, 0.6, 9.0)
	for j in 2:
		var r := 1.7 + j * 1.35
		for i in 7 + j * 4:
			var w := i * TAU / (7 + j * 4) + randf() * 0.3
			var o := Vector3(cos(w), 0, sin(w))
			var p := at + o * r
			if g.blocked(p, 0.0, false):
				continue
			p.y = g.ground(p.x, p.z)
			grow(p, randf_range(0.45, 0.95), randf_range(0.22, 0.38), o * randf_range(0.4, 0.9), Color(0.17, 0.145, 0.125) if i % 3 else Color(0.72, 0.36, 0.08), 1.3 + j * 0.2, 0.05 + j * 0.11, 0.0 if i % 3 else 0.9)
		fx.after(0.05 + j * 0.11, func():
			fx.dust(at, 14, 1.4 + j * 0.5)
			g.shake(0.25))
	for e in near(at, 3.6):
		var d: Vector3 = e.position - at
		d.y = 0
		hurt(e, 38.0 * k, (d.normalized() if d.length() > 0.1 else Vector3.RIGHT), {push = 5.0, stagger = true})
## Everything the staff was holding goes at once.
func clap(at: Vector3, k: float) -> void:
	g.sfx.play("thunder", at, 2.0, 1.15)
	g.shake(0.6)
	g.stop(0.04)
	var o := at + Vector3(0, 1.0, 0)
	circle(at, 3.9, TINT[3], 0.7)
	fx.flash(o, Color(0.70, 0.78, 1.0), 16.0, 13.0, 0.35)
	fx.ring(at, 0.45, 10.0)
	for i in 11:
		var w := i * TAU / 11 + randf() * 0.4
		var q := at + Vector3(cos(w), 0, sin(w)) * randf_range(3.0, 4.1)
		q.y = g.ground(q.x, q.z) + 0.1
		bolt(o, q, TINT[3], 0.12, 0.16, 2, 0.26)
		if i % 3 == 0:
			fx.scorch(q, 1.2, Color(0.5, 0.6, 1.0))
	zap(o, 2.2)
	for e in near(at, 3.9):
		var d: Vector3 = e.position - at
		d.y = 0
		e.shock = 1.1
		hurt(e, 52.0 * k, (d.normalized() if d.length() > 0.1 else Vector3.RIGHT) + Vector3(0, 0.2, 0), {push = 6.5, stagger = true, burst = true})
## A line of cold light through everything in the way.
func lance(P: Player, at: Vector3, a: Vector3, dmg: float) -> void:
	var L := 11.0
	for i in range(1, 23):
		var q := at + a * i * 0.5
		if g.blocked(q, 0.05, false) or g.outside(q):
			L = i * 0.5
			break
	var b := at + a * L
	b.y = g.ground(b.x, b.z) + 1.1
	var pts := PackedVector3Array()
	for i in 9:
		pts.append(at.lerp(b, i / 8.0))
	line(3, pts, Color(1.0, 0.92, 0.85), 0.07, 0.30)
	line(3, pts, TINT[4], 0.24, 0.42)
	for j in 2: # two threads wound round it
		var w := PackedVector3Array()
		var x := a.cross(Vector3.UP).normalized()
		for i in 26:
			var f := i / 25.0
			w.append(at.lerp(b, f) + (x * cos(f * 22.0 + j * PI) + Vector3.UP * sin(f * 22.0 + j * PI)) * 0.17 * sin(f * PI))
		line(3, w, TINT[4].lerp(Color(1.0, 0.82, 0.5), 0.5 * j), 0.035, 0.5)
	fx.burst("star", b, 10, {speed = 3.4, damp = 2.5, size = 0.08, life = 0.6})
	fx.flash(b, TINT[4], 6.0, 6.0, 0.25)
	for e in near(P.position + a * L * 0.5, L * 0.5 + 0.5):
		var d: Vector3 = e.position - P.position
		d.y = 0
		var f := d.dot(a)
		if f > 0.0 and f < L + 0.4 and (d - a * f).length() < 0.40 + e.rad():
			hurt(e, dmg, a, {push = 2.4})
			fx.burst("star", e.chest(), 6, {dir = a, spread = 40.0, speed = 5.0, damp = 2.5, size = 0.07, life = 0.5})
## A marked circle, and then the sky comes down in it piece by piece.
func starfall(at: Vector3, k: float) -> void:
	circle(at, 3.6, TINT[4], 2.4)
	g.sfx.play("star", at, 1.0, 0.75)
	for i in int(8 + 4 * k):
		fx.after(0.25 + i * 0.12, func():
			var l := near(at, 3.6)
			var p := at + Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).limit_length(1.0) * 3.3
			if not l.is_empty() and randf() < 0.6:
				p = l.pick_random().position
			p.y = g.ground(p.x, p.z)
			var from := p + Vector3(randf_range(-2.4, -1.2), 10.0, randf_range(-2.6, -1.4))
			var q := {k = "falling", p = from, v = (p - from) / 0.40, t = 0.0, life = 0.40, at = p, dmg = 34.0, hit = {}}
			q.rib = ribbon(3, TINT[4] if i % 2 else Color(1.0, 0.82, 0.55), 0.16, 16, 0.45)
			q.m = ball(0.20)
			q.m.set_instance_shader_parameter("tint", Color(1.0, 0.88, 0.75, 1.0))
			add_child(q.m)
			shots.append(q))
## The short road between two places, with lightning laid along it.
func storm_line(a: Vector3, b: Vector3) -> void:
	g.sfx.play("zap", b, 0.0, 0.8)
	g.sfx.play("thunder", b, -9.0, 1.5)
	for i in 3:
		bolt(a + Vector3(0, 0.5 + 0.5 * i, 0), b + Vector3(0, 0.4 + 0.5 * i, 0), TINT[3], 0.10, 0.10, 2, 0.3)
	zap(a + Vector3(0, 1, 0), 0.8)
	zap(b + Vector3(0, 1, 0), 1.3)
	var d := b - a
	d.y = 0
	var L := d.length()
	if L < 0.1:
		return
	d /= L
	for e in near((a + b) * 0.5, L * 0.5 + 0.8):
		var q: Vector3 = e.position - a
		q.y = 0
		if (q - d * clampf(q.dot(d), 0.0, L)).length() < 0.9 + e.rad():
			e.shock = 0.8
			hurt(e, 24.0, d.cross(Vector3.UP) * signf(q.dot(d.cross(Vector3.UP)) + 0.01), {push = 3.0, stagger = true})

# ---------------------------------------------------------------- what comes the other way
## Something thrown at the knight. It is slower than anything he throws back.
func hex(at: Vector3, d: Vector3, dmg: float, c := Color(1.0, 0.24, 0.06), v := 8.0, r := 0.17) -> void:
	var q := {p = at, v = d.normalized() * v, t = 0.0, dmg = dmg, c = c}
	q.rib = ribbon(0 if c.r > c.b else 3, c, r * 0.9, 14, 0.3)
	q.m = ball(r)
	q.m.set_instance_shader_parameter("tint", Color(c, 1.0))
	add_child(q.m)
	hexes.append(q)
func fly(dt: float) -> void:
	var P: Player = g.player
	for i in range(hexes.size() - 1, -1, -1):
		var q: Dictionary = hexes[i]
		q.t += dt
		var y0: float = g.ground(q.p.x, q.p.z)
		q.p += q.v * dt
		q.p.y += g.ground(q.p.x, q.p.z) - y0
		q.m.global_position = q.p
		push(q.rib, q.p)
		var hit := not P.dead and Vector2(q.p.x - P.position.x, q.p.z - P.position.z).length() < 0.55 and P.dash <= 0
		if hit:
			P.hurt(q.dmg, q.p - q.v.normalized())
		if hit or q.t > 3.0 or g.blocked(q.p, 0.0, false) or g.outside(q.p):
			fx.flash(q.p, q.c, 4.0, 5.0, 0.22)
			fx.burst("spark", q.p, 16, {speed = 5.0, gravity = -7.0, size = 0.034, life = 0.45})
			fx.burst("smoke", q.p, 4, {speed = 1.2, damp = 2.0, size = 0.36, life = 0.6, offset = 0.3, color = [[0.0, Color(0.10, 0.04, 0.03, 0.4)], [1.0, Color(0.04, 0.03, 0.03, 0.0)]]})
			q.m.queue_free()
			q.rib.live = false
			hexes.remove_at(i)
func guard(P: Player, dt: float) -> void:
	var on: bool = (P.veil > 0.0 or P.ward > 0.0) and P.visible and not P.dead
	if on and veil.is_empty():
		for i in 4:
			veil.append(ribbon(1 if P.veil > 0.0 else 3, TINT[1] if P.veil > 0.0 else TINT[4], 0.13 if P.veil > 0.0 else 0.05, 22, 0.4))
	elif not on and not veil.is_empty():
		for r in veil:
			r.live = false
		veil.clear()
	for i in veil.size():
		var w := life * (3.4 + 0.3 * i) * (1.0 if i % 2 else -1.0) + i * TAU / 4
		push(veil[i], P.position + Vector3(cos(w) * 0.82, 1.05 + sin(life * 2.3 + i * 1.7) * 0.55, sin(w) * 0.82))
	bubble.visible = on and P.ward > 0.0
	if bubble.visible:
		bubble.global_position = P.position + Vector3(0, 1.0, 0)
		bubble.set_instance_shader_parameter("tint", Color(TINT[4], 0.8 + 2.0 * P.flash))
	for i in range(zones.size() - 1, -1, -1):
		var z: Dictionary = zones[i]
		z.t += dt
		z.f -= dt
		z.n -= dt
		if z.f <= 0.0:
			z.f = 0.13
			var w := randf() * TAU
			var p: Vector3 = z.at + Vector3(cos(w), 0, sin(w)) * sqrt(randf()) * z.r
			p.y = g.ground(p.x, p.z) + 0.12
			fx.burst("fire", p, 6, {spread = 14.0, speed = 1.9, damp = 0.8, size = 0.42, life = 0.75, rad = 0.35, offset = 0.3, grow = [[0.0, 0.7], [1.0, 0.8]]})
			if randf() < 0.4:
				fx.burst("spark", p, 8, {spread = 30.0, speed = 2.4, gravity = 0.8, size = 0.022, life = 1.2, rad = 0.4, swirl = 1.2, color = HOT})
		if z.n <= 0.0:
			z.n = 0.45
			for e in near(z.at, z.r):
				e.burn = maxf(e.burn, 1.2)
				hurt(e, 7.0, Vector3.UP, {dot = true})
		if z.t < 0.5 or z.t > z.last - 0.9:
			var k: float = minf(z.t / 0.35, 1.0) * clampf((z.last - z.t) / 0.8, 0.0, 1.0)
			for j in z.l.size():
				fx.flame_put(z.m, j, z.l[j], k)
		if z.t > z.last:
			z.m.queue_free()
			zones.remove_at(i)
	for i in range(g.walls.size() - 1, -1, -1):
		g.walls[i].t -= dt
		if g.walls[i].t <= 0.0:
			g.walls.remove_at(i)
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
	g.sfx.play("water", at, 1.0, 0.75)
	circle(at, 3.4, TINT[1], 1.5)
	for i in 5: # streams wind upward and close in
		var R := ribbon(1, TINT[1] if i % 2 else Color(0.5, 0.85, 1.0), 0.26, 26, 0.5)
		shots.append({k = "spout", p = at, v = Vector3.ZERO, t = 0.0, life = 0.62, rib = R, ph = i * TAU / 5, hit = {}, dmg = 0.0})
	fx.burst("drop", at + Vector3(0, 0.3, 0), 48, {spread = 40.0, speed = 9.0, gravity = -11.0, size = 0.06, life = 1.0, rad = 1.6, explode = 0.3})
	fx.after(0.62, func():
		g.shake(0.55)
		g.stop(0.04)
		g.sfx.play("ice", at, 2.0, 0.9)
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
			e.frozen = 0.0 if e.k.has("boss") else 2.4 if not e.k.has("slam") else 1.0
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
			g.sfx.play("thunder", p, -5.0, 1.2, 0.16)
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
	g.sfx.play("blast", w.at, 1.0, 1.25)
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
	guard(P, dt)
	fly(dt)
	for i in range(shots.size() - 1, -1, -1):
		var q: Dictionary = shots[i]
		q.t += dt
		if q.k == "stone" and q.t < 0:
			q.p.y += dt * 2.2
			q.m.global_position = q.p
			if not q.has("lance"):
				q.m.rotate(q.spin, dt * 9)
			continue
		if q.k == "tide":
			roll(q, dt)
			if q.t >= q.life:
				shots.remove_at(i)
			continue
		if q.k == "falling":
			q.p += q.v * dt
			q.m.global_position = q.p
			push(q.rib, q.p)
			if q.t >= q.life:
				strike(q)
				q.m.queue_free()
				q.rib.live = false
				shots.remove_at(i)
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
		var y0: float = g.ground(q.p.x, q.p.z)
		q.p += q.v * dt
		q.p.y += g.ground(q.p.x, q.p.z) - y0 # keeps its height over rising ground
		var at: Vector3 = q.p
		if q.has("amp") and q.amp > 0:
			var d: Vector3 = q.v.normalized()
			var s := d.cross(Vector3.UP).normalized()
			var e2 := s.cross(d)
			var o := minf(1.0, q.t * 6.0) * float(q.amp)
			at += s * cos(q.ph + q.t * q.w) * o + e2 * sin(q.ph + q.t * q.w) * o * 0.7
		if q.has("m"):
			q.m.global_position = at
			if q.k == "stone" and not q.has("lance"):
				q.m.rotate(q.spin, dt * 13)
		if q.has("rib"):
			push(q.rib, at)
		if q.has("rib2"):
			push(q.rib2, at + Vector3(sin(life * 31), cos(life * 27), sin(life * 23)) * 0.14)
			if randf() < dt * 14:
				fx.burst("drop", at, 2, {speed = 1.0, gravity = -8.0, size = 0.035, life = 0.45})
		var gone: bool = q.t > q.life or g.blocked(q.p, 0.0, false) or g.outside(q.p)
		var got: Enemy = null
		var close := near(q.p, 0.34)
		if not q.has("armed"): # whoever is standing inside the reach of the staff is hit as it leaves
			q.armed = true
			var a: Vector3 = g.player.position
			var d: Vector3 = q.p - a
			d.y = 0
			var L := d.length()
			if L > 0.05 and L < 3.5:
				d /= L
				for e in near(a + d * L * 0.5, L * 0.5 + 0.3):
					var v: Vector3 = e.position - a
					v.y = 0
					if v.dot(d) > -0.25 and (v - d * clampf(v.dot(d), 0.0, L)).length() < 0.42 + e.rad() and not close.has(e):
						close.append(e)
		for e in close:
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
				e.vel += d.normalized() * dt * (4.0 if e.k.has("boss") else 26.0 if not e.k.has("slam") else 10.0)
				if not e.k.has("boss"):
					e.stun = maxf(e.stun, 0.12)
		if u >= 1.0:
			collapse(w)
			for r in w.r:
				r.live = false
			w.m.queue_free()
			wells.remove_at(i)
	draw_ribbons(dt)
func roll(q: Dictionary, dt: float) -> void:
	q.p += q.v * dt
	q.p.y = g.ground(q.p.x, q.p.z)
	var a: Vector3 = q.v.normalized()
	var side := a.cross(Vector3.UP).normalized()
	var u: float = q.t / q.life
	var tall := sin(minf(1.0, u * 1.35) * PI * 0.86) * 1.25
	q.n -= dt
	if q.n <= 0.0:
		q.n = 0.035
		for j in 2:
			var pts := PackedVector3Array()
			for i in 11:
				var f := (i - 5) / 5.0
				var p: Vector3 = q.p + side * f * 2.0 - a * (f * f * 0.7 + 0.25 * j)
				p.y = g.ground(p.x, p.z) + maxf(0.12, tall * (1.0 - f * f * 0.55) * (1.0 - 0.45 * j) + sin(life * 19.0 + i * 1.7) * 0.08)
				pts.append(p)
			line(1, pts, TINT[1] if j else Color(0.55, 0.85, 1.0), 0.36 + 0.12 * j, 0.11)
		var p: Vector3 = q.p + side * randf_range(-1.8, 1.8) + Vector3(0, tall * 0.7, 0)
		fx.burst("drop", p, 8, {dir = a + Vector3(0, 0.7, 0), spread = 32.0, speed = 5.0, gravity = -10.0, size = 0.055, life = 0.6, rad = 0.4})
		fx.burst("smoke", p, 3, {speed = 1.4, damp = 2.0, size = 0.55, life = 0.6, offset = 0.3, rad = 0.4, color = [[0.0, Color(0.40, 0.52, 0.60, 0.26)], [1.0, Color(0.3, 0.45, 0.6, 0.0)]]})
	for e in near(q.p, 2.4):
		var d: Vector3 = e.position - q.p
		d.y = 0
		if absf(d.dot(a)) > 0.95 + e.rad():
			continue
		if not e.k.has("slam") and not e.k.has("boss"): # the light ones go with it
			e.vel.x = a.x * 10.0
			e.vel.z = a.z * 10.0
		if not q.hit.has(e):
			q.hit[e] = true
			e.chill = maxf(e.chill, 2.5)
			e.burn = 0.0
			hurt(e, q.dmg, a, {push = 3.0, stagger = true})
	if g.blocked(q.p, 0.0, false):
		q.t = q.life
func strike(q: Dictionary) -> void:
	var at: Vector3 = q.at
	fx.flash(at + Vector3(0, 0.6, 0), Color(0.86, 0.70, 1.0), 9.0, 7.0, 0.28)
	fx.burst("star", at + Vector3(0, 0.3, 0), 14, {speed = 5.0, damp = 3.0, size = 0.11, life = 0.7, spread = 80.0})
	fx.burst("mote", at + Vector3(0, 0.3, 0), 24, {speed = 7.0, gravity = -7.0, damp = 1.0, size = 0.030, life = 0.6, spread = 70.0, color = [[0.0, Color(1, 0.95, 0.85)], [0.5, Color(0.8, 0.65, 1)], [1.0, Color(0.35, 0.15, 1.0, 0)]]})
	fx.scorch(at, 1.5, Color(0.65, 0.45, 1.0))
	fx.dust(at, 5, 0.8)
	g.sfx.play("star", at, -7.0, 1.5, 0.07)
	g.sfx.play("hit", at, -4.0, 0.8, 0.07)
	g.shake(0.14)
	for e in near(at, 1.25):
		var d: Vector3 = e.position - at
		d.y = 0
		hurt(e, q.dmg, (d.normalized() if d.length() > 0.1 else Vector3.RIGHT) + Vector3(0, 0.3, 0), {push = 3.0, burst = randf() < 0.4})
func clear() -> void:
	for q in hexes:
		q.m.queue_free()
	hexes.clear()
	for z in zones:
		z.m.queue_free()
	zones.clear()
	veil.clear()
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
