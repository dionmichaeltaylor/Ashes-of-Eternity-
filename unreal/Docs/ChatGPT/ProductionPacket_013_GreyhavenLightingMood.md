# Production Packet 013 — Greyhaven Lighting and Time-of-Day Mood

**Priority:** Starting-area production  
**Base:** Unreal Engine 5.9, `unreal/phase-1`  
**Implementation:** Claude on the owner's PC  
**Design/review:** ChatGPT

## Goal
Polish the established dusk lighting only; do not add a day/night cycle. Use cool ambient dusk fill with warm practical windows, lanterns and forge light with realistic falloff. Keep forge illumination local, avoid washing the lane orange. Ensure Vessel, Ashen Hollow, props and ground remain distinct at default and far zoom. Wet materials must respond differently by material, not become uniformly glossy. Mist catches light subtly, lantern glass/metal reads physically, windows do not reveal unfinished interiors, and forge flicker remains restrained. Capture matched shots with player, creature, lanterns, forge, rain and wet ground; report performance.

## Requirements
- Preserve fixed dusk direction; local warm practical lights with cool ambient fill.
- Maintain character and enemy silhouettes, restrained flicker and material-specific wetness.
- Avoid unfinished interiors visible through windows; subtle mist and realistic falloff.
- Capture matched scenes and frame-time measurements.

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
