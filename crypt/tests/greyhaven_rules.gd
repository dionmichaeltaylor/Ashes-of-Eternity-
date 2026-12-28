extends SceneTree
const Siege := preload("res://scripts/greyhaven_siege.gd")
var failures: Array[String] = []
var checks := 0
func _initialize() -> void:
	var q := Siege.new()
	q.start(0)
	expect(q.phase == "travel" and q.stage == 0, "new game")
	expect(q.checkpoint_location() == Siege.FIELD_START, "wake outside the village")
	expect(not q.at_trigger(Siege.FIELD_START), "no spawn immediately on waking")
	expect(q.at_trigger(q.location()), "objective reached")
	expect(Siege.valid_checkpoint(null) == 0, "legacy save safely maps to opening")
	expect(Siege.valid_checkpoint({schema = 0, next_stage = 4}) == 0, "unknown schema rejected")
	expect(Siege.valid_checkpoint({schema = 1, next_stage = 999}) == Siege.STAGES.size(), "invalid large progress clamped")
	var id := 0
	var expected_total := 0
	for stage in Siege.STAGES.size():
		expect(q.stage == stage and q.phase == "travel", "ordered sector start %d" % stage)
		for sub in Siege.STAGES[stage].groups.size():
			var group: Array = q.prepare_group()
			expect(group == Siege.STAGES[stage].groups[sub], "authored deterministic group")
			var ids: Array = []
			for k in group:
				id += 1
				ids.append(id)
				expect(["HuskMan", "HuskWoman", "HuskOld", "Burst", "Crusher", "AshenHollow"].has(k), "existing asset kind")
			expect(not q.register_group(ids.slice(1)), "partial group refused")
			var repeated := ids.duplicate()
			repeated[-1] = repeated[0]
			expect(not q.register_group(repeated), "duplicate group refused")
			expect(q.register_group(ids), "complete group registered")
			expect(q.defeat(-999) == "", "foreign corpse cannot advance")
			for i in ids.size():
				var outcome := q.defeat(ids[i])
				expected_total += 1
				expect(q.total_defeated == expected_total, "count each enemy once")
				expect(q.defeat(ids[i]) == "", "duplicate defeat ignored")
				if i < ids.size() - 1:
					expect(outcome == "defeated", "not complete until all defeated")
			if sub + 1 < Siege.STAGES[stage].groups.size():
				expect(q.phase == "reinforcing", "next group waits")
				expect(not q.reinforcement_ready(0.5, q.location()), "delay prevents immediate reinforcement")
				expect(not q.reinforcement_ready(2.0, q.location() + Vector3(20,0,20)), "distant group waits until found")
				expect(q.reinforcement_ready(0.1, q.location()), "approached reinforcement releases")
		var saved: Dictionary = q.checkpoint_data()
		expect(Siege.valid_checkpoint(saved) == stage + 1, "checkpoint advances after sector only")
		var resume := Siege.new()
		resume.start(Siege.valid_checkpoint(saved))
		expect(resume.stage == q.stage and resume.total_defeated == q.total_defeated, "resume does not duplicate kills")
	expect(q.phase == "liberated", "all six sectors and leader required")
	expect(q.total_defeated >= 60, "substantial opening siege")
	expect(q.prepare_group().is_empty(), "no combat after liberation")
	expect(Siege.STAGES[-1].groups[-1].has("Crusher"), "existing heavy leader archetype")
	var retry := Siege.new()
	retry.start(3)
	var subtotal := retry.total_defeated
	retry.prepare_group()
	retry.cancel_pending()
	expect(retry.phase == "travel" and retry.stage == 3 and retry.total_defeated == subtotal, "pool shortage safe retry")
	print("GREYHAVEN RULES: %d checks, %d failures, %d staged enemies" % [checks, failures.size(), expected_total])
	for f in failures:
		push_error(f)
	quit(0 if failures.is_empty() else 1)
func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
