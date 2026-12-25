# The Ashen Hollow

First creature, a corrupted humanoid. The owner's concept sheets are the target. The second sheet leads: bone crown and cowl, violet eyes, about 2.1 m tall. The first sheet has a cloth hood and white eyes.

**Must have:** human anatomy with deliberate distortion, tall hunched shape, long arms, uneven bone growths, weathered stone-like skin, layered torn medieval cloth, faint glow in the eyes, everything believably attached. Never cartoonish, never a generic humanoid, never the picture on a flat card.

| Stage | State, 25 December 2026 |
|---|---|
| Sculpt (`Tools/Creatures/hollow_*.py`) | Done. Old draft `hollow.py` is no longer used |
| Game mesh, baked maps, separate materials | Done: 67,478 triangles, three 2048 materials, 2.30 m with the crown. Distant versions are made at import |
| Movement | 11 movements fitted to its own height and stoop. Seen in Blender only |
| Senses and attacks (`CreateAshenHollow`) | Written from the fight sheet. **Not built** |
| Shown in Unreal for the owner's approval | **Not yet** |

**Open point:** the brief asks for an Animation Blueprint. The project currently blends poses in C++ (`AOEAnimInstance`). A Blueprint made from that class keeps the C++ work and gives an asset to edit.

**Source of the body:** MakeHuman's base mesh and shapes, CC0, from `makehumancommunity/mpfb2`. Skin and cloth surfaces are made from the owner's own concept sheet.
