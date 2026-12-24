# Blood, wounds and hits

Mature, dark and controlled. Blood supports the fight. It never hides the player, an enemy or a warning.

## What happens when a blow lands

| Part | What it is | Cost |
|---|---|---|
| Splash | A film strip of thrown liquid: sheets, strings, beads. From our own simulation, `Tools/Art/fx/splash.c`. Lit by the scene | One or two quads |
| Loose drops | Stretched along their flight | 2 to 26 quads, no collision tests |
| Clots | One to three unseen points that fly, find what they land on and leave one mark | One line test a frame each, 60 at most |
| Mark | A decal holding a picture of many drops | 130 at most, shared with burns |
| Wound | Opens on the enemy's own skin where it was struck, and stays there | Four per body, in its material |
| Reaction | The struck part is knocked away, the body folds over the wound, then recovers | Bone turns added to the recorded movement |
| Hold | The struck enemy's time stops for 0.04 to 0.10 s | None |

## Surfaces

`AAOESurfaceMap` knows what the ground is, every 20 cm, from the same numbers that paint it. Anything else says what it is with a tag such as `Surface.Stone`.

| Surface | Blood |
|---|---|
| Earth | Sinks in, dark and dull, dries in seconds |
| Leaves and moss | Breaks up over them |
| Stone | Runs into the joints between the stones and stays wet longest |
| Wood | Follows the grain |
| Water | Swirls, thins and is gone in a few seconds |
| Any wall | Runs down it |

## Clean-up

Marks spread, dry and fade: about 50 seconds on Full, 14 on Reduced. Past 105 marks the oldest fade early instead of vanishing. Three layers in one place is the limit; after that the place is only made wet again. Remains sink after 14 seconds, and there are never more than 36. Bodies sink after 14 seconds, or sooner when more than 14 are lying about.

## Settings

Press **K**, then left once, for **Options: blood and gore**. The choice is saved.

| Setting | Shows |
|---|---|
| Full | Blood, lasting wounds, limbs cut off or destroyed |
| Reduced | About a third of the blood, gone sooner. Limbs can be cut but not destroyed |
| Off | No blood, wounds or lost limbs. Blows raise dust, so they can still be read. The rules of combat do not change |

`AOE.Gore 0`, `1` or `2` in the console overrides it for testing. `-1` goes back to the player's choice.
