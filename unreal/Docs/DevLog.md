# Development log

## 22 December 2026: Phase 0 and Phase 1 foundation

**Written, not yet compiled or run**

| System | State |
|---|---|
| Project, build and config files | Written. Lumen, Nanite, virtual shadow maps and ray tracing are off |
| First and third person with smooth switching | Written, with stair smoothing |
| Walk, run, sprint, jump | Written. Sprint does not use stamina yet |
| Keyboard, mouse and gamepad input | Written |
| Interaction | Written |
| Gameplay Ability System base | Health, mana and stamina only |
| World state with unique object IDs | Written |
| Save and load | Written. Same map only |
| Corruption system | Written ahead of schedule, because enemy art depends on it |
| Benchmark commands | Written |

**Phase 1 still to do:** the animation framework. The player is a cylinder until there is a character mesh and animation set.

**Decisions**

- Unreal 5.9 instead of 5.8, because 5.9 is the version the code was checked against. To use 5.8, change `EngineAssociation` in the `.uproject`.
- One camera on a spring arm, instead of two cameras.
- The world state stores only what has changed.
- Quick save is F6 and quick load is F7. F5 and F9 are engine debug keys.
- Mutations blend in over time and never pop.

**Checks**

- Every `#include` resolves in the 5.9 source.
- Engine functions were compared by hand with their 5.9 declarations.
- Build result: none yet.
- Performance result: none yet. 1080p at 60 FPS is unproven.

**Known limits**

- Loading a save made on another map is refused, with a message in the log.
- All shapes are engine placeholders.
- Quick save writes to disk on the game thread. Fine at this size; it must become asynchronous before regions grow, or saving will hitch.

**Next**

1. First compile on the development PC, then the README test table.
2. Baseline benchmark.
3. Character mesh, locomotion animation and foot IK, to finish Phase 1.
4. Phase 2: sword combat.

## 22 December 2026, evening: World, gore and progression

**Written, not yet compiled or run**

| System | State |
|---|---|
| Limb cutting and bursting, blood, chunks, gore setting | Written. Works on placeholder bodies and by bone name on real ones |
| Levels, attributes, eleven skills, ten classes, 119 perks | Written |
| Character screen | Placeholder, keyboard and gamepad |
| Save format version 2 | Written. Version 1 saves load as level 1 |

**What perks do today:** those that change health, mana, stamina, running speed and experience gain have an effect. The rest are saved and counted, but need combat and spells before they do anything.

**Made:** terrain for Eryndor, the Forsaken Valley and Aetherdeep; 13 gore meshes; six blood splashes; a script that places markers and water.

**Checks:** heightmaps are 16-bit with no clipped values, and ground masks add up to exactly 255 everywhere. Every perk's requirements exist, with no loops. Includes and braces pass. No build, no import into Unreal and no performance result yet.

**Next:** the first compile comes before any further system. Then sword combat, which gives limb damage and most sword perks something to act on.

**Added later the same evening:** the Sorcerer class, the Sorcery tree (ten perks) and the spell list with six cataclysms. The class and perks are data in `AOEProgressionTable.inl`. The spells are design only: there is no casting code yet.

## 23 December 2026: handoff package

Added an illustrated breakdown, instructions for other AI tools (`AGENTS.md`), and a one-file offline build of the browser demo. The offline demo was opened with the network off: it loaded, started wave 1 and cast a spell with no errors. No Unreal code changed, and it still has not been compiled.

## 23 December 2026, afternoon: top-down prototype

Direction from the user: top-down, Diablo-like, still open world, iPad M2 as the target, procedurally generated dungeons, large mobs, detailed skill trees, gear with unique perks, everything over the top. Four trees: blood, fire, void, earth.

Built as a browser prototype: 640 x 640 m valley, three dungeon themes generated from a seed, 17 spells, 86 skills, 27 relics, the Herd as a boss, saving. Checked in Chromium with simulated touches, a simulated controller and a bot that played from level 1. Not run on a real iPad, so its frame rate there is unknown.

## 24 December 2026: first builds in Unreal, and the approved isometric recording

