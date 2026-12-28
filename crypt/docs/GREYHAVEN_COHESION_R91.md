# Greyhaven R9.1 — targeted native-review correction

This additive review is based on the exact R9 town-cohesion commit 807700ef5509689514129cdd82fc726079f271e5. It does not promote the art, alter camera settings, edit quests, or change physical footprints, collision, AI paths, attack timings or resident services. It addresses two observed issues from the R9 native review.

## Grouped cutaways

Phase-dependent door boards, shutters and related mesh attachments had their own independent height/fade evaluation, which could leave boards and shadows visible after the supporting dwelling faded. The owning placed dwelling's largest original opaque visual now serves as the fade driver for each marked attachment. Two-pass target and fade computation makes attachments match the driver exactly; the material and shadow state are restored on reveal. The attached baked doorway and window participate, and the cached window fade material follows the occupied/liberated emission state. Unrelated decorative meshes are not linked.

Reproduction: `godot --headless --path crypt -s res://tests/greyhaven_cohesion_r91_smoke.gd`. Native comparison fixture: `godot --path crypt -s res://tests/greyhaven_cohesion_r91_review.gd -- --out=/absolute/output`. Pass `--cohesion-r91-baseline` to retain R9's prior smithy/occlusion behavior. This flag is review-only; normal camera and gameplay are unchanged.

## Smithy roof

`tools/greyhaven/refine_smithy_roof_r91.py` produces the replacement from the existing source smithy GLB. It removes 1,442 coarse shake roof triangles and fits the real existing roof plane from 584 upward faces. It builds 130 overlapping slate plates (1,040 triangles) plus 32 continuous timber underlay/eave triangles, using existing shared GH_Slate/GH_Timber materials. Non-roof primitive data and 84 referenced accessors are preserved. Geometry source 14,494 -> 14,124 triangles; no additional texture maps. Output SHA256 1296ce4297c79566c699d2cfb662b5146fe9d351c7b373233ee362cc749412ef. The generator and QA JSON document exact source provenance; retained R7/R9 CC0 material license references still apply.

## Verified Linux Godot 4.7.2 gate

- R9.1 targeted actual-scene headless: 1,925 assertions, 48 linked attachments (46 phase pieces), four actual player-approach fades; two visibly phased attachments; exact restoration and phase emission tests.
- R9 cohesion: 251 assertions; 120 occupied / 115 liberated colliders.
- World visual smoke: PASS; 31 materials, 160 foliage batches; 120 occupied/reset colliders.
- Live combat/quest: 425 checks, zero failures, 72 actual pooled defeats.
- Recovery: 99 checks, zero failures.
- Actual attack-driven playthrough: 72/72; liberation stage 6; 76.07 simulated seconds.

Imported cached UID fallbacks (local environment generated texture sidecars) appeared in initial headless logs; all gates exited 0. Native actual game-camera captures are a separate visual acceptance gate. No claim of iPad/M2 device frame rate, physical-device performance, complete approved town, or cinematic visual fidelity.
