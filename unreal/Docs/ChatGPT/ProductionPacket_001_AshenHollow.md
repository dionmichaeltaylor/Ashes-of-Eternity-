# Production Packet 001 — Ashen Hollow Reference + First In-Game Enemy

**Owner:** Claude (implementation and PC validation)  
**Design / review:** ChatGPT  
**Base branch:** `unreal/phase-1`  
**Design branch:** `chatgpt/ashen-hollow-design-review`  
**Priority:** First production task  
**Status:** Design packet ready; generated visual reference is in the accompanying ChatGPT conversation, not committed to this public repository.

## Read first

1. `unreal/Docs/REVIEW.md`
2. `unreal/Docs/AshenHollow.md`
3. `unreal/Docs/ChatGPT/AshenHollow_Design.md`
4. `unreal/Docs/ChatGPT/AshenHollow_FightSheet.md`

The current `REVIEW.md` says the creature sculpt is in progress, the game mesh / baked maps / LODs / materials / animation / collision / AI / in-game approval are not complete, and the current C++ enemy behaviour has not yet been tested with a body.

## Goal

Create one consistent Ashen Hollow creature asset and integrate it as the first real enemy body in the existing fixed-isometric Greyhaven lane. Do not expand the map, change the camera, or build a new encounter area.

The target design is the **second concept sheet** described in `AshenHollow.md`: approximately 2.1 m tall, bone crown and cowl, faint violet eyes. Do not revert to the first concept's cloth hood and white eyes.

## Reference sheet

Use the accompanying generated sheet as a **shape / material direction reference only**, not as final approved canon or a production mesh. It depicts one creature in front, side and back views with head, hands, torso and feet close-ups. The sheet contains a decorative lore caption; do not treat that caption as canon. In particular, do not add a Reliquary-origin explanation unless found in approved source material.

Design priorities:
- Believable human-derived anatomy with deliberate, coherent distortion.
- Tall, forward-hunched silhouette; long arms; narrow, wasted frame.
- Uneven fused bone crown, not a metal crown or random spike cluster.
- Soot-dark layered cowl and torn medieval cloth.
- Weathered ash-grey, heat-desiccated, stone-like skin.
- Restrained, faint violet eyes.
- Natural attachment and believable material transitions.
- No gratuitous blood, exposed bones, extra limbs, horns, spikes, glowing lava channels or unrelated mutations.
- Strong read at the actual isometric gameplay distance.

## Implementation scope

### A. Asset preparation
1. Inspect the current `Tools/Creatures/hollow.py` and the latest sculpt before changing anything.
2. Preserve the owner's source and concept files. Do not add Fab / Epic / Quixel source content to Git.
3. Finish one high-quality source sculpt with consistent front / side / rear proportions.
4. Produce a game-ready mesh, baked maps and practical LODs.
5. Use separate material instances for skin, cloth and bone where the existing asset pipeline supports it.
6. Keep the mesh rig-compatible with the existing enemy skeleton / animation approach. Do not invent a new rig until checking available husk recordings and current import tooling.

### B. Integration
1. Integrate the creature into the existing `AOEEnemy` path and current Greyhaven lane only.
2. Keep existing movement and animation code ownership boundaries in `REVIEW.md`.
3. Use the existing C++ pose path unless a Blueprint subclass of the current `AOEAnimInstance` is needed as an editable asset. Do not replace the animation architecture.
4. Add collision appropriate to the body and attack reach; avoid oversized capsule collisions.
5. Create a single enemy instance for validation. Do not populate the village with placeholders.

### C. Animation minimum
Use existing older husk recordings where they fit:
- Idle: slow breathing / restrained head and shoulder movement.
- Stalk: deliberate, weighted walk.
- Attack: clear anticipation and committed movement.
- Hit: localized reaction without foot skating.
- Death: believable loss of balance and grounded fall.

Do not claim an animation is integrated until it is visible in a running Unreal build.

## Acceptance checks

### Visual
- [ ] One creature only; same design in front / side / back and close-up references.
- [ ] Crown, cowl, eye colour, cloth tears and bone growth positions remain consistent.
- [ ] Skin reads as weathered / heat-desiccated rather than orange, smooth or glossy.
- [ ] No floating, intersecting or implausibly attached geometry.
- [ ] Silhouette reads clearly at the fixed isometric camera distance.
- [ ] Owner can approve or reject the in-game lighting result.

### Technical
- [ ] Asset imports through the existing project pipeline.
- [ ] No Epic / Fab / Quixel source files added to the public repository.
- [ ] LODs and material instances are present and assigned.
- [ ] Collision does not snag on ordinary lane geometry.
- [ ] Creature uses existing enemy architecture and does not change player movement / camera.
- [ ] Build succeeds on owner's PC.
- [ ] Runtime footage shows idle, stalk, attack, hit and death in the actual game.

### Evidence
Provide:
1. Commit hash and branch.
2. Build result and exact Unreal version.
3. In-game front / side / rear captures where possible.
4. A 10–20 second gameplay capture showing all available states.
5. Any missing animation or known issue.
6. Performance measurement with one creature in the lane.
7. Explicit label for each item: **built and run**, **built but not run**, or **not tested**.

## Do not do

- Do not create a cinematic instead of an in-game creature.
- Do not expand Greyhaven or alter the fixed isometric camera.
- Do not rewrite movement, `AOEAnimInstance`, `AOEMoveLibrary`, or `AOEStaffComponent`.
- Do not modify Claude-owned files from the review ownership table without coordination.
- Do not add new lore or state a cause / faction / origin for the creature without source evidence.
- Do not build a boss, dungeon, new map or multiple enemy variants in this task.

## Next packet

After the Ashen Hollow is visible and approved in the running game, ChatGPT prepares Packet 002 for the Vessel's starting rags (no armour). Then we move to the remaining fight integration and broader enemy tuning.
