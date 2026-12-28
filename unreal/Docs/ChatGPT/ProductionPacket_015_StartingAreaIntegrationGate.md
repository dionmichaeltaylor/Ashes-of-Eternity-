# Production Packet 015 — Starting Area Integration and Polish Gate

**Priority:** Starting-area production  
**Base:** Unreal Engine 5.9, `unreal/phase-1`  
**Implementation:** Claude on the owner's PC  
**Design/review:** ChatGPT

## Goal
Integrate the lane, landmarks, interactables, merchant, blacksmith, residents, weather, weather responses, soundscape, dusk lighting and optional onboarding. Record one uninterrupted fixed-camera route: enter and orient; visit landmarks; buy/sell a supported item; use smith repair if supported or clearly show unavailable service; inspect two props; observe resident routines; transition clear weather to rain, gusts and clearing; cast and dodge in rain; save/reload; return to overview. Measure 1080p average, 99th percentile and worst frame times in clear/rain/heavy rain with NPCs and shop UI. No camera changes, map expansion, unapproved lore, placeholder-as-final claims, input locks, hidden attack warnings or unlicensed assets. Owner approval requires gameplay footage and open-decision list.

## Requirements
- Require local Unreal build and uninterrupted route through all supported services and landmarks.
- Exercise combat/dodge, residents, interactions, weather transitions and save/reload; show unsupported repair as unavailable.
- Record 1080p average, p99 and worst frame time for clear/light/heavy rain with NPCs and shop UI.
- Document failures, unsupported functions, footage and owner decisions; no approval by syntax check alone.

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
