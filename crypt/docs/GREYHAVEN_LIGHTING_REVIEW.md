# Greyhaven — reversible Mobile lighting review

Exact base runtime: a31dd46c4706a70bf5f5ff39981881868759d2f7 (same gameplay/art runtime as 6b518bcb3ac0af33c0b600397e219a6638034e56). The review does not alter geometry, textures, collision, camera, stage, enemy, quest, control, UI, or iPad render configuration. `--lighting-baseline` restores the exact retained R9.1 profile. Existing older art baseline switches still function.

## An inexpensive light hierarchy

- One existing shadow-casting directional light only. Cooler key, slightly more elevated angle and restrained softer shadow filter; no extra directional fill.
- Desaturated blue-gray ambient energy .62 occupied / .65 liberated (from .40/.37). Direct moon key 1.19 / 1.08 (from 1.37/1.25). Avoid pitch-black roofs and alley shadow; energy is adjusted, not a new probe or indirect bake.
- Same four authored landmark lamps and existing authored sconces. No additional OmniLights, no local shadows; bounded existing radii, warmer color, only modest energy boost. Occupation fire and player/ability lighting untouched. Restored sconces remain off in occupation.
- Pinned Godot 4.7.2 actually reports `Environment.TONE_MAPPER_ACES == 3`; same prior exposure 1.12, white 5.0, ACES mapped highlights. Subtle high-threshold glow (1.75), bloom zero, no global overlay/vignette affecting HUD. Low depth/height haze; occupied density .0050, liberated .0037; restrained height density .018, height .25 m.
- Existing source scans and authored UV/masks unchanged. Existing footprint packed blue channel shadows the immediate foundations; its attenuation moves from .18 to .27. No new texture sample, transparent decal, shader pass, or geometry. Actual scan roughness and normal maps continue to create localized dampness, moss/grime and stone grain; scan AO remains active.

## Physical indirect light: what is possible and what is not

Official Godot 4.7 renderer table:
https://docs.godotengine.org/en/4.7/tutorials/rendering/renderers.html

Mobile supports LightmapGI, environment fog, tone mapping, glow and decals. It does not support SSAO, SSIL, SDFGI, SSR or volumetric fog. None of those unsupported features are enabled. Existing source ambient occlusion and actual footprint contact are not a claim of SSAO or true indirect light.

Static source audit examined 53 Greyhaven GLBs / 391 mesh primitives: only 6 primitives have TEXCOORD_1, all from two tree assets. Actual building surfaces lack authored lightmap UV2. Baking a mixed-phase scene would also permanently darken removed boards, occupation blockers, dynamic fires and camera-cutaway structures. A true lightmap pass requires nonoverlapping authored lightmap UVs, phase-safe source geometry, controlled static emissive/recovery contributions, deliberate hidden-versus-visible instance strategy, baking an isolated phase, then exact performance and visual validation. Do not turn on a global baked indirect solution without that gate. Environment sky fill remains the accurate reversible fallback for this profile.

## Reproduce

`godot --headless --path crypt -s res://tests/greyhaven_lighting_smoke.gd`, and again with `-- --lighting-baseline`.
`godot --path crypt --resolution 1180x820 --fixed-fps 60 --audio-driver Dummy -s res://tests/greyhaven_lighting_review.gd -- --out=/absolute/candidate`.
Run identical command with `--lighting-baseline` and different output folder for prior lighting. Real game entry point, same fixed camera and point coordinates. Verify physical iPad profiling separately; software Vulkan is native engine visual proof but not a mobile hardware benchmark.

## Actual verified gates

Clean full import on pinned engine exited 0 with no script parse errors. Candidate and exact previous profile each passed 74 actual scene assertions; 14 local unshadowed lights (same count both profiles), 27/569 placed structure surfaces with UV2 (not a certification of valid lightmap charting), same 121/116 phase colliders. R9.1 cutaway/smithy passed 1,925 assertions, ground art passed 25 checks, live smoke passed 425 checks and 72 actual pooled defeats, recovery passed all 99 checks, real attack-driven campaign completed 72/72 at stage 6 in 73.27 s simulated time.

## Exact renderer-source check (for optional future AO)

https://github.com/godotengine/godot/blob/4.7.2-stable/servers/rendering/renderer_rd/forward_mobile/render_forward_mobile.cpp

The pinned Mobile implementation uses packed A2B10G10R10 color target by default and does not permit storage usage on its render buffers (lines 459–468). Desktop sample compositor image writes cannot simply be transplanted. Mobile post-opaque compositor callback is explicitly rejected, and resolved depth for compositor callbacks with MSAA is explicitly not supported (lines 887–910). Current project uses MSAA=1 (2x); do not disable it merely to claim AO support. Pre-transparent/post-transparent callbacks also split mobile subpasses and add memory traffic. In contrast, the established spatial shader depth texture read path performs a supported explicit copy/resolve fallback (lines 1346–1353). A depth-only raster contact experiment can be tested separately with fixed-camera opaque geometry; it has no normal/roughness buffer, is not physical AO, can darken light and cause silhouette halos, and requires GPU capture and iPad profiling before any promotion. No experimental extra pass is enabled here.
