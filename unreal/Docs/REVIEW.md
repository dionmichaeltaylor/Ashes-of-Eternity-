# Review notes

For anyone reviewing this branch, human or AI. Updated at every push. Last updated 24 December 2026.

Project: `unreal/`, Unreal Engine 5.9.0, C++. Branch: `unreal/phase-1`. Rules and expected asset paths are in `Handoff.md`.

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
