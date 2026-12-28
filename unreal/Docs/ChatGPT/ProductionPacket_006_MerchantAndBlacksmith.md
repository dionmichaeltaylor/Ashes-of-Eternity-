# Production Packet 006 — Merchant and Blacksmith

**Priority:** Starting-area production  
**Base:** Unreal Engine 5.9, `unreal/phase-1`  
**Implementation:** Claude on the owner's PC  
**Design/review:** ChatGPT

## Goal
Build a general merchant and a blacksmith as distinct usable services in the existing Greyhaven footprint. The merchant supports finite stock, buy and sell quotes, affordability and inventory-capacity checks. The blacksmith supports repair only if durability already exists; do not invent a durability system or alter balance without approval. Reuse existing interaction, item, currency, inventory and save systems after inspection. Transactions must be atomic, reject duplicate input, and never silently delete items. Merchant visuals: canvas awning, scales, crates, jars, folded cloth and lantern. Smithy: soot-dark forge, anvil, tongs, quench trough, scrap and restrained sparks. Keep menus controller-friendly and restore input correctly when closed. No invented NPC names, backstories or lore. Test purchases, sales, insufficient funds, no stock, full inventory, cancellation, repeated input and save/load where supported.

## Requirements
- Reuse existing inventory, item, currency, interaction and save systems; audit capacity before changes.
- Validate current stock, ownership, price and funds on commit. Purchase/sale is atomic; duplicate input cannot repeat transaction.
- Repair only if durability exists; otherwise expose no functional repair service.
- Preserve approved merchant/smith visual roles; test cancellation, insufficient funds, full inventory, stock exhaustion and save/load.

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
