# The camera

**Permanent design decision by the owner, 24 December 2026: Ashes of Eternity is seen through one isometric camera, everywhere.** Exploration, combat, dungeons and bosses all share it. There is no first person, no over-the-shoulder view, no rotation and no switch. Do not add one, not even for dialogue, menus over the world or finishing blows. This replaces every line about first and third person in `GameSpec.md`.

Diablo is a reference for how it plays and how finished it feels, never a source of assets or presentation.

## What the audit found, and what happened to it

| Found | Now |
|---|---|
| `AOEPerspectiveComponent` blended three views and could switch | Removed, with its spring arm. `Characters/AOEIsometricCamera` is the camera component itself |
| V and D-pad up changed the view | Removed. V is free |
| Mouse and right stick turned the camera | They only aim. `AAOEPlayerController::UpdateRotation` is empty, so no input can ever turn the view |
| Saves kept a view and a look direction | Removed. They keep the player's zoom. Older saves still load |
| Aiming had a second way of working, from the centre of the screen | Removed. Cursor, or right stick with help towards enemies |
| Interaction traced from the crosshair | Nearest thing in reach |
| Movement was tuned for a low camera | One set of values: 3,400 to start, 3,000 to stop, 1,080 degrees a second to turn |
| Dodging on the spot went backwards | Goes where you point |

Unchanged: staff, spells, health and stamina, progression, enemies' behaviour, gore, sound, the village.

## How each requirement is met

| Requirement | How |
|---|---|
| Elevated three-quarter view | 50 degrees down, compass 42, 40 degree lens. Set in one place |
| No rotation | The angle is written fresh every frame from those numbers |
| Smooth following | Critically damped: never overshoots. Height follows more slowly, so stairs do not bounce it. Leads 1.3 m the way he runs |
| Player always visible | However far the picture leans, he may drift at most 38% of the way to an edge. He also has his own soft light |
| Controlled zoom | Wheel, 13 to 23 m. Z or a click of the right stick steps near, middle, far. Kept in the save |
| Walls and obstacles | Four lines are checked from the camera to his head, chest and shoulders, against the true shape of roofs and trees. If two are blocked, a soft circle opens. Its shadow stays whole |
| Larger encounters and bosses | From three enemies up, it finds the box that holds everyone and pulls back by up to 9.5 m, leaning towards them. A boss always gets room, from further off. It waits 2.5 s after the fight before coming back |
| The same everywhere | One component on the player. Levels cannot replace it |

Per enemy, in its definition: `bBoss`, and `FramingMargin`, the space kept round it.

## For anyone building a level

- Anything tall enough to hide the player must block the channel **CameraView** and use a material with the cutaway (`cutaway()` in `Tools/setup_project.py`).
- Roofs, ground and silhouettes are most of the picture. Skies are not seen.

## Seeing it work

`-AOEFilm` on the command line plays and films itself through the real controls, and writes `Saved/Film/camera.csv`: angle, zoom, extra room, opening and where he is on screen, frame by frame. See `Testing/AOEFilmSubsystem.h`.

## Next, in this order

1. Navigation mesh for groups, and one shared manager for attack turns. Goal: 40 enemies at 60 frames a second on a GTX 1660 Ti.
2. Four ability slots beside the basic cast and the dodge.
3. Drops, inventory and equipment that shows on the body, starting in rags.
