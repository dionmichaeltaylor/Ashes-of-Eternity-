# Production Packet 007 — Greyhaven NPCs and Daily Life

**Priority:** Starting-area production  
**Base:** Unreal Engine 5.9, `unreal/phase-1`  
**Implementation:** Claude on the owner's PC  
**Design/review:** ChatGPT

## Goal
Add a small purposeful resident population in the existing lane: merchant, smith, one functional guide/greeter and two to four ambient residents. Use neutral role labels, no invented canonical names or stories. Give residents simple low-cost routines: work station, short walk, shelter/idle and return. Subtle player reactions only; no synchronized turning. Civilians must not block paths, doors, counters or interactables. If combat starts, civilians seek a safe shelter/fallback and must not become targets. Use compatible existing animations; ensure hands meet props and task timing matches motion. Test navigation, collisions, combat avoidance, interaction priorities and performance.

## Requirements
- Use neutral resident roles and existing animation/navigation systems; no new canon.
- Keep paths, doors and services clear; work/walk/idle/shelter routines must return safely.
- Combat triggers safe civilian fallback; civilians are not targets.
- Verify prop contact, interaction priority, navigation and performance.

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
