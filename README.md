# Ashes of Eternity: The Forsaken Valley

A top-down, open-world dark fantasy action RPG for iPad, playable in the browser with touch, a controller, or keyboard and mouse.

**Content warning:** strong gore and body horror. Gore can be reduced or turned off in the options.

## Two versions

- **`crypt/`** is the native iPad Godot 4.7.2 app. The isolated Greyhaven 0.3.2 test candidate opens with the Vessel in tattered starting rags in the field, traverses the connected fortified cobblestone town during its siege, clears ten distinct hostile groups, defeats the leader using the existing Crusher archetype, and restores the hub. It retains the Chapel Crypt as a diagnostic arena. The isolated nightly workflow produces an unsigned IPA artifact, without replacing the main branch release. Open this folder in Godot 4.7.2.
- **`game/`** is the first browser version, with the whole valley, kept for trying out spells and balance.

## Play the browser version on your computer

    cd game
    python3 -m http.server 8000

Then open http://localhost:8000.

## Native Greyhaven review candidate

- Awaken outside Greyhaven, follow persistent mission navigation and secure six sectors.
- Ten distinct hostile group locations, 72 enemies (including two explicitly provisional Ashen Hollow model-review encounters); clear the leader and restore the tavern hub.
- Resume at secured sector checkpoints, or return to the liberated hub.
- Five original magic schools: Fire, Blood, Earth, Lightning and Celestial. Blood replaces the legacy native Frost slot.
- Native non-pausing Character and Mastery review panels; touch/controller/keyboard controls, separate Gore, Camera Shake, Reduced flashes and Detail settings. Sound settings independently control effects, outdoor ambience, master mute and reduced intensity.
- 27 original non-musical sounds (staff/charge, all five magic release cues, footsteps, enemy tells, contact, dodge, impacts, collapse and looping wind), delivered via a bounded positional pool. No copyrighted recording or music.
- Actual authored GLB environment, revised equipment mesh, animated enemies, collision-aware pursuit, timed contact, and attack telegraphs.
- Mastery catalogue is a review planner, not an implemented live skill economy. Merchant and smith interactions are provisional dialogue, not a finished inventory or crafting system.

See [Greyhaven implementation and exact test entry points](crypt/tests/GREYHAVEN_OPENING.md). An IPA passing CI still requires physical iPad Air M2 performance/thermal and visual review. Neither the existing Unreal branch nor the browser game's canonical status is changed by this candidate.

## What is in the older browser prototype

- An open valley with a ruined village, forest, river, roads and nine places to find
- Three dungeons that are different every time
- Four schools of magic (blood, fire, void, earth): 17 spells and 87 skills
- Staves, gear and 27 relics that change how spells work
- Mutated thralls, a Split Stag and the Herd, whose limbs can be cut off or burst
- Motion-captured movement for every human body

## Where things are

| Folder | What it holds |
| --- | --- |
| `game/` | The game itself. Nothing needs building. |
| `game/m/`, `game/t/` | Models, textures and motion data |
| `tools/` | Scripts that made the motion data, the crypt and its light, and the start menu |
| `LEVELS.md` | The plan, one level at a time |
| `CREDITS.md` | Where outside material came from |
