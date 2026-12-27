# The Ashen Hollow

First creature, a corrupted humanoid. The owner's concept sheets are the target. The second sheet leads: bone crown and cowl, violet eyes, about 2.1 m tall. The first sheet has a cloth hood and white eyes.

**Must have:** human anatomy with deliberate distortion, tall hunched shape, long arms, uneven bone growths, weathered stone-like skin, layered torn medieval cloth, faint glow in the eyes, everything believably attached. Never cartoonish, never a generic humanoid, never the picture on a flat card.

## The fourth sculpt, 27 December 2026, afternoon: a candidate, not in the game by default

Seen with `-AOEHollow=4`. Made in `Tools/Art/hollow4/` (`all.sh` runs it from the sheet to the files Unreal reads). **Not approved, and not yet ready for approval.** The third sculpt stays the game's default until the owner says yes to this one.

| Round | What was wrong | What was changed |
|---|---|---|
| 1 | The outline was right, the forms were not: a bird's beak for a face, sticks for horns, an egg for a cowl. The Academy's internal reviewer: not ready | Helm, face, horns, shoulder bone, cowl, bindings and toes became solid forms, made after the sheet's own head studies |
| 2 | Horns like lumps of clay. The cowl hung in rows like roof tiles. The skirt was one flat panel. The horns looked stuck on | **The way of making them was replaced.** A horn is now a bundle of fibres that twist round one another, split at the broken end and run out over the skull as roots (`strands.py`). The cowl's folds run down from the neck and grow deeper; it is torn into strips. Lengths of cloth hang over the skirt. Dry roots are strung across his breast, as on the sheet |
| 3 | From the game's camera: a dark blot beside the hero | Skin and cloth lighter in the game, and a thin edge of night sky round his outline (`Lift` and `Rim` of his materials). Off in the film renderer |

105,000 corners and 117,000 triangles, drawn whole at every distance, because Unreal's lighter copies turned the horns into splinters.

**Still wrong:** the jaw does not move; the belt has no pouch and no buckle; the face hangs less far forward than on the sheet; the horns are yellower and the cloth lighter than there; the flat pieces at the hips.

## The third sculpt, 27 December 2026: the one that walks now

Made from the approved sheet and `AshenHollowProductionR2.md`. **It is below the target and was withdrawn on 27 December at noon (`ProductionStandard.md`): the crown stands upright instead of tearing back, a bare skull stands where the draped, beaked mask should be, and the body lacks the sheet's wrung flesh. The method, sculpting by code, has missed the sheet three times and is given up.** `-AOEHollow=2` on the command line brings the second one back for comparison; its files are untouched.

| | |
|---|---|
| Why the second one looked like stone and plaster | Its surfaces were turned inside out by our own sculpting tool, 61 percent of them. Unreal draws only the outside of a surface, so it showed the far side of every fold with the shadows of the wrong side. Fixed at the source, and `Tools/Art/facing.py` looks for it in every model now |
| Shape | Open ribs, bare sinewy arms, thinner mask with a face that can be read, hood that lies on him, layered torn skirts, bone crown. 91,000 triangles near, four levels of detail |
| Height | 204 cm to the top of the crown. The sheet says about 210 |
| Colour | Ash grey, dry. Violet in the eyes only, and it goes out over two seconds when he dies |
| Fighting | Unchanged: same skeleton, movements, health, damage, warnings (0.50 s and 0.75 s) and poise |
| Feet | The planted foot moves 3 to 20 cm a second while the body does 150. It turns on the ball of the foot, it does not slide |
| Dying | He falls the way he was struck. Then arms, legs and head sink to the ground, never twice the same way. Before, every one lay in the same pose with a hand in the air |
| Obstacles | He looks for a way round. One of them had stood behind the notice board for a whole fight |
| Speed | 12 of them fighting: 13.6 ms a frame. 24 of them: 14.1 ms. 1920x1080 on the owner's GTX 1660 Ti, full blood |

Where it differs from the sheet: the arms are smoother than the drawing, the hood sits lower, and the face is more open, as R2 asks.

## The second sculpt, 26 December

| Stage | State, 26 December 2026, evening |
|---|---|
| Sculpt (`Tools/Creatures/hollow_*.py`) | Done. Old draft `hollow.py` is no longer used |
| Game mesh, baked maps, separate materials | Done: 67,478 triangles, three 2048 materials, four levels of detail. **2.10 m** in the game |
| Movement | 11 movements fitted to its own height and stoop. **Filmed and measured in the game** |
| Senses and attacks (`CreateAshenHollow`) | **Built, filmed, measured.** Numbers match the fight sheet |
| Shown in Unreal for the owner's approval | Footage sent. **Waiting for his answer** |

## Review of 26 December: against the approved design

| Asked for | In the game |
|---|---|
| About 210 cm, hunched forward | 2.10 m. It stood 2.31 m before the review |
| Long arms | Yes, hands reach the knee |
| Bone crown and cowl | Yes. The crown is what reads first from the camera |
| Violet eyes | Yes. They flooded the whole face at first, then were too faint, now two points |
| Ash-grey, stone-like skin | Yes, paler and greyer than before the review |
| Layered torn cloth | Yes, simulated |

## Movement and fighting, measured from the film

| | |
|---|---|
| Idle | Feet still |
| Walk and run | The planted foot moves 10 to 20 cm a second while the body does 150 |
| Claw | 0.50 s warning, 10 damage, lands inside its window, 0.8 s before the next |
| Lunge | 0.75 s warning, 18 damage, can be stepped aside once begun. It no longer stops dead in the air |
| Light hits | A flinch, the blow goes on |
| Charged spell | Breaks off its blow and staggers it. It stands before it walks again |
| Death | Falls the way it was struck. It could spin half round before |

**Changed by the review:** height, paler skin and cloth, eyes, head held higher while it stalks, both attacks carried through, poise 20 to 30 so that a common bolt does not stop it, feet held in stagger, no spin on death, a smaller and shorter blast so that the stagger can be seen.

**Not there, and not added without the owner:** marks on the ground, corruption particles. None are drawn on it now apart from wounds and burning.

**Still open:** the owner's yes; difficulty, since nobody has played it; the prompt of a nearby stall or well can lie over a fight beside it.

**Open point:** the brief asks for an Animation Blueprint. The project currently blends poses in C++ (`AOEAnimInstance`). A Blueprint made from that class keeps the C++ work and gives an asset to edit.

**Source of the body:** MakeHuman's base mesh and shapes, CC0, from `makehumancommunity/mpfb2`. Skin and cloth surfaces are made from the owner's own concept sheet.
