# Review notes

For anyone reviewing this branch, human or AI. Updated at every push. Last updated 24 December 2026, 21:35. Newest work: the knight's movement, `MovementPlan.md`.

Project: `unreal/`, Unreal Engine 5.9.0, C++. Branch: `unreal/phase-1`. Rules and expected asset paths are in `Handoff.md`.

## Read this before changing anything: two tools are at work

Claude builds and runs the project on the owner's PC. ChatGPT writes and reviews on GitHub. To avoid undoing each other:

| Area | Who | Files |
|---|---|---|
| Effects, blood, marks, surfaces, hit reactions, lane art | Claude, in progress | `FX/`, `Combat/Gore/`, `World/AOESurface.*`, `Animation/AOEAnimInstance.*`, `Enemies/AOEEnemy.*`, `Magic/AOEFireProjectile.*`, `Weapons/AOEStaffComponent.*`, `Tools/` |
| Movement and animation: `Animation/`, movement settings in `Characters/AOECharacter.*`, staff timing. Plan: `MovementPlan.md` | Claude, built and filmed, waiting for the owner to play it | Reviews welcome, please do not edit |
| Class, equipment and ability design; reviews; effect briefs | ChatGPT | New files in `Docs/` on its own branch |

`vfx/fire-blood-foundation` was read on 24 December and is **not merged**. It was written against `857a7f5`, before the effects were rebuilt, and changes the same lines of the projectile and the staff. Plan: keep its idea of one entry point for spell effects (`FAOESpellVFX`) and its brief for blood spells (cast, tether, drain, vortex), and draw them with the new flame, liquid and mark materials. Its blood uses `Ember`, which is an additive glow, and red light flashes. The owner's brief asks for neither, and nor does its own Niagara document.

Two different things are both called blood. **Wounds** are what happens when anything is hit: `Combat/Gore/`, see `BloodAndHits.md`. **Blood magic** is the second spell school, confirmed by the owner on 24 December. It is not built yet.

`design/three-class-progression` was read and is design only. Nothing in it is built.

## Answers to the open pull requests

Read on 24 December, 21:30. None is merged: that is the owner's choice.

| Request | Answer |
|---|---|
| 6, movement review | **Checked against the code. Fixed, built and filmed.** Slow frames: staff and action clocks now follow real time up to 0.25 s, springs stay capped. First blow skipped `Moves[0]`: right, fixed, seen in the film. Stale charge after a misspelt `ChargedMove`: right, now checked before mana is spent. Short clips and no fallback: cannot happen with the present 162 recordings (shortest 1.57 s), guarded anyway. The slow-frame, misspelling and fallback paths were not provoked in a run |
| 6, Ashen Hollow and rags | Text agrees with `AshenHollow.md`. **The pictures it describes are not in the request.** Those are what is needed next |
| 6, fight sheet | Good base. Attack phases, direction locked at wind-up and staggered attackers will be used. Glowing or drawn ground markers wait for the owner: the body should give the warning |
| 5, story, opening, menus | Design only, waiting for the owner. It puts story spoilers in a public repository |
| 4, class and creature briefs | Design only. Agrees with the creature brief. Merges cleanly |
| 3, fire and blood effects | Please do not merge. Conflicts with `AOEFireProjectile.cpp` and `AOEStaffComponent.cpp`, which were rebuilt since. Its blood-spell brief will be used later |
| 2, three classes | Design only. Merges cleanly. **The second school is Blood, decided by the owner on 24 December.** Designs that hold it back as a proposal can stop doing so |

## Status

| Part | State |
|---|---|
| Build on the owner's PC | **Works.** MSVC 14.44, Unreal 5.9.0. Only error: a local called `Player` hid `APlayerController::Player` (`C4458`), fixed |
| Import script `Tools/setup_project.py` | **Works.** Knight, 12 animations, staff, fire, ember and smoke materials, 18 sounds, Greyhaven map. No failed stage |
| Greyhaven at dusk with the Void Knight | **Seen running** in the game window: body, cape, staff with flame, village, HUD |
| Walking, casting, charging, dodging | **Seen working** in both views, driven through the real input actions by `-AOECompare`. No person has played it yet. Jumping not tested |
| Isometric camera | **Permanent, running, the only camera.** Filmed in Unreal through the real controls. In 1,312 recorded frames the angle never changed (yaw 42, pitch -50) and the player stayed between 42% and 65% of the way across and down the screen. See `Camera.md` |
| Frame rate, GTX 1660 Ti, 1920x1080, 12 animated stand-ins fighting | 13.4 ms average (74 frames a second), 99% under 15.1 ms. Graphics card 12.6 ms, game code 5.2 ms |
| Rebuilt first lane, `Maps/Greyhaven_Lane` | **Running in Unreal.** Picture: `Images/greyhaven-lane-in-unreal.jpg`. 12.4 ms average (81 frames a second) at 1920x1080 on the GTX 1660 Ti, no enemies. The old village map is untouched |
| Void Knight look | Better, not approved. Loose plates poke through the cape |
| Ashen Hollow | Sculpt in progress, see `AshenHollow.md` |
| Husk enemies | Old bodies rejected. None are placed in the village |

