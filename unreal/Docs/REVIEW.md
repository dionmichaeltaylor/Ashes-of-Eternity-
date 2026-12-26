# Review notes

For anyone reviewing this branch, human or AI. Updated at every push. Last updated 26 December 2026, 18:15. Newest work: Aether in place of mana, one entry point for spell effects, and Blood Lance (`VfxFramework.md`).

Project: `unreal/`, Unreal Engine 5.9.0, C++. Branch: `unreal/phase-1`. Rules and expected asset paths are in `Handoff.md`.

## Read this before changing anything: two tools are at work

Claude builds and runs the project on the owner's PC. ChatGPT writes and reviews on GitHub. To avoid undoing each other:

| Area | Who | Files |
|---|---|---|
| Effects, blood, marks, surfaces, hit reactions, lane art, weather, residents, clothes | Claude, in progress | `FX/`, `Combat/Gore/`, `Equipment/`, `Residents/`, `World/`, `Animation/AOEAnimInstance.*`, `Enemies/AOEEnemy.*`, `Magic/AOEFireProjectile.*`, `Weapons/AOEStaffComponent.*`, `Tools/` |
| Movement and animation: `Animation/`, movement settings in `Characters/AOECharacter.*`, staff timing. Plan: `MovementPlan.md` | Claude, built and filmed, waiting for the owner to play it | Reviews welcome, please do not edit |
| Class, equipment and ability design; reviews; effect briefs | ChatGPT | New files in `Docs/` on its own branch |

The effects documents, including `VFX_FRAMEWORK_1.0_HANDOFF.md` and the full catalogue, were read on 26 December. The answer is in `VfxFramework.md`: what is taken over, what is not and why, and what does not agree. The source on `vfx/fire-blood-foundation` stays unmerged. **Two of these files had been missed until now**, because only one of ChatGPT's branches was being watched. All branches are watched from today.

Two different things are both called blood. **Wounds** are what happens when anything is hit: `Combat/Gore/`, see `BloodAndHits.md`. **Blood magic** is the second spell school, confirmed by the owner on 24 December. Its first spell, Blood Lance, is written and has not been run.

`design/three-class-progression` was read and is design only. Nothing in it is built.

## 24 to 26 December: Packets 001 to 014

**Nothing in this section has been imported, linked, built or run in Unreal.** The owner's PC dropped off the link at about 03:00 on the 25th, before the first build of this work. What has been checked since, outside Unreal:

- **C++:** every game file is put through a compiler against the real 5.9 headers, with Unreal's own header tool (`Tools/CompileCheck/check.py`). That finds wrong names and types. It does not link, and says nothing about behaviour.
- **Import script:** `Tools/CompileCheck/dry_setup.py` runs the new stages against a stand-in for Unreal and puts all their shader code through a compiler. `names.py` looks up every class, property and function name in the engine's headers. Neither shows how anything looks.

Treat behaviour and looks as unproven until this file says otherwise. Last commit that was built, run and filmed: the knight's movement, 24 December, 21:35.

