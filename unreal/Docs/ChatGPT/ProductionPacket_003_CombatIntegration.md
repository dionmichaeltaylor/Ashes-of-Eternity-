# Production Packet 003 — Ashen Hollow Combat Integration

**Owner:** Claude (implementation and PC validation)  
**Design / review:** ChatGPT  
**Status:** Specification only; not tested.

## Read first
- `unreal/Docs/REVIEW.md`
- `unreal/Docs/ChatGPT/AshenHollow_FightSheet.md`
- `unreal/Docs/ChatGPT/ProductionPacket_001_AshenHollow.md`
- `unreal/Docs/MovementPlan.md`

## Goal
Connect one Ashen Hollow to the existing player staff combat and damage systems in the current Greyhaven lane. Keep this a focused vertical-slice encounter. Do not redesign the staff, player movement, camera, or existing damage architecture.

## Encounter states
1. Idle / patrol near authored home position.
2. Notice player through line of sight or existing noise event.
3. Investigate last known position.
4. Approach using existing enemy movement.
5. Choose one of two attacks when in range and facing.
6. Recover after attack.
7. React to light hit / heavy stagger.
8. Die and remain grounded according to existing cleanup policy.

## Attack definitions
Use the values in `AshenHollow_FightSheet.md` as initial tuning proposals. Confirm with the owner before treating numbers as final balance.

### Attack A — Raking swipe
- Range target: 180 cm.
- Wind-up: 0.50 s.
- Active hit window: 0.18 s.
- Recovery: 0.65 s.
- Damage target: 10 before player defence.
- Warning: shoulder and arm visibly draw back; restrained dry inhale / cloth tension sound. No mandatory glowing ground decal.

### Attack B — Hunched lunge
- Range target: 180–260 cm.
- Wind-up: 0.75 s.
- Active hit window: 0.25 s.
- Recovery: 0.95 s.
- Damage target: 18 before player defence.
- Warning: head lowers, shoulders draw back, hips compress; short rough growl. Attack direction locks when wind-up begins.

## Fairness requirements
- Never begin an attack while the player is behind the creature or the path is blocked.
- Lock direction at wind-up start; do not track the player through the warning.
- Damage collision is enabled only during the active window.
- Heavy stagger before the active frame cancels the attack.
- Do not let recovery be interrupted into an immediate second attack.
- Multiple enemies should stagger their attack starts so the player can read and respond.
- Use the body's pose, movement and audio as the first telegraph. Do not add a large bright decal without owner approval.

## Integration
- Reuse existing `AOEEnemy` and damage interfaces where possible.
- Inspect the current enemy source before adding components or subclasses.
- Keep new behaviour in new files / assets where feasible and respect `REVIEW.md` ownership.
- Do not rewrite `AOEAnimInstance`, `AOEMoveLibrary` or `AOEStaffComponent`.
- Use data-driven attack values if consistent with the current project architecture.
- Ensure hit reactions do not cause root snapping or foot skating.

## Acceptance tests
- [ ] Enemy detects the player with line-of-sight rules.
- [ ] Enemy investigates rather than instantly tracking through walls.
- [ ] Enemy approaches at controlled speed and turns with body weight.
- [ ] Both attacks have distinct, readable wind-ups.
- [ ] Attack direction is locked during wind-up.
- [ ] Damage occurs only during active frames.
- [ ] Heavy stagger can interrupt before the active frame.
- [ ] Recovery prevents attack spam.
- [ ] Enemy can be killed and plays a grounded death.
- [ ] One-enemy and multi-enemy tests are recorded.
- [ ] Existing player movement, camera and staff timing remain unchanged.

## Evidence
Provide commit hash, branch, build result, Unreal version, short clips of notice / approach / swipe / lunge / hurt / death, damage timing notes, and performance with one and several enemies. Explicitly mark anything not tested.

## Do not do
No map expansion, no camera changes, no new boss, no new lore, no public third-party asset drops, and no edits to Claude-owned movement / effects files without coordination.
