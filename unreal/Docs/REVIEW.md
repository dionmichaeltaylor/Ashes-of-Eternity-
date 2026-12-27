# Review notes

For anyone reviewing this branch, human or AI. Updated at every push. Last updated 27 December 2026, 17:25. **The owner's quality directive of 27 December (`ProductionStandard.md`) now stands above everything here: nothing below is finished, and nothing in it is approved unless it says so with a date.** What came before is further down and is kept as it was written.

Project: `unreal/`, Unreal Engine 5.9.0, C++. Branch: `unreal/phase-1`. Rules and expected asset paths are in `Handoff.md`.

## Read this before changing anything: two tools are at work

Claude builds and runs the project on the owner's PC. ChatGPT writes and reviews on GitHub. To avoid undoing each other:

| Area | Who | Files |
|---|---|---|
| Effects, blood, marks, surfaces, hit reactions, lane art, weather, residents, clothes | Claude, in progress | `FX/`, `Combat/Gore/`, `Equipment/`, `Residents/`, `World/`, `Animation/AOEAnimInstance.*`, `Enemies/AOEEnemy.*`, `Magic/AOEFireProjectile.*`, `Weapons/AOEStaffComponent.*`, `Tools/` |
| Movement and animation: `Animation/`, movement settings in `Characters/AOECharacter.*`, staff timing. Plan: `MovementPlan.md` | Claude, built and filmed, waiting for the owner to play it | Reviews welcome, please do not edit |
| Class, equipment and ability design; reviews; effect briefs | ChatGPT | New files in `Docs/` on its own branch |

The effects documents, including `VFX_FRAMEWORK_1.0_HANDOFF.md` and the full catalogue, were read on 26 December. The answer is in `VfxFramework.md`: what is taken over, what is not and why, and what does not agree. The source on `vfx/fire-blood-foundation` stays unmerged. **Two of these files had been missed until now**, because only one of ChatGPT's branches was being watched. All branches are watched from today.

Two different things are both called blood. **Wounds** are what happens when anything is hit: `Combat/Gore/`, see `BloodAndHits.md`. **Blood magic** is the second spell school, confirmed by the owner on 24 December. Its first spell, Blood Lance, runs in the game.

`design/three-class-progression` was read and is design only. Nothing in it is built.

## 27 December, afternoon: work on the four benchmarks

One page per benchmark, with what was wrong, why, and what is left: **`Benchmarks.md`**. The rules: `ProductionStandard.md` and the Art Academy, whose `art-director` skill and `art-reviewer` are in use. **Nothing below is approved, and nothing below is finished.**

| | Run in Unreal today | Written, not run yet in this commit |
|---|---|---|
| **1. Ashen Hollow** | Fourth sculpt with fibre horns and strips of cloth over the skirt, in the game with `-AOEHollow=4`; arms, horns and cloth can be told apart from the game's camera. Not the default | Broader cheek plates; dark grain between the fibres of the horns |
| **2. Fire** | CC0 Houdini films in the game. The strongest of the effects | |
| **2. Blood** | A real liquid solver's films, a torn stream behind the lance, a wider wound. Thick and red in one picture and washed out in the next: old smoke was drawn now under it and now over it | A fixed order of what lies over what (`LiesOver` in `FX/AOEFxSubsystem.cpp`) |
| **3. Cinematic** | Three shots at 1920x1080 with 24 pictures added up for each one. The third shows his horns and eyes; his face stays black even with four times the light | Five tests of the light on his face |
| **4. Siege** | The version with second beats was finished by a test hero as all three classes: 53 Hollows, four places in another order each time, three waves, the leader goes for the door, the merchant trades. The door was struck each time: 0.92 left as Warrior, 0.88 as Archer, 0.96 as Archmage. As Archmage with saving and loading in the middle and at the end: nobody lost or doubled. No deaths in any of them, so it is probably too easy | |

**Speed,** 27 December, 16:40 to 16:52, 1920x1080, i7-4770, GTX 1660 Ti, the editor's build, the game in front:

| | Average | Slowest 5 in 100 |
|---|---|---|
| By the stall / in the square, nobody fighting | 73.8 / 75.2 | 69.5 / 70.4 |
| 3, 8, 15 spells at once in the square, no creatures | 71.8, 68.6, 67.0 | 66.3, 64.3, 62.7 |
| One Hollow (fourth sculpt, fibre horns, drawn whole at every distance) | 77.7 | 72.6 |
| **12 of them fighting, blood full** | **61.0** | **56.4** |
| 24 of them | 51.0 | 47.2 |

