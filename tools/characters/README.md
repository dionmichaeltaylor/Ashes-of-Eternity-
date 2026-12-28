# Native iPad character quality pass — Dec 28 review candidates

This package preserves the existing playable Knight identity, material IDs, named
skeleton and movement architecture. No new class or story revelation is implied.

## Knight
The original authored `tools/knight/model.py` geometry has been revised:
- Shoulder armour no longer swallows the upper arms: compact, layered, angled
  pauldrons keep the larger left / smaller right identity and intentional broken
  spines.
- Four different finger lengths and individual knuckle armour, anatomically
  positioned opposing thumb, slimmer wrists and smaller incidental spikes.
- Chamfered, contoured, plantar boot soles; feet remain attached to the unchanged
  foot bones. The floating chest shards, existing helmet, cape and broken
  void chest remain.
- Original material UV2 and vertex-colour conventions, 38 named bones and
  staff grip rest locations retained.

## Ashen Hollow
`crypt/art/AshenHollow.glb` is a **review candidate reconstructed from the approved
front/side/back art supplied by Dion**, using the existing Hollow4 source
pipeline in Unreal branch commit `b90e9fde22fa6ffc06b60fdaeaa9e649210ce3dc`
(`unreal/Tools/Art/hollow4`). It is **not** the original missing model binary
pictured in the middle row of the owner's comparison, and it is not silently
substituted for one of Malachar's original Thralls.

The actual reconstruction used local Apache-2.0 Depth Anything V2 Small
(ONNX community revision `4472b7362082ad9968fee890ca0f1e5aca36b93d`),
multi-view figure silhouettes, source anatomy segments, separately formed
cowl/helm/crown/shoulder bone/claws/cloth, retopology, xatlas UVs and baked
base colour, tangent-space normals, material roughness and violet eye emission.
The sheet and model weights remain outside Git; no private reference appears in
the repository. The separately generated 2K source candidate is retained
locally for higher-detail review; the 1K atlas is chosen for this mobile build.
The GLB has one material surface for Body's existing shared shader cache.

The Hollow's long legs need a different floor correction after retargeting.
`crypt/scripts/character_grounding.gd` samples the actual weighted outsole
markers and supplies small, clamped pelvis offsets. Consumers must call it
**only after Pose.write() when this model is grounded**, preserve the returned
correction between frames, and reset when rising, airborne, crawling or dying.

## Outdoor materials
For both body and armour shaders, set the **per mesh instance** parameter
`outdoor=true` on the outdoor map. Default false preserves the crypt-specific
probe look. Use a strong overhead directional light and low ambient fill.
The outdoor material path removes unrelated baked crypt illumination,
reduces geometric-looking excessive normal relief, and makes forged blackened
steel, trim, articulated mail and fabric materially distinct. For the Hollow,
bind the imported StandardMaterial3D emission_texture to `emissive_tex` in
Body.setup; leave the default black for models without one.
No new technique adds a runtime transparency or dynamic light pass.

## Actual validation
| Asset | Triangles | glTF vertices | Skin bones | Height | File size |
|---|---:|---:|---:|---:|---:|
| Original Knight | 77,168 | 55,942 | 38 | 2.0703 m | 4,499,616 B |
| Revised Knight | 76,900 | 56,011 | 38 | 2.0703 m | 4,278,772 B |
| Reconstructed Hollow candidate | 44,150 | 51,079 | 28 | 2.3474 m | 7,512,648 B |

These are exact GLB measurements, not performance estimates.
One duplicate triangle in the Hollow reconstruction was detected and repaired
by Blender mesh validation. The structural audit passed for both revised assets:
normalized bone weights, valid indices, finite positions/normals and UV
contracts. The Godot 4.7.2 native headless test loaded both assets and drove the
actual Moves.fit / Pose.write retargeter across idle, walk, run, claw, lunge and
fallBack sample frames. 60 sample frames passed finite bone transforms and
preserved per-bone lengths within 8mm. 25 Hollow grounded frame samples passed
the outsole correction with residual marker height below 9mm.

Run at repository root:
```sh
python3 tools/characters/audit_glb.py crypt/art/Knight.glb crypt/art/AshenHollow.glb
godot --headless --path crypt --import
godot --headless --path crypt --script res://tests/verify_character_pose.gd
```
Optional Godot test argument after `--` writes JSON pose matrices for Blender
visual QA. The candidate was reviewed in actual Blender CPU renders (front,
high game camera angle and projected size); offline lights/materials approximate
outdoor shading rather than being a Godot screenshot. No iPad GPU, FPS,
sustained thermal or final owner approval claim is made.
