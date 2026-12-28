# Vessel – starter rags production candidate

**Design intent:** The Vessel wakes vulnerable in tattered, repaired clothing. The old Knight model is retained for future earned equipment; it is not the starting body or canonical identity. Actual human anatomy (head, eyelids, hands, toes, joint positions) replaces approximated primitive humanoid silhouettes. This is a reviewable gameplay-scale art candidate, not final hero close-up quality or a claim of AAA cinematics.

## Deliverables

- `crypt/art/VesselRags.glb`: one opaque, textured, tangented and skinned mesh; 28 named bones; exact Knight rest transforms on the 20 required mocap bones. 37,750 triangles, 21,474 exported vertices, height 1.869 m. No metal, void light, or helmet. Actual PBR skin, coarse fabric and hand-stitched repair patches.
- `crypt/art/ui_i_vessel.png`: real transparent 256×256 portrait rendered from this model using its recorded walking pose (not unrelated concept art).
- Original authored Blender/Python pipeline in this directory. Rebuild produces the exact compact asset Git object `43a0fb2259ca772f5d92488f973642680f4dae58`. The wardrobe manifest records real polygon regions, not hypothetical categories.
- `crypt/tests/verify_vessel_rags.gd` and `qa_results.json`: tested actual Godot 4.7.2 importer, material contract, exact rig rest agreement, 153 mocap poses, finite transforms, bone length retention, and 1114 actual sole vertices per foot. No specific real-device FPS claim. Offline pose inspection is based on real Godot skin matrices at the exact 36° FOV, 0.96 rad pitch, 17m camera distance; it is not a substitute for the integrated native renderer.

## Production method and provenance

1. Start from MakeHuman's established anatomical base `hm08` and actual authored joint skin weights; blend small CC0 adult face morphs. Collapse the detailed humanoid rig to the existing game's 20 main named bones and extend with eight existing garment/root nodes, preserving exact Knight global rest transforms. Retarget anatomy by joint-segment basis transforms, not arbitrary lump geometry.
2. Refit a CC0 tailored garment mesh via its original MHCLO barycentric bindings. Entire branded modern diffuse is discarded: the mesh is re-cut into uneven tunic and breeches, with newly authored waist cloth, asymmetric wraps, ragged hip panels, diagonal fabric sash and hand-sewn repair patches. Photographic skin and eye textures and opaque short haircut from MakeHuman are retained with restrained weathering.
3. One 2048 PBR atlas: anatomical skin and garment UVs plus authored cloth UV regions; scanned Poly Haven coarse hessian microstructure, CC0 real baked garment normal/ambient occlusion, separate roughness. No transparency, metallic, emission, dynamic cloth simulation or expensive unique materials. Three embedded maps. Repack PNGs as glTF core JPEGs at high quality 4:4:4; measured normal angle P95 1.826°, average 0.681°, albedo MAE 1.26/255; 11.85MB -> 5.50MB. Blender generated mesh/tangents/accessors remain byte-for-byte unchanged by texture compaction.
4. Automated Godot import and structural gate, inspect actual animation deformation, shoes/soles, and matching permanent game camera. Rest-capture foot history shows grounded clips max penetration 2.3cm. Walking ranges -1.2 to +2.0cm, run/jog/sprint legitimately have airborne phases (up to 8.6cm), so do not force floor snapping during those phases. No Hollow-specific foot correction needed for this model.

**CC0 source licenses** (all are graphical assets, no third-party code copied):

