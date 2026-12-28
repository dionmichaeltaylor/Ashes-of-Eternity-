# Production Packet 002 — The Vessel: Starting Rags

**Owner:** Claude (implementation and PC validation)  
**Design / review:** ChatGPT  
**Base:** `unreal/phase-1`  
**Status:** Implementation brief; not tested.

## Read first
- `unreal/Docs/REVIEW.md`
- `unreal/Docs/MovementPlan.md`
- `unreal/Docs/ChatGPT/AshenHollow_Design.md`
- `unreal/Docs/ChatGPT/ProductionPacket_001_AshenHollow.md`

## Goal
Give the canonical protagonist, **the Vessel**, a believable starting outfit made from worn rags. The player must not begin in the Void Knight armour. The outfit must work with the existing character skeleton, movement and staff handling, and must be replaceable by later equipment.

## Design
- Poor, practical medieval clothing, not armour and not a fantasy uniform.
- Loose, worn charcoal / brown-grey tunic, coarse linen or wool appearance, irregular repairs, frayed cuffs and hem.
- Plain dark trousers with knee wear and visible repair stitching.
- Simple cloth belt or rope tie; no ornate buckle.
- Optional rough hand / forearm wraps only; no bracers.
- Worn leather ankle boots with simple soles; no greaves or metal toes.
- Muted natural fabric palette, visible weave and varied roughness. Dirt gathers naturally at hems, knees, cuffs and seams.
- Soft shoulder line and unarmoured silhouette. No helmet, armour plates, shield, jewellery or magical glow.
- Keep the Vessel's identity and body proportions; this is an outfit, not a new character design.

## Technical scope
1. Inspect current character mesh, skeleton, material and import pipeline before making changes.
2. Keep body and clothing separate where practical so later equipment can replace clothing slots.
3. Use existing rig and animation assets; do not change movement code or animation ownership.
4. Ensure cloth does not intersect the legs or staff during idle, walk, run, dodge and casting.
5. Prefer restrained skeletal cloth motion or existing project cloth setup. Do not introduce an expensive simulation without profiling.
6. Provide LODs and material instances if the existing pipeline supports them.
7. Do not add Epic / Fab / Quixel source files to the public repository.
8. Do not add the Void Knight armour as a starting item or alter the canonical protagonist identity.

## Acceptance
- [ ] Vessel wears the rags at spawn in the existing Greyhaven test map.
- [ ] No armour or helmet is visible.
- [ ] Outfit fits the current skeleton without broken weights or obvious clipping.
- [ ] Check front, side, back and fixed isometric camera.
- [ ] Check idle, walk, sprint, turn, dodge and staff cast.
- [ ] Staff grip and hand placement remain unchanged.
- [ ] Outfit can be hidden / replaced as a distinct clothing layer or documented as the first equipment slot.
- [ ] Build and run on owner's PC; include capture.
- [ ] Report performance impact and any remaining clipping.

## Evidence required
- Commit hash and branch.
- Build result and Unreal version.
- In-game footage showing idle, walk, sprint, dodge and staff casting.
- Screenshots from front / side / back if available, plus fixed isometric gameplay view.
- Exact status: **built and run**, **built but not run**, or **not tested**.

## Restrictions
No edits to Claude-owned movement files listed in `REVIEW.md`. Do not change the camera or expand the map. No story additions. Do not claim success without a running build.
