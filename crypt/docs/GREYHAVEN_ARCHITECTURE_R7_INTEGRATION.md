# Greyhaven R7 architecture integration — isolated review

Base: combined 0.3.5 review `069104249ba07253e7dfc1f9368b48c63a50037b`. Dion approved the localized R7 architectural direction, not the final full-town art or a release. This is an isolated successor to the unchanged functional build. The R7 source is original geometry derived from the project's own existing GLBs; no third-party model, paid service or external asset upload was used. Existing Poly Haven CC0 PBR materials and their precise author/source/hash records remain in `art/greyhaven/town_r6/PROVENANCE.json` (https://polyhaven.com/en/license).

The two previously reviewed buildings are now real production resource routes. Tavern slate courses extend to its central cross-gable and dormers rather than retaining coarse random stacks; exact approved original 13,080 primary roof triangles and façade trim retained. A continuous underlay closes the roof underneath thin staggered slates/shakes. The approved HomeD GLB remains byte-exact; five extra measured home/cottage families use the same coherent thin overlapping roof construction, retaining their existing silhouette constraints, unchanged nonroof primitive geometry and materials. Thirteen real placements across seven families use new assets. Authored window/arch and weatherboard trim from the previous R7 is retained on the tavern. Other house wall geometry remains inherited, not represented as fully remodeled.

The street shader packs analytic footprint contact shading into the previously unused B channel; original 768-square street/mud mask R/G source values are exact. This is not baked ray-traced AO. No additional terrain sampler. One small 256-square amber obscured-glass texture, existing four existing landmark lamps, one existing shadowed sun; phase suppresses window emission during occupation and restores it when liberated. No new lights, displacement or runtime terrain tessellation. R7 changes global direction/fog/exposure deliberately, not merely textures. Existing quest/collision and asset IDs retained; `--architecture-baseline` selects exact 0.3.5 R6.1 art and `--pbr-baseline` selects previous materials. Both original model sets remain available for reversal.

## Budget and verification

- Actual placement-weighted source geometry: 320,995 -> 316,857 triangles (-4,138), 98 -> 114 surfaces (+16). These are authored source triangles and surface counts, not measured engine draw calls. Additional active variant GLB source size 17,041,720 B, with original GLBs retained for fallback. Existing GLB import LOD/shadow mesh generation enabled. GLB compaction removes unused accessors and verifies retained arrays lossless.
- Ground source mask replaces one existing 768-square mask in the R7 shader; one additional 256-square glass image. Conservative uncompressed RGBA estimate (full mip chain) 3 MiB mask, 0.25 MiB glass base (no mips); baseline mask retained on disk, loaded only if requested. Unchanged 1K runtime R6.1 PBR material pack. No physical M2 measurement, exported IPA, target FPS, GPU/VRAM/device thermals or final visual quality claim.
- `python tools/greyhaven/validate_architecture_r7.py crypt/art/greyhaven` verifies seven variants/hashes, exact nonroof primitive arrays, valid new topology and normals/tangents, original scene/material/node records, 13 placements, budget and R/G identity.
- Godot 4.7.2 native project headless import; `godot --headless --path crypt --audio-driver Dummy --script res://tests/greyhaven_architecture_r7_smoke.gd` passed **209 assertions**: exact occupied/liberated baseline collision arrays 95/90, all original placement transforms, 7 true resource routes, actual material instances/masks and reversible phase behavior.
- Native full-scene camera review harness: `godot --path crypt --audio-driver Dummy --resolution 1180x820 --fixed-fps 60 --script res://tests/greyhaven_architecture_r7_review.gd -- --out=/tmp/arch-candidate`; add `--architecture-baseline` for the matched retained art. Captures actual production game scene, not a painted mockup. Linux software Vulkan cannot verify iPad performance.

## Reproduction (Python 3, NumPy, SciPy, Pillow)

In a scratch copy of the repo, let `A=crypt/art/greyhaven` and `T=tools/greyhaven`. The original retained artifacts `tavern.glb`, all home GLBs and R6.1 textures remain authoritative. Generate intermediates outside the runtime directory (or remove after deterministic comparison). Preserve QA JSONs accompanying the output.

```
python $T/refine_tavern_roof_r7.py $A/tavern.glb /tmp/tavern_roof_r7.glb
python $T/refine_tavern_facade_r7.py /tmp/tavern_roof_r7.glb /tmp/tavern_approved_r7.glb
python $T/complete_tavern_gables_r7.py /tmp/tavern_approved_r7.glb /tmp/tavern_architecture_complete_r7.glb /tmp/tavern_roof_r7.qa.json
python $T/compact_architecture_glb_r7.py /tmp/tavern_architecture_complete_r7.glb $A/tavern_architecture_complete_r7.glb
python $T/refine_adjacent_home_r7.py $A/homed.glb $A/homed_roof_r7.glb
for house in homea homeb homec homee cottage; do
  python $T/refine_house_roofs_r7.py $A/$house.glb /tmp/${house}_roof_r7.glb
  python $T/compact_architecture_glb_r7.py /tmp/${house}_roof_r7.glb $A/${house}_roof_r7.glb
done
python $T/build_architecture_r7_look.py $A $A/architecture_r7 --town
```

Keep the exact source hashes in `greyhaven.json` when comparing regenerated candidate files. The old localized R7 private source is separately preserved and not needed to run this integrated revision. Broader visual gaps: detailed walls and street clutter, finer stone/wood weathering, animated civic life, hero/creature silhouettes, spatial storytelling and physical device quality/performance still require production review. Do not promote simply because import passed.
