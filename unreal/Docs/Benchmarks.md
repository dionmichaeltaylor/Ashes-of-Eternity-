# The four benchmarks: what was wrong, what was changed, what is left

One page for each of the Art Academy's exercises, written by whoever made the thing. **None of it is an approval, and none of it is an independent review.** The pictures and films are private and are shown to the owner directly. State words as in `ProductionStandard.md`.

Internal critique by the Academy's `art-reviewer`: benchmark 1, revision of 27 December 14:29, answer "not ready". Its five points are worked through below.

## 1. The Ashen Hollow

| | |
|---|---|
| Target | The owner's approved sheet: front, side, back, three head studies, bone, cloth and skin close up |
| What the target asks for | A cracked bark helm with long torn cheek plates, three or four thick blunt horns, a narrow fibrous face deep in the shadow with small eyes; a smooth bone plate with holes on the shoulder; a horn along the spine; black cloth in torn layers; bound shins and forearms; clawed hands and feet |
| What was wrong | Four sculpts in a row had the outline and not the forms. The fourth took everything from the sheet's three standing views and nothing from its head studies: a bird's beak in place of the face, thin sticks in place of horns, a smooth egg in place of the cowl. The sheet's painted light was baked into the colours, so bone, skin and cloth ran together into speckle |
| Why | The method could copy a silhouette and a surface, but not what no standing view shows |
| Changed method | Body, limbs and skirt still come from the sheet's outline. Helm, face, horns, shoulder bone, spine horn, cowl, wrappings, cords and toes are now solid forms sculpted after the studies (`Tools/Art/hollow4/head.py`). Each stuff has its own colour; the painted light is left out |
| Changed a second time | The same day, because the horns still looked like lumps of clay and the cowl like roof tiles. Horns are now bundles of fibres with roots, the cowl hangs in torn strips, cloth hangs over the skirt (`strands.py`) |
| Seen since | All of it from six sides without colour, with colour, and in the game. In the game the cloth went black and Unreal's lighter copies turned the horns into splinters: cloth made lighter, and he is drawn whole at every distance. With that and the fibre horns: 12 of them fighting, 61 pictures a second; 24 of them, 51 |
| Known faults | The jaw does not move. The horns are yellower and the cloth lighter than on the sheet. No pouch at the belt. The hips' side pieces are flat. He stoops more than the sheet in some movements |
| State | In work. Not the game's default; seen with `-AOEHollow=4` |

## 2. One fire spell, one blood spell

| | |
|---|---|
| Target | The owner's words: convincing combustion, turbulent flames, hot cores, heat distortion, layered smoke, embers, powerful impacts; blood as a dense viscous liquid with organic tendrils and directional drops, never like red fire, never neon. **No approved picture exists for either** |
| What was wrong | Fire: five versions of our own burning gas all rolled into balls. Blood: drawn strand by strand, it looked like hair |
| Why | Both were simulators written for the purpose, too coarse for the one thing that matters: how a flame tears and how a liquid skin breaks |
| Changed method | Fire: films simulated in Houdini by Unity Labs, CC0. Blood: Blender's liquid solver. See `VfxFramework.md` |
| Seen since | Fire in the game: a thrown tongue, a burst that rolls, tears and goes to soot, flames that stand on the ground. The first moment of a charged cast burned out to cream and was turned down. Blood in the game: glossy sheets that tear into ropes; its highlights were too white and its largest sheets too large, both turned down |
| Changed since | The throw and the wound read as two stains with nothing between them: a torn stream now follows the lance, seen in the game. It was washed out in some pictures because smoke was drawn over it; the order is fixed now, not run yet |
| Known faults | The blood lance in flight is still the older film. The smoke of the staff's own flame is older than the rest. 15 at once in the square: 66 pictures a second |
| State | In work |

## 3. Seven seconds of film

| | |
|---|---|
| Target | A short sequence rendered apart from the game that does not look like the game, inside the owner's private treatment |
| What was wrong | The first take moved through one long shot, almost all of it out of focus, against a flat blue sky; the shutter was made of a row of copies instead of a streak |
| Why | One shot had to do three jobs, and the camera jumped between two pictures |
| Changed method | Three shots with one job each: a foot, a host, a face. Light only from behind and from the side. A shutter that is open for half of each picture and streaks what moves |
| Seen since | The middle shot has depth, weather and scale. The other two were badly framed, and some walls still wore the engine's grey squares: the renderer now waits until everything is dressed |
| Known faults | No approved storyboard. Sound not heard by anybody yet |
| State | In work |

## 4. The siege of Greyhaven

| | |
|---|---|
| Target | A meaningful, village-wide clearance before the village is free; the exact plan needs the owner's review (`SiegeMission.md`) |
| What was wrong | One fight in the square, then an objective line |
| Changed method | A mission in stages: the road, four places in any order, the tavern's door in three waves, their leader. Each place now has a second beat, and near his end the leader goes for the door himself |
| Seen since | Played by a test hero as all three classes, 27 December: 109, 117 and 181 seconds, no deaths, nobody lost or doubled over saving and loading in the middle and at the end, the merchant trades afterwards. **The door was never struck.** With the second beats: finished again as all three classes without a death, the door struck each time and at 0.88 to 0.96 when it was over, the leader went for the door, saving and loading in the middle lost nobody |
| Known faults | Too easy for the test hero. Not played by a person. The leader still wears a Hollow's body |
| State | Design in review, playable version in work |
