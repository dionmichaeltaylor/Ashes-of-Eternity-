class_name GreyhavenSiege extends RefCounted
## Closed-loop mission progression. All encounters are production proposals;
## the approved facts are the Vessel awakening outside Greyhaven, the siege,
## the defeat of its leader and the village becoming the permanent hub.
## No boss-specific lore or new named creature is introduced here.

const SCHEMA := 1
const FIELD_START := Vector3(0, 0, 34)
const STAGES := [
	{
		id = "road", title = "The Road to Greyhaven", location = "South road",
		entry = Vector3(0, 0, 25), checkpoint = FIELD_START, trigger = 5.0,
		objective = "Reach the road. Find out what happened here.",
		combat = "Drive the attackers from the road.",
		groups = [["HuskMan", "HuskWoman", "HuskOld", "HuskMan"]]
	},
	{
		id = "gate", title = "Break the Siege", location = "South gate",
		entry = Vector3(0, 0, 15), checkpoint = Vector3(0, 0, 25), trigger = 5.0,
		group_locations = [Vector3(0, 0, 15), Vector3(1, 0, 5)],
		group_objectives = ["Push through the southern breach.", "Follow the attackers into the inner gate lane."],
		objective = "Push through the southern breach.",
		combat = "Clear the gate and hold off reinforcements.",
		groups = [
			["HuskMan", "HuskWoman", "HuskOld", "HuskMan", "HuskWoman", "HuskOld"],
			["HuskMan", "HuskWoman", "HuskMan", "HuskOld", "HuskWoman", "Burst"]
		]
	},
	{
		id = "west", title = "Through the Smoke", location = "West cottages",
		entry = Vector3(-15, 0, 0), checkpoint = Vector3(1, 0, 5), trigger = 5.0,
		group_locations = [Vector3(-15, 0, 0), Vector3(-17, 0, -10)],
		group_objectives = ["Reach the western cottages. Survivors may be hiding.", "Search the northwestern yard for the remaining pack."],
		objective = "Reach the western cottages. Survivors may be hiding.",
		combat = "Destroy the mobs searching the cottages.",
		groups = [
			["HuskMan", "HuskOld", "HuskWoman", "HuskMan", "HuskWoman", "Burst", "HuskOld"],
			["HuskMan", "HuskOld", "HuskWoman", "HuskMan", "HuskWoman", "HuskOld", "Burst", "HuskMan"]
		]
	},
	{
		id = "east", title = "No House Left Behind", location = "East cottages",
		entry = Vector3(15, 0, 0), checkpoint = Vector3(-17, 0, -10), trigger = 5.0,
		group_locations = [Vector3(15, 0, 0), Vector3(17, 0, 10)],
		group_objectives = ["Cross the lane to the eastern cottages.", "Clear the eastern houses along the southern lane."],
		objective = "Cross the lane to the eastern cottages.",
		combat = "Clear every remaining attacker in the east.",
		groups = [
			["HuskWoman", "HuskOld", "HuskMan", "Burst", "HuskWoman", "HuskMan", "HuskOld"],
			["HuskMan", "HuskOld", "HuskWoman", "HuskMan", "Burst", "HuskWoman", "HuskOld", "HuskMan"]
		]
	},
	{
		id = "commons", title = "Hold the Hearth", location = "Tavern common",
		entry = Vector3(0, 0, -15), checkpoint = Vector3(17, 0, 10), trigger = 5.0,
		group_locations = [Vector3(0, 0, -15), Vector3(-1, 0, -24)],
		group_objectives = ["Reach Greyhaven's tavern at the heart of the village.", "Secure the far side of the tavern common near the well."],
		objective = "Reach Greyhaven's tavern at the heart of the village.",
		combat = "Protect the common. Stop both waves of invaders.",
		groups = [
			["HuskMan", "HuskWoman", "HuskOld", "HuskMan", "Burst", "HuskWoman", "HuskOld", "HuskMan", "HuskWoman"],
			["HuskOld", "HuskWoman", "HuskMan", "Burst", "HuskWoman", "HuskOld", "HuskMan", "Burst", "HuskMan", "HuskWoman", "AshenHollow"]
		]
	},
	{
		id = "leader", title = "The Last Holdout", location = "North approach",
		entry = Vector3(0, 0, -30), checkpoint = Vector3(-1, 0, -24), trigger = 4.5,
		objective = "Find the siege leader at the north approach.",
		combat = "Defeat the siege leader and its escort.",
		# Existing flexible Crusher archetype, not a new approved boss design.
		groups = [["HuskMan", "HuskWoman", "Burst", "Crusher", "HuskOld", "AshenHollow"]]
	}
]

var stage := 0
var group := 0
var phase := "travel" # travel / pending / combat / reinforcing / liberated
var active_ids: Dictionary = {}
var expected := 0
var defeated := 0
var total_defeated := 0
var reinforce_timer := 0.0