This is the first day the Unreal project was compiled and run. Everything below was measured on the owner's PC: i7-4770, 16 GB, GTX 1660 Ti 6 GB, Windows 10, Unreal 5.9.0, MSVC 14.44.

**The recording the owner reviewed** (`isometric-camera-in-unreal.mp4`, 1,311 frames at 30 a second, 43.7 seconds; commit `857a7f5`)

| | Result |
|---|---|
| Build | Succeeded |
| Import | Lane, effects and stand-ins: no failed stage |
| Played by | `-AOEFilm`: a script pressing the real controls. Not a person |
| Camera angle | Yaw 42, pitch -50 in every recorded frame |
| Player on screen | 43% to 58% across, 42% to 65% down |
| Zoom | 13 to 22 m, plus up to 9.5 m more room in fights |
| Walls | Roof opened when it hid him, and closed again |
| Lane without enemies, 1920x1080 | 12.35 ms average (81 frames a second) |
| 12 stand-ins fighting, 1920x1080 | 13.44 ms average (74 frames a second), 99% under 15.04 ms, worst 35.9 ms |

**Owner's decision:** the camera direction is approved. Keep following, zoom, wall handling, fight framing and boss framing as they are. Improve visual quality in this one lane, and do not make the map larger yet.

**Not tested in that recording:** play by hand, a pad, jumping, loading an older save, a dungeon, a boss arena.


## 24 December 2026, evening: effects, blood and scenery polished in the same lane

Asked for by the owner after the recording above. The camera was not changed and the map is no larger. Every line was built and watched on the owner's PC. **Not yet approved by the owner.**

| | Before | Now |
|---|---|---|
| Fire | Soft round puffs | Tongues of flame from a gas simulation (`Tools/Art/fx/fire.c`). The bolt streams behind itself, the staff drags fire when swung |
| Burning enemies | Orange squiggles | Charred, with smouldering edges and small flames |
| Blood | Red bursts, pale smears | Dark and lit by the scene, different on earth, litter, stone, wood and water. Full, reduced or off |
| Knight | White glints, strong purple light | Dull old steel, quieter light |
| Lane | My own ferns, stones and twigs | Scanned rocks, roots, logs, branches and ferns from Epic's free Medieval Village sample. Not in this repository: the licence does not allow it. A clone without them uses the old pieces |

Frame time at 1920x1080, mid-fight, blood on full:

| | Average | 99% under | Worst |
|---|---|---|---|
| 12 stand-ins, approved recording | 13.44 ms | 15.04 ms | 35.9 ms |
| 12 stand-ins, now | 13.52 ms | 17.90 ms | 24.6 ms |
| 24 stand-ins, now | 13.75 ms | 18.46 ms | 46.9 ms |

About 2.5 ms came back from `r.TSR.History.ScreenPercentage=100`. Compared side by side, the picture was as sharp.

**Known faults:** single slow frames of up to 47 ms, cause not found. The blood setting was changed by the film's script, never by hand. A pad, jumping, older saves, a dungeon and a boss arena are still untested. The enemies are grey stand-ins: no creature has been approved.


## 24 December 2026, night: the knight moves like a man in armour

Asked for by the owner as the next priority. Result, numbers, faults and what is not tested: `MovementPlan.md`. In short: recorded starts, stops, turns and sidesteps chosen by what he is about to do, feet that stay planted (typical slide 9.1 cm before, 0.6 now), hips that lead a cast, a dodge that is thrown, cape, skirts and staff with weight. No measurable frame cost.

Found on the way: a loop could go on playing after he had stopped, so he walked on the spot. Fixed, and a shot of quick taps was added to the end of the test course to catch it.

## 25 December 2026, night: the production queue, written ahead of the build

**Written and checked outside Unreal. Not compiled, not run.** The link to the PC was lost at about 03:00. The table in `REVIEW.md` says what exists for each packet and how it was checked.

Faults found while checking outside Unreal, and fixed:

