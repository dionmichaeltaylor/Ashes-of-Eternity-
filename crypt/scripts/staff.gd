class_name Staff
## How the staff moves. Every move is a path for the middle of the staff and the way it points, in the knight's own space:
## x is his left, y is up, z is forward. The hands follow the staff, never the other way round.
## key: time, middle, direction, both hands (0-1), twist of the body, lean
## The plain attack is three moves in turn, and each school has its own three.
const TURNS := [["thrust", "wheel", "rake"], ["pour", "thrust", "sweep"], ["heave", "thrust", "sweep"], ["jab", "jab", "sweep"], ["thrust", "lift", "sweep"]]
const REST := [Vector3(-0.47, 1.00, 0.20), Vector3(0.05, 1.0, 0.10), 0.0, 0.0, 0.0]
const MOVES := {
	thrust = {n = 0.62, hit = 0.18, legs = "lunge", keys = [
		[0.09, Vector3(-0.34, 1.20, -0.10), Vector3(0.30, 0.12, 0.95), 1.0, -0.42, -0.05],
		[0.18, Vector3(-0.06, 1.30, 0.62), Vector3(0.0, 0.05, 1.0), 1.0, 0.34, 0.20],
		[0.29, Vector3(-0.10, 1.28, 0.52), Vector3(0.05, 0.10, 1.0), 1.0, 0.22, 0.12],
		[0.45, Vector3(-0.36, 1.10, 0.30), Vector3(0.12, 0.80, 0.60), 0.3, 0.0, 0.0]]},
	wheel = {n = 0.70, hit = 0.33, legs = "throw", keys = [
		[0.07, Vector3(-0.34, 1.18, 0.36), Vector3(0.65, 0.74, 0.15), 0.0, -0.20, 0.0],
		[0.13, Vector3(-0.24, 1.24, 0.46), Vector3(0.98, -0.10, 0.15), 0.0, -0.10, 0.0],
		[0.19, Vector3(-0.20, 1.26, 0.48), Vector3(0.10, -0.98, 0.15), 0.0, 0.05, 0.0],
		[0.25, Vector3(-0.20, 1.28, 0.48), Vector3(-0.96, 0.05, 0.25), 0.0, 0.10, 0.02],
		[0.33, Vector3(-0.12, 1.32, 0.54), Vector3(-0.05, 0.42, 0.90), 1.0, 0.24, 0.12],
		[0.43, Vector3(-0.12, 1.28, 0.50), Vector3(0.05, 0.36, 0.93), 1.0, 0.18, 0.08],
		[0.57, Vector3(-0.38, 1.08, 0.28), Vector3(0.08, 0.92, 0.36), 0.2, 0.0, 0.0]]},
	sweep = {n = 0.72, hit = 0.23, legs = "cut", keys = [
		[0.10, Vector3(-0.30, 1.14, 0.14), Vector3(-0.92, 0.14, -0.30), 1.0, -0.62, 0.0],
		[0.17, Vector3(-0.16, 1.10, 0.42), Vector3(-0.62, 0.02, 0.78), 1.0, -0.15, 0.10],
		[0.23, Vector3(0.0, 1.10, 0.50), Vector3(0.10, 0.02, 1.0), 1.0, 0.22, 0.14],
		[0.31, Vector3(0.12, 1.14, 0.36), Vector3(0.86, 0.10, 0.44), 1.0, 0.62, 0.06],
		[0.42, Vector3(-0.02, 1.26, 0.36), Vector3(0.62, 0.74, 0.22), 0.6, 0.35, 0.0],
		[0.58, Vector3(-0.38, 1.08, 0.26), Vector3(0.18, 0.97, 0.14), 0.1, 0.0, 0.0]]},
	call = {n = 0.95, hit = 0.42, legs = "", keys = [ # a turn above the head, then the staff comes down pointing at them
		[0.10, Vector3(-0.22, 1.52, 0.26), Vector3(-0.50, 0.80, -0.20), 0.6, -0.22, -0.08],
		[0.19, Vector3(-0.10, 1.74, 0.24), Vector3(-0.80, 0.42, 0.42), 0.0, 0.0, -0.12],
		[0.27, Vector3(-0.08, 1.78, 0.24), Vector3(0.40, 0.42, 0.82), 0.0, 0.10, -0.14],
		[0.34, Vector3(-0.08, 1.70, 0.28), Vector3(0.20, 0.96, -0.20), 0.7, 0.0, -0.10],
		[0.42, Vector3(-0.06, 1.26, 0.56), Vector3(0.0, 0.34, 0.94), 1.0, 0.18, 0.22],
		[0.62, Vector3(-0.08, 1.24, 0.54), Vector3(0.02, 0.40, 0.92), 1.0, 0.12, 0.16],
		[0.80, Vector3(-0.36, 1.08, 0.30), Vector3(0.08, 0.92, 0.36), 0.2, 0.0, 0.0]]},
	plant = {n = 0.95, hit = 0.36, legs = "", keys = [ # lifted, and driven into the ground
		[0.12, Vector3(-0.16, 1.44, 0.40), Vector3(0.10, 0.98, 0.10), 1.0, -0.10, -0.12],
		[0.24, Vector3(-0.08, 1.62, 0.42), Vector3(0.0, 1.0, -0.12), 1.0, 0.0, -0.16],
		[0.36, Vector3(-0.06, 1.12, 0.52), Vector3(0.0, 0.99, 0.10), 1.0, 0.0, 0.26],
		[0.66, Vector3(-0.06, 1.12, 0.52), Vector3(0.0, 0.99, 0.10), 1.0, 0.0, 0.20],
		[0.82, Vector3(-0.32, 1.08, 0.32), Vector3(0.04, 0.99, 0.10), 0.3, 0.0, 0.0]]},
	rake = {n = 0.78, hit = 0.24, legs = "cut", keys = [ # fire: dragged low from behind and thrown wide
		[0.10, Vector3(-0.38, 0.98, -0.04), Vector3(-0.86, -0.34, -0.38), 1.0, -0.78, 0.10],
		[0.18, Vector3(-0.18, 0.96, 0.40), Vector3(-0.62, -0.22, 0.76), 1.0, -0.20, 0.22],
		[0.24, Vector3(0.02, 1.08, 0.54), Vector3(0.22, 0.06, 0.97), 1.0, 0.34, 0.18],
		[0.33, Vector3(0.16, 1.24, 0.36), Vector3(0.90, 0.34, 0.26), 1.0, 0.80, 0.04],
		[0.46, Vector3(0.02, 1.34, 0.30), Vector3(0.52, 0.85, -0.05), 0.7, 0.45, -0.06],
		[0.62, Vector3(-0.36, 1.10, 0.26), Vector3(0.16, 0.97, 0.14), 0.1, 0.05, 0.0]]},
	cast_down = {n = 0.80, hit = 0.34, legs = "throw", keys = [ # fire: flung at the ground ahead
		[0.12, Vector3(-0.30, 1.40, -0.02), Vector3(-0.15, 0.86, -0.48), 0.5, -0.46, -0.14],
		[0.24, Vector3(-0.18, 1.52, 0.24), Vector3(0.0, 0.96, 0.28), 1.0, -0.10, -0.06],
		[0.34, Vector3(-0.06, 1.16, 0.60), Vector3(0.05, -0.30, 0.95), 1.0, 0.36, 0.30],
		[0.46, Vector3(-0.08, 1.10, 0.58), Vector3(0.06, -0.22, 0.97), 1.0, 0.28, 0.24],
		[0.64, Vector3(-0.38, 1.06, 0.30), Vector3(0.08, 0.86, 0.50), 0.2, 0.0, 0.04]]},
	pour = {n = 0.94, hit = 0.42, legs = "cut", keys = [ # water: one long unbroken line, no corners in it
		[0.12, Vector3(-0.32, 1.12, 0.16), Vector3(-0.70, 0.62, -0.35), 0.8, -0.40, 0.0],
		[0.22, Vector3(-0.12, 1.36, 0.36), Vector3(-0.10, 0.98, 0.10), 1.0, -0.12, -0.06],
		[0.32, Vector3(0.10, 1.28, 0.44), Vector3(0.78, 0.36, 0.50), 1.0, 0.26, 0.02],
		[0.42, Vector3(0.0, 1.14, 0.56), Vector3(0.18, -0.08, 0.98), 1.0, 0.16, 0.18],
		[0.54, Vector3(-0.14, 1.16, 0.48), Vector3(-0.42, 0.16, 0.89), 1.0, -0.10, 0.12],
		[0.74, Vector3(-0.36, 1.10, 0.28), Vector3(-0.06, 0.94, 0.32), 0.3, 0.0, 0.0]]},
	ward = {n = 0.86, hit = 0.32, legs = "", keys = [ # held upright before him, drawn in, and opened out
		[0.12, Vector3(-0.12, 1.18, 0.40), Vector3(-0.30, 0.95, 0.05), 1.0, -0.14, 0.06],
		[0.22, Vector3(-0.02, 1.14, 0.30), Vector3(0.0, 1.0, -0.05), 1.0, 0.0, 0.16],
		[0.32, Vector3(-0.02, 1.36, 0.46), Vector3(0.0, 1.0, 0.06), 1.0, 0.0, -0.12],
		[0.56, Vector3(-0.04, 1.32, 0.44), Vector3(0.0, 1.0, 0.06), 0.8, 0.0, -0.07],
		[0.72, Vector3(-0.34, 1.10, 0.28), Vector3(0.05, 0.99, 0.10), 0.2, 0.0, 0.0]]},
	heave = {n = 1.02, hit = 0.46, legs = "", keys = [ # earth: got under the weight of it, and lifted
		[0.14, Vector3(-0.12, 0.92, 0.44), Vector3(0.62, -0.42, 0.66), 1.0, 0.10, 0.34],
		[0.28, Vector3(-0.10, 0.86, 0.50), Vector3(0.40, -0.60, 0.70), 1.0, 0.06, 0.42],
		[0.46, Vector3(-0.06, 1.44, 0.48), Vector3(0.0, 0.72, 0.70), 1.0, 0.0, -0.20],
		[0.62, Vector3(-0.08, 1.46, 0.42), Vector3(0.0, 0.92, 0.38), 1.0, 0.0, -0.16],
		[0.84, Vector3(-0.36, 1.10, 0.28), Vector3(0.05, 0.98, 0.14), 0.3, 0.0, 0.0]]},
	jab = {n = 0.46, hit = 0.12, legs = "punch", keys = [ # lightning: out and back before you see it
		[0.06, Vector3(-0.40, 1.24, 0.02), Vector3(0.10, 0.22, 0.97), 1.0, -0.34, -0.02],
		[0.12, Vector3(-0.08, 1.36, 0.66), Vector3(0.0, 0.10, 1.0), 1.0, 0.38, 0.14],
		[0.19, Vector3(-0.16, 1.32, 0.50), Vector3(0.05, 0.22, 0.97), 1.0, 0.18, 0.06],
		[0.32, Vector3(-0.38, 1.12, 0.28), Vector3(0.10, 0.84, 0.50), 0.3, 0.0, 0.0]]},
	lift = {n = 1.00, hit = 0.44, legs = "", keys = [ # the stars: raised slowly, as if it weighed nothing
		[0.16, Vector3(-0.20, 1.26, 0.40), Vector3(0.05, 0.98, 0.16), 0.6, -0.06, 0.0],
		[0.32, Vector3(-0.10, 1.58, 0.44), Vector3(0.0, 1.0, 0.04), 0.4, 0.0, -0.10],
		[0.44, Vector3(-0.08, 1.60, 0.52), Vector3(0.0, 0.80, 0.58), 0.6, 0.04, -0.04],
		[0.66, Vector3(-0.10, 1.52, 0.50), Vector3(0.0, 0.84, 0.52), 0.6, 0.02, -0.04],
		[0.84, Vector3(-0.36, 1.12, 0.30), Vector3(0.05, 0.96, 0.24), 0.2, 0.0, 0.0]]},
	charge = {n = 999.0, hit = 0.0, legs = "", keys = [
		[0.16, Vector3(-0.20, 1.20, 0.42), Vector3(0.20, 0.96, 0.18), 1.0, -0.08, 0.04],
		[0.34, Vector3(-0.05, 1.40, 0.44), Vector3(0.0, 1.0, 0.08), 1.0, 0.0, -0.10],
		[998.0, Vector3(-0.05, 1.40, 0.44), Vector3(0.0, 1.0, 0.08), 1.0, 0.0, -0.10]]}}