func start(checkpoint: int) -> void:
	stage = clampi(checkpoint, 0, STAGES.size())
	group = 0
	phase = "liberated" if stage >= STAGES.size() else "travel"
	active_ids.clear()
	expected = 0
	defeated = 0
	total_defeated = completed_enemy_count(stage)
	reinforce_timer = 0.0

static func completed_enemy_count(checkpoint: int) -> int:
	var result := 0
	for i in clampi(checkpoint, 0, STAGES.size()):
		for wave in STAGES[i].groups:
			result += wave.size()
	return result

static func valid_checkpoint(value: Variant) -> int:
	if value is not Dictionary:
		return 0
	var schema: Variant = value.get("schema", 0)
	var stage_value: Variant = value.get("next_stage", 0)
	if (schema is int or schema is float) and float(schema) == SCHEMA and (stage_value is int or stage_value is float) and is_finite(float(stage_value)):
		return clampi(int(stage_value), 0, STAGES.size())
	return 0

func location() -> Vector3:
	if phase == "liberated":
		return FIELD_START
	var locations: Array = STAGES[stage].get("group_locations", [STAGES[stage].entry])
	return locations[clampi(group, 0, locations.size() - 1)]

func checkpoint_location() -> Vector3:
	return Vector3(0, 0, -8) if phase == "liberated" else STAGES[stage].checkpoint

func at_trigger(player_position: Vector3) -> bool:
	if phase != "travel":
		return false
	var point: Vector3 = location()
	return Vector2(player_position.x - point.x, player_position.z - point.z).length() <= float(STAGES[stage].trigger)

func prepare_group() -> Array:
	if phase != "travel" and phase != "reinforcing":
		return []
	phase = "pending"
	active_ids.clear()
	defeated = 0
	var kinds: Array = STAGES[stage].groups[group]
	expected = kinds.size()
	return kinds.duplicate()

func register_group(ids: Array) -> bool:
	if phase != "pending" or ids.size() != expected:
		return false
	var unique := {}
	for id in ids:
		unique[int(id)] = true
	if unique.size() != expected:
		return false
	active_ids = unique
	phase = "combat"
	return true

func cancel_pending() -> void:
	if phase == "pending":
		phase = "reinforcing" if group > 0 else "travel"
		reinforce_timer = 1.0
		active_ids.clear()
		expected = 0

## Returns the outcome of the unique defeat. A duplicate, foreign or late
## corpse callback cannot advance a stage.
func defeat(id: int) -> String:
	if phase != "combat" or not active_ids.has(id):
		return ""
	active_ids.erase(id)
	defeated += 1
	total_defeated += 1
	if not active_ids.is_empty():
		return "defeated"
	if group + 1 < STAGES[stage].groups.size():
		group += 1
		phase = "reinforcing"
		reinforce_timer = 1.8
		return "reinforcing"
	stage += 1
	group = 0
	expected = 0
	defeated = 0
	if stage >= STAGES.size():
		phase = "liberated"
		return "liberated"
	phase = "travel"
	return "checkpoint"

func reinforcement_ready(dt: float, player_position: Vector3) -> bool:
	if phase != "reinforcing":
		return false
	reinforce_timer -= maxf(dt, 0.0)
	var point := location()
	var distance := Vector2(player_position.x - point.x, player_position.z - point.z).length()
	# This is another authored location, not an endless spawn queue in one
	# arena. The next group waits until the Vessel reaches the indicated lane.
	return reinforce_timer <= 0 and distance <= float(STAGES[stage].trigger)

func title() -> String:
	return "Greyhaven Liberated" if phase == "liberated" else STAGES[stage].title

func objective() -> String:
	if phase == "liberated":
		return "Visit the survivors. Greyhaven is safe."
	if phase == "travel":
		return STAGES[stage].objective
	if phase == "reinforcing":
		var goals: Array = STAGES[stage].get("group_objectives", [STAGES[stage].objective])
		return goals[clampi(group, 0, goals.size() - 1)]
	return STAGES[stage].combat

func counter() -> String:
	if phase == "liberated":
		return "All %d sectors secured" % STAGES.size()
	if phase == "travel":
		return "%s  ·  %d/%d secured" % [STAGES[stage].location, stage, STAGES.size()]
	if phase == "reinforcing":
		return "Locate group %d/%d  ·  %d/%d secured" % [group + 1, STAGES[stage].groups.size(), stage, STAGES.size()]
	return "Group %d/%d  ·  %d/%d defeated" % [group + 1, STAGES[stage].groups.size(), defeated, expected]

func checkpoint_data() -> Dictionary:
	return {schema = SCHEMA, next_stage = stage, liberated = phase == "liberated"}
