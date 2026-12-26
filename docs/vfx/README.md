# Ashes of Eternity — VFX Production Packs

**Target:** Unreal Engine 5.9, C++, Niagara, Material Editor/HLSL. Unreal 5.9 is authoritative; older references to Godot in repository documentation are stale and must be verified against the actual project before being changed.

This folder contains the VFX production direction, original procedural source textures, material recipes, implementation sequence, and validation gates. These are source/design assets—not completed Unreal `.uasset` systems.

## Canon and boundaries
- Protagonist: the Vessel. Void Knight is not the canonical protagonist identity.
- Schools: Fire, Blood, Earth, Lightning, Celestial. There is no Water school.
- Named reactions: Sanguine Ignition, Molten Rupture, Plasma Ignition, Solar Combustion, Graveheart, Hematic Conduction, Eclipse of Life, Storm Ground, Astral Citadel, Astral Discharge.
- Convergences: World's End, Eclipse of Ruin, Throne of Storms.
- Do not invent spell names, spell mappings, costs, damage, cooldowns, triggers, or gameplay rules. Use neutral IDs/TBD until authoritative data is supplied.
- Aether: defensive reward cooldowns are dodge 2s, block 1.5s, interrupt 3s; repeated identical attack rewards within 5s are 100%, 75%, 50%, then 25%; Convergence unlock threshold is 110 maximum Aether from progression and equipment combined.
- Original or properly licensed assets only. Other games may inform high-level craft/readability, never recognizable copying.

## Art direction
Grounded spectacle: physical foundation (smoke, dust, debris, sparks, surface response) plus a controlled supernatural accent. One dominant read, one supporting layer, restrained detail. Judge every effect at the actual isometric gameplay camera and during motion—not only in close-up.

### School visual grammar
- **Fire:** turbulent tongues/crescents/expanding fronts; convection, emissive core, heat distortion, smoke, char, embers; amber/orange/coal with sparing white-hot accents.
- **Blood:** viscous tendrils, droplets, hooks, ritual forms; pull, pulse, suspension; oxblood, deep crimson, near-black. Must not read as recoloured fire.
- **Earth:** angular slabs, wedges, fractured rings, chunks; heavy lift, ballistic debris, settling; strata, grit, dust, slate, umber.
- **Lightning:** branching paths and snapping filaments; rapid directional propagation and brief after-arcs; blue-white core with restrained glow.
- **Celestial:** original radial geometry, rings, lattices and halos; measured orbit/alignment/expansion/implosion; ivory, gold, pale blue, restrained violet. Use original symbols only.

## Source texture pack
See `Content/VFX/SourceTextures/` in this repository for the five school masks and shared utility masks:
- `T_AOE_Fire_TurbulentMask_01.png`
- `T_AOE_Blood_ViscousTendrils_01.png`
- `T_AOE_Earth_FractureNetwork_01.png`
- `T_AOE_Lightning_BranchFilament_01.png`
- `T_AOE_Celestial_RadialLattice_01.png`
- `T_AOE_Impact_RadialFalloff_01.png`
- `T_AOE_Noise_Cloud_01.png`

Import as grayscale masks; inspect compression, sRGB (normally off for data masks), mipmaps, filtering, and texture group per use.

## Claude implementation order
1. Inspect the actual UE 5.9 project, modules, naming conventions, existing gameplay/VFX code, and content structure. Do not assume the repo root is the project root.
2. Import source masks and create the master materials below.
3. Create school-specific material instances; compile and inspect in-engine.
4. Build reusable Niagara emitters/modules and effect recipes, with scalable quality tiers.
5. Integrate via data-driven event IDs and the project's existing gameplay architecture. Preserve all existing mechanics.
6. Validate at gameplay camera distance, capture before/after screenshots, profile GPU/CPU, and report what is actually complete.

## Material masters
- `M_AOE_FX_Unlit_Additive`
- `M_AOE_FX_Unlit_Translucent`
- `M_AOE_FX_Masked`
- `M_AOE_FX_SurfaceResponse`
- `M_AOE_FX_Ribbon`

Shared parameters: `FX_Intensity`, `FX_Opacity`, `FX_Fade`, `FX_Tint`, `FX_EmissiveStrength`, `FX_UVSpeed`, `FX_DistortionStrength`, `FX_NoiseScale`, optional `FX_Seed`. Keep parameter names stable across compatible masters.

## Acceptance gates
- Correct school identity and distinct material behaviour.
- Readable silhouette and timing at isometric zoom; no excessive bloom or screen-filling noise.
- Clean spawn, loop, impact, fade and teardown; no persistent orphan particles.
- LOD/scalability, culling, pooling where appropriate, bounded GPU overdraw and CPU cost.
- Test on representative hardware and report measured results; do not claim 60 FPS without a measured build.
- All assets are original or appropriately licensed.
