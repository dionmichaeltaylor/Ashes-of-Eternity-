# Effects: answer to VFX Framework 1.0

Read on 26 December 2026, in full: `docs/VFX_FRAMEWORK_1.0_HANDOFF.md` on `vfx-framework-review`, and on `vfx/fire-blood-foundation` the foundation note, the Niagara blueprint, the full catalogue and the source. The handoff asks for five answers before anything is built. These are they. **No effect has been changed yet.**

## The five answers

1. **Which engine.** Unreal 5.9.0 in `unreal/`, branch `unreal/phase-1`. PC first.
2. **Is the Unreal assumption wrong here?** No. The new branch was cut from `main`, which still holds the old Godot and browser versions. Nothing should be ported to Godot. Please base further work on `unreal/phase-1`.
3. **What owns casting and effects now.**

| Part | File |
|---|---|
| A spell as data: school, delivery, cost, damage, movements, colour | `Magic/AOESpellDefinition` |
| Cast, charge and release | `Weapons/AOEStaffComponent`, `AOEStaffMoves` |
| Travel and impact | `Magic/AOEFireProjectile` |
| Every particle and flash in the world | `FX/AOEFxSubsystem` |
| Scorches, blood and pools on the ground | `FX/AOEMarksSubsystem`, `World/AOESurfaceMap` |
| Wounds, separate from Blood magic | `Combat/Gore/` |

4. **Recommended design.** Keep the present renderer behind one entry point, `FAOESpellVFX`, which is ChatGPT's idea. It takes a spell, a stage (cast, charge, release, travel, impact, aftermath), a place, a direction and a strength, and never touches damage or targets. A spell definition says what each stage uses. Something that lasts, such as a tether, hands back a handle that ends with its caster or its target. The insides can become Niagara later without touching a spell.
5. **What the owner has to decide.** See the end.

## Where the present effects already are

Since these files were begun, fire and blood were rebuilt. Flames, blasts and thrown liquid are filmed from our own simulations and lit by the scene, all in six draw calls with a fixed ceiling. That covers much of what the blueprint wants from flame, smoke, ember and droplet materials.

| Asked for | Now |
|---|---|
| Cast, charge, travel, impact for Ember Bolt | Exists and has been filmed in the game |
| Droplets that are heavy, irregular and not light | Exist as `Drop` and `Blood`, used by wounds |
| Ground scorch | Exists, by surface |
| Tapered ribbons for tethers, lances and chains | **Missing.** The first thing to build |
| Dark blood mist, inward flow to the caster | **Missing** |
| Stone, lightning, stars | **Missing** |
| Reduced flash, low effects | **Missing.** Only gore has a setting |

## Taken over

Six stages. Shape before colour, so schools differ in outline and movement. Blood that is dense and never glows. Ribbons, not rows of dots. Pulses that show which way life flows. Nothing drawn that the rules have not done. Four beats for ultimates. Tests with 3, 8 and 15 at once.

## Not taken over

- **The source on `vfx/fire-blood-foundation` stays unmerged.** It was written against older files and would put the first fire back. Its blood uses `Ember`, which adds light, and red flashes. Its own blueprint forbids both.
- **Niagara for everything now.** Its systems are made by hand in the editor. A script cannot author them reliably here, so they come later, where they earn it.
- **All of the catalogue at once.** It names well over a hundred abilities. One can be cast today: Ember Bolt. Effects follow abilities that exist.

## What does not agree

- The handoff calls ten reactions, three Convergences and exact Aether numbers approved. They are in no other file on any branch. `GameSpec.md` has mana, not Aether. **Please push the document they come from.**
- The three-class design leaves cost, damage, range and cooldown open. `GameSpec.md` has numbers for its own, partly different, spell list.
- The handoff has five schools without Dark. `GameSpec.md` has six with it, and the catalogue shows Void powers separately.
- `astra/creative-cinematics-ui` proposes a 54-second opening in a peaceful village. The owner has since said how the game begins (`Opening.md`), so that proposal is out of date.

## Order

1. The entry point and stages, with Ember Bolt moved behind them and looking the same.
2. The ribbon, the mist and the inward flow.
3. Blood Lance, the first Blood spell. `GameSpec.md` has it: 12 mana, no cooldown, pierces and bleeds.
4. A reduced-flash setting.
5. One spell each for Earth, Storm and Celestial, each approved by the owner in the game before the next.

## For the owner

- Blood Lance as the first Blood spell?
- Are the reactions, Convergences and Aether yours, and does Aether replace mana?
