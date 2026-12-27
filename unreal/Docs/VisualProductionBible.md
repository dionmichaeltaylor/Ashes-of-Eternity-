# Ashes of Eternity — Visual Production Bible
Version 1.0: owner-directed workflow and established visual constraints. This is the authoritative production process, not a claim that every design sheet already exists. Existing owner-approved story, character concepts and layout remain authoritative for their subject. Major new concept images and exact art specifications require Dion's approval before final production.

## Ownership
- Dion Taylor: approves creative targets and finished production presentation; decides canon and artistic changes.
- ChatGPT: designs the visual target, supplies consistent reference sheets and exact production specifications, reviews concept fidelity. ChatGPT cannot independently continue in the background outside an active session.
- Claude: implements approved targets using Unreal, Blender and other appropriate tools, selects technically suitable methods and licensed components, tests, profiles and corrects defects. Technical decisions may not redefine the approved appearance.
Technical iteration is expected. Artistic guess-and-check is not the workflow.

## Fixed visual constraints
Original gothic dark fantasy ARPG, permanent isometric camera. Diablo III max settings is the practical quality/performance reference on owner's i7-4770, GTX1660 Ti 6GB and 16GB RAM; native 1080p/60 FPS target, not a measured guarantee. Realistic forms and distinct physical materials, no cartoon style, generic glow, unnecessary spikes or primitive-looking assets. Preserve dynamic gear, starter rags and Vessel identity. Five schools: Fire, Blood, Earth, Lightning, Celestial; no Water school. Blood magic is non-emissive and distinct from injury blood. Keep gore and reduced flash options. Use only original or appropriately licensed sources and respect redistribution limits.

## Required design records
Give each major asset a stable ID and revision. Store exact reference filenames/paths and approval evidence (owner message/date or linked approved sheet, not an invented yes). Mark design as proposed, approved or superseded; track production status separately (not started, source ready, staged, engine verified, owner approved). Record explicitly unresolved decisions. Use Tools/Development/OvernightShowcase/design_record.example.json as a starting template, not an approved design. A design can be approved while its implemented asset is rejected.

### Character, creature, armour
Provide consistent front, side, back and three-quarter views in neutral lighting; facial close-up, actual isometric silhouette, anatomical landmarks, height and proportional dimensions, garment construction, layered materials, colour palette in stated color space, roughness/metalness/normal treatment, mutation attachment and skin transitions where relevant. Define motion/poses: idle, movement, anticipation, contact, follow-through, recovery, reactions and death as applicable. Preserve actual hit windows and existing skeleton contracts unless a change is authorized. Specify mesh/LOD and texture memory targets based on measured scene budget, not arbitrary increases. Compare to approved views and actual camera. Review close-ups, daylight and dusk, motion, clipping, equipment and collision.

### VFX
One approved benchmark per school before library expansion. Provide frame-by-frame or staged reference of gather, charge, release, travel, impact and aftermath; shape, direction, scale in world units, colour, material, core and secondary motion, distortion, light response, decay, synchronization with existing animation and sound. Explicitly distinguish proposed visual timing from approved gameplay timings. Define standard/charged variants, concurrent effect stress and accessibility variants. Reuse current renderer or stage superior authored systems; no copying assets. Fire/Blood actual spells first; other three may be visual demonstrations until gameplay approved. Current five-school footage is rejected as production visual standard.

### Environment and UI
Provide approved layout or annotated change plan, key views, architecture proportions, material palette, furnishing/vegetation placement, lighting, weather and ambient audio references. Preserve approved Greyhaven geography, existing opening and taken/Freed world states. No new districts or facilities without owner decision. Interface work requires exact layout, states, typography hierarchy and game-camera contrast, not an invented UI style. Validate readability in context.

## Existing design reference register (initial)
| Subject | Existing authority | Production status / unresolved |
|---|---|---|
| Ashen Hollow | Owner concept sheets referenced in AshenHollow.md; CreatureDirection.md; crown/cowl, violet eyes, approximately 2.10 m, elongated arms, hunched silhouette | Latest pale render not accepted as finished: branch-like bone, plaster-like skin, uniform ribs, weak face/material separation and missing layered garments. Locate original approved sheet and lock exact file/version. New exact views and anatomical/material callouts must be supplied or approved before substantial redesign; R2 is a candidate only. |
| Vessel | Opening.md and owner-approved starter-rags/dynamic gear requirement | No fixed Void Knight identity. Resolve exact approved reference for each new equipment/body design. |
| Greyhaven | Opening.md and approved VillagePlan.md | Preserve approved layout and state transition; match existing accepted structures. New large visual change needs approval. |
| Five magic schools | VfxFramework.md, owner five-school direction, premium VFX requirements in OvernightShowcase.md | Prototype visuals rejected. Exact storyboard/design locks pending. No guessed spell mechanics. |
| Combat / injury blood | CombatFluidityAndBlood.md and existing approved combat rules | Technical corrections and visible kill blood authorized; premium visual presentation still subject to review. |

## Production sequence and release gate
1. Identify asset and approved reference. If none, request a concept/specification; do not create an unrelated alternative and call it approved.
2. Lock revision and dimensions/materials/motion/camera targets; verify they are mutually consistent. Any unresolved major creative decision is flagged.
3. Stage production using Accelerator2; preserve existing approved assets and local work. Choose a technically sound asset pipeline, including professional licensed sources if superior, without drifting from target.
4. Compare exact views, scene lighting, isometric scale, animations or VFX stages to reference. Record deviations. Technical fixes within design lock are permitted; major departures need approval.
5. Validate Unreal import, collision/rig, material channels, texture/geometry budgets, LODs and matched runtime performance, then submit final visual evidence to Dion. No automatic promotion as approved. Keep a reversible known-good build.
6. When approval is unavailable overnight, work on independent technical tasks, approved-reference refinements, combat responsiveness, blood feedback, optimization, tests and reference preparation. Unapproved candidates remain staged. Morning report must include explicit outstanding approvals and evidence. Do not wait idly, invent canon or lower quality merely to complete a checklist.

## Universal asset quality gate
Read AssetQualityGate.md. Every visible asset, from hero and spell to ordinary crate, UI and environment dressing, must be assessed against the same cohesive art standard. Classify actual native assets, preserve superior existing work, review at the gameplay camera and document evidence/defects. Do not silently treat legacy placeholders or generated candidates as production approved. The gate applies to future regions as well.
