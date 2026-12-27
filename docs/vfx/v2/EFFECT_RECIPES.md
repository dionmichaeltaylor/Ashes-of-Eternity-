# Signature effect recipes v2
All durations below are proposed visual-only tuning ranges; existing game event timing and telegraphs override them. Never add abilities, change damage windows or assign reaction mechanics.

| School | Cast silhouette | Travel | Impact / residue |
|---|---|---|---|
| Fire | compressed ember crescent with rising smoke | turbulent tapered ribbon, separated hot core | expanding broken flame front, ash, char and sparse embers |
| Blood | inward-drawn dark droplets converging on an organic core | viscous forked tendrils, lagging droplets | radial hooks recoil into wet dark residue; crimson accent only |
| Earth | dust pulls inward around angular uplift | heavy ballistic stone chunks with grit | directional fractured ring, stone chips and settling dust |
| Lightning | brief localized charge with discrete branch | seeded ribbon with sharp branch silhouettes | short white-blue flash and sparse after-arcs, no lingering electric fog |
| Celestial | sevenfold lattice aligns, thin ivory lines | controlled geometric motion and restrained gold core | broken radial halo with measured contraction and sparse motes |

## Niagara emitter stack
- Core: one dominant silhouette, short lifetime tied to event; scale/colour/seed from event attributes.
- Secondary: school-specific material response, no generic recolour. Smoke/ash for Fire, droplets for Blood, grit/mesh chunks for Earth, ribbons for Lightning, sparse geometric motes for Celestial.
- Contact: oriented to impact normal, short decal or mesh residue where supported by surface. Keep decal count bounded.
- Gameplay tell: separate emitter/material with authoritative radius, direction, and duration. Never let decorative layers conceal it.
- Pool transient systems if existing architecture supports it; reset parameters on reuse. Explicitly stop continuous systems when owner is destroyed or effect ends.

## Prototype budgets (starting points, not measured)
At 1080p on GTX 1660 Ti 6GB, begin ordinary impact effects with 12–24 core/secondary sprites, <=8 mesh fragments, 0–2 ribbons; hero effects may start at 2x these counts if profiling allows. Low quality: halve secondary counts, disable distortion and nonessential decals; preserve silhouette and telegraph. Measure GPU effect time, game thread, render thread, active components, particle counts and overdraw; revise budgets against actual baseline. Target 60 FPS (16.67ms total frame budget), not a promise. Test simultaneous casts, crowded enemies, boss overlap, pause/resume and teardown.

## Review
Capture each effect at gameplay zoom, with neutral lighting and actual combat. Score silhouette, school identity, material motion, timing/readability, originality, performance and lifecycle. Reject any effect with hidden telegraph, indistinct school identity, persistent orphan components or unbounded spawning.
