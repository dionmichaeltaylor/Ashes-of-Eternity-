# VFX Material Architecture and School Recipes

Target Unreal Engine 5.9. These are implementation recipes, not finished compiled material assets.

## Master material architecture

Create reusable masters:
- `M_AOE_FX_Unlit_Additive`: bright energy cores, controlled emissive elements.
- `M_AOE_FX_Unlit_Translucent`: smoke, soft energy, translucent layers; carefully manage overdraw.
- `M_AOE_FX_Masked`: cutout shapes, decals/cards, crisp silhouettes.
- `M_AOE_FX_SurfaceResponse`: ground scorch, cracks, impact residue and material response.
- `M_AOE_FX_Ribbon`: trails, tendrils and directional filaments.

Shared scalar/vector parameters: `FX_Intensity`, `FX_Opacity`, `FX_Fade`, `FX_Tint`, `FX_EmissiveStrength`, `FX_UVSpeed`, `FX_DistortionStrength`, `FX_NoiseScale`, optional deterministic `FX_Seed`. Use Material Instances for school variants. Avoid duplicating graph logic.

## Fire — turbulent convection
Use `T_AOE_Fire_TurbulentMask_01` and `T_AOE_Noise_Cloud_01`. Distort UVs with slowly evolving noise; use the turbulent mask to shape a rising, broken flame silhouette. Drive a restrained emissive gradient from deep ember through orange to a small white-hot centre. Add heat distortion only as a subtle secondary layer. Smoke and embers belong in Niagara, not baked into the flame material. Avoid a flat orange additive blob.

## Blood — viscous organic energy
Use `T_AOE_Blood_ViscousTendrils_01`. Preserve connected tendril shapes and uneven thickness. Animate a slow pull/pulse rather than flame-like upward turbulence. Use dark oxblood body, deep crimson edge and sparse wet highlights. Keep opacity and silhouette legible against varied environments. Avoid gore clutter and avoid using the fire material with a red tint.

## Earth — fracture and strata
Use `T_AOE_Earth_FractureNetwork_01` and the shared noise mask. Use the fracture network as a masked crack/edge map; add restrained emissive or dust-lit crack accents only where magical energy is intended. Pair with opaque/ masked stone geometry and Niagara grit. Material should communicate weight and broken strata, not a glowing energy puddle.

## Lightning — branching filament
Use `T_AOE_Lightning_BranchFilament_01`. Use the mask for sharp branching opacity/emissive control on ribbons or cards. Animate fast directional UV motion and brief intensity pulses; use Niagara for path variation and short after-arcs. Blue-white core, minimal halo. Avoid continuous noisy electric fog.

## Celestial — radial lattice
Use `T_AOE_Celestial_RadialLattice_01`. Animate slow alignment, rotation and radial reveal; combine with thin masked geometry and controlled emissive lines. Palette ivory/gold/pale blue with restrained violet. Symbols and glyphs must be original. Avoid generic runic circles or excessive decorative rings.

## Shared utility masks
- `T_AOE_Impact_RadialFalloff_01`: impact opacity/intensity envelope, radial fades.
- `T_AOE_Noise_Cloud_01`: distortion, breakup and soft secondary detail.

## Authoring and validation
Import data masks with sRGB disabled unless a specific colour workflow requires otherwise. Confirm compression and mip behaviour in-engine. Keep master graphs readable and parameterized. Validate blend mode, depth sorting, translucency cost, emissive exposure and overdraw. Test at gameplay zoom and in motion. Record any compromises and measured performance.
