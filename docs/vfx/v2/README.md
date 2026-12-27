# VFX 2.0 — implementation-ready source prototype
Start here, then read SHADER_INTEGRATION.md and EFFECT_RECIPES.md. This is an additive upgrade to the existing vfx-framework-review branch, not a replacement of approved gameplay. The branch snapshot does not contain a .uproject; Claude must locate the actual UE5.9 project before integrating. Do not implement the effects in the legacy JavaScript/Godot prototype.

## Generate source art
From the repository root:
    python -m pip install numpy Pillow
    python docs/vfx/v2/generate_vfx_sources.py --out VFXSource/v2 --size 512
This produces 12 original PNG source masks/packed atlases plus a manifest. These are procedural v2 alternatives, not the previous v1.2 ZIP or final cooked assets. At 512 the animation tiles are 128px including gutters; use 1024 for close-up prototypes only after profiling. Earth/Lightning atlas frames intentionally remain static; their apparent motion must be authored in Niagara. All other atlas loops are periodic. Import linear data (sRGB off), inspect compression and texture samples. No binary upload or native .uasset is claimed.

## Integration
Validate source generation, then build one playable vertical slice in the real UE5.9 project: one cast/travel/impact per school using existing approved abilities, one defensive effect, one boss tell. Do not change gameplay timing, hitboxes, costs or damage. Use the Vessel identity and five schools Fire, Blood, Earth, Lightning, Celestial only. For reactions and Convergences use approved names in existing handoff; do not infer trigger rules. Use existing gameplay events as authority.

## Deliverables
Claude: run generator, inspect masks at target camera, wire material functions and Niagara systems, compile shaders and game, capture actual combat, compare against baseline and profile. Record source art licenses (original procedural), asset paths, engine version, test results and exact blockers. Do not merge main automatically.
