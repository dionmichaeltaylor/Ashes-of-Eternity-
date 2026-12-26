# Packet 017: Greyhaven round its tavern square

**A proposal, 26 December 2026. Nothing has been moved or built.** The owner asked for an annotated plan of the existing level before any large building moves, and has not yet said yes to it.

The owner's aerial picture arrived on 26 December. He called it a visual and architectural reference, not a map and not a list of buildings. What is taken from it: the tavern's character (stone below, timber above, a steep gable, lower wings, a porch, red cloth, amber windows), crooked homes close together, cobbles, and warm light against a cold dusk. **Left out, by his instruction:** every other building and district in the picture, fast travel, new facilities and new lore.

`Tools/Art/village_plan.py plan OUT.png` draws the plan. `Tools/Art/tavern_place.py OUT 28 "8.0,2.4,1.2"` shows the tavern in the existing level through the game's camera angle. The pictures went to the owner and are not in the repository. All positions are in the script, in metres.

## What stands where

| | |
|---|---|
| Stays | Map size and edges, camera, road, entrance, approach from the field, well, merchant, bench, smithy, notice board, wayside cross |
| Moves | The furnished cottage, 11 m east, behind the merchant, with its blocking shape and lights |
| New | The tavern, 12.7 by 6.7 m, where the cottage is now, its door on the square. Five homes: four on the north side, one in the south-east |
| Square | About 15 by 8 m, spreading from ground that is already paved. The road runs through it |
| Side lane | From the square, behind the merchant, to the smithy. It doubles as the cottage's courtyard. A small yard lies west of the tavern |
| Main ways | Field, broken fence, road, square, merchant, smithy, road on. Unchanged |
| Taken out | Nine trees that stand inside the new footprints, and the fence along the square |
| Ground that closes | The strips behind the new buildings. The player can stand there today. Afterwards low walls, carts and woodpiles shut the gaps |

## What the camera decided

- It sees about 14 m across, so the whole tavern is never in one picture. Its door, lit windows, porch and red cloth have to say what it is.
- Homes on the north side can come within 3.5 m of the middle of the road and hide nothing, as long as their ridges stay near 5 m.
- South of the tavern the player vanishes behind it, so nothing playable goes there.
- The packet's arrival sight line to the tavern is not possible with this camera. Smoke, light and sound can announce it.

## The tavern

Modelled in `Tools/Art/tavern.py`: about 145,000 triangles. Rendered outside Unreal only. It has no export yet, and its slate and red cloth materials do not exist in Unreal yet.

## Not known yet

- Cost in frame time of six more buildings.
- Whether walking and fighting near the porch posts feels cramped. Nothing here has been in Unreal.