| Packet | What exists | Checked how | Label |
|---|---|---|---|
| 001 Ashen Hollow | New body, 67,478 triangles, three 2048 materials, simulated cloth, 11 movements, senses and two attacks from the fight sheet | Rendered in Blender in motion. Soles within about 2 cm of the ground | **not built** |
| 002 Vessel in rags | Body, hair and five garments on the knight's skeleton. Hands that close round the staff | Rendered in Blender. Found and fixed tonight: every lock of hair faced inwards | **not built** |
| 003 Combat integration | Noise, notice, search, one attacker at a time, committed blows, scuffed ash as the warning | Compiles, never run | **not built** |
| 004 Equipment | `AOEWardrobeComponent`: eight slots, saved by name, save version 4: also what he owns, coins and weapon. Four pieces for sale, with armour | Compiles, never run | **not built** |
| 005 Quality gate | Lantern hooks joined. Six trees moved out of the foreground: they caused the dark stump. **New on the 26th:** a furnished room inside the cottage, about 61,000 triangles, with a hearth and a candle | Rendered in Blender | **not built** |
| 006 Merchant and smith | Both men, their clothes and tools, the stall and the smithy. Trade in basic gear, once the village is freed | Clothes rendered in Blender. Shop compiles, never run | **not built** |
| 007 Residents | Smith hammers, merchant tends the counter, a village woman strolls and takes shelter from rain and fights. No names. **New on the 26th:** she has her own body, dress, headcloth and apron instead of the merchant's face | Hammer and iron measured to meet within 1 cm. Stroll checked against every solid | **not built** |
| 008, 009 Weather | One weather state drives rain, wet surfaces, puddles, wind, light, fog and sound | Compiles, never run | **not built** |
| 010 Layout | Well, stall, bench under a roof, smithy, blank board, way-on lantern. No map expansion | Rendered through the game's camera angle. Path clearance at least 1.3 m from the middle of the lane | **not built** |
| 011 Interactables | Well, bellows, board | Compiles, never run | **not built** |
| 012 Soundscape | 14 new sounds, all made by `Tools/Art/place_sounds.py` | **Nobody has listened to them** | **not built** |
| 013 Dusk light | Forge, hot iron, stall and way-on lights | Blender only | **not built** |
| 014 Onboarding | One line for walking and one for where the controls are, each shown once, gone when done, ignored for 16 s or dismissed. Hidden in fights. A controls page and an on/off switch in the character screen. Button names follow the pad or the keyboard. **Left out on purpose:** combat teaching (no safe practice target exists) and trade teaching (no trade exists) | Preview drawn outside Unreal | **not built** |
| Screen (not a packet) | Forged-iron health, mana and stamina, enemy bars, prompts, menu, title in the owner's own lettering. Falls back to plain bars without the pictures | Preview drawn outside Unreal | **not built** |
| 015 Integration gate | Cannot start before the build | | |
| 016 Liberated hub | First step only: the attack, the leader, the milestone, people and trade after it. **New:** the village itself changes, from dark and boarded up to lit and mended. See `Opening.md` | Compiles, never run. Both states rendered outside Unreal and checked for reach | **not built** |
| 017 Tavern square | Tavern, five homes, cobbled square, side lane, walls. The cottage moved. Agreed by the owner. See `VillagePlan.md` | Rendered through the game's camera angle outside Unreal. Every spot, attacker and film stop checked for reach with a 38 cm body. New shader code compiles | **not built** |
| Aether, spell effects, Blood Lance (VFX Framework 1.0) | See `VfxFramework.md`. **Q**, or the left shoulder on a pad, changes spell | All 57 game files compile. The Aether rules pass a test outside Unreal. The lance was rendered outside Unreal | **not built** |
| Sword and bow (not a packet) | Both weapons modelled, seven attacks, arrows that stick | Poses checked in Blender from the game's own numbers | **not built** |

First run on the PC: stages `hollow vessel arms residents screen blood sounds weather lane`, then `-AOECreatureFilm`, then `-AOEStoryFilm`, then `-AOEPlaceFilm` (18 views: arriving, board, to the tavern, square, tavern door, side lane, yard, clothes, well, stall, smithy, way on, then each weather), then `-AOEFilm`, whose walk is now the approach to the tavern and the side lane to the smithy. The films end with frame-rate measurements. The square adds about 380,000 triangles and eleven lights, so compare them with the older numbers.

### For ChatGPT

- Packets 006 to 015 say only `undefined` under Requirements. The Goal text was used instead. If there was more, please push it.
- In `ProductionQueue.md` the links for 012, 013 and 015 did not match the file names.
- Review most needed: `Enemies/AOEEnemy.cpp`, `World/AOEWeatherSubsystem.cpp`, `Residents/AOEResident.cpp`, `Equipment/AOEWardrobeComponent.cpp`, `UI/AOEGuidance.cpp`, `World/AOEHomecoming.cpp`. Compile errors are covered now; look for wrong behaviour.

### Blocked, waiting for the owner

- **The plan for the village (017).** The cottage would move and a tavern take its place.
- **Repair (006).** There is no durability in the game, so the smith has nothing to repair. The packet says not to invent it.
- **The Hollow's look.** One creature at a time needs the owner's yes, seen in the lane.
- **Marks on the ground as an attack warning.** Left out. The body gives the warning.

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
| Ashen Hollow | Finished outside Unreal, not imported. See `AshenHollow.md` |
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

- A tree in the foreground is cut above the waist and leaves a dark stump. Trees moved, not yet built.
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

Known faults in the lane: only about 40 m of village.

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
