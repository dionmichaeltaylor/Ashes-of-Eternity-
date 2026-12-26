# Packet 017: Greyhaven round its tavern square

**Agreed by the owner on 26 December 2026. Laid out in the level's source files the same day. Not yet imported, built or run in Unreal.**

The owner's aerial picture is the reference for character only: he called it neither a map nor a list of buildings. **Left out, by his instruction:** every other building and district in it, fast travel, new facilities and new lore.

## What stands where

| | |
|---|---|
| Stays | Map size and edges, camera, road, entrance, approach from the field, well, merchant, bench, smithy, notice board, wayside cross |
| Moves | The furnished cottage, 11.6 m east, behind the merchant, with its blocking shape, room, lights and smoke |
| New | The tavern, 12.7 by 6.7 m, where the cottage was, its door on the square. Five homes, each its own size, roof and state: four on the north side, one in the south-east |
| Square | Cobbled, about 15 by 8 m, spreading from ground that was already paved. Two tables, one bench thrown over, the broken cart that was always there |
| Side lane | From the square, behind the merchant, to the smithy |
| Closed | The strips behind the southern houses, where the camera loses the player. A dry stone wall runs from the notice board to the southern edge |
| Taken out | Five trees and the fence along the square |

## Different from the plan he saw

- **Five trees, not nine.** Four of the nine had already been moved out of the way on the 25th and were counted twice.
- **Six old graves** stood where the cottage now stands, and the plan did not show them. They are now in the small walled yard between the wayside cross and the tavern.
- The dry stone wall behind the merchant lost two metres at its west end and one at its east end, and the smith's trough is turned end-on. Without that the side lane was too narrow to walk.
- No tables stand under the tavern's awnings. They closed the mouth of the side lane, so they are out in the square.

## Two states

The buildings are the same in both. `SM_L_Taken` and `SM_L_Back` are never there together, and each has its own blocking shapes. Nobody is ever closed in: a shape waits until the player has stepped away. The street lamps, the merchant's stall and the wayside cross burn in both, so the fight can be seen.

## Files

| | |
|---|---|
| `Tools/Art/village_plan.py` | Positions of everything, and the annotated plan |
| `Tools/Art/tavern.py` | The tavern, about 147,000 triangles |
| `Tools/Art/village.py` | Homes, walls, tables, cobbles. `see` renders the lane outside Unreal, `export` writes the meshes and `village.json` |
| `Tools/Art/village_walk.py` | Stands a man of 38 cm radius on every spot and checks he can get there |
| `Tools/setup_project.py` | `add_village` moves, removes and adds. Three new materials: slate, red cloth, old glass |

Order to rebuild from nothing: `lane.py export`, `lane_more.py export`, `lane_inside.py export`, `village.py export`, `story_spots.py`, then stage `lane` in Unreal. The first script writes a ground without the square, and `village.py` replaces it.

## What the camera decided

- It sees about 14 m across, so the whole tavern is never in one picture. Its door, lit windows, porch and red cloth have to say what it is.
- Homes on the north side can come within 3.5 m of the middle of the road, as long as their ridges stay near 5 m.
- The packet's arrival sight line to the tavern is not possible with this camera. Smoke, light and sound can announce it.

## Not known yet

- **Frame time.** About 390,000 triangles and twelve lights more than before, two of the lights with shadows.
- Whether fighting between the porch posts feels cramped.
- How the new slate, cloth and glass look in Unreal. Only their shader code has been compiled.
- How the change from taken to freed plays. See `Opening.md`.
