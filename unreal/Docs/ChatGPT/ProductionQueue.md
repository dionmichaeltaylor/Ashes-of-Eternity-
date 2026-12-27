# Ashes of Eternity — Production Packet Index

**For:** Claude implementation on the owner's PC  
**Design / review:** ChatGPT  
**Base project:** `unreal/phase-1` (Unreal Engine 5.9, C++)  
**Design branch:** `chatgpt/ashen-hollow-design-review`

## Priority reconciliation (26 December 2026)
- [Approved Ashen Archive UI direction](DesignSpecification_2.7_AshenArchive.md): live character view, gear preview, future transmog boundary, HUD and runtime acceptance; supersedes visual trials.
- [Aether ledger candidate](AetherLedgerIntegration.md): standalone C++ accounting prototype; 33 assertions passed, UE integration pending.
- [UI art direction trials](UIArtDirectionTrials.md): three visual concepts, no implementation before owner approval.
- [Corrective patch 01 handoff](CorrectiveImplementationHandoff01.md): guarded source edits, 21 reference-model cases, Aether/shop integration blockers; not yet applied or UE-tested.
- [Independent design audit](IndependentDesignAudit_2026-12-26.md): review findings and evidence limits.
- [Approved magic rules](ApprovedMagicRules.md): authoritative baseline for Aether, ten reactions and three Convergences; unresolved tuning marked. Reconcile before new spells and balance.
- [Revised interface specification](DesignSpecification_2.6_Interface.md): earlier visual prototype withdrawn; benchmark art routes and owner approval before rollout.
- Packets 006–015 requirements repaired; links 012, 013 and 015 corrected. Further conversational packets are not yet delivered in this index. No claim of runtime completion.

## Execution order

| Order | Packet | Goal | State |
|---|---|---|---|
| 001 | [Ashen Hollow](ProductionPacket_001_AshenHollow.md) | Build and integrate the first enemy | Ready for Claude |
| 002 | [Vessel starting rags](ProductionPacket_002_VesselStartingRags.md) | Give the Vessel the unarmoured starting outfit | Ready after 001's asset pipeline is understood |
| 003 | [Combat integration](ProductionPacket_003_CombatIntegration.md) | Integrate Ashen Hollow attacks with existing combat | Ready after enemy body / animation path is available |
| 004 | [Equipment visual architecture](ProductionPacket_004_EquipmentVisualArchitecture.md) | Establish modular gear that visibly changes the Vessel | Inspect now; implement after 002 pipeline findings |
| 005 | [Greyhaven visual quality gate](ProductionPacket_005_GreyhavenVisualQualityGate.md) | Finish and verify the existing lane before expanding the world | Ready for a focused polish pass |

## Recommended work sequence for the next Claude session

1. Fetch and read this queue and all relevant packets.
2. Continue the current Ashen Hollow work under Packet 001. Do not discard existing sculpt work.
3. In parallel, inspect Packet 004's equipment architecture questions and report the current code/asset state. Do not begin a competing equipment system.
4. Work through Packet 005's known Greyhaven visual defects and quality checks when they do not block creature production.
5. Packet 002 and Packet 003 remain sequenced behind the dependencies stated in their headers. Do not skip their checks just to report more completed tasks.

| 006 | [Merchant and blacksmith](ProductionPacket_006_MerchantAndBlacksmith.md) | Functional general merchant and smith services | Ready after existing inventory/economy inspection |
| 007 | [Greyhaven NPCs and daily life](ProductionPacket_007_GreyhavenNPCAndDailyLife.md) | Residents and simple routines | After merchant roles are established |
| 008 | [Detailed dynamic weather](ProductionPacket_008_DynamicWeatherSystem.md) | Rain, wind, fog, wetness and transitions | Inspect existing ambience/weather first |
| 009 | [Weather and world response](ProductionPacket_009_WeatherWorldResponse.md) | NPC shelter, foliage, smoke and puddle response | Depends on 008 |
| 010 | [Starting-area layout](ProductionPacket_010_GreyhavenStartingAreaLayout.md) | Landmarks and navigation clarity in current footprint | Can run alongside 006/008 |
| 011 | [World interactables](ProductionPacket_011_InteractablesAndWorldProps.md) | Well, board, bellows and tactile props | Reuse existing interaction system |
| 012 | [Greyhaven soundscape](ProductionPacket_012_GreyhavenSoundscape.md) | Village, shop, forge and weather audio | Coordinate with 008 |
| 013 | [Dusk lighting mood](ProductionPacket_013_GreyhavenLightingMood.md) | Coherent practical lighting and wet-surface response | Can run alongside 008 |
| 014 | [Starting-area onboarding](ProductionPacket_014_StartingAreaOnboarding.md) | Optional functional player guidance | Depends on interaction/shop UI |
| 015 | [Starting-area integration gate](ProductionPacket_015_StartingAreaIntegrationGate.md) | Integrate and verify the complete opening area | Initial opening-area gate; coordinate with 016 |
| 016 | [Greyhaven liberated village and permanent hub](ProductionPacket_016_GreyhavenLiberatedHub.md) | Make Greyhaven the persistent central hub after the opening threat is cleared; support milestone-driven evolution | Architecture inspection after / alongside 006–015; coordinate with existing world-state, progression and save systems |
| 017 | [Greyhaven tavern square and village layout](ProductionPacket_017_Greyhaven_TavernSquareAndVillageLayout.md) | Establish the central tavern square and dense, atmospheric medieval village layout using the supplied visual reference | Inspect current level footprint first; coordinate with 010, 013, 015 and 016 |


## Working rules

- Read `unreal/Docs/REVIEW.md`, `unreal/Docs/MovementPlan.md`, `unreal/Docs/Handoff.md` and `unreal/Docs/Camera.md` before touching the project.
- Claude owns implementation, local build, runtime tests and footage on the owner's PC.
- ChatGPT owns design packets, independent review and documentation in its own branch.
- Never edit files listed as Claude-owned in `REVIEW.md` from the ChatGPT branch.
- Keep the permanent isometric camera and current map bounds.
- Do not add Epic, Fab or Quixel files to the public repository.
- Keep the protagonist identified as the **Vessel**. The Void Knight is a menu / visual prototype label, not the canonical protagonist.
- Visual quality comes before adding more gameplay features or expanding the map.
- Commit small, modular changes. Build after each packet and capture evidence.
- Update `REVIEW.md` with what was actually built, run, filmed and what remains untested.
- If blocked by an asset, plugin, source file or design ambiguity, document the blocker and continue only with independent tasks.

## Required completion report

For each packet, Claude reports:
1. Branch and commit SHA.
2. Files added / changed.
3. Build result and Unreal version.
4. Runtime test steps and observed result.
5. Short in-game footage / screenshots.
6. Performance measurement where relevant.
7. Known issues and anything explicitly **not tested**.

Do not claim an item works unless it has been run in Unreal.
