# The Ashen Hollow, fourth sculpt: made out of the approved sheet

A candidate. Not approved, and not the default in the game: it is seen with `-AOEHollow=4`. The sheet itself is private and is not in this repository; the scripts expect it, and what is cut out of it, in a folder of their own (`/tmp/hv`, `/tmp/dp` in the workspace they were written in).

| Step | Script | What it does |
|---|---|---|
| 1 | `views_of_sheet.py`, `depth_of_sheet.py` | Cuts the front, the side and the back out of the sheet, and reads near and far off them (Depth Anything V2 Small, Apache-2.0) |
| 2 | `sheet.py`, `parts.py`, `side.py`, `bonemask.py` | Lays the back over the front, and tells arms, legs, cloth, body and bone apart |
| 3 | `build.py`, `hollow.py` | Limbs, skirt and body: the sheet's outline, as thick as it is broad, with the sheet's own relief |
| 4 | `head.py` | Helm, face, crown, shoulder bone, the horn on his back, the torn cowl, the wrappings and the toes: sculpted as solid forms after the sheet's head studies |
| 5 | `low.py` | The game's mesh |
| 6 | `paint.py`, `maps.py` | Colour, relief and roughness. Each stuff keeps its own colour; the sheet's painted light is not carried over |
| 7 | `rig.py`, `ship.py` | His own skeleton, the eleven movements, and the files Unreal reads |
| 8 | `match.py`, `look4.py`, `headclay.py`, `movesee.py` | Pictures of him beside the sheet, in his colours, in bare clay, and moving |

`all.sh 4096` runs steps 3 to 8.
