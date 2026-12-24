class_name Moves
## Real human movement, recorded from actors and fitted to every body.
## Motion data: mocap.cs.cmu.edu, created with funding from NSF EIA-0196217.
static var bones: PackedStringArray
static var ix := {}
static var clips := {}
static var flip: PackedInt32Array
static var dirs := {}
static var full: PackedFloat32Array
static var upper: PackedFloat32Array
static var mostly: PackedFloat32Array
const NEXT := {upperarm_l = "lowerarm_l", lowerarm_l = "hand_l", upperarm_r = "lowerarm_r", lowerarm_r = "hand_r", thigh_l = "calf_l", calf_l = "foot_l", thigh_r = "calf_r", calf_r = "foot_r"}

class Clip:
	var n: int
	var loop: bool
	var dist: float
	var hit: int
	var q: Array[Quaternion]
	var p: PackedVector3Array

static func init() -> void:
	if not bones.is_empty():
		return
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://art/moves.json"))
	var b := FileAccess.get_file_as_bytes("res://art/moves.bin")
	bones = PackedStringArray(j.bones)
	var n := bones.size()
	for i in n:
		ix[bones[i]] = i
	for i in n:
		var s := bones[i]
		flip.append(ix[s.left(-2) + "_r"] if s.ends_with("_l") else ix[s.left(-2) + "_l"] if s.ends_with("_r") else i)
		var u := 0.0 if s.begins_with("thigh") or s.begins_with("calf") or s.begins_with("foot") or s == "pelvis" else 0.35 if s == "spine_01" else 0.7 if s == "spine_02" else 1.0
		upper.append(u)
		full.append(1.0)
		mostly.append(maxf(u, 0.45))
	for k in j.dirs:
		dirs[k] = Vector3(j.dirs[k][0], j.dirs[k][1], j.dirs[k][2]).normalized()
	var w := n * 4 + 3
	for c in j.clips:
		var o := Clip.new()
		o.n = int(c.n)
		o.loop = c.has("loop")
		o.dist = c.get("dist", 0.0)
		o.hit = int(c.get("hit", 0))
		var at := int(c.off) * 2
		for f in o.n:
			var a := at + f * w * 2
			for i in n:
				o.q.append(Quaternion(b.decode_s16(a + i * 8) / 32000.0, b.decode_s16(a + i * 8 + 2) / 32000.0, b.decode_s16(a + i * 8 + 4) / 32000.0, b.decode_s16(a + i * 8 + 6) / 32000.0).normalized())
			var e := a + n * 8
			o.p.append(Vector3(b.decode_s16(e), b.decode_s16(e + 2), b.decode_s16(e + 4)) / 8000.0)
		clips[c.name] = o

## How one skeleton lines up with the recorded one. Worked out once per model.
class Fit:
	var idx: PackedInt32Array
	var bone: PackedInt32Array
	var par: PackedInt32Array
	var base: Array[Quaternion]
	var ppq: Array[Quaternion]
	var kids := {}
	var hip := 1.0
	var pelvis := 0
	var prest := Vector3.ZERO
	var pinv := Quaternion.IDENTITY
	var legs := true

