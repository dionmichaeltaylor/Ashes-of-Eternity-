# Production Packet 017 — Greyhaven Tavern Square and Dense Village Layout

**Priority:** High — accepted visual / spatial direction  
**Project:** Ashes of Eternity  
**Target:** Unreal Engine 5.9, existing C++ project  
**Implementation owner:** Claude on the owner's PC  
**Design / review owner:** ChatGPT  
**Implementation branch:** `unreal/phase-1`

## 1. Design intent

Establish Greyhaven as a dense, atmospheric medieval settlement whose **main tavern and its square form the geographic, visual and social centre** of the permanent hub.

The owner's supplied aerial image is the primary visual reference for:
- Dense, irregular timber-and-stone building clusters.
- Steep, overlapping slate / shingle roof silhouettes and varied building heights.
- Narrow cobbled lanes opening into occasional courtyards and a larger central public square.
- Cool blue-grey night / dusk atmosphere contrasted with warm amber windows, lanterns and forge light.
- Chimney smoke, subtle mist, stone paving, low walls, small bridges / water edges where already supported by the current map.
- A lived-in settlement rather than a neat, symmetrical collection of isolated buildings.

Use the image as a **mood, density, material and composition reference**, not as a literal map to copy. Greyhaven must retain its own identity and fit the existing game footprint.

## 2. Non-negotiable project constraints

- Preserve the permanent isometric camera and existing map bounds. This packet does not authorize expanding the level.
- Inspect the current Greyhaven blockout, camera framing, collision, paths and available assets before proposing placements.
- Adapt the layout to the existing footprint. If the reference density cannot fit without expanding the map, prioritize the central tavern square, legible routes and strong silhouettes; do not enlarge the level.
- Do not replace, rebuild or move existing gameplay-critical areas without reporting the impact and obtaining owner approval.
- Do not add Epic / Fab / Quixel content to the public repository.
- Do not invent lore, named NPCs, factions, quests, signage text or story explanations.
- Keep the realistic gothic dark-fantasy direction. Avoid cartoon proportions, generic bright fantasy styling or a Diablo imitation.
- Preserve readable combat and traversal sightlines. Avoid tall props that cause excessive isometric camera cutaway.
- Extend existing environment / world systems; do not create duplicate systems.

## 3. Spatial hierarchy and proposed arrangement

The tavern square is the anchor. Use the following functional relationships as a design guide, not fixed compass coordinates:

### A. Central tavern and public square — highest priority
- Place the main tavern on or directly adjoining the largest central public space available in the current footprint.
- The tavern should be one of Greyhaven's largest and most recognizable buildings: two-storey where practical, strong roof silhouette, warm windows, substantial entrance and a visible chimney.
- Give it an outdoor social frontage: a few tables / benches, lanterns, barrels and restrained clutter.
- The square should have enough clear space for NPC circulation and player combat / interaction movement. Do not fill it with props.
- A communal well or another existing approved landmark may sit off-centre in the square; it must not obstruct the main route.
- The tavern should be identifiable from at least one major approach, but do not force an artificial straight sightline if the current organic layout provides a better reveal.

### B. Merchant and trade frontage
- Position the merchant close enough to the square to be easy to find, but not inside the tavern entrance or in the main circulation lane.
- Use a stall, shopfront or compact trade building with a distinct silhouette and warm practical lighting.
- Keep interaction space clear and make the route between merchant and tavern obvious.

### C. Blacksmith / working quarter
- Place the smithy on a connected side lane near the square, with a forge-facing work area and visible chimney / warm forge glow.
- Keep forge smoke and audio spatially distinct from the tavern.
- Preserve safe separation between the forge, player route and nearby flammable-looking set dressing.

### D. Residential lanes
- Group smaller cottages and homes along narrower branching lanes around the central area.
- Vary footprints, roof directions, heights and setbacks. Avoid a grid or repeated identical house placement.
- Add small domestic details: firewood, rain barrels, patched shutters, modest gardens, baskets and laundry / awnings where suitable.
- Ensure NPC routines can move between homes, square and services without clipping or blocking player routes.

