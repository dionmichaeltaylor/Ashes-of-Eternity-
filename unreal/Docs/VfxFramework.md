# Effects: answer to VFX Framework 1.0

Read on 26 December 2026, in full: `docs/VFX_FRAMEWORK_1.0_HANDOFF.md` on `vfx-framework-review`, and on `vfx/fire-blood-foundation` the foundation note, the Niagara blueprint, the full catalogue and the source. The handoff asks for five answers before anything is built. These are they.

**The owner has answered, 26 December 2026, 17:20.** The ten reactions, the three Convergences and Aether are his, and Aether takes the place of mana. Blood Lance is the first Blood spell. Steps 1 to 4 of the order below were written the same evening. Built and run in Unreal the same evening. Aether and the fire work through the new entry point. Blood Lance flies and wounds, but was too dark to read from the game's camera; it is brighter and slower since, and has not been looked at again.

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
| Tapered ribbons for tethers, lances and chains | Written on the 26th |
| Dark blood mist, inward flow to the caster | Written on the 26th |
| Stone, lightning, stars | **Missing** |
| Reduced flash | Written on the 26th |
| Low effects | **Missing** |

## Taken over

Six stages. Shape before colour, so schools differ in outline and movement. Blood that is dense and never glows. Ribbons, not rows of dots. Pulses that show which way life flows. Nothing drawn that the rules have not done. Four beats for ultimates. Tests with 3, 8 and 15 at once.

## Not taken over

- **The source on `vfx/fire-blood-foundation` stays unmerged.** It was written against older files and would put the first fire back. Its blood uses `Ember`, which adds light, and red flashes. Its own blueprint forbids both.
- **Niagara for everything now.** Its systems are made by hand in the editor. A script cannot author them reliably here, so they come later, where they earn it.
- **All of the catalogue at once.** It names well over a hundred abilities. One can be cast today: Ember Bolt. Effects follow abilities that exist.

## What does not agree

- The handoff calls ten reactions, three Convergences and exact Aether numbers approved. The owner confirms it. Their rules are still in no file on any branch.
- The three-class design leaves cost, damage, range and cooldown open. `GameSpec.md` has numbers for its own, partly different, spell list.
- The handoff has five schools without Dark. `GameSpec.md` has six with it, and the catalogue shows Void powers separately.
- `astra/creative-cinematics-ui` proposes a 54-second opening in a peaceful village. The owner has since said how the game begins (`Opening.md`), so that proposal is out of date.

## Order

1. The entry point and stages, with Ember Bolt moved behind them and looking the same.
2. The ribbon, the mist and the inward flow.
3. Blood Lance, the first Blood spell. `GameSpec.md` has it: 12 mana, no cooldown, pierces and bleeds.
4. A reduced-flash setting.
5. One spell each for Earth, Storm and Celestial, each approved by the owner in the game before the next.

## Written on 26 December

| | |
|---|---|
| `FX/AOESpellVFX` | The one way in. Four stages have code: gather, which covers both cast and charge, release, travel and impact. What stays behind belongs to the impact. Ember Bolt's own code was moved here line for line |
| `UAOEFxSubsystem::Ribbon` | A cord through a row of points. Rounded, overlapping pieces, one draw call |
| `bHoming` on a burst | Drops that leave, bend and arrive. They never fly past |
| `FAOESpellVFX::Flow` | Life coming back to him. Drawn only when the Leech perk has really healed him |
| `Magic/AOEBloodLance` | Runs through up to four, each at 78 percent of the one before. Bleeds for 4 seconds. Takes limbs more easily |
| `Tools/Art/blood_lance.py` | The lance itself |
| `Tools/setup_project.py`, stage `blood` | Its two materials. Neither glows |
| Flashes: softened | In the options. A third as bright, and slower to fade |

Blood has no light, no sparks and no red flash. It is told by what it does: cords wind, drops fall, mist sinks.

## Aether

| Rule | Where it comes from | State |
|---|---|---|
| The same attack again within 5 seconds earns 100, 75, 50, then 25 percent | Approved | Written, tested outside Unreal |
| Dodge reward at most every 2 seconds, interruption every 3 | Approved | Written, tested outside Unreal |
| Block reward at most every 1.5 seconds | Approved | Waits for a block. He cannot block yet |
| Convergence from 110 maximum Aether | Approved | Waits for the Convergences |
| Ember Bolt 7, sword and bow 6, dodge 14, interruption 12, and 5 a second at rest | **Claude's first proposals** | To be tuned in play |
| Blood Lance costs 12 | `GameSpec.md` | Written |
| A charged lance costs 30, damage 34, 2.6 times that when charged | **Claude's first proposals** | To be tuned in play |

Where `GameSpec.md` says mana, read Aether.

## Still needed from ChatGPT

**Please push the document with the approved rules for the reactions and Convergences.** Their names are here, but not which two schools make each one, what it does, or for how long. They will not be built from guesses.

## 27 December 2026: one look for each of the five schools

Asked for by the overnight directive. `FX/AOESpellVFX` and `FX/AOESchoolLooks`; `-AOESchoolFilm` shows them one after another. **None is approved by the owner yet.**

| School | What tells it apart | Rules in the game |
|---|---|---|
| Fire | Films of simulated burning gas, coloured by heat: deep red at the edge, orange, yellow only in the heart. It tears open, goes to soot and drifts off. A full charge breaks out in six places instead of being one picture blown up. Small flames stay on black ground | Ember Bolt, as before |
| Blood | A heavy mass with strings behind it, drops that fall, mist that sinks. It gives no light and mirrors almost nothing | Blood Lance, as before |
| Earth | Slabs heave up, stones fly and lie where they fall, brown dust that thins quickly | **None. A look only** |
| Storm | One channel from the sky lights at once, side branches die first, light on the ground | **None. A look only** |
| Celestial | Shafts of light with dust turning in them, drawn silk, a figure on the ground. No rings of wire | **None. A look only** |

What the footage corrected: fire that burned out to cream; an explosion like a cauliflower; blood that came out white, then lilac, because so broken a surface mirrors the violet sky, and the same again on the ground; smoke with a round edge; dust too large; a shaft of light too bright to look past.

Speed with 3, 8 and 15 spells going off at once in the square: see `REVIEW.md`.

Settings that hold for all of them: blood full, reduced or off; flashes full or softened.

## 27 December 2026, afternoon: another method for fire and for blood

**Neither is approved. No approved picture exists for either spell; there is nothing exact to match them against but the owner's words.**

| | What was wrong, twice | What replaced it |
|---|---|---|
| Fire | Our own burning gas (`gas3.c`, `fire4.c`, and a fifth try that was thrown away) kept rolling into balls: an explosion like a cauliflower, flames like candles | Fire simulated in Houdini by Unity Labs and given away under CC0. `Tools/Art/fx/films5.py` turns it into the game's own films: heat instead of colour, in-between pictures along the movement, tongues laid on their side, a bolt with a head and a tail |
| Blood | `blood4.c` drew it strand by strand. It looked like hair | Blender's liquid solver (`Tools/Art/fx/blood5.py`): two masses strike each other, are pressed into a skin, and the skin tears into ropes and drops. Nobody draws anything |

Source of the fire films: Unity Labs, "Free VFX image sequences & flipbooks", licence CC0 1.0, <https://unity.com/blog/engine-platform/free-vfx-image-sequences-flipbooks>. The originals are kept beside the project's art and are not needed to build. The finer copies of some pictures were made with Real-ESRGAN (BSD-3-Clause).