## Smooth through every key, without stopping at any of them.
static func at(nm: String, t: float) -> Array:
	var m: Dictionary = MOVES[nm]
	var K: Array = [[0.0] + REST] + m.keys + [[m.n] + REST]
	var i := 0
	while i < K.size() - 2 and t > K[i + 1][0]:
		i += 1
	var a: Array = K[i]
	var b: Array = K[i + 1]
	var o: Array = K[maxi(i - 1, 0)]
	var c: Array = K[mini(i + 2, K.size() - 1)]
	var span := maxf(b[0] - a[0], 0.001)
	var k := clampf((t - a[0]) / span, 0.0, 1.0)
	var pre: float = o[0] - a[0]
	var post: float = c[0] - a[0]
	if post > 20.0 or span > 20.0:
		return [a[1].lerp(b[1], k), a[2].slerp(b[2], k).normalized(), lerpf(a[3], b[3], k), lerpf(a[4], b[4], k), lerpf(a[5], b[5], k)]
	var P: Vector3 = a[1].cubic_interpolate_in_time(b[1], o[1], c[1], k, span, pre, post)
	var D: Vector3 = a[2].cubic_interpolate_in_time(b[2], o[2], c[2], k, span, pre, post)
	var e := k * k * (3.0 - 2.0 * k)
	return [P, D.normalized(), clampf(lerpf(a[3], b[3], e), 0, 1), cubic_interpolate(a[4], b[4], o[4], c[4], k), cubic_interpolate(a[5], b[5], o[5], c[5], k)]