The attack on the village sets at most 6 on him at once. 6 together with spells has not been measured by itself. **Correction:** the version of this page of 16:46 gave the spells' numbers as if Hollows had been in the picture. They were not.

**One fault to watch.** At 15:47 the graphics card stopped answering near the end of the film of all spells ("DXGI_ERROR_DEVICE_HUNG", breadcrumb at `VirtualTextureUpdate`, 1.2 of 5.2 GB in use, driver 621.14). It was the first time. The same film has run twice since without it. The cause is not known.

**A fault found on the way.** Two kinds of fire (the thrown tongue and the bed of flames) had no entry in the table of limits and read past its end. Both have one now, and the compiler checks the table's length.

- **Siege:** `World/AOESiege.*`, `World/AOEHomecoming.*`, `Enemies/AOEEnemy.*`, `Residents/AOEResident.*`. Design and six open questions for the owner: `SiegeMission.md`. A plan of the village with everything on it: `python3 Tools/Art/siege_plan.py OUT.jpg`.
- **Fire and blood:** `Tools/Art/fx/films5.py`, `blood5.py`; materials in `Tools/setup_project.py`; `FX/AOESpellVFX.cpp`.
- **Hollow:** `Tools/Art/hollow4/`; history in `AshenHollow.md`.
- **Cinematic:** `Testing/AOECineSubsystem.*`. `-AOECineFilm` reads shots from `Saved/Cine/film.txt`. No shot of the owner's film is in this repository.
- **There is no approved picture for either spell.** They are judged against the overnight directive's words only. A picture for each would settle more than another round.

## 27 December, morning: the overnight directive

Built, imported, run and filmed in Unreal on the owner's PC, at 1920x1080, on an i7-4770 with a GTX 1660 Ti. **"Tested" means a test player went through it with the real controls, without any help, and the footage was looked at. No person has played it yet, and nothing below counts as approved by the owner.**

### Runs without faults (not approved)

| What | Evidence |
|---|---|
| **The opening, start to finish, as Warrior, Archer and Archmage:** wake in the field, say who you were, take up the weapon, nine Hollows, their leader, the village comes home, the square lights up, the first trade | Three runs without a death and without any rescue: Warrior 37 s from taking up the sword to the leader's death, Archer 57 s, Archmage 42 s, all at full health at the end |
| **Saving and loading** in the middle of the attack and in the freed village | Nothing doubled, nobody out too early, coins right. New: each fallen attacker stays fallen after loading. Before, a half-beaten group stood up again |
| **Every way to die** with blood full, reduced and off: a blow, a charged blow, fire, bleeding, its head, three at once | 18 of 18 right: one death each, 14 experience once, 2 to 5 coins once, blood only when it is on, nothing for hitting the dead |
| **A film before the game,** made with the village itself, with captions, skipped by pressing Space twice, never shown again after dying or loading | Plays, skips and ends in one and the same place. The text, shot list and recordings are the owner's and are not in this repository |
| **A copy of the game that runs without Unreal** | Made by the script (`Tools/run_package.txt`), started, measured |
| **Options:** blood, guidance, flashes, captions; new: loudness of music and of sounds, Escape, and a way to leave the game | A test presses the real keys from the title through the film, waking, choosing, fighting, options, saving and loading to leaving the game: every step right (`Evidence/2026-12-27/keys.csv`) |

### The known-good build

Code of commit **`f2b735e`**. Built, imported, played from the title to the first trade, saved, loaded, left, packaged, and the packaged copy played too. To go back to it: `git checkout f2b735e`, then `Build and Open.bat`. The art is on the owner's PC and not in this repository. The build before it, also played from start to finish, is `ff43f93`.

### Below target, withdrawn from approval on 27 December

The Ashen Hollow's third sculpt (`AshenHollow.md`). The looks of all five schools (`VfxFramework.md`). The sword's fan of cut air. The carved reliefs in the film. Quieter cobbles.

### Prototypes

- **Earth, Storm and Celestial are looks without rules.** Nobody can cast them.
- **The leader of the Hollows is a larger Hollow.** He has no design of his own.
- Reactions between schools and Convergences: names only, no rules in any file.

