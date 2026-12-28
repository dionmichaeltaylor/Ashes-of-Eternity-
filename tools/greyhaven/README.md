# Greyhaven native visual production — December 28

Native opening art is adapted from the owner-agreed Packet 017 Greyhaven architecture and original procedural production scripts in the separate Unreal development line (source revision `b90e9fde22fa6ffc06b60fdaeaa9e649210ce3dc`). The detailed existing tavern, moved cottage, five homes, merchant stall, smithy, well, board, bench, fences, damaged roadside cart, wayside cross, and old graves are represented as actual mobile geometry, not generated screenshot backdrops. All new placements are **native adaptation proposals**, retaining the identity of the approved original forms and central settlement while allowing the owner-requested expanded opening encounter.

The exported vertex-color tints derive from source individual piece/weathering/moss/shading data, shared scanned and authored textures, normalized normal maps and original roughness maps. Terrain uses the project's existing CC0 dirt, grass, and cracked-stone scans and weathered original cobbles. Distinct occupation/liberated geometry controls the visual state; liberated windows restore warm emissive material and temporary fires go out. Gameplay controls mission state; this world has no independently invented narrative or enemy behavior.

## Runtime integration

`crypt/scripts/greyhaven_world.gd` exports class `GreyhavenWorld`. Instantiate and add as a child, then call `room = world.build(self)`. The returned Dictionary contains agreed `bounds`, current `solid` collision rectangles/circles, and optional active `braziers` for fire effects. `world.hub_points` contains Vector3 service interaction positions. `world.set_liberated(true/false)` toggles the siege art, collision additions, fire presentation, and shared window materials. `world.set_quality(0..2)` controls vegetation range and directional shadow distance. All imported GLB meshes have named surface slots and actual normals, tangents, UVs, and color vertices. Material maps are reused from one cache; no per-building dynamic lighting explosion. Terrain is physical-flat for existing movement code, but its microdetail comes from texture/normal material. Grass, fern, source stones, twigs and leafless trees are MultiMesh-instanced in 24m spatial buckets.

All original meshes are never modified in place; native exports are decimated versions using Blender 4.3.2. Detailed source remains recoverable in the owner's previous Greyhaven Packet 017 Rebuild Source archive. To regenerate, use the exact source archive and original source code modules `lane.py`, `lane_more.py`, `props3.py`, `tavern.py`, `village.py`, and `village_plan.py` alongside the supplied exporter. Place the archive's `textures/` and the source `game/t` tiles into its expected directories, including the project's previously existing `crypt/art/crack.webp` and `crack_n.webp`. It writes `out/` next to the source folder. The original owner reference image is not redistributed or embedded.

## Verification

- CPU Blender 4.3.2 actual geometry conversion and sample rendered evidence.
- `python tools/greyhaven/validate_glbs.py crypt/art/greyhaven` checks binary GLB structure, triangle indices, named PBR materials, complete vertex attributes, collision clearance (all seven encounter centers >6 m), service positions, and exact manifest asset inventory.
- `godot --headless --path crypt --import` with Godot 4.7.2.
- `godot --headless --path crypt --check-only --script res://scripts/greyhaven_world.gd`.
- `godot --headless --path crypt --script res://tests/greyhaven_visual_smoke.gd` validates instantiation, shared materials, vegetation batches, occupation/liberation/reset, colliders and emissive state.
- CI actual mobile renderer screenshots remain the visual gameplay gate; headless resource tests do not demonstrate Vulkan/Metal shading, 60 FPS, shader compilation or iPad performance. The opening IPA should be side-loaded and tested on the M2 target before visual signoff.

No private approved concept image or unpublished character reference is included in this public repository asset change. The actual approved Ashen Hollow model is handled independently from these environment exports.
