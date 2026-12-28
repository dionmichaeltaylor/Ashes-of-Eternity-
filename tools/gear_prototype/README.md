# Wearable Loot Prototype — actual male/female fitted gear

**Proposed art direction and tested technical proof-of-concept only. Not owner-approved final loot art or a production equipment-system integration.** Existing release/main/Claude branches and player rags are preserved. Three actual wearable pieces were fitted separately to genuine R6 male and female Vessel anatomical source meshes, using exact shared Knight rig/skin conventions.

## Actual assets
- Leather Arming Cap: anatomically fitted, sewn leather gores, real seam/rivet geometry.
- Ironbound Travel Cuirass: tailored leather jerkin, formed iron chest/back plates and real rivets/straps, matched to each actual torso.
- Ironbound Leather Boots: CC0 anatomically authored MakeHuman shoes03 topology, exact barycentric MHCLO and original shoe skin weights, new medieval material/shaft UV/cuff details, real fitted outsole contacts. Source original modern diffuse is discarded.
- Actual transparent 512px loot icon artwork rendered from each modeled gear piece.
- `output/runtime/male|female/`: three independent gear meshes and full wardrobe prototype per gender as real skinned GLBs. All share one 1K PBR gear atlas at `../gear_textures/`. Keep the relative layout.
- `output/male|female/Wearable_Loot_*.blend`: editable source with real geometry, packed 2K source PBR maps, rig and separate skin/gear/tuck parts.
- `output/runtime/packing_metrics.json`, `structural_metrics.json`, `review/native_qa.json` and `godot472_gear_pose_final.log`: actual verified QA. `native_test/tests/verify_wearable_gear.gd`: actual independent mesh visibility+shared rig and pose test.

## Actual equipment proof
Each WardrobePrototype contains **7 independently skinned meshes, one exact 28-bone skeleton, two PBR material families**:
- permanent body with original rags and originally uncovered skin;
- hair and original feet/wraps/lower trousers, each separately restored when corresponding equipment is removed;
- separate physically clipped/tucked pant cuff slice when boots are equipped (source UV/weights interpolated at clipped edge);
- cap, cuirass and boots.

Slot visibility:
- head gear on: cap visible, hair hidden; head gear off: cap hidden, original hair restored.
- torso armor on/off: fitted overlay toggled, intact original torso rags beneath.
- boots on: boot pair and tucked trouser cuff visible, original feet/wrap/lower trouser region hidden; boots off: original feet/body cloth restored, boot and tucked cuff mesh hidden.
- all 8 combinations tested for each gender with actual MeshInstance visibility, independent pieces, shared atlas resource paths; no stat-only toggle or missing skin. A real engine test proves all 16 combinations across both body types, and exact 306 mocap samples over 17 clips. This is isolated, future wardrobe infrastructure: current gameplay Body cache assumes a single mesh/surface and needs integration, item IDs, inventory handling, serialization and class gear/animation validation.
- Structural tests verify normalized max-four skin weights, real normals/tangents, zero degenerate triangles, valid indices and exact shared skeleton. Pinned Godot 4.7.2 tested actual imports including shared external textures and independent wearable GLBs. Preview source shows corrected tucked boots without visible resting-pose clipping; close-up extreme animation cloth weighting still needs artist QA, device performance remains untested.

## Reproduce
Packed source textures: 2K actual artist-authored atlas. Runtime variant uses one real 1K atlas shared across all six assets, geometry buffer hashes unchanged by image unembedding. Original source fit code reuses verified deterministic anatomy prefix and actual packed male/female source .blends.

```sh
python build_atlas.py
blender -b -t 2 --python-exit-code 2 --python wearables.py -- male MALE_SOURCE.blend source/male_anatomy_verified.py MALE_CC0_INPUTS atlas output/male
blender -b -t 2 --python-exit-code 2 --python wearables.py -- female FEMALE_SOURCE.blend source/female_anatomy_verified.py FEMALE_CC0_INPUTS atlas output/female
python pack_runtime.py
python verify_runtime.py
blender -b output/female/Wearable_Loot_female.blend -t 2 --python preview_gear.py -- review/female
```

Existing shared sources:
- Male candidate remote commit 636a3ed7fc3e4b02978c53895e61738069dd4a26.
- Female R6 remote commit b94ad6ecedd016ac5cb31b31c6f74b274e72cb66; production source already saved in owner Library.
- Obtain exact preexisting source .blend/input archives from user project source package, not redesign. The included `source/male_anatomy_verified.py` and `source/female_anatomy_verified.py` are verified-source snapshots solely for deterministic anatomy fitting.

## License/provenance
All newly authored gear cap/torso geometry original project production candidate. Boot base licensed MakeHuman CC0 system assets pack, SHA256 b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107. Original source geometry/weights explicitly CC0 (Data Collection AB / Joel Palmius / Jonas Hauquier, 2020), same base/rig source as approved male/female R6; source .mhclo and .mhw bundled. No source brand-bearing diffuse used. CC0 actual surface maps from [Poly Haven Brown Leather](https://polyhaven.com/a/brown_leather) and [Metal Plate 02](https://polyhaven.com/a/metal_plate_02), original official metadata MD5 verified, precise map URLs/checksums in materials/*/provenance.json. Artist-tinted leather/metal and crop texture, actual PBR normal and rough/metal map. No paid service; no external unpublished asset transfer.

