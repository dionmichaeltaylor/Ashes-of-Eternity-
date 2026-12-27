# Approved magic rules — reconciliation baseline
Owner-confirmed systems, transcribed from design discussions; unresolved tuning explicitly excluded. Supersedes conflicting proposals, not a runtime implementation. Coordinate with Claude's VfxFramework.md. Unreal 5.9; no merge of obsolete VFX source.
## Aether
One pool for Fire, Blood, Earth, Lightning, Celestial. No Water, separate Dark school or school-specific resource bars. Level L capacity = 100 + 100*(L-1)/99; rounding policy pending. Equipment capacity bonus <=30% base; level 100 = 200 base, 260 equipment-enhanced before Mastery. Convergence eligibility >=110 max. Mastery capacity cap pending.
Passive 1.5/s in combat, equipment bonus <=30% (1.95/s before Mastery); outside combat 3/s baseline, exit delay pending. Respawn 50% max. Basic spells 0 Aether with cooldown; advanced 15–25, major 35–55, Convergence 110. Exact spell classifications/costs require reconciliation; do not silently convert older mana prices.
Combat generation: 0.5% actual eligible post-mitigation damage, <=3/s per target and <=6/s global damage; all combat sources <=10/s rolling window; excess discarded; passive separate. Successful distinct attack 0.5; identical attacks within 5s multiply 1,.75,.5,.25 thereafter. Variation cannot be trivially exploited; exact reset semantics pending. Proposed attack-event-only multi-target multiplier 1+0.5 log2(n), not approved as final implementation. Well-timed dodge 1 with 2s ICD, successful block .5 with 1.5s ICD, interrupt 1.5 with 3s ICD; first reaction in chain 1.5, later stages zero. At cap discard overflow. Exclude self-sacrifice and ineligible damage; exact eligibility taxonomy pending. Current provisional dodge 14, interrupt 12, rest 5/s and other legacy costs are NOT approved replacements.
## Natural reactions
Automatic on compatible overlapping effects. Damage derives from controlled portions of both contributing abilities; coefficients, trigger/consumption tables, durations and exact radii not yet approved unless specified below. Bosses take reaction damage and applicable debuffs but resist hard CC. Maximum initial reaction + two propagation stages per interaction chain, only explicitly permitted reaction-created effects can propagate. Deduplicate overlap events, prevent resource recursion.
- Fire + Blood: Sanguine Ignition — close-range detonation stronger against bleeding enemies.
- Fire + Earth: Molten Rupture — eruption plus temporary molten hazard.
- Fire + Lightning: Plasma Ignition — direct hit followed by smaller chain discharge.
- Fire + Celestial: Solar Combustion — radiant fire burst.
- Blood + Earth: Graveheart — blood-infused stone restrains ordinary enemies.
- Blood + Lightning: Hematic Conduction — electrical chain among blood-affected enemies.
- Blood + Celestial: Eclipse of Life — heavy single-target damage and vitality drain.
- Earth + Lightning: Storm Ground — electrified terrain damages and slows.
- Earth + Celestial: Astral Citadel — absorbing barrier releases defensive pulse on depletion.
- Lightning + Celestial: Astral Discharge — concentrated high-damage electrical burst.
## Convergence
Manual activation, dedicated unlocked/equipped ability, required three effects present within 6s setup window, consume all three, 110 Aether, 3s animation commitment, baseline 30s recovery starting after animation. Interrupt partial refund and shorter recovery: exact values pending. Boss damage subject to phase-specific protections; hard CC resisted. Animation input lock policy pending.
World's End (Fire/Earth/Lightning): 12m initial radius, 8s molten battlefield, bursts at 2/4/6s each 20% initial damage, max 160% pre-mitigation per target if all events land; distinct damage events, no repeated reaction loop.
Eclipse of Ruin (Fire/Blood/Celestial): manually targeted primary, secondary explosion 8m, each eligible secondary takes 65% primary pre-mitigation, no target count falloff or recursive explosion.
Throne of Storms (Blood/Lightning/Celestial): primary plus up to 5 nearby targets, 8m chain spacing, each once; 65% prior target damage (100,65,42.25,27.4625,17.850625,11.60290625%). 8s empowerment +15% spell and reaction damage; combined applicable Astral Mark and Throne amplification capped at 30%, additive not runaway multiplicative; individual mitigation; no self-amplifying recursion.
## Implementation gates
Do not invent coefficients, consume/preserve rules or unfinished timings. First implement and test deterministic generation/rolling windows, per-target caps, frame-rate independence, deduplication and one authoritative resource. Use current spell VFX facade; no gameplay mutations from visual effects. Keep current renderer until profiled Niagara migration. Blood spell VFX must not glow; distinguish Blood magic from wounds. Local UE build, Crucible test, 3/8/15 effects stress test, frame time, footage and owner approval required. No narrative outline in public repo.