- Every lock of the Vessel's hair faced inwards, so it would have been lit from the wrong side.
- The awning hid the merchant from the game's camera. Half of it is now rolled back.
- A lantern post stood exactly between the camera and the anvil. Moved.
- Six trees stood between the camera and the lane. Moved behind the camera.


## 26 December 2026: more to load when the PC is back

**Written and checked outside Unreal. Not built, not run.** Details per packet are in `REVIEW.md`.

- A furnished room inside the cottage, a forged-iron screen with its own lettering and title, a woman of the village with her own body and clothes, short guidance for a first-time player and a controls page.
- The game's C++ can now be compiled here against the real 5.9 headers, and the import script can be rehearsed with its shaders compiled. Two faults came out of it and are fixed: a material slot name that only exists in the editor, and names that hid others, which Unreal's build refuses.

Faults found in the pictures, and fixed:

- The headcloth sank into the dress. It now lies over it everywhere.
- The dress was split at the back, because the space it was made in was too small for a long skirt.
- Low health barely showed at the edge of the screen. Stronger now.

**Later the same day:** the beginning of the game, from waking in the field to the first trade (`Opening.md`), a sword and a bow that can be fought with, clothing to buy, and a plan for the village round its tavern (`VillagePlan.md`). Compiles; not built, not run.

## 26 December 2026, afternoon: the tavern, and the plan drawn again

The owner sent an aerial picture as a reference, with a clear limit: develop the level that is there, add no districts or facilities, and show an annotated plan before anything large moves.

- `Tools/Art/tavern.py`: the tavern as a model. The first porch roof hid its door from the camera, so the roof is now open in the middle. Cloth and glass were too bright for the dusk and were taken down.
- `Tools/Art/tavern_place.py`: the tavern in the existing level, seen from the game's camera angle. It showed two clashes the plan had missed, with the wayside cross and the chopping block, and both are cleared.
- `Tools/Art/village_plan.py`: the plan with every change numbered. Counting properly, nine trees are in the way, not four as said before.

Nothing was moved, exported, built or run.

## 26 December 2026, 16:15: the square is laid out

The owner agreed to the plan. `VillagePlan.md` has what stands where, and what differs from the plan he saw.

- `Tools/Art/village.py`: five homes, walls, tables and cobbles, and the list the import script reads to move the cottage and take out five trees.
- `Tools/Art/village_walk.py`: found four faults before they reached the game. A barrel closed the side lane, one attacker stood against a crate, and two steps of the filmed walk ran into the well.
- The third fire of the attack is on the tavern's awning now, and one attacker stands 80 cm further west.

Not imported, built or run in Unreal.

## 26 December 2026, evening: taken, and set free

- `World/AOEHomecoming`: holds the village in one of two states and lights it, outwards from the tavern, when the leader is dead. A loaded game goes straight to the right state.
- `Tools/Art/village.py`: two new pieces, `SM_L_Taken` and `SM_L_Back`.
- Four materials now ask whether anybody is at home: old glass, the lights in the houses, the smith's coals and the hearth.
- The bellows cannot be worked while the village is taken.
- The story film stands in the square and watches the lights before it goes to the merchant.

Compiles. Not imported, built or run in Unreal.

**Later:** ChatGPT's effects framework, blueprint and catalogue read and answered in `VfxFramework.md`. No effect was changed.

## 26 December 2026, 18:15: Aether, and the first Blood spell

The owner approved Aether in place of mana, with the reactions and Convergences, and chose Blood Lance.

- Mana is Aether everywhere, and older saves still load what was left of it. It is earned by blows that land, by dodging one that would have landed and by stopping one before it falls. Until now it came back for every bolt thrown, whether it hit or not.
- Spells are drawn through one entry point. The fire was moved, not changed.
- Blood Lance: 12 Aether, through up to four enemies, and they bleed. The first model was a thread at the game's distance. It is twice as thick now, with thorns.
- The Leech perk heals now. It was listed and did nothing.
- The staff carries two spells. **Q** changes between them, and the choice is saved.

Compiles. Not imported, built or run in Unreal.

## 26 December 2026, 17:45 to 20:00: everything since the 24th, on the PC

