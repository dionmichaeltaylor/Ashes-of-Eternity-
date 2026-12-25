# Ashes of Eternity — Production Packet Index

**For:** Claude implementation on the owner's PC  
**Design / review:** ChatGPT  
**Base project:** `unreal/phase-1` (Unreal Engine 5.9, C++)  
**Design branch:** `chatgpt/ashen-hollow-design-review`

## Execution order

| Order | Packet | Goal | State |
|---|---|---|---|
| 001 | [Ashen Hollow](ProductionPacket_001_AshenHollow.md) | Build and integrate the first enemy | Ready for Claude |
| 002 | [Vessel starting rags](ProductionPacket_002_VesselStartingRags.md) | Give the Vessel the unarmoured starting outfit | Ready for Claude after 001's asset pipeline is understood |
| 003 | [Combat integration](ProductionPacket_003_CombatIntegration.md) | Integrate Ashen Hollow attacks with existing combat | Ready after enemy body / animation path is available |

## Working rules

- Read `unreal/Docs/REVIEW.md` and `unreal/Docs/MovementPlan.md` before touching the project.
- Claude owns implementation, local build, runtime tests and footage on the owner's PC.
- ChatGPT owns design packets, independent review and documentation in its own branch.
- Never edit files listed as Claude-owned in `REVIEW.md` from the ChatGPT branch.
- Keep the permanent isometric camera and current map bounds.
- Do not add Epic, Fab or Quixel files to the public repository.
- Keep the protagonist identified as the **Vessel**. The Void Knight is a menu / visual prototype label, not the canonical protagonist.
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
