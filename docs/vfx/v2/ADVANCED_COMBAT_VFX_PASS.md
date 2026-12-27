# Advanced combat VFX pass — proposed production tasks
Owner approved advancing beyond basic spell particles. Implement only presentation hooks supported by existing authoritative gameplay; do not add damage, status effects, dismemberment mechanics or collision changes without approval.

- Fire: layered contact scorch, ember shedding, localized smouldering and optional burn visual driven by existing status lifetime. Fade/recycle; never imply damage that is not occurring.
- Blood: dark viscous impact droplets with directional velocity, wet-to-dry roughness transition and bounded terrain decals. Surface projection/normal and decal lifetime must be correct.
- Earth: normal-oriented ground fracture, angular stone meshes and dust settling; cosmetic only. Respect existing navigation and collisions.
- Lightning: seeded directional branches, brief localized flash, surface sparks and after-arcs; avoid full-screen flashing. Provide reduced-flash option where practical.
- Celestial: geometrical alignment, restrained local light, radial collapse and sparse residue; original glyphs only.
- Enemy hit/death: directional impact using existing damage events; blood, ash, dust or spectral residue by material/species. Optional stylized dismemberment presentation only if existing approved gameplay and rig/asset support it; otherwise defer. No changes to hit logic.
- Dynamic illumination: short local light accent on hero effects only when budget supports it; no shadow-casting particle light by default. Disable on low tier and cap concurrent lights; validate exposure and readability.
- Impacts: separate initial readable contact, secondary material response and bounded aftermath. Prioritize telegraphs independently of decoration.

Claude: integrate with VFX 2.0 and existing gameplay, verify actual UE project. Build matched baseline/after captures, measure crowded combat, test pooling/reset, expiry, destruction, level transition and low-quality fallback. No native Unreal assets are provided by this document; actual authoring and profiling required.
