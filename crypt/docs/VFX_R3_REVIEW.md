# Greyhaven VFX R3 — isolated native polish proposal

Base: 0.3.1 exact integrated commit `7f4c06849ec2419b2e7a80a34f2c6c54d29cd5f3`. This branch is for comparison only; no publication, IPA rebuilding or mutation of main, opening or Unreal branches. Keep 0.3.1 safe until an actual native render and owner review demonstrate improvement.

## Fire
The prior emissive projectile orb and flat additive streak are replaced by a shared alpha-composited flame-body material: a compressed ivory/amber head, lower-luminance turbulent orange perimeter and broken trailing tongues. The original noise texture is reused; no external source assets. The body is one quad per live projectile (replacing the prior sphere), explicitly aligned to actual travel in the fixed isometric camera. Actual projectile/impact remain the existing gameplay events.

Visual anticipation follows the currently queued Fire cast or held charge and disappears on cancellation or death; does not imply extra hits. Controlled supplementary contact lobes use one material, a 24-mesh pool, and authored decay. Medium/High add tiny pooled embers; High adds a small smoke wake on just one lane. Contact light pulse lowered, not enlarged. Reduced detail keeps the core and tells readable.

## Blood
Previously flat translucent pinwheel ribbons are replaced by a single **opaque** native ArrayMesh surface of six-sided tubular sections, smooth radial normals, tapered endpoints and mild surface irregularity. No additive blends, red point light or emission. Lit deep crimson fluid material has a higher specular and roughness variation, under real scene lighting. The spear lathe has more defined volume; a shared low-poly tear mesh replaces spherical cosmetic droplets and aligns to actual ballistic velocity. Existing 48-droplet cap, gore-off two-secondary limit and separate injury gore remain.

The charged burst emits unequal curved fluid tendrils with small branching cords, unfolding within 0.095s and thinning/retracting on existing cosmetic lifetime. Geometry clips against the actual outdoor obstacles rather than faking collision. One bounded 48-ribbon visual surface; packed attribute buffers allocated once per frame. All damage, radius, cost, floor, pose timing, cooldown and target-authority rules unchanged.

## Acceptance and diagnostics
- No change to native Fire/Blood gameplay coefficients or any other discipline mechanic.
- Run legacy `blood_magic_smoke`, `combat_presentation_smoke`, `greyhaven_playthrough` and added `vfx_r3_smoke` on pinned 4.7.2.
- Use original 0.3.1 `--shots=... --part=greyhaven` native renderer route for matched comparison. New diagnostic script `res://tests/vfx_review_r3.gd` captures representative stages through real touch input, staff pose release and actual Godot Mobile/Vulkan render at 1180x820. No painted overlay, no postprocessed game image substituted.
- Both original baseline snapshots and R3 evidence must be assessed visually, using the actual isometric distance. If a change reads less clearly or obscures enemies, retain the older implementation.
- Cloud Mesa renderer evidence is not a physical iPad Metal performance result. On-device quality and owner approval remain separate acceptance gates.

This material revision is not the final five-school VFX art bible. No claim of finished premium quality; remaining effect families and spell balance intentionally unchanged.

## Local verification receipt
Godot 4.8 headless local import/parser checks passed. Legacy Blood (16 assertions), combat presentation (50 assertions), new R3 VFX smoke (15 assertions), and actual full native pilot Greyhaven playthrough (72/72 hostiles; stage 6; 62 simulated seconds) passed. Final geometry/seed-only refinements were rechecked by the R3 smoke. The isolated pinned 4.7.2 rendered CI remains the production visual comparison gate.
