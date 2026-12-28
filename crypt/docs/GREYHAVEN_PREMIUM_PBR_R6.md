# Greyhaven texture-only R6 review

This branch is a **review candidate**, not owner-approved art or an iPad performance result. It compares exact 0.3.4 materials against a higher-quality set while preserving every original GLB, authored vertex tint, camera, layout, collision, light, progression, HUD, and character behavior. The old material path is retained for an identical test via `--pbr-baseline`.

## Why this pass exists

Current 0.3.4 roofing has already-modeled slate/shake pieces with a *complete grid of roof tiles* in their texture; putting a roof photograph on each modeled tile creates a second grid. Original PBR wood also has multiple long plank seams on modeled boards. Ground mixes weakly detailed broad patches, mud relief and uniformly blue-ish stones. More pixels alone cannot fix the wrong material scale/content.

* Slate uses a weathered neutral stone-face scan, rather than another entire shingle roof photo. This is a plausible slate-look material study (source is a natural rock scan, not authenticated slate mineralogy).
* Stone geometry uses coarse but neutral natural stone; actual masonry joints remain geometric. Board, beam, shake and willow share one natural-grain timber material with real cracks rather than simulated extra plank joints. Source vertex tint remains active.
* Paving uses irregular, varied rounded setts with their own coherent normal/roughness; the main street-mask interior remains fully stony instead of blurring every stone with mud. Two non-commensurate dirt repeats blend in spatially varying patches rather than averaging away detail. The photo-derived sparse grass/roots and gravel replace the soft procedural ground with real material structure. Underlying mask remains identical.
* No parallax, tessellation, geometry, extra ground texture sampler, shader loop, light, or draw-call architecture changes. Geometry still has holes and block-like shingle construction; texture changes cannot fix the silhouette. Separate carefully authored roofing geometry, trim, materials/UVs for plaster, art placement, lighting and character work remain necessary for the requested premium look.

## Sources and budget

All six scans are [Poly Haven CC0 1.0](https://polyhaven.com/en/license). `town_r6/PROVENANCE.json` records the exact artists, URLs, original hashes, material transformations, real source physical dimensions, channel packing, runtime hashes and map sizes. Original 2K source downloads were checksum-verified, not upscaled; runtime images remain 1K. Files are converted to sRGB albedo and linear normal/+Y AO/roughness (metal=0). Normals are renormalized after downsampling; full mip chain and Godot high-quality BPTC/ASTC import are set. `tools/greyhaven/pack_premium_pbr.py` reproduces the pack from the recorded source files and API metadata; its offline dependencies are NumPy and Pillow.

15 unique 1K runtime maps (9 shared structure, 6 terrain) are ~20 MiB at ASTC 4×4 / 8 bits per pixel, including mip chains, or ~80 MiB if uncompressed RGBA8. That is the same count as the replaced R4/terrain material families; new timber routing shares maps across 4 slots. Source package addition is ~24.9 MB; existing R3/R4 maps retained for the A/B fallback will add inactive exported storage with `all_resources`. Exact device-effective texture residency, sustained frame rate and thermal behavior require the actual M2 device. This is not a measured iPad memory or FPS result.

## Native R6.1 correction

The first actual 1180×820 Godot Mobile material-lab pair showed promising natural grain/masonry and paving, but raw photo roughness around 0.51 gave slate and wooden shake tiles glossy plastic highlights. R6.1 remaps their original roughness variation into 0.68–0.95 and reduces dielectric specular response, warms slate-face hue, and compresses over-bright isolated dirt grains around a believable mineral soil colour. Same meshes, texture counts, view and lights. No geometry fixes are bundled into this texture pass. The local material-lab fixture renders actual authored tavern, house, well and ground with production material routing and fixed game camera; it omits the rest of town and actors/HUD.

## Validation

`python tools/greyhaven/validate_premium_pbr.py crypt/art/greyhaven` verifies all source runtime hashes and import settings; `validate_town.py` unchanged verifies both layout/collision states. Run Godot 4.7.2 with `--headless --path crypt --script res://tests/greyhaven_premium_pbr_smoke.gd` (repeat with `-- --pbr-baseline`) and existing `greyhaven_visual_smoke.gd`. Native review uses `--rendering-method mobile --rendering-driver vulkan --resolution 1180x820 --fixed-fps 60 --audio-driver Dummy --script res://tests/greyhaven_premium_pbr_review.gd -- --out=<dir>` and optional `--pbr-baseline`, same exact main scene, camera and landmarks. Capture results should be reviewed visually before integration. Linux CPU/Vulkan evidence is not physical iPad evidence.
