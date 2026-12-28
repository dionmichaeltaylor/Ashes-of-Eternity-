# Greyhaven civilian art production – provisional resident silhouettes

Three actual skinned civilian bodies to populate liberated Greyhaven. Job labels are provisional; no new canonical names or narrative identities are established. The gameplay branch owns post-liberation visibility, locations, service/dialogue and purposeful idle/work/walk animation state machines. These are not reused Knight, Vessel, or corrupted enemy meshes.

| Runtime GLB | Silhouette | Mobile budget |
|---|---|---|
| `GreyhavenInnkeeper.glb` | Older adult, earthy linen shirt, flour/work-stained tied apron, work boots | 17,241 triangles, 1.60 MB |
| `GreyhavenBlacksmith.glb` | Distinct muscular adult anatomy, rolled-short sleeves, soot-dark **real scanned leather** apron, sturdy work boots | 18,702 triangles, 1.74 MB |
| `GreyhavenMerchant.glb` | Lean older adult, muted olive/slate wool shoulder mantle, layered split coat, hand-modeled leather satchel, work boots | 19,103 triangles, 1.66 MB |
| `GreyhavenSmithHammer.glb` | Small ordinary cross-peen smithing hammer; elliptical tapered ash handle, modeled forged octagonal/beveled head | 0.87 MB, separate rigid prop; no skeleton or collision body |

All three humans have actual anatomical surface and anatomical source weights, same exact Knight required bone global rest transforms, 28 named bones, single opaque PBR draw surface and 1024² albedo/normal/roughness textures. Decimation is performed after skin weights and UV creation, before native export. No metal/emission on civilian bodies, no transparent hair cards. The hammer has two ordinary PBR surfaces (wood and iron) and a real hand-grip origin, local +Y shaft in Godot, head across local X, head center 0.248m above grip.

**Smith mounting:** Godot `hand_r` rest basis identity; actual right wrist and palm/knuckle analysis suggests `position = Vector3(-0.033,-0.084,0.033)` and `basis = Basis(Quaternion(Vector3.UP, Vector3(0.093,0,0.996).normalized()))` under BoneAttachment3D. Inspect the resulting native work pose and tune millimeters as needed. Current shared rig does not articulate individual finger closure; no claim of perfectly clenched hand. The tool is for forging work, not a combat weapon.

## Asset source licensing

Same CC0 licensed MakeHuman base, official system pack, anatomical skeleton, garment-fit metadata, and Poly Haven hessian as the Vessel source documented in `tools/vessel/README.md`. New source morphs from the same pinned MakeHuman repository commit `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`: `caucasian-male-young`, `caucasian-male-old`, `african-male-young`, `asian-male-old`, `universal-male-old-averagemuscle-maxweight`, `universal-male-young-maxmuscle-averageweight`, `universal-male-young-averagemuscle-minweight`; all graphical assets explicitly CC0. Original adult profile variation choices are art proposals, not canonical identity definitions.

Additional official CC0 pack source assets: `old_caucasian_male`, `middleage_african_male`, `old_asian_male` skins, `short04/short01/short02` hair and texture assets, `shoes03` boot mesh + MHCLO + diffuse texture. Existing `male_casualsuit06` topology and baked normal/AO refit and recolored; **original branded diffuse discarded**. Original apron, waist straps, merchant mantle, split tails/satchel, thumbward grip calculation and smithing tool modeled for this project. The input pack SHA and source licenses are in the Vessel README. Brown leather is [Poly Haven brown_leather](https://polyhaven.com/a/brown_leather) under [CC0](https://polyhaven.com/license); actual 1K diffuse, normal and roughness SHA256s in `brown_leather_provenance.json`. Hammer PBR derives from existing repository-owned `crypt/art/greyhaven/textures/ForgedIron_*` and `Timber_*` maps. No paid generation service, reference upload, or proprietary asset source.

## Rebuild

From repo root use `tools/vessel/fetch_sources.py` to materialize pinned data and hessian. Then `tools/residents/fetch_additional.py` obtains and verifies the additional CC0 profile morphs, extracts official boots/skins/hair from the already validated pack, and obtains hashed leather textures. For each profile:

```sh
python tools/residents/atlas.py /tmp/vessel-input /tmp/innkeeper-atlas --hessian /tmp/vessel-input/hessian_230 --profile innkeeper
blender -b -t 2 --python tools/residents/model.py -- /tmp/vessel-input /tmp/innkeeper-atlas crypt/art/GreyhavenInnkeeper.glb innkeeper /tmp/resident-source --source-only
python tools/vessel/compact_glb.py crypt/art/GreyhavenInnkeeper.glb
python tools/characters/audit_glb.py crypt/art/GreyhavenInnkeeper.glb
# repeat profile blacksmith, merchant and matching output filename
blender -b -t 2 --python tools/residents/smith_hammer.py -- crypt/art/GreyhavenSmithHammer.glb /tmp/smith_hammer.png
godot --headless --path crypt --editor --import --quit
godot --headless --path crypt --script res://tests/verify_greyhaven_residents.gd -- /tmp/resident_poses.json
blender -b /tmp/resident-source/vessel_source.blend -t 2 --python tools/residents/review_pose.py -- /tmp/resident_poses.json GreyhavenInnkeeper idleB:3 /tmp/resident-review
```

Native integrated renderer, actual M2/Metal performance and individual resident narrative remain the owner/gameplay branch review gates. These are practical background NPC candidates, not final close-up character portraits. No fake procedural blobs; underlying anatomical and fitted cloth geometry are established CC0 mesh bases, with real custom apparel fitting, colors and accessory silhouettes.
