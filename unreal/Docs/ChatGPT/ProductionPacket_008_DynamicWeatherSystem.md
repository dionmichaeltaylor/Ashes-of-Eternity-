# Production Packet 008 — Detailed Dynamic Weather

**Priority:** Starting-area production  
**Base:** Unreal Engine 5.9, `unreal/phase-1`  
**Implementation:** Claude on the owner's PC  
**Design/review:** ChatGPT

## Goal
Inspect existing AOEAmbience, AOELevelMood, FX and material systems before implementation. Build one shared, data-driven weather state: clear/overcast, light rain, heavy rain, wind gusts, low ground fog and post-rain clearing. Include near/mid/far rain layers, roof runoff and drips where geometry supports them, local puddle ripples, gradual material-specific wetness, coherent wind affecting foliage/cloth/smoke/rain angle, and patchy low fog that preserves character and enemy readability. Add restrained rain/wind/drip audio using licensed existing or owner-supplied assets. No snow, lightning storms, time-of-day cycle, weather damage or combat modifiers. Use pooled effects, no per-drop actors, smooth transitions and shared parameters. Profile clear, light rain, heavy rain, wind+rain and fog at 1080p on GTX 1660 Ti; capture matched camera views and report frame times.

## Requirements
- One authoritative shared weather state; smooth transitions for approved conditions only.
- Pool near/mid/far rain, runoff and ripples; drive wetness, fog, wind and audio from shared parameters.
- No per-drop actors, new time cycle or gameplay modifiers.
- Capture matched clear/rain/heavy rain/wind/fog views and frame-time evidence.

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