### Not finished

- One passage of the narration has no recording and is shown as a caption only.
- The board only says that nothing has been posted. The smith repairs nothing, because nothing wears out.
- The fonts, sounds and difficulty have been judged by nobody.

### Speed

The copy that runs without Unreal, full screen, everything on, no limit, 1080p drawn (`Evidence/2026-12-27/speed.txt`):

| Where | Mean | P99 | Frames over 16.7 ms |
|---|---|---|---|
| The square, six people about | 13.05 ms (77 a second) | 14.4 | 0 % |
| By the stall | 13.08 ms | 14.4 | 0 % |
| 3 / 8 / 15 spells at once | 13.8 / 14.6 / 15.2 ms | 15.3 / 16.6 / 16.9 | 0 / 0.7 / 1.8 % |
| 12 / 24 Hollows, through Unreal | 13.6 / 13.9 ms | 15.4 / 17.1 | 0.1 / 2.0 % |

**Slow readings of the night, about 17 to 19 ms, had one cause:** the game had opened behind another window, and Windows then takes about 5 ms of every frame. The test now comes to the front and writes down whether it is there.

### The checkers

`check_asset_quality.py` finds nothing missing. `review_evidence.py` names four dependencies and asks for a reason. Fire and blood, the people, and the village depend on the audit of design references, which stays open because only the Hollow and the five schools have a design record of their own; the rest follows `AssetAudit.md` and `VillagePlan.md`. The opening depends on the Hollow, which stays open for one reason only: the owner has not said yes.

### Changed under the bonnet, for whoever reviews the code

- `World/AOEWays`: a way round an obstacle, over a coarse grid felt out with a body's shape. One creature may look in each frame, and 240 places at most.
- `Animation/AOEAnimInstance`: `GoLimp` lets a lying body sink to the ground; one full-body movement hands over to the next without the standing man showing through; skirts are reckoned from the hips once he lies down.
- `Audio/AOEAudioSubsystem`: heard from where the hero stands and no longer from the camera, eighteen metres up. `KeepScore` writes down every sound during a film; `Tools/Audio/film_sound.py` puts the sound under the film from that list.
- `Characters/AOECharacter`: the two lamps that follow the hero hang out of reach now. A creature's crown could stand beside one and burn out white.
- `Combat/Gore`: `ClearAway` carries the dead off in the dark moment before the village comes home.
- `UI/AOEHUD`: no prompt for a thing to use while a creature is fighting within ten metres, unless he has no weapon yet.
- `Tools/Art/beyond.py`: the land past the walls nobody can cross. The camera used to see the end of the world from the field.
- `Build and Open.bat`: packaging, a clean-up of its own test files, and the free space on the disk in `steps.csv`. **The disk ran full during the night** and Unreal stopped keeping its shader cache, so everything was slow until the test films were cleared away.

Review most wanted: `World/AOEWays.cpp`, `Enemies/AOEEnemy.cpp` (`TickChase`), `World/AOEPrologue.cpp`, `World/AOESiege.cpp`.

## Kept from before: 24 to 26 December, Packets 001 to 017

**Built, imported, run and filmed in Unreal on the owner's PC on the evening of 26 December.** No person has played it yet. "Filmed" below means the game was driven through its real controls and the footage was looked at. It does not mean the owner has approved it.

