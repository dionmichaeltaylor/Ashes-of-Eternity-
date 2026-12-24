# The Ashen Hollow

First creature, a corrupted humanoid. The owner's concept sheets are the target. The second sheet leads: bone crown and cowl, violet eyes, about 2.1 m tall. The first sheet has a cloth hood and white eyes.

**Must have:** human anatomy with deliberate distortion, tall hunched shape, long arms, uneven bone growths, weathered stone-like skin, layered torn medieval cloth, faint glow in the eyes, everything believably attached. Never cartoonish, never a generic humanoid, never the picture on a flat card.

| Stage | State |
|---|---|
| Sculpt (`Tools/Creatures/hollow.py`) | Second draft in progress. The first was not good enough: bald cowl, orange skin, beaded cloth |
| Game mesh, baked maps, LODs, separate material instances | Not started |
| Animation: idle, unsettling head and shoulders, slow stalk, fast attacks, hits, death | Not started. Recordings for most of these exist for the older husk |
| Collision, Animation Blueprint, AI | Not started. Enemy behaviour exists in C++ (`Enemies/AOEEnemy`) and has not been tested with a body |
| Shown in Unreal lighting for approval | Not started |

**Open point:** the brief asks for an Animation Blueprint. The project currently blends poses in C++ (`AOEAnimInstance`). A Blueprint made from that class keeps the C++ work and gives an asset to edit.

**Source of the body:** MakeHuman's base mesh and shapes, CC0, from `makehumancommunity/mpfb2`. Skin and cloth surfaces are made from the owner's own concept sheet.
