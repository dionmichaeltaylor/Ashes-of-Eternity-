# Overnight engineering handoff

**Start with the artist inputs.** No replacement creature or comparison is
approved. No project content, C++ runtime, plugin, live branch, native save or
existing production tool was changed by these additions. The baseline is
[83f133ce](https://github.com/dionmichaeltaylor/Ashes-of-Eternity-/commit/83f133ceaf4255faadd15ae5363948a89cce910f).
Keep the work isolated until reviewed. Rerun checks against any later checkout
before integration. The active branch moved during development.

## First production run

1. Obtain the second approved Ashen Hollow reference, calibrated orthogonal
   and three-quarter views, licensed anatomical source, pristine rig with
   actions, matched current and R2 captures, motion event table and actual
   gameplay camera. Keep private data outside version control.
2. Read [Methods](../../Creatures/CreatureAccelerator/METHODS.md) and
   [Studio](../../Creatures/CreatureAccelerator/STUDIO.md). Confirm visual
   targets before sculpting. Preserve the 230 cm source rig and the existing
   0.913 gameplay multiplier. Use matched geometry and lighting evidence.
3. Use [Creature Accelerator](../../Creatures/CreatureAccelerator/README.md)
   to prepare export copies, check modular joins, preview compatible motion,
   bake high to low and export LODs. Review physical material identity, UV
   seams and live deformations. Inspect finger/jaw contact, garment gaps and
   skull insertion points from all views. Keep render comparisons private.
4. Run [Accelerator 3](README.md) in a dedicated local cache. Follow the
   inventory and editor checklist. The automated plan delegates texture
   staging to A2. Skeletal import remains manual. Isolate new assets, keep the
   current skeleton and animation folders untouched and review every slot.
   Do not drop skeletal FBXs into A2 static import. Inspect texture tags with
   [TextureReview](../../TextureReview/README.md) after painting final maps.
5. Record matched baseline and candidate captures at the gameplay camera.
   Recheck LOD transitions, pool occupancy, pose contacts, world interactions,
   accessibility and peak frame time on target hardware. Do not promote until
   independently approved. To reverse a study stop using its isolated suffix
   and retain private evidence. Never overwrite a successful staging batch.

## Other implemented tools

* [Encounter sessions](../../EncounterReview/SESSIONS.md) compile packet
  timings into a standalone C++17 evaluator. Cue, cancellation, phase, reward
  hook and checkpoint behavior are simulation only. Connect reviewed outputs
  to existing authoring systems individually. Do not create a competing tick
  loop or drive live damage from the test driver.
* [Quest rehearsal](../../EncounterReview/QUESTS.md) validates state graphs,
  one binding per graph, conditional availability, seven-slot completeness,
  choices, counters, failure/recovery, world effects and replay receipts.
  Preserve the active opening and world-state authority.
* [VFX](../../EncounterReview/FX.md) reads renderer limits and checks concurrent
  layer intervals for four accessibility settings. Recheck source pool
  definitions after renderer edits. The fixture also parsed the expanded
  pools on 6dc08658. No live visual or performance conclusion follows.

## Reproducible evidence

Tested source [fc159a50](https://github.com/dionmichaeltaylor/Ashes-of-Eternity-/commit/fc159a50db94ed7ba8994c9d9b69494ce61c140c)
on Linux in a clean isolated tool tree with baseline A2 plan writer and FX
sources. Python 3.12.16, jsonschema 4.26.0, Pillow 13.0.0, NumPy 2.3.5,
Blender 4.3.2 CPU Cycles, g++ 14.2.0. From this directory run
python regression.py /private/new-results after installing dependencies
as described in README.md. The final run returned 0 on all ten steps.

| Check | Actual result |
| --- | --- |
| Python discovery | 16 encounter, 7 texture, 6 studio and 4 accelerator tests passed |
| C++17 | Strict compile and session driver passed with ten synthetic IDs |
| Cycles | Synthetic 64×64 normal, diffuse and roughness maps baked |
| Blender reimport | Two skeletal FBXs reopened with preserved width and bone names, 288 to 128 triangles, 2 to 1 weighted bones |
| Custom fixture | UV packing, connected and offset branches, shared boundary and deliberate weight-error detection passed |
| Reference fixture | Four-view placement, neutral/dusk images, numerical region and silhouette checks on synthetic data |
| Accelerator | Synthetic cold build 4.381 s and cached 0.653 s for the reported work before A2 plan writing, one cloud run |
| Guardrails | Missing dependency, cache damage, invalid budget, wrong inventory class, contact drift and duplicate receipt scenarios exercised |

The timing is specific to a tiny swatch. Blender FBX import does not prove
UE 5.9 interoperability. No engine editor, local build headers, packaged
game, target GPU or matched production benchmark was available here.
No replacement claim, automatic art decision, 60 FPS claim or narrative
content is included.

## Hardening changes for the next artist run

* Refresh referenceBind on the trusted source to include bone lengths and
  connected flags. Old records lack those comparisons. The new fork test
  exported and reimported two distinct offset branches under one root.
* Apply object scale and repair disconnected face fans before binding.
  Failed validation discards temporary exports. Keep treating an interrupted
  final copy as incomplete until stage.json parses and all files verify.
* Use explicit .blend scene and .json config roles, finite integer budgets,
  unique JSON keys and a fresh output directory. Role changes invalidate the
  Blender cache. Do not reuse a pre-hardening import plan.
* Regression now checks independent quest snapshots, event redelivery,
  world-effect collisions, cancelled cues, death during an attack, contradictory
  frame evidence and malformed artist inputs. Inspect guards.log for the
  skinned offset fork. All examples remain synthetic.