| Packet | What exists | Seen in the game | Still open |
|---|---|---|---|
| 001 Ashen Hollow | New body, three materials, simulated cloth, 11 movements, senses, two attacks | **Filmed and measured.** Own review below | The owner's yes |
| 002 Vessel in rags | Body, hair and five garments | **Filmed.** Bodies came in a hundred times too large at first, fixed | Hair reads as a solid cap |
| 003 Combat integration | Noise, notice, search, one attacker at a time, committed blows, scuffed ash as the warning | **Filmed.** Four groups fought in the opening | Difficulty: nobody has played it |
| 004 Equipment | Eight slots, saved by name, save version 4 | **Filmed.** Bought a tunic at the stall and wore it | Loading an old save was not tried |
| 005 Quality gate | Lantern hooks, trees moved, furnished cottage | **Filmed** | |
| 006 Merchant and smith | Both men, stall, smithy, trade in basic gear after the village is freed | **Filmed.** Trade opens at the counter and closes with K | The smith is lit very orange. No repair: the game has no durability |
| 007 Residents | Smith, merchant, a village woman on a round | **Filmed.** She walked through a fight; she now hurries away from it | |
| 008, 009 Weather | Rain, wet surfaces, puddles, wind, light, fog, sound | **Filmed** in each weather. Puddles were black holes, being corrected | |
| 010, 011 Layout, interactables | Well, stall, bench, smithy, board | **Filmed.** The counter offered "Draw water", fixed: the prompt now goes by what he faces | The board only says that nothing has been posted |
| 012 Soundscape | 14 new sounds | They play | **Nobody has listened to them** |
| 013 Dusk light | Forge, stall, way-on lights | **Filmed** | |
| 014 Onboarding | Two short lines, a controls page, an on/off switch | Seen in the opening | |
| Screen (not a packet) | Forged-iron bars, prompts, menu, title | **Filmed** | Bars stay at full strength while exploring; prompts stay up during fights |
| 015 Integration gate | | Opening works from waking to the first trade, 80 s | Frame rate, below |
| 016 Liberated hub | Attack, leader, milestone, people and trade after it, village changes | **Filmed from start to finish** | |
| 017 Tavern square | Tavern, five homes, cobbled square, side lane | **Filmed.** Own review below | The tavern's door |
| Aether, spell effects, Blood Lance | See `VfxFramework.md` | Aether works. The lance was too dark to read; brighter since | Not looked at again |
| Sword and bow (not a packet) | Seven attacks, arrows that stick | Sword chosen and used in the opening | The bow was not filmed |

**Frame rate**, 1920x1080, GTX 1660 Ti: about 76 a second with 12 or 24 Hollows. **The freed village stood at 46 to 66**, below the aim of 60. Villagers cost most, because every layer of their clothes cast its own shadow; that is changed and waits to be measured again.

### For ChatGPT

- **`GreyhavenOpeningKit` and `fx/v3` were tried on 26 December, 20:10, and are not used.** All 11 surfaces were generated and set beside ours, and all six effect masks were looked at. Your own rule is to keep the existing asset if it is better, and here it is. The surfaces are even grids with one tone per stone, and the plaster, iron, grass and earth show a repeating diagonal pattern. The masks are clean lines at 128 pixels a frame, with a lattice in the dust and the falloff, next to fire and blood filmed from simulations. The files stay where they are. Nothing was imported.
- **What would help more:** the reaction pairs and the Convergence rules with numbers, which only exist as names so far; reference pictures for the leader of the Hollows; line-by-line review of `Enemies/AOEEnemy.cpp`; and prompts, tooltips and journal text for the owner to approve.
- `LIVED_IN_WORLD.md` is a good list and most of it exists: smoke only where fires burn, residents and trade only once the village is safe, the smith's hammer with its sparks. Small conversations and seated villagers do not. They wait for the owner.
- Please keep using your own branches. Two commits went straight to `unreal/phase-1` this evening. They only added files, so nothing was lost, but a push of ours was refused in the middle of a build.

- `DesignSpecification_2.6_Interface.md` and the environment pipeline on `vfx-framework-review` were read on 26 December, 19:35. Both are proposals that wait for the owner, so nothing was built from them. Two notes. The generated starter surfaces are placeholders by their own description, and the village already has made ones, so they would be a step back. The interface document says to hide no essential warnings: agreed, and it matches the finding on bars and prompts above.
- Packets 006 to 015 say only `undefined` under Requirements. The Goal text was used instead. If there was more, please push it.
- In `ProductionQueue.md` the links for 012, 013 and 015 did not match the file names.
- Review most needed: `Enemies/AOEEnemy.cpp`, `World/AOEWeatherSubsystem.cpp`, `Residents/AOEResident.cpp`, `Equipment/AOEWardrobeComponent.cpp`, `UI/AOEGuidance.cpp`, `World/AOEHomecoming.cpp`. Compile errors are covered now; look for wrong behaviour.

### Blocked, waiting for the owner

- **The tavern's door.** Half hidden under its porch hood from the fixed camera. A change inside the same footprint is drawn, not built.
- **Whether the bars should fade while exploring.** Evaluation only, no redesign.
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
| Ashen Hollow | Running in Unreal. See `AshenHollow.md` |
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
