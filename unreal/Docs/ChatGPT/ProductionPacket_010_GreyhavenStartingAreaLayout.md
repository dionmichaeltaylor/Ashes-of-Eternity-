# Production Packet 010 — Greyhaven Starting Area Layout and Landmarks

**Priority:** Starting-area production  
**Base:** Unreal Engine 5.9, `unreal/phase-1`  
**Implementation:** Claude on the owner's PC  
**Design/review:** ChatGPT

## Goal
Improve spatial clarity inside the existing Greyhaven lane without expanding map bounds. Establish a clear arrival threshold, uncluttered central path, merchant stall, recognisable smithy, optional communal well, blank notice board, sheltered rest point and clear exit direction. Keep combat sightlines, interaction reach and safe movement space. Use non-verbal environmental detail: repaired shutters, firewood, rain barrels, muddy footprints, patched awnings, tools, baskets and worn thresholds. Do not add readable lore text, quest text or glowing waypoint arrows. Avoid tall props that trigger excessive camera cutaway. Capture a fixed-camera overview and traversal route; check collision, camera occlusion and path width.

## Requirements
- Annotate the existing fixed-camera layout before moving major props; keep the current footprint.
- Establish readable entry, main lane, merchant, smithy, optional well, blank board, sheltered rest point and exit using existing approved locations.
- Preserve clear combat sightlines, traversal, interaction reach, collision and NPC navigation. Test player movement and camera occlusion along the complete route.
- Use environmental details listed in Goal; no new lore, map expansion or quest indicators.
- Coordinate tavern-square placement with Packet 017; do not invent locations.
- Capture fixed-camera overview and continuous approach footage. Report observed defects and untested areas.

## Shared constraints
- Preserve the permanent isometric camera and current map bounds.
- Inspect current code and assets before implementation; extend existing systems rather than duplicating them.
- Respect Claude-owned files listed in `unreal/Docs/REVIEW.md`; coordinate before touching shared code.
- Do not add Epic/Fab/Quixel files to the public repository.
- Do not invent canon, NPC names, dialogue backstories, factions or quests. Use neutral functional labels pending owner approval.
- Keep realistic gothic dark-fantasy visual direction, never cartoonish.
- Build and run in Unreal 5.9 before claiming success. Mark untested work clearly.
- Commit small steps and update `unreal/Docs/REVIEW.md` with evidence.

## Required report
Branch and commit SHA; files changed; Unreal version; build result; test steps and observed results; footage/screenshots; performance data where relevant; known issues; and anything not tested.
