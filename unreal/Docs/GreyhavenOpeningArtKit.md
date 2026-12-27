# Greyhaven & Opening Mission — asset production handoff
Owner approved source kit. Install from unreal/Tools/Art/GreyhavenOpeningKit/README.md on unreal/phase-1. Verify local checkout and existing Opening.md / story progression first. Preserve the current mission, geography, gameplay, camera and narrative. No new story beats or level redesign inferred from this pack.

## Greyhaven
Architecture: weathered ashlar, irregular cobble, aged timber, lime plaster, shingles, iron and canvas. Separate materials by real construction; use trim, bevels and authored wear, not blanket noise. Props: barrels, crates, benches, stalls, carts, signs, fencing, doors. Use intentional activity clusters, believable occupation and environmental storytelling. Add goods, baskets, sacks, tools and firewood using existing approved meshes or newly authored assets; these are not included as finished meshes.

## Opening
Compacted earth, wheel-rut mud, dry grass and localized scorch as appropriate to approved scene. Reuse route props, maintain readable paths and encounter telegraphs. Use approved map dressing, atmosphere and VFX, no invented barricade or fire event. Read existing opening implementation before selecting any assets.

## State and safety
Residents and normal civilian services/routines are unavailable while town is under attack. Suspend ambient activity and restore only when authoritative story/world state confirms safety; no inferred restoration from random kills. Reuse existing siege, story, ambience and world-state systems. Do not create new casualties or persistent consequences.

## Integration
Stage under separate project paths; preserve existing approved meshes/materials, import settings, animations and references. Do not rerun setup_project with replace_existing enabled on approved assets. Compare each new prototype against current mesh; retain existing asset if better. Fix UV, seam, pivot, shading, collision, texture and material issues; review at actual gameplay zoom. Generate/import no automatic production changes. Test matched before/after Greyhaven safe/attack and opening mission traversal, material/lighting, navigation, animation, crowd and combat performance. 1080p/60 FPS is target on GTX 1660 Ti, not a guarantee. Record source provenance, exact paths, build, visual evidence, frame times and blockers. No main merge.

## Boundaries
No native Unreal assets or finished character/creature meshes in this commit. Original downloadable ZIP is separate; this source edition regenerates the intended 44 maps, includes eight static prop prototypes and audit/export scripts. Source scripts need local execution and validation; do not claim installed until confirmed.
