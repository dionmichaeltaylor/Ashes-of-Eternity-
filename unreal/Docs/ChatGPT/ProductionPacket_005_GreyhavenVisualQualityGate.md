# Production Packet 005 — Greyhaven Visual Quality Gate

**Priority:** Highest visual-quality gate  
**Type:** Art direction, scene polish and verification  
**Owner:** Claude implements and records on the owner's PC; owner approves the result.  
**Depends on:** Current Greyhaven lane and latest visual-polish work described in `Docs/REVIEW.md` and `Docs/DevLog.md`.

## Goal

Bring the existing Greyhaven lane to a cohesive, approval-ready visual standard before expanding the world or adding more gameplay systems. The owner has explicitly prioritised visual quality over new gameplay features. The camera and map bounds are locked.

This is a focused quality pass on the current lane, not a request to build more village.

## Locked constraints

- Keep the permanent isometric camera exactly as approved: yaw 42, pitch -50, fixed perspective and existing follow/zoom/cutaway behaviour.
- Do not enlarge the map. Current lane is approximately 40 m; keep the existing footprint.
- Do not add another camera, alternate view, cinematic camera or camera rotation.
- Do not add Epic/Fab/Quixel source assets to the public repository. Existing locally installed sample assets may be used only within their licence terms.
- Do not add new lore or story signage.
- Preserve current controls, spell release timing, damage and movement.
- The owner has not yet approved the latest visual-polish pass. A build being technically successful is not visual approval.

## Work order

### 1. Fix known composition defects

- Fix the foreground tree that is cut above the waist and reads as a dark stump. Either correct its placement/height or remove/replace it with an asset that reads intentionally from the fixed camera.
- Join lantern brackets to their posts so they do not look like floating or disconnected pieces.
- Check all major silhouettes against the ground and background. The player and enemies must remain readable without artificial outline effects that contradict the lighting.
- Inspect roofs and walls for awkward cutaway transitions. When a roof opens, the interior must not reveal bare earth in a way that looks like a missing building interior. If interiors are out of scope, use a deliberate dark occlusion/interior treatment rather than pretending a complete room exists.

### 2. Ground, vegetation and material coherence

- Review moss, puddles, mud, leaf litter, cobbles, roots, logs, ferns, brambles and scattered twigs at actual gameplay zoom.
- Remove repeated patterns that become obvious from the fixed camera.
- Avoid excessive scatter that obscures navigation, combat readability or the Vessel's feet.
- Ensure wet surfaces read as wet without every surface becoming glossy.
- Keep material response physically coherent across stone, wood, soil, cloth, metal and blood.
- Check the transition between path, yard and building edges. Avoid obvious hard procedural borders.

### 3. Lighting, atmosphere and readability

- Preserve dusk as the scene's established lighting direction unless the owner asks otherwise.
- Keep mist local and layered; do not blanket the entire scene or erase silhouettes.
- Fire should illuminate nearby surfaces but should not flatten the scene into orange light.
- The player, enemy, interactables and ground hazards must remain readable at the default zoom and the farthest approved zoom.
- Check dark armour against dark ground. Prefer scene lighting/material separation over neon outlines.
- Ensure blood marks remain visible enough to communicate impact while respecting the owner's subdued, realistic palette. Do not add red light flashes or additive Ember glow to blood.

### 4. Ashen Hollow readiness in this scene

Do not place a grey stand-in and call the creature approved. Once a game-ready Ashen Hollow body exists:
- place one in the existing lane;
- inspect its silhouette, bone crown, cowl, violet eyes, skin and cloth under the actual dusk lighting;
- verify it reads as a distinct humanoid creature from gameplay zoom;
- check it does not disappear into the ground or become over-bright;
- keep all anatomy and equipment physically attached and believable.

If the creature is not ready, leave this subsection explicitly blocked and continue with independent lane polish.

### 5. Performance and stability

Run repeatable measurements at 1920x1080 on the owner's GTX 1660 Ti:
- empty lane;
- 12 stand-ins / enemies;
- 24 stand-ins / enemies;
- blood/effects full setting;
- blood/effects reduced setting.

Record average, 99th percentile and worst frame time. Investigate single-frame spikes rather than hiding them in averages. The latest report mentions spikes up to approximately 47 ms with 24 stand-ins; identify whether these are shader compilation, asset streaming, effect preparation or another cause.

Do not sacrifice visual quality based only on one worst-frame sample. Repeat the run and identify repeatable causes.

## Approval capture

Record a fixed, repeatable set of shots through the approved isometric camera:
1. Full lane overview at default zoom.
2. Main path and ground-material close view.
3. Building fronts and roof cutaway.
4. Lanterns and foreground tree.
5. Player idle, walk and sprint.
6. Fire spell impact and nearby lighting.
7. Blood marks on at least earth, stone and wood.
8. Combat readability with 12 and 24 actors if available.

Do not use a free camera or editor-only beauty shot as the approval evidence. The owner should see the scene as the player sees it.

## Acceptance gate

The packet is complete only when:
- the known tree and lantern defects are fixed or explicitly documented with a reason;
- no obvious ground/vegetation repetition distracts at gameplay zoom;
- building cutaways no longer expose unfinished geometry in a visually broken way;
- the Vessel and enemy silhouettes read clearly at near and far zoom;
- fire, blood, mist and dusk lighting feel like one coherent scene;
- performance numbers are recorded with repeatable test conditions;
- the owner has reviewed the capture and approved or listed specific remaining changes.

## Required report

Include branch and commit, files changed, exact Unreal version, build result, test conditions, average/99th/worst frame times, footage, known defects, and anything not tested.

**Do not expand the map or move on to a new level as a substitute for finishing this one.**
