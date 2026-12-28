# Greyhaven opening: implementation and tests
Native Godot/iPad development branch; existing Unreal work is untouched. Built from main fd9a6c015a8dfa82502d151086b501ff8b271fea.

## Play sequence
New Game opens with the Vessel waking south of the town (not the old Chapel Crypt arena). Follow the gold objective marker; it tracks the next sector and distance. Six sectors, ten groups and 70 authored enemies utilize the current project's HuskMan/HuskWoman/HuskOld/Burst/Crusher asset pool. Reinforcements arrive in distinct groups, not continuously spawning from unrelated objective areas.

1. South road: find the road and drive off the first four attackers.
2. Gate: clear the breach and reinforcements (12).
3. Western cottages: two groups (15).
4. Eastern cottages: two groups (15).
5. Tavern common: protect the central hub and stop both waves (19).
6. North approach: defeat the leader/escort using the existing Crusher archetype (5). This is a provisional encounter composition, not a new named or approved boss design.

No sector unlocks until every registered enemy has been defeated. Foreign/duplicate corpse callbacks, incomplete or duplicate pool registration, airborne deaths and retreat/retry cannot advance or duplicate the objective. The old crypt arena remains accessible as the diagnostic route used by pre-existing screenshot commands.

After liberation, hostile spawning ceases; visual world switches to liberated state. Approach the innkeeper, blacksmith or merchant markers and tap, press R or use the controller's left shoulder. The innkeeper restores health/Aether. Blacksmith and merchant dialogue are placeholder service storylines awaiting a proper inventory/economy; they do not fabricate a completed trading or crafting system. All dialogue, stage counts, pacing and commander mechanics are implementation proposals for owner review; established canon remains unchanged.

## Progress and recovery
Checkpoint after each full sector, not between individual enemy defeats. Death restores the last secured sector with fresh enemies, player health, resource and combat-state reset. Continue restores checkpoint or permanent safe hub. Legacy crypt saves are not mistaken for campaign progression. Progress is stored in versioned JSON under the existing user save; save replacement writes to a temporary file first. Fresh New Game resets only Greyhaven progression and contacts, preserving settings. Diagnostic tests do not write user saves.

## Controls
Existing touch twin-thumb, keyboard/mouse and controller combat retained. Quest UI is always visible during campaign. Character/mastery panels are independent and non-pausing; controls are ignored for touches/pointers owned by those UI modules. No auto-close on damage. Gore toggle persists with existing camera shake/detail settings.

## Navigation
An outdoor AStarGrid2D uses the same room collision map as actor movement. Pursuit favors clear direct routes, recomputes obstructed paths at a bounded interval and caches per enemy. Outdoor line checks prevent building-obstructed melee and ranged attacks when combat scripts use the shared interface. Crypt movement and diagnostic camera remain unchanged.

## Test commands
Use the project's actual Godot version 4.7.2:
    godot --headless --path crypt --import
    godot --headless --path crypt --script res://tests/greyhaven_rules.gd
    godot --headless --path crypt --script res://tests/greyhaven_smoke.gd

Pure quest rules (362 assertions, 0 failures, 70 staged enemies) passed on local Godot 4.7.2. Main, HUD, menu, siege and live smoke scripts also passed exact-version check-only parsing. The live integration test uses actual enemy objects and Enemy.die callbacks, not a static checklist; it also verifies all encounter spawn positions, checkpoint death/retry, hub contact and crypt restoration. The test requires the integrated GreyhavenWorld and other production modules. Run against the final combined branch before shipping. The developer screenshot route walks the actual animated campaign scene via:
    godot --path crypt --rendering-method mobile --rendering-driver vulkan --resolution 1180x820 --fixed-fps 60 --audio-driver Dummy -- --shots=/absolute/output --part=greyhaven

Screenshot/CI checks are required before candidate acceptance. A successful Linux import or headless simulation does not prove iPad Metal performance, 60 FPS, animation quality, or device installation; retain the IPA as candidate until those are checked.
