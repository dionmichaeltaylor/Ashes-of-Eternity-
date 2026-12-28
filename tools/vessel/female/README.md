# Ashes of Eternity — Female Vessel starter-rags candidate

**Future character-creation foundation; not a claim that character selection, class-specific gameplay or dynamic gear is complete.** The male Vessel model is preserved. This genuinely distinct adult female candidate shares the exact existing animation and wardrobe contract. All visible geometry is a real skinned mesh, not a generated illustration. Design is practical, weathered starter clothing, no sexualized armor or unitard. Source visual still requires owner approval.

## Deliverables

- `output/VesselFemaleRags.glb`: reviewed mobile-oriented skinned model with one opaque draw surface, three embedded 2048 PBR maps, 28 bones, max four weight influences, 35,130 triangles, 19,642 exported vertices.
- `review/r6/vessel_female_source.blend`: editable Blender source, packed PBR textures, original per-face wardrobe slot attribute `aeg_slot`.
- `review/r6/slots_source.json`: exact same 11 slot IDs and 28 source rest-head locations/parent hierarchy as male counterpart.
- `model_female.py`, `atlas_female.py`, `compact_glb.py`, `verify_glb.py`, `extract_slots.py`: reproduce geometry, atlas, texture size, validate, and extract independently skinned gear-slot meshes.
- `review/r6/structural_metrics.json`, `compact_metrics.json`, `godot_pose.log`, `poses.json`, and native test script `native_test/tests/verify_vessel_female.gd`: actual mesh + engine validation. Visual reviews are actual Blender Cycles renders of this model.
- Source assets and license/provenance included for reproduction.

## Anatomy and material choices

Underlying body uses the established MakeHuman hm08 anatomical topology and weighted adult female macro morphs (neutral blend of three regional source targets), not the male final mesh distorted by scaling. Vertical anatomical landmarks are aligned to the shared Knight skeleton while preserving distinct female cross-sections and facial anatomy; shoulder/elbow/knee/ankle segment transforms and original detailed MakeHuman weights map to exact existing rig. Clothing is genuine tailored female system mesh refit through its MHCLO barycentric bindings, then re-cut, eased and made asymmetric as a layered medieval tunic, breeches, sash, waist binding, individual limb wraps, cloth repairs and rag waist panels. The original logo/denim diffuse was not used. A practical short female haircut is geometrically refit through its source binding and continuously sculpted around the fringe, with opaque texture and skinning. Source skin is a middle-aged female photographic UV texture with restrained dirt, and eye geometry is genuine separately authored mesh. The art pipeline preserves adult anatomical structure, finger/foot forms and material distinction instead of constructing primitive body geometry.

## Repeat the build

From the extracted package root, with Python 3 + Pillow/NumPy and official Blender 4.3.2. The Library source archive includes all referenced inputs. From the repository checkout only, first run `python fetch_sources_female.py source hessian_inputs` to fetch and verify public CC0 inputs.

```sh
python atlas_female.py source atlas --hessian hessian_inputs
blender -b -t 2 --python-exit-code 2 --python model_female.py -- source atlas output/VesselFemaleRags.glb review/r6 --source-only
python compact_glb.py output/VesselFemaleRags.glb
python verify_glb.py output/VesselFemaleRags.glb
blender -b review/r6/vessel_female_source.blend -t 2 --python review_rest_final.py -- review/r6
```

A fully modular wardrobe requires a base-body occlusion mask per new armor combination and attachment replacement rather than a fixed geometry or stat-only inventory. The current rags mesh omits hidden body polys to avoid poke-through and save mobile geometry. Do not strip its shirt/trousers indiscriminately and expect hidden skin to exist. Recompute the relevant visibility mask from the original anatomical source and final garment fit. Shared `aeg_slot` tags and exact rig rest enable separate clothing production for both male/female; new class clothes are intended to be truly separate fitted mesh variants. Existing runtime Body cache assumes one PBR surface; modular gear source extraction does not by itself make wardrobe equipping functional in-game. Female has independent atlas assets and requires texture material cache keyed by model identity. Rig rest/hierarchy and bone naming is shared across all three planned class archetypes; class ability sets and each class wardrobe remain work to complete.

Example extracted gear component usage (each keeps exact same skinning, skeleton, UV atlas and original slot ID from source):

```sh
blender -b review/r6/vessel_female_source.blend -t 2 --python extract_slots.py -- review/r6/slots_source.json output/slots_demo torso_outer waist_binding hip_panels forearm_l_wrap
```

## Provenance and license

- MakeHuman official asset license [CC0 assets](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md); copy included as `source/LICENSE.MakeHuman.assets.md`. Copyright holders listed in originals: Data Collection AB, Joel Palmius, Jonas Hauquier; source release CC0 2020. Original anatomical base, default rig and weight data, face targets, and adult female macro targets pinned to revision `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`; exact pinned female target bytes verified against fetch. Neutral regional mix is a starting appearance, not a canonical identity declaration.
- Official [MakeHuman system assets CC0 pack](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip), SHA256 `b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107`. Used `female_casualsuit01` geometry/MHCLO/AO/normal, `middleage_asian_female` skin source, `short03` haircut mesh/binding/diffuse, `low-poly` eyes and brown iris. Original casual clothing logo-bearing diffuse never used.
- Poly Haven [hessian_230](https://polyhaven.com/a/hessian_230), [CC0 license](https://polyhaven.com/license), actual scanned coarse fabric diffuse and OpenGL normal. Source metadata and exact hash in `hessian_inputs/provenance.json`.
- No paid service, no external upload of owner assets, no unauthorized game assets. Original new rag styling, atlas weathering, fitting, skin mapping, animation compatibility and gear-slot design authored for Ashes of Eternity. These are licensed sources combined and modified, not a claim every vertex was hand-sculpted.

## Verification and limits

Native import/pose test executed using pinned release Godot 4.7.2.stable.official.ed1daf0bf headless (also tested Godot 4.8) to compare actual female candidate against existing Knight exact rest and project's MO-CAP Moves data: 153 poses across 17 existing clips, exact required rest transforms, one PBR surface, all finite poses, bone lengths stable, populated sole anchors. It measures foot contact; source run/fall clips retain their original airborne arcs, and the fallBack clip's low sole can dip ~8.3 cm (same inherited rig animation behavior, not corrected here). Blender structural validation of actual GLB checks four influence cap, normalized weights, valid joint/index ranges, zero degenerate triangles, 28 bones and three maps. PBR compaction preserves mesh vertex data; measured normal compression mean 0.679°, P95 1.823°, albedo MAE 1.236/255. Actual retargeted idle/walk/slash close-up frames show some stiff shoulders and minor cloth-sash intersection at extreme motion; this needs a final artist weighting/polish pass before promotional close-ups. This is an import/skin/readability test, not an iPad M2 test, frame rate, final animation acceptance or proof of a shippable character creator.

