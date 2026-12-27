# Shader and material integration

Use the source include-style HLSL as a reference for UE Custom nodes; paste individual function bodies or integrate via a correctly configured shader include directory in the active UE project. Do not assume include mappings or external .ush paths are already configured. Compile all target permutations; no engine validation has yet occurred.

Atlas UV: pass local UV, frame index, atlas pixel size. Tile border is two pixels per side. Sample linear RGB with sRGB disabled. For first-pass sprite sheets use clamped sampling and no mips if bleed is visible; compare with purpose-built isolated mip chains before finalizing. Never rely on additive alpha alone for dark Blood or Earth: use translucent/masked or mesh material with physically grounded body. Use a separate small additive core for bright accents.

Parameters: preserve FX_Intensity, FX_Opacity, FX_Fade, FX_Tint, FX_EmissiveStrength, FX_UVSpeed, FX_DistortionStrength, FX_NoiseScale, FX_Seed. Additional visual-only phase/age and frame interpolation parameters may be added under project conventions. Material instance and particle attributes must agree.

Use two-frame interpolation for looping packed textures. For Lightning, skip interpolation and use short flicker pulses plus Niagara ribbons with a deterministic seeded path. For Earth, use static fracture atlas and mesh displacement/ballistic fragments. Fire uses moving core and independently rising smoke; Blood uses dark core and restrained wet edge; Celestial uses thin lines and measured rotation. Avoid expensive per-pixel noise stacks and full-screen distortion.

Render gate: review in tone-mapped gameplay camera, against dark/bright surfaces, and at low quality. Keep gameplay telegraphs on independent, unambiguous visual layers. Never make collision timing dependent on shader age.
