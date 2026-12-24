# Review notes

For anyone reviewing this branch, human or AI. Updated at every push. Last updated 24 December 2026.

Project: `unreal/`, Unreal Engine 5.9.0, C++. Branch: `unreal/phase-1`. Rules and expected asset paths are in `Handoff.md`.

## Status

| Part | State |
|---|---|
| First build on the owner's PC | **Succeeded, 24 December 2026.** MSVC 14.44, Unreal 5.9.0, 41 steps. One error on the way: `C4458`, a local called `Player` hiding `APlayerController::Player` in `AOEPlayerController.cpp`. Fixed. The game process starts; what it shows has not been checked yet |
| Import script `Tools/setup_project.py` | Being written |
| Void Knight | Being resculpted to match the latest menu art, on the same skeleton |
| Husk body, Greyhaven, sounds | Not in Unreal yet |

No gameplay has been checked in Unreal yet. A part is only called working once it has been built and run on the owner's PC.

## Changes since the handoff

- `AshesOfEternity.Build.cs`: added `PhysicsCore`, `Slate` and `SlateCore`. Added as a precaution, not because of a link error.
- `Build and Open.bat`: also finds Unreal in the user's own folder, runs the import script after a build, then starts the game. It writes `BuildLog.txt`, `SetupLog.txt` and `GameLog.txt`.

## Decisions by the owner

- For testing, the Void Knight looks like the knight in the latest menu. Dark fantasy and realistic, never cartoony, and never stiff. The first resculpt was turned down for being smooth and silver.
- In the finished game the player does **not** start in that armour. They start in basic rags. So the body and its armour must become separate, swappable pieces before the opening is built.

## Useful things to review

1. `Animation/AOEAnimInstance.cpp`: poses are built by hand in the proxy's `Evaluate`, without an animation graph.
2. `FX/AOEFxSubsystem.cpp`: particles are instanced quads updated on the game thread, up to 1,120 of them.
3. `Weapons/AOEStaffComponent.cpp`: staff path, hand placement and the moment a spell leaves.

## Not on GitHub

Models, textures and sounds in `SourceArt`. Large-file storage could not be reached from the build workspace, so the owner has them as a zip.