static func fit(sk: Skeleton3D) -> Fit:
	var f := Fit.new()
	var row := {}
	for i in bones.size():
		var b := sk.find_bone(bones[i])
		if b < 0:
			continue
		var g := sk.get_bone_global_rest(b).basis.get_rotation_quaternion()
		var nm := bones[i]
		if NEXT.has(nm) and sk.find_bone(NEXT[nm]) >= 0:
			var d := (sk.get_bone_global_rest(sk.find_bone(NEXT[nm])).origin - sk.get_bone_global_rest(b).origin).normalized()
			g = Quaternion(d, dirs[nm]) * g
		row[b] = f.idx.size()
		f.idx.append(i)
		f.bone.append(b)
		f.base.append(g)
	for k in f.idx.size():
		var p := sk.get_bone_parent(f.bone[k])
		f.ppq.append(sk.get_bone_global_rest(p).basis.get_rotation_quaternion() if p >= 0 else Quaternion.IDENTITY)
		while p >= 0 and not row.has(p):
			p = sk.get_bone_parent(p)
		f.par.append(row[p] if p >= 0 else -1)
	# parents first
	var order: Array = range(f.idx.size())
	var depth := func(k: int) -> int:
		var d := 0
		var p := f.par[k]
		while p >= 0:
			d += 1
			p = f.par[p]
		return d
	order.sort_custom(func(a, b): return depth.call(a) < depth.call(b))
	var g2 := Fit.new()
	var back := {}
	for k in order:
		back[k] = g2.idx.size()
		g2.idx.append(f.idx[k])
		g2.bone.append(f.bone[k])
		g2.base.append(f.base[k])
		g2.ppq.append(f.ppq[k])
		g2.par.append(-1 if f.par[k] < 0 else back[f.par[k]])
	for k in g2.idx.size():
		var l := PackedInt32Array([g2.idx[k]])
		for o in g2.idx.size():
			var p := g2.par[o]
			while p >= 0:
				if p == k:
					l.append(g2.idx[o])
					break
				p = g2.par[p]
		g2.kids[bones[g2.idx[k]]] = l
	var pb := sk.find_bone("pelvis")
	g2.pelvis = pb
	g2.hip = sk.get_bone_global_rest(pb).origin.y
	g2.prest = sk.get_bone_rest(pb).origin
	var pp := sk.get_bone_parent(pb)
	g2.pinv = (sk.get_bone_global_rest(pp).basis.get_rotation_quaternion() if pp >= 0 else Quaternion.IDENTITY).inverse()
	g2.legs = sk.find_bone("thigh_l") >= 0
	return g2

## The pose of one body while it is being worked out.
class Pose:
	var q: Array[Quaternion]
	var p := Vector3(0, 1, 0)
	var s: Array[Quaternion]
	var sp := Vector3.ZERO
	var last: Array[Quaternion]
	var lastp := Vector3(0, 1, 0)
	var fade := 0.0
	var span := 1.0
	var G: Array[Quaternion]
	func _init() -> void:
		q.resize(Moves.bones.size())
		q.fill(Quaternion.IDENTITY)
		G.resize(q.size())
	func mix(nm: StringName, f: float, w := 1.0, mask := Moves.full, mir := false) -> void:
		if w <= 0.001:
			return
		var c: Clip = Moves.clips[nm]
		var n := q.size()
		var a: int
		var b: int
		if c.loop:
			f = fposmod(f, float(c.n))
			a = int(f)
			b = (a + 1) % c.n
		else:
			f = clampf(f, 0.0, c.n - 1.001)
			a = int(f)
			b = a + 1
		var k := f - a
		var x := a * n
		var y := b * n
		var Q := c.q
		for i in n:
			var m := w * mask[i]
			if m < 0.002:
				continue
			var e: Quaternion
			if mir:
				var o := Moves.flip[i]
				e = Q[x + o].slerp(Q[y + o], k)
				e = Quaternion(e.x, -e.y, -e.z, e.w)
			else:
				e = Q[x + i].slerp(Q[y + i], k)
			q[i] = e if m > 0.998 else q[i].slerp(e, m)
		var pp := c.p[a].lerp(c.p[b], k)
		if mir:
			pp.x = -pp.x
		p = p.lerp(pp, w * mask[0])
	func swing(l: PackedInt32Array, axis: Vector3, ang: float) -> void:
		if absf(ang) < 0.0005:
			return
		var r := Quaternion(axis, ang)
		for i in l:
			q[i] = r * q[i]
	func hold(t: float) -> void:
		if last.is_empty():
			return
		s = last.duplicate()
		sp = lastp
		fade = t
		span = t
	func write(f: Fit, sk: Skeleton3D, dt: float, posk := 1.0, ymin := -9.0, ymax := 9.0) -> void:
		if fade > 0.0:
			fade -= dt
			var t := maxf(0.0, fade / span)
			var k := t * t * (3.0 - 2.0 * t)
			if k > 0.0:
				for i in q.size():
					q[i] = q[i].slerp(s[i], k)
				p = p.lerp(sp, k)
		last = q.duplicate()
		lastp = p
		for k in f.idx.size():
			var g := q[f.idx[k]] * f.base[k]
			G[k] = g
			var pa := f.par[k]
			sk.set_bone_pose_rotation(f.bone[k], (G[pa] if pa >= 0 else f.ppq[k]).inverse() * g)
		var o := Vector3(p.x, p.y - 1.0, p.z) * f.hip * posk
		o.y = clampf(o.y, ymin, ymax)
		sk.set_bone_pose_position(f.pelvis, f.prest + f.pinv * o)
