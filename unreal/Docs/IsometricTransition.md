# From over-the-shoulder to isometric

Owner's direction, 24 December 2026: Ashes of Eternity is a dark fantasy **isometric action RPG**. Diablo is a reference for how it plays and how finished it feels, never a source of assets or presentation. Nothing already built is thrown away. The owner sees both cameras in the engine before the change becomes final.

## Audit of what exists

| System | What it does now | From above |
|---|---|---|
| Camera (`AOEPerspectiveComponent`) | One spring arm, blends first and third person, smooths steps | Keep. A third view fits the same blend |
| Movement (`AOECharacter`) | WASD or stick, relative to the camera. Heavy: 1,700 cm/s² to start, 540°/s to turn | Keep, but it reads as delay from above. Needs roughly twice the response |
| Aim (`FindAim`) | Traces from the centre of the screen, helps within 4.5° | Meaningless from above. Needs cursor aim, and stick aim with target help on a pad |
| Facing | Turns to the aim only while casting | Keep. Exactly right for this kind of game |
| Staff and spells | Recorded and written movement, projectile, charge | Keep. Shots must fly level, or they hit the ground early |
| Dodge | 0.3 s with a safe window, costs stamina | Keep. Standing still, it should go towards the cursor, not backwards |
| Interaction | What is under the crosshair | Nearest thing in reach |
| Enemies (`AOEEnemy`) | Notice, circle, take turns, at most 2 attack at once | Keep the brain. The turn check asks every enemy about every other enemy, each frame: fine for 6, wrong for 60 |
| Finding a way | Walks straight, sidesteps when stuck | Not enough for groups in a village. Needs a navigation mesh |
| Walls | The camera pulls in | The camera must pass over, and walls in the way must open |
| HUD | Development bars and text | Replace either way |
| Loot, inventory, equipment | Do not exist yet | Unchanged by the camera. Better suited to this view |

## What is built for the comparison

Press **V** to go round the three views. The default is still third person until the owner decides.

- Camera at 50° down, fixed compass direction, long lens (40°), wheel zoom from 12 to 25 m.
- W is always up the screen. Mouse is a cursor, left button casts where it points, right button charges. On a pad: left stick moves, right stick aims, with help towards the nearest target.
- Twice as quick to start, stop and turn, in this view only.
- Walls between him and the camera open in a soft dithered circle. Their shadows stay whole.
- `-AOECompare` on the command line plays the same half minute with each camera, films both, and measures both frame rates. See `Testing/AOECompareSubsystem.cpp`.

## Proposed order, once approved

1. Isometric becomes the default. The close views stay for the menu, dialogue, finishing blows and boss entrances.
2. Navigation mesh, and one shared manager that hands out attack turns. Goal: 40 enemies on screen at 60 frames a second on the owner's GTX 1660 Ti.
3. Ability bar: four spells beside the basic cast and the dodge, on both mouse and pad.
4. Drops, inventory, equipment that shows on the body, starting in rags.
5. Environment built for the view: roofs, ground and silhouettes first, because that is most of the screen. The sky matters far less.

## Its own identity

- Fire is drawn in from the air and carried by a staff that really moves. No floating casts.
- Slow, heavy, warned blows and a dodge that matters, even in a crowd.
- A dusk valley with colour in the sky and lit windows, not a brown dungeon.
- The camera comes down to the knight for quiet moments, which a pure isometric game cannot do.

## Open decision for the owner

Moving with **WASD and aiming with the mouse** (built now), or **clicking to move**. Both can exist, but fights are designed around one. WASD suits the dodge and carries over to a pad.
