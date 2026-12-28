# Production Packet 011 — World Interactables and Small Discoveries

**Priority:** Starting-area production  
**Base:** Unreal Engine 5.9, `unreal/phase-1`  
**Implementation:** Claude on the owner's PC  
**Design/review:** ChatGPT

## Goal
Use the existing AOEInteractionComponent and interactable interface. Add a restrained set of tactile interactions: inspect/draw water at well (no buffs), inspect a blank notice board, activate smith's bellows, inspect crates/barrels unless loot already exists, optional practice post only if clearly separated from enemies, and doors only where interior/occlusion is visually supported. No random loot, quests or progression rewards. Prompts must be readable at approved zoom, prioritise nearest valid target, be cancellable and restore input reliably. Test in-range/out-of-range, blocked sight, repeated input, cancellation, keyboard and controller.

## Requirements
- Reuse existing interactable interface and selection component; nearest valid target, clear prompt and reliable cancellation.
- Implement only supported well/board/bellows/inspection interactions; no buffs, loot or progression added.
- Practice target optional only if safe; doors require supported interiors/occlusion.
- Test range, obstruction, repeat input, cancellation and both input devices.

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
