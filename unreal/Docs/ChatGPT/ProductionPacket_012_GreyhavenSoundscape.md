# Production Packet 012 — Greyhaven Soundscape

**Priority:** Starting-area production  
**Base:** Unreal Engine 5.9, `unreal/phase-1`  
**Implementation:** Claude on the owner's PC  
**Design/review:** ChatGPT

## Goal
Create a layered, distance-aware soundscape: low-level village bed, wind, birds, wood movement, merchant handling, forge roar/hammer/bellows/quench, rain on roof/awning/earth, gusts, post-rain drips, footsteps by surface if supported, and small interaction sounds. Smith hammer audio must match visible strikes. Crossfade weather layers using Packet 008 state. Keep ambience below dialogue/UI and combat feedback; attack telegraphs and spell/hit cues must remain clear. Avoid repetitive loops, excessive random layering and clipping. Use existing or owner-supplied licensed audio only; never commit Epic/Fab/Quixel audio. Capture clear, rain and heavy-rain audio passes.

## Requirements
- Use distance-aware licensed or original sound layers; sync hammer to visible strike.
- Crossfade rain/wind/drips using shared weather state; preserve combat and dialogue priority.
- No excessive overlapping loops, clipping or unlicensed assets.
- Capture audible clear/light/heavy rain passes and verify cues in combat.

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
