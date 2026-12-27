# The Ashen Hollow

First creature, a corrupted humanoid. The owner's concept sheets are the target. The second sheet leads: bone crown and cowl, violet eyes, about 2.1 m tall. The first sheet has a cloth hood and white eyes.

**Must have:** human anatomy with deliberate distortion, tall hunched shape, long arms, uneven bone growths, weathered stone-like skin, layered torn medieval cloth, faint glow in the eyes, everything believably attached. Never cartoonish, never a generic humanoid, never the picture on a flat card.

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
