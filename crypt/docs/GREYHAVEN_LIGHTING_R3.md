# Greyhaven R3 – damp gray, localized contrast review

Base: exact held R2 source `1d89746d92b1eb4f2110cb4a5d67198f77ce7033`.
This is an isolated reversible visual candidate, not a release or device performance claim.

- Preserve R2 AgX/exposure, roof readability and existing one directional shadow/
  fourteen unshadowed practicals; the R3 key is near-neutral (.90,.91,.92),
  retaining amber light only where actual lamps illuminate. No global grade.
- Correct the *local stone* palette in linear RGB toward damp/cool-gray,
  correcting R2's dry beige. Reuse the existing broad macro and fine noise
  samples (no new texture fetches) for small regional albedo/roughness variation.
  All scan textures, stone joints, procedural masks, and geometry are unchanged.
- Darken exposed earth materially, keep ground's original green edges, and
  preserve height-aware ragged street boundaries. No postprocessing blur,
  arbitrary geometry, opacity, displacement, or new shader passes.
- Existing albedo-weighted outdoor body fill receives one bounded diffuse
  directional term on R3 only. No additive glow/outline, new samplers, or VFX
  or changed attack/character logic. R2's fill is exact at parameter 1,
  earlier reviews and indoor crypt remain 0.
- Original inputs, collision, phase, camera, rendering method, 2x MSAA and
  authored textures retained. Review-only default here is R3; flags
  `--lighting-r2`, `--lighting-r1`, `--lighting-baseline` restore prior profiles.

Desired ROI (manual visual approval still required): a tavern road median
roughly 90–100 luminance with B-R only +2 to +8, roof readability near R2,
darker soil vs R2. R3 remains review-only even if tests pass. Compare actual
same-camera rendered shots against earlier archived originals, not concept art.

Pinned engine 4.7.2. Run the existing lighting smoke script four ways, then
targeted cutaway, ground, gameplay, recovery and actual combat playthrough
gates. Native same camera harness:
`godot --path crypt --rendering-method mobile --rendering-driver vulkan --resolution 1180x820 --fixed-fps 60 --audio-driver Dummy -s res://tests/greyhaven_lighting_review.gd -- --out=/absolute/r3`.