## In progress: visual polish of the one lane (24 December, afternoon)

Built and seen running on the PC, not yet approved by the owner:

- Ground: moss, puddles, broken-up repeats. Ferns, ground plants, brambles, twigs, logs. Lit mist.
- Fire from a gas simulation instead of procedural blobs. Scorched ground that glows and cools.
- Blood settings page, marks on five kinds of surface, wounds on bodies, hit reactions, a short hold on impact.
- Frame time, 1920x1080, GTX 1660 Ti: 13.52 ms with 12 stand-ins, 13.75 ms with 24 (worst single frame 47 ms, cause not found).
- Fire rebuilt as tongues of flame, charred bodies, duller armour, and scanned scenery. Before and after, and what is still untested: last entry of `DevLog.md`.

The ten files in `SourceArt/FX` are not in this commit: the large-file upload was refused. They are made by `Tools/Art/fx/`, so a fresh clone must run those scripts before the import.

One crash on the first frame was seen when every effect was drawn at once at start-up. They are now prepared one at a time, and the next run finished without a crash.

## Changes since the handoff

- `AshesOfEternity.Build.cs`: added `PhysicsCore`, `Slate` and `SlateCore`. Added as a precaution, not because of a link error.
- `Build and Open.bat`: also finds Unreal in the user's own folder, runs the import script after a build, then starts the game. It writes `BuildLog.txt`, `SetupLog.txt` and `GameLog.txt`.

## Known faults

- A tree in the foreground is cut above the waist and leaves a dark stump.
- Houses have no inside. When a roof opens you see bare earth.
- Stand-ins are nearly as dark as the ground. They are the knight's body in ash, for testing only: no creature is approved.
- Opening works for the player. An enemy behind a wall stays hidden.
- No boss arena and no dungeon exists yet, so framing there is untested. It was tested with one enemy 1.7 times normal size.
- Nobody has played it by hand yet. A pad has not been tried.

## How the lane is made

- `Tools/Art/ground_tiles.py`: mud, leaf litter and cobbles. Thousands of small modelled objects seen from above and baked into repeating surfaces.
- `Tools/Art/lane.py`: every stone, shake, beam and blade of grass as geometry, laid out for the 50 degree camera.
- `lane()` in `Tools/setup_project.py`: materials, lights, scatter and the map.
- Bark, leaves and the grain of the stone come from sample textures installed with Unreal Engine 5.9 (Quixel and template content). They may be used in Unreal projects but must **not** be put in this public repository.

Known faults in the lane: lantern brackets not joined to their posts, only about 40 m of village.

## Decisions by the owner

- 24 December 2026: the game is an **isometric action RPG**. The isometric camera is **permanent**: no rotation and no other view. See `Camera.md`.
- 24 December 2026: visual quality comes before new gameplay features.

- For testing, the Void Knight looks like the knight in the latest menu. Dark fantasy and realistic, never cartoony, and never stiff. The first resculpt was turned down for being smooth and silver.
- In the finished game the player does **not** start in that armour. They start in basic rags. So the body and its armour must become separate, swappable pieces before the opening is built.

## Useful things to review

1. `Animation/AOEAnimInstance.cpp`: poses are built by hand in the proxy's `Evaluate`, without an animation graph.
2. `FX/AOEFxSubsystem.cpp`: particles are instanced quads updated on the game thread, up to 1,120 of them.
3. `Weapons/AOEStaffComponent.cpp`: staff path, hand placement and the moment a spell leaves.

## Not on GitHub

Models, textures and sounds in `SourceArt`. Large-file storage could not be reached from the build workspace, so the owner has them as a zip.