### E. Village edge / arrival threshold
- Preserve the established approach from the field to Greyhaven and the existing entrance / defensive threshold.
- The opening sequence is: the Vessel wakes after passing out in a field, sees / approaches Greyhaven while it is under attack, and must clear the hostile mobs before gaining access to the functioning village hub.
- The route from the approach to the village should lead naturally toward the central square, with the tavern becoming the destination landmark.
- The attacked / threatened state may use damage, barricades, smoke, hostile occupation and subdued activity only where consistent with existing assets and approved opening content.
- Do not invent a new attack cause, enemy faction or lore explanation.

## 4. Street and composition language

- Prefer an organic, slightly irregular street network over a symmetrical radial plan.
- Use a few clear primary routes: arrival threshold to square, square to merchant, square to smithy, and square to residential lanes.
- Secondary alleys can be narrow and atmospheric, but must remain traversable and not create confusing dead ends unless the existing design intentionally uses them.
- Let buildings form enclosure around the tavern square. The square should feel like a protected civic heart, not a huge empty plaza.
- Use small offsets, building-to-building variation and occasional courtyard openings to create layered sightlines.
- Avoid visual noise: cluster clutter intentionally and leave clean movement corridors.
- Check all routes from the permanent camera at gameplay zoom / framing, including camera collision and roof / wall occlusion.

## 5. Threatened and liberated states

The layout must support both states without requiring a second map.

**Threatened state:**
- The village is under attack and access to normal village life is restricted by the actual enemy encounter / objective.
- Use existing approved enemy placement and environmental storytelling.
- Do not expose fully functioning hub services prematurely if the established gameplay condition has not been met.

**Liberated state:**
- The central square and tavern become the obvious social centre.
- Residents can return to visible daily activity and services can operate according to Packets 006, 007 and 016.
- The same buildings and paths remain; the difference is conveyed through NPC presence, service availability, ambience and approved set-dressing changes.
- Do not instantly rebuild the whole village or change the map footprint.

## 6. Implementation workflow

1. Capture / inspect the current level from the permanent gameplay camera and an editor top-down view.
2. Inventory existing buildings, props, paths, landmarks, collision and available environment assets.
3. Produce a proposed annotated top-down blockout over the **existing footprint** before moving major structures. Mark tavern, square, merchant, smithy, residential lanes, arrival threshold and main circulation paths.
4. Report any conflict with existing gameplay-critical placements before making destructive changes.
5. Implement a first-pass layout using existing assets / modular pieces. Prioritize the tavern-square relationship and readable circulation.
6. Add restrained lighting / atmosphere consistent with Packet 013; do not independently introduce a day/night cycle.
7. Validate player traversal, interaction reach, NPC pathing, camera occlusion, collision and performance.
8. Capture fixed-camera overview shots and a continuous player traversal from the field approach / village entrance to the tavern square, if the current level supports the full route.

## 7. Acceptance criteria

1. The tavern and its square read immediately as the centre of Greyhaven.
2. Merchant, smithy, homes and village entrance have clear spatial relationships to the central square.
3. Architecture matches the supplied reference's dense, irregular medieval character without copying it literally.
4. The layout fits the current map bounds and preserves the permanent isometric camera.
5. Main paths are readable and traversable; the square remains usable for NPC activity and player movement.
6. Threatened and liberated states use the same underlying village layout.
7. No unapproved lore, named content, new quest content or new map area is introduced.
8. Build / runtime validation and footage are supplied before claiming completion.

## 8. Required Claude report

- Existing level footprint and relevant assets / systems inspected.
- Annotated top-down proposed layout before major placement changes.
- Files / assets changed and commit SHA.
- Unreal version and build result.
- Traversal, camera, collision, NPC-pathing and performance test results.
- Screenshots / footage from the fixed gameplay camera, including the approach-to-tavern route.
- Known issues, blockers and anything not tested.

**Do not claim this packet is complete until the layout has been run in Unreal and the central tavern square is demonstrated in gameplay footage.**
