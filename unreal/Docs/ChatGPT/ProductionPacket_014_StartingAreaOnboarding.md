# Production Packet 014 — Starting Area Onboarding

**Priority:** Starting-area production  
**Base:** Unreal Engine 5.9, `unreal/phase-1`  
**Implementation:** Claude on the owner's PC  
**Design/review:** ChatGPT

## Goal
Add optional, concise, skippable functional guidance for movement, interaction, merchant and smith services, and basic combat only if a safe practice target exists. No intrusive quest arrows, lore exposition or forced tutorial gates. First movement prompt clears after movement; interaction prompt appears near a valid interactable. Reuse existing help/pause UI and save/settings conventions. Provide readable high-contrast text, controller navigation and no colour-only cues. Keep prompts clear of character/combat silhouettes. Test first launch, repeat launch, save/load, dismissal, keyboard/controller and multiple nearby interactables.

## Requirements
- Optional skippable guidance; no lore, quest arrows or forced gates.
- Dismiss movement hint after movement; interaction hint only for valid target; combat teaching only with safe practice target.
- Reuse settings/help and input glyphs; preserve silhouette visibility and readable contrast.
- Test first/repeat launch, save/load, dismissal, keyboard/controller and competing prompts.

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
