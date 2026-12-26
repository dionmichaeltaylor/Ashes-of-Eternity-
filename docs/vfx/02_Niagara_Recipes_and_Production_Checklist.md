# Niagara VFX Recipes and Production Checklist

## Reusable effect stages
Build reusable modules/emitters rather than bespoke one-off graphs:
1. **Cast/activation:** short directional tell, controlled origin cue.
2. **Travel:** projectile/trail/ribbon with deterministic seed and bounded lifetime.
3. **Impact:** dominant silhouette, brief energy pulse, debris/surface response where appropriate.
4. **Persistent field:** stable readable boundary, restrained loop, clear exit.
5. **Death/transition:** staged collapse, dissipate, and cleanup; avoid lingering particles.

## First production batch
- Vessel: basic locomotion dust/foot contact, dodge burst, block contact, interrupt contact, damage reaction and death.
- Humanoids: melee swing trail, hit confirm, armour/weapon contact, stagger and death.
- Beasts: heavy footfall, claw/bite impact, charge tell, stagger and death.
- Undead: spectral residue, reassembly/rupture and death; keep identity distinct from Blood school.
- Elemental fragment: school-specific idle, attack tell, impact, break/death.
- Boss: telegraph, phase transition, arena warning and defeat sequence.
- School spell families: activation, travel, impact and persistent field templates for Fire/Blood/Earth/Lightning/Celestial. Do not assign spell names or mechanics without approved data.

## Reaction and Convergence naming
Use these approved names as labels only; do not invent trigger logic or assign spell mappings:
- Reactions: Sanguine Ignition; Molten Rupture; Plasma Ignition; Solar Combustion; Graveheart; Hematic Conduction; Eclipse of Life; Storm Ground; Astral Citadel; Astral Discharge.
- Convergences: World's End; Eclipse of Ruin; Throne of Storms.

## Niagara implementation checklist
- Use parameters for intensity, scale, colour, direction, surface normal, seed and lifetime where appropriate.
- Keep event payloads data-driven; do not hard-code gameplay assumptions in VFX graphs.
- Prefer GPU particles for large visual populations only when profiling supports it; CPU particles for event logic/low counts. Keep ribbon and mesh counts bounded.
- Add scalability tiers, distance culling, bounds, significance, pooling/reuse and graceful fallback.
- Prevent overdraw-heavy stacked translucency and oversized bounds.
- Ensure deterministic variation where useful; seed effects from event data.
- Test spawn, attachment, detach, impact, cancellation, interruption and destruction.
- Confirm all emitters terminate and no orphan components remain.
- Test at isometric gameplay camera, in motion, against bright/dark environments and crowded combat.
- Profile GPU and CPU in representative scenes. Capture measured frame times and settings.

## Claude report format
For each effect/system: status (not started/in progress/implemented/validated), asset paths, implementation notes, test evidence, known issues, performance measurements and next action. Distinguish implemented from compiled, and compiled from visually validated. Never report a task as complete without evidence.