- [MakeHuman license](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.md), [CC0 asset license](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md). Copyright holders as listed in originals: Data Collection AB, Joel Palmius, Jonas Hauquier; 2020 explicit CC0 release. Base, anatomical weights, head morph targets from fixed commit `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`.
- [Official MakeHuman CC0 system assets](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip), SHA256 `b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107`. Used official `middleage_caucasian_male` skin, `low-poly` eye geometry / brown eye texture, `short04` hair geometry/diffuse, and `male_casualsuit06` garment base `.obj`/`.mhclo` plus normal/AO maps. No logo-bearing original garment diffuse used. All new rag design, textures, shaping, stitching, UV atlas, rig fitting and tests authored for Ashes of Eternity. These are sources, not a claim that the mesh was sculpted from scratch, and no source identity is defined as canonical.
- [Poly Haven hessian_230](https://polyhaven.com/a/hessian_230), [CC0 license](https://polyhaven.com/license). Diffuse and OpenGL normal 2K source hashes validated by `fetch_sources.py`.
- Existing repository's CMU-derived `moves.bin` / `moves.json` is unchanged. Knight skeleton transforms copied exactly for compatibility, Knight artwork untouched. No stock art upload, no paid external generation, no Quixel/Fab assets.

## Reproduce (Blender 4.3.2, Python 3 + numpy/Pillow)

From repo root:

```sh
python tools/vessel/fetch_sources.py /tmp/vessel-input
python tools/vessel/atlas.py /tmp/vessel-input /tmp/vessel-atlas --hessian /tmp/vessel-input/hessian_230
blender -b -t 2 --python tools/vessel/model.py -- /tmp/vessel-input /tmp/vessel-atlas crypt/art/VesselRags.glb /tmp/vessel-review --source-only
python tools/vessel/compact_glb.py crypt/art/VesselRags.glb
python tools/characters/audit_glb.py crypt/art/VesselRags.glb
godot --headless --path crypt --editor --import --quit
godot --headless --path crypt --script res://tests/verify_vessel_rags.gd -- /tmp/vessel-poses.json
blender -b /tmp/vessel-review/vessel_source.blend -t 2 --python tools/vessel/review_pose.py -- /tmp/vessel-poses.json /tmp/vessel-posed-review
```

`--source-only` writes a packed `.blend` and source slot manifest without running studio renders. Omit `--source-only` for five additional rest-camera studio PNGs. Source fetch is ~290MB; only generated runtime GLB and lightweight sources are checked in. Do not commit generated `.godot`, `.import`, raw downloaded sources, or asset cache.

## Equipment slots (future wardrobe, actual source geometry)

Source `.blend` face attribute `aeg_slot` marks `body_skin`, `head_hair`, `head_eyes`, `torso_outer` (shirt, sash, repairs), `legs_outer`, `waist_binding`, `hip_panels`, left/right forearm wraps and ankle wraps. `slots_source.json` gives actual face counts, IDs and exact bone rest data. `extract_slots.py` exports real independently swappable rigged section(s) sharing one atlas and exact base bind pose, without resculpting.

```sh
blender -b /tmp/vessel-review/vessel_source.blend -t 2 --python tools/vessel/extract_slots.py -- /tmp/vessel-review/slots_source.json /tmp/vessel-slots torso_outer legs_outer waist_binding hip_panels
```

Current runtime `Body.setup()` expects one mesh/surface; this initial build intentionally keeps a merged rag model. A future wardrobe implementation must assign the extracted MeshInstance skin to the **same** player Skeleton3D, not animate one new skeleton per wardrobe slot. Equipment `hand_r` / `hand_l` attachment points remain exact; headwear uses `head`, chest uses upper spine/clavicles, legs use thigh/calf/foot, hip panels use existing `robe_*`, cape uses `cape_*`. Coverage masks: hidden body faces under long shirt and trousers are omitted for no poke-through; regenerate the anatomical body visibility mask for each gear coverage set rather than pretending this optimized body is a fully exposed under-model. New armor must be tailored and tested at shoulders, elbows, hips, knees and every combat pose. Actual per-slot runtime equip/unequip, collision fitting, clipping tests and LOD tuning are **not yet implemented** by this art commit. Existing Knight asset stays as separate future equipment.

## Acceptance and remaining polish

Structural, UV/texture, deterministic rebuild, and actual mocap compatibility gates pass. At permanent isometric scale the starting silhouette reads clothed human, not armored knight. Close-up art remains provisional: better draped seam/fibre detail, richer head sculpt/skin patina and more organic fingers should be reviewed against owner art direction. Bare feet and rag clothing remain vulnerable. No final identity, class, gender selection system, performance on M2/Metal, or player equipment system implied. Integration branch must visually verify the actual Godot rendering under Greyhaven key/ambient lighting and combat animations.
