# Greyhaven opening: implementation and tests
Native Godot/iPad development branch; existing Unreal work is untouched. Built from main fd9a6c015a8dfa82502d151086b501ff8b271fea.

## Play sequence
New Game opens with the Vessel in tattered starting rags, not Knight armour, waking south of the town (not the old Chapel Crypt arena). Follow the gold objective marker; it tracks the next sector and distance. Six sectors, ten physically distinct group locations and 72 authored enemies utilize the current project's HuskMan/HuskWoman/HuskOld/Burst/Crusher asset pool, plus two explicitly provisional Ashen Hollow review-model candidates using the existing HuskOld combat template. Dressing and poses were validated separately; owner approval of reconstructed appearance remains pending. Reinforcements arrive in distinct groups, not continuously spawning from unrelated objective areas.

1. South road: find the road and drive off the first four attackers.
2. Gate: clear the breach and reinforcements in the inner lane (12).
3. Western cottages and northwestern yard: two distinct groups (15).
4. Eastern cottages and southern lane: two distinct groups (15).
5. Tavern common and far-side well approach: two distinct groups (20, including one Hollow review candidate).
6. North approach: defeat the leader/escort using the existing Crusher archetype (6, including one Hollow review candidate). This is a provisional encounter composition, not a new named or approved boss design.

No sector unlocks until every registered enemy has been defeated. Secondary groups activate at the next marked physical location rather than auto-spawning in the same arena; no arbitrary idle wait padding. Foreign/duplicate corpse callbacks, incomplete or duplicate pool registration, airborne deaths and retreat/retry cannot advance or duplicate the objective. The old crypt arena remains accessible as the diagnostic route used by pre-existing screenshot commands.

After liberation, hostile spawning ceases; visual world switches to liberated state. Approach the innkeeper, blacksmith, merchant or well contact markers and tap, press R or use the controller's left shoulder. The innkeeper restores health/Aether. Civilian visual meshes are still pending; the contacts use the actual associated structures. Blacksmith and merchant dialogue are placeholder service storylines awaiting a proper inventory/economy; they do not fabricate a completed trading or crafting system. All dialogue, stage counts, pacing and commander mechanics are implementation proposals for owner review; established canon remains unchanged.

## Progress and recovery
Checkpoint after each full sector, not between individual enemy defeats. Death restores the last secured sector with fresh enemies, player health, resource and combat-state reset. Continue restores checkpoint or permanent safe hub. Legacy crypt saves are not mistaken for campaign progression. Progress is stored in versioned JSON under the existing user save; save replacement writes to a temporary file first. Fresh New Game resets only Greyhaven progression and contacts, preserving settings. Diagnostic tests do not write user saves.

## Controls
Existing touch twin-thumb, keyboard/mouse and controller combat retained. Quest UI is always visible during campaign. Character/mastery panels are independent and non-pausing; controls are ignored for touches/pointers owned by those UI modules. No auto-close on damage. Gore and Reduced flashes toggles persist with existing camera shake/detail settings. Reduced flashes limits dynamic light bursts and damage/hit flash, not a guarantee of photosensitivity safety. In Settings > Sound, Audio On/Off, independent SFX and Ambience presets (Off, Quiet, Normal, Full), and separate Reduced audio control are persisted. Sound is available in actual combat hooks, with ten pooled positional voices plus one non-musical outdoor wind loop; no added music. The 0.3.1 audio candidate caps rendering at the target 60 FPS; measured device performance remains pending.

## Navigation
An outdoor AStarGrid2D uses the same room collision map as actor movement. Pursuit favors clear direct routes, recomputes obstructed paths at a bounded interval and caches per enemy. Exact segment/box and segment/circle outdoor line checks prevent building-obstructed melee and ranged attacks. An actual close-range Lightning targeting issue was corrected so the cast heading begins at the Vessel while its visual bolt still emerges from the animated staff tip. Crypt movement and diagnostic camera remain unchanged.

## Test commands
Use the project's actual Godot version 4.7.2:
    godot --headless --path crypt --import
    godot --headless --path crypt --script res://tests/greyhaven_rules.gd
    godot --headless --path crypt --script res://tests/greyhaven_smoke.gd
    godot --headless --path crypt --script res://tests/greyhaven_playthrough.gd

Pure rules, live scene smoke and companion combat/character/magic/UI tests use the actual Godot 4.7.2 editor. The live integration test drives touch movement, staff attacks and evasion; checks every authored encounter route on the outdoor collision grid; uses actual enemy objects and unique Enemy.die callbacks for all 72 defeats; verifies checkpoint write/atomic replacement/reload, death retry and liberation. A separate real gameplay pilot traverses all ten group locations and defeats all 72 enemies through actual staff animation, spell contacts, movement and enemy damage - no direct Enemy.die or quest mutation. It deliberately uses an invulnerable Lightning pilot to isolate functional traversal/completion, not human survivability, difficulty, pacing, or performance. With this optimized pilot, the final authored-orientation candidate completed in 57.23 simulated seconds, so numerical encounter pacing is a review proposal. The new Hollow model has a 28-bone rig with corrected outsole positions, no replacement of existing Thrall meshes; tailored Hollow dismemberment visuals are not yet approved, so its existing limb damage outcomes remain but generic mismatch-prone stump/sever art is suppressed for this review model only.
The developer screenshot route samples the actual animated campaign scene. It executes all 60 Hz simulation steps, renders only the last six settling frames per shot, and then renders one full-resolution normal-camera image. It includes the actual Sound page, authored walkable landmarks, occupied/liberated same-location tavern, Hollow detail (diagnostic camera only), and actual Character/Mastery panels. No gameplay timing or ordinary camera behavior is changed. Use:
    godot --path crypt --rendering-method mobile --rendering-driver vulkan --resolution 1180x820 --fixed-fps 60 --audio-driver Dummy -- --shots=/absolute/output --part=greyhaven

Screenshot/CI checks are required before candidate acceptance. A successful Linux import or headless simulation does not prove iPad Metal performance, 60 FPS, animation quality, or device installation; retain the IPA as candidate until those are checked.

## 0.3.2 starting outfit
The playable Vessel starts in tattered cloth clothing. The physical equipment model, HUD portrait, Character Sheet name and hit presentation share the real equipped appearance. The existing Knight model remains a potential future equipment appearance, not the initial protagonist identity or an available inventory item. No health, movement speed, cast timings, damage, resource or class mechanics were changed by this presentation correction.
