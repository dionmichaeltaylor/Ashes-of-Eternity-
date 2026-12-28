class_name MasteryData extends RefCounted
## Draft planner, not the live combat progression system. Data contains prior
## creative proposals. The shared budget and investment gates are established.
const DATA_FILE := "res://data/mastery_review.json"
const BUDGET := 60
const REQUIREMENT := [0, 6, 14, 20]
const TIERS := ["Foundation", "Advanced", "Major", "Keystone"]
var schools: Array = []
var by_id := {}
var selected := {}

func _init() -> void:
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(DATA_FILE))
	if not (parsed is Dictionary) or not (parsed.get("schools") is Array):
		push_error("Mastery review data is unavailable")
		return
	schools = parsed.schools
	for s in schools.size():
		for b in schools[s].branches.size():
			for n in schools[s].branches[b].nodes:
				var row: Dictionary = n.duplicate()
				row.school = s
				row.branch = b
				by_id[row.id] = row

func total() -> int:
	var points := 0
	for id in selected:
		if by_id.has(id):
			points += int(by_id[id].cost)
	return points

func branch_points(s: int, b: int, ignore_keystones := false) -> int:
	var points := 0
	for id in selected:
		if not by_id.has(id):
			continue
		var n: Dictionary = by_id[id]
		if n.school == s and n.branch == b and not (ignore_keystones and n.tier == 3):
			points += int(n.cost)
	return points

func has_keystone(s: int, except_id := "") -> bool:
	for id in selected:
		if id == except_id or not by_id.has(id):
			continue
		var n: Dictionary = by_id[id]
		if n.school == s and n.tier == 3:
			return true
	return false

func reason(id: String) -> String:
	if not by_id.has(id):
		return "Unknown node"
	if selected.has(id):
		return "Already allocated"
	var n: Dictionary = by_id[id]
	if total() + int(n.cost) > BUDGET:
		return "Not enough review points"
	if branch_points(n.school, n.branch, true) < REQUIREMENT[n.tier]:
		return "Requires %d points invested in this branch" % REQUIREMENT[n.tier]
	if n.tier == 3 and has_keystone(n.school):
		return "One active keystone per school"
	return ""

func spend(id: String) -> bool:
	if not reason(id).is_empty():
		return false
	selected[id] = true
	return true

## Ensure each selected tier has a valid path of prior-tier investment.
## Counting only lower tiers prevents circular prerequisite satisfaction.
func _valid() -> bool:
	if total() > BUDGET:
		return false
	for id in selected:
		if not by_id.has(id):
			return false
		var row: Dictionary = by_id[id]
		var invested := 0
		for other in selected:
			if not by_id.has(other):
				return false
			var n: Dictionary = by_id[other]
			if n.school == row.school and n.branch == row.branch and n.tier < row.tier:
				invested += int(n.cost)
		if invested < REQUIREMENT[row.tier] or (row.tier == 3 and has_keystone(row.school, id)):
			return false
	return true

func refund(id: String) -> bool:
	if not selected.has(id):
		return false
	selected.erase(id)
	if not _valid():
		selected[id] = true
		return false
	return true

func reset() -> void:
	selected.clear()

func restore(ids: Array) -> bool:
	# Work on a trial copy. A corrupt preview never loses the existing allocation.
	var before := selected.duplicate()
	selected.clear()
	for id in ids:
		if not (id is String) or not by_id.has(id) or selected.has(id):
			selected = before
			return false
		selected[id] = true
	if not _valid():
		selected = before
		return false
	return true

func snapshot() -> Array:
	var ids := selected.keys()
	ids.sort()
	return ids
