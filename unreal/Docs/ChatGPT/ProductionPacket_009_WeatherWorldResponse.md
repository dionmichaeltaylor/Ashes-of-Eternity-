# Production Packet 009 — Weather and World Response

**Priority:** Starting-area production  
**Base:** Unreal Engine 5.9, `unreal/phase-1`  
**Implementation:** Claude on the owner's PC  
**Design/review:** ChatGPT

## Goal
Depends on Packet 008; extend its shared weather state rather than reimplementing weather. Residents seek shelter in heavy rain and resume routines after clearing; birds/insects subtly change activity; forge smoke and exposed smoke bend with wind; awnings, hanging signs and cloth respond with damped motion; puddle ripples track rain and settle after it; footsteps may use wet/dry surface audio only if existing routing supports it. No cold/wet damage, stealth modifiers, lightning hits, combat balance changes or camera shake. Verify no physics jitter, oscillation, clipping, audio spam or AI path congestion.

## Requirements
- Subscribe to Packet 008 shared state; do not create competing weather logic.
- Shelter and resume resident routines safely; damp cloth/sign motion and coherent smoke response.
- Puddle ripples settle after rain; wet footsteps only if existing surface routing supports them.
- Test congestion, clipping, jitter, audio spam and repeated transitions.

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
