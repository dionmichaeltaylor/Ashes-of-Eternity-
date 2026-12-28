extends SceneTree
const Planner = preload("res://scripts/mastery_data.gd")
var fails := 0
func check(ok: bool, label: String) -> void:
	if ok:
		print("PASS: " + label)
	else:
		fails += 1
		push_error("FAIL: " + label)
func invest20(p: MasteryData, s: int, b: int) -> bool:
	for n in 6:
		if not p.spend("%d-%d-%02d" % [s,b,n+1]):
			return false
	for n in 4:
		if not p.spend("%d-%d-%02d" % [s,b,n+8]):
			return false
	for n in 3:
		if not p.spend("%d-%d-%02d" % [s,b,n+15]):
			return false
	return p.branch_points(s,b) == 20
func _initialize() -> void:
	var p := Planner.new()
	check(p.schools.size() == 5 and p.by_id.size() == 315, "315 source draft nodes in five schools")
	var names: Array = []
	var all_21 := true
	for s in p.schools:
		names.append(s.name)
		all_21 = all_21 and s.branches.size()==3
		for b in s.branches:
			all_21 = all_21 and b.nodes.size()==21
			for n in b.nodes:
				all_21 = all_21 and n.status=="proposed"
	check(all_21 and names==["Fire","Blood","Earth","Lightning","Celestial"], "3x21 per school, proposed effect status and canonical order")
	check(not p.spend("0-0-08") and not p.spend("0-0-15") and not p.spend("0-0-21"), "locked tiers cannot be bought early")
	for i in 6:
		p.spend("0-0-%02d" % (i+1))
	check(p.branch_points(0,0)==6 and p.spend("0-0-08"), "advanced unlocks at six invested")
	check(not p.spend("0-0-08"), "duplicate purchase rejected")
	p.reset()
	check(invest20(p,0,0) and p.spend("0-0-21") and p.total()==25, "major and keystone path unlocks 14/20, five-point Keystone purchase")
	check(not p.refund("0-0-01") and p.total()==25, "refund respects prerequisites")
	check(invest20(p,0,1), "same-school second branch can specialise")
	check(not p.spend("0-1-21"), "one active keystone per school")
	p.reset()
	check(invest20(p,0,0) and p.spend("0-0-21") and invest20(p,1,0) and p.spend("1-0-21"), "two school hybrid keystones permitted")
	for i in 7:
		p.spend("2-0-%02d" % (i+1))
	p.spend("2-0-08")
	p.spend("3-0-01")
	check(p.total()==60 and not p.spend("3-0-02"), "60-point shared cap")
	var saved: Array = p.snapshot()
	var p2 := Planner.new()
	check(p2.restore(saved) and p2.snapshot()==saved and p2.total()==60, "review build serialization reload")
	check(not p2.restore(["0-0-21"]) and p2.snapshot()==saved, "malformed locked build rejected without loss")
	check(not p2.restore(["invalid"]) and p2.snapshot()==saved, "unknown save ID rejected")
	check(p2.refund("0-0-21") and p2.total()==55, "refund unblocks five points")
	p2.reset()
	check(p2.total()==0 and p2.selected.is_empty(), "full review reset")
	print("Mastery rules: ", "PASS" if fails==0 else "FAIL")
	quit(fails)