The PC came back at 17:44. Three days of work were built, imported, run and filmed. What the footage showed that nothing outside Unreal could:

- **Bodies a hundred times too large.** The player, the residents and the lance came in in the wrong unit. A sleeve filled the screen.
- **Names that clash with the engine.** Three, found by Microsoft's compiler and not by ours. `Tools/CompileCheck/clashes.py` looks for them now.
- **"Draw water" at the merchant's counter.** The nearest thing won, whichever way he faced. What he looks at counts now.
- **A black tavern cloth, windows like printed paper, puddles like holes.** All three materials changed.
- **A villager who walked through a fight,** because her shelter lay on the other side of it.
- **Clothes cost more than walls.** Every layer of every villager cast its own shadow. Only the ones that shape the shadow do now.

Then two reviews by the owner's briefs: the Ashen Hollow (`AshenHollow.md`) and Greyhaven (`VillagePlan.md`).

## 26 December 2026, 20:10 to midnight: the visual refinement package

The owner asked for the whole package at once: people, props, ground, a village that is lived in, the opening, effects, and an audit. His bar, in his words: "As long as it doesn't look like shit when I play. Even if we go with diablo 3 level graphics I'm fine", and "Remember d3 optimization". So everything was judged at the distance of the game's camera, and 60 frames a second came before detail.

- **Frame rate first.** Eight lamps cast shadows, and each draws everything near it six times over: 6.5 of 17.7 milliseconds. `World/AOELampSubsystem` lets the two nearest the player cast them and leaves the rest shining. 17.2 to 13.0 ms by the stall, 58 to 77 frames a second. `AOE.LampShadows` sets the number.
- **Clothes that hang.** They were smooth bags. Blender's cloth solver did not get through ten frames in five minutes at this detail, so there is one of our own now (`Tools/Creatures/cloth.c`): small steps, a grid of distances from the body, cloth against cloth. 60,000 points settle in about a minute.
- **Everybody has his own colours,** taller laced boots, and the smith has the arms of a smith. What cloth always covers was taken off the residents' bodies, because skin came through at the shoulder.
- **Two more people at work:** one sweeps the tavern's step, one drinks at the table in the square. Their movements are keyed by hand in `Tools/Art/work_moves.py`. Nobody is there during the attack.
- **Cobbles and props.** ChatGPT's R2 and R3 were set beside ours under one light. What was good in them is in ours. See `AssetAudit.md`.
- **Earth, Storm and Celestial have a look and no spell.** `FX/AOESchoolLooks` draws them through the same entry as Fire and Blood. The first film showed a crack like a squid, a rock that shone like a lamp, and a figure of light bright enough to read by. All three changed.
- **Saved games were tested in the attack and after it.** Nothing doubled, nobody out of doors too early.
- **No prompts over a fight,** and the hero stands out from the crowd a little more.

Mistakes worth remembering: a portrait film showed four seconds of empty sky, because taking away the hero's collision let him fall through the world with the camera; and a text edit cut the end off the import script's first comment, which the dry run caught before the PC did.

## 27 December 2026, midnight to morning: the overnight directive

The owner's order was quality before quantity, no invented designs, the known-good build kept, and one report in the morning.

- **Why sculpted things looked like stone and plaster.** Everything made by our own sculpting tool had its faces turned inwards. Unreal draws only the outside of a face, so it showed the far side of every hood, sleeve and claw, with the shadows of the wrong side. Turned round at the source (`Tools/Creatures/sculpt.py`), and every person and the Hollow exported again. `Tools/Art/facing.py` looks through all models for this now. It found three aprons as well.
- **The Ashen Hollow, third sculpt.** From the approved sheet and `AshenHollowProductionR2.md`: thinner mask with an open face, hood that lies on him, bare arms, layered skirts, open ribs. Same bones, so it moves and fights as before. It is the one that walks now, because it has to be judged in play; `-AOEHollow=2` shows the second one. **The owner has not approved it.**
- **Fire burned out to cream.** The films of burning gas were good and were shown three times too bright. They are given their depth back in the material, and their colour goes by heat: red at the edge, orange, and only the heart is yellow. The first long simulation (208 cells) looked like a cauliflower; the shorter one (112), smoothed, looks like fire. Measured against the game's own picture instead of guessed.
- **Blood was white, then lilac.** White, because a card shown for one frame was given no colour. Lilac, because so broken a surface mirrors the whole evening sky at once. It mirrors very little now and has small wet points instead.
- **Smoke with an outline.** Loose smoke and mist were cut from the film of an explosion and kept its round edge. They are torn wisps now, from a cloud that repeats without a seam (`Tools/Art/fx/smoke_noise.py`). The same cloud eats the blast's smoke and the thrown-up dust, so neither hides a fight for long.
- **Cobbles were louder than people.** Trodden silt between them, in places up to the tops, and stones nearer to one another in tone. Creatures get the lamps that follow the hero when they are close to him.
- **A sword leaves a thin fan of cut air behind it,** lit by whatever stands near. Before, it was loose puffs.
- **Movements hand over without a dip.** While one full-body movement replaced another, the standing man underneath showed through for a moment. The old one stays now until the new one has covered it.
- **A film before the game** (`World/AOEPrologue`), played with the village itself: `Tools/Cinematic/README.md`. Its words, shots, pictures and recordings are the owner's and are not in this repository.
- **The test player finds his way round corners and is no longer rescued.** With a save and a load in the middle, or without, all three classes get from waking to the first trade.
- **Every way to die is tested** with each blood setting (`-AOEDeathTest`).

**After two in the morning:**

- **A Hollow stood behind the notice board for a whole fight** and neither of the two could reach the other. Creatures look for a way round now (`World/AOEWays`), and the test player sees the board as the blade does.
- **The dead all lay in one pose, a hand in the air, eyes alight.** The recordings end with an actor holding still. Now arms, legs and head sink to the ground, each time differently, and the light goes out of the eyes. The same makes the sleeper in the field lie like a sleeper, and his tunic lies with him instead of standing up like a lampshade.
- **Blood on the ground was lilac** for the same reason as blood in the air: it mirrored the dusk. It is dark red now and shines only where it stands deep.
- **A full charge of fire was one picture blown up,** and a blur. It breaks out in six places.
- **Nobody comes home to a street full of the dead.** They are gone when the dark lifts.
- **Loading brought back creatures that were already dead,** if the rest of their group still stood. Each one is remembered now, in the moment he falls and once more before a save: the last test caught one that had died a quarter of a second too late to be written down.
- **There was no way to leave the game** and none to change its loudness. Escape opens the options, and both are there. On a screen finer than 1080 lines the game fills it without drawing more.
- **Packaging works.** Two people would have been missing from it, and an Unreal editor left open for another project stopped it; both fixed. It takes ten minutes.
- **A test presses the keys a person presses** (`-AOEKeysTest`), from the title to leaving the game, where Windows hands them to the engine.
- **The world ended.** Who walked to the edge of the field saw the sky under it. The hills, the grass and the road go on now, past the wall nobody can cross (`Tools/Art/beyond.py`), and the place film presses him into all four corners to look.
- **The opening film took the music with it.** The place's own music comes back when he wakes.
- **No prompt for the board in the middle of a fight.**
- **The sound of the films is the game's own.** The game writes down every sound it plays with its moment, and `Tools/Audio/film_sound.py` puts them together. What it showed: he was heard from the camera, eighteen metres up. He is heard from where he stands now.

Mistakes worth remembering: the disk of the PC filled up with test films, Unreal could no longer keep what it had worked out, and every start took minutes; the script clears them away now and writes down how much room is left. Speed tests read 17.6 ms at one hour and 12.8 at another, with the same build and the same work for the graphics card. I first blamed the copying of films. It was the window: started from a script, the game sometimes opened behind another one, and Windows then takes about 5 ms of every frame. Within one test the reading fell from 18.9 to 13.5 ms at the moment the game came to the front. Tests now bring themselves to the front and write down whether they are there. And a list of shots had been written into public code for an hour before the commit, and was moved out in time.
