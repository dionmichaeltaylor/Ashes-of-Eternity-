# Ashes of Eternity — VFX Framework 1.0 Handoff

**Status:** design/implementation proposal for Claude to inspect.  
**Branch:** `vfx-framework-review`  
**Purpose:** establish a premium dark-fantasy VFX framework and an implementation plan before building individual spells.

> **Important repository mismatch discovered during preparation:** the current `main` README describes `crypt/` as a native iPad app built with Godot 4.7.2 and `game/` as the browser version. The previously discussed VFX starter package was written for Unreal Engine 5.9 (C++, Niagara). Do not copy Unreal C++ into this Godot project or claim it compiles here. First inspect the actual project and report the current engine, active game path, architecture, and intended target. If the current project is still Godot, propose a Godot-native implementation (GPUParticles3D/2D, shaders, meshes, GPUParticles process materials, animation/tween orchestration, resource-based spell definitions) and port the design rather than the Unreal code. If there is a separate UE5.9 project/branch, identify it and ask which target is authoritative before implementing.

## Canonical creative constraints

- Five schools: **Fire, Blood, Earth, Lightning, Celestial**. There is no Water school.
- Protagonist: **the Vessel**. Void Knight is not the canonical protagonist identity.
- Premium, realistic dark-fantasy ARPG aesthetic; cinematic but readable in isometric gameplay.
- Preserve approved spell names, costs, cooldowns, damage, status effects, reaction rules and Convergence mechanics. Do not invent canon from concept-art labels.
- Approved reaction names: Sanguine Ignition, Molten Rupture, Plasma Ignition, Solar Combustion, Graveheart, Hematic Conduction, Eclipse of Life, Storm Ground, Astral Citadel, Astral Discharge.
- Approved Convergence names: World's End, Eclipse of Ruin, Throne of Storms.
- Approved Aether details: defensive reward cooldowns — dodge 2 s, block 1.5 s, interrupt 3 s; repeated identical attack rewards inside the 5 s tracking window — 100%, 75%, 50%, then 25% for subsequent events; Convergence becomes available at 110 maximum Aether from progression and/or equipment.
- Performance target discussed: 60 FPS at 1080p on the baseline PC (GTX 1660 Ti 6 GB, 16 GB RAM). Profile the actual target device(s); don't promise this without measurements.

## Desired VFX language

Every spell should be designed as a coherent sequence where applicable:
1. Cast — readable initiation cue.
2. Charge — energy gathers and silhouette/scale intensifies.
3. Release — decisive change that communicates launch.
4. Travel — directional motion, stable focal core and controlled trail.
5. Impact — short focal flash, physical response and expanding energy/debris.
6. Aftermath — low-frequency residue or persistent gameplay indicator.

### School identities

**Fire:** white-hot/amber core, orange flame body, deep crimson outer tongues, charcoal smoke; turbulent convection, ember shedding and restrained heat shimmer. Avoid a simple glowing orange sphere.

**Blood:** dark oxblood and arterial crimson; viscous ribbons, branching tendrils, pulsing contraction, droplets with weight and restrained crimson mist. Avoid pink neon and generic red lightning.

**Earth:** basalt, umber and slate with mineral highlights; mass-first motion, fractured stone, heavy chunks, believable gravity, dust plumes and ground cracks. Avoid weightless floating rocks.

**Lightning:** cold white core with electric blue/violet branches; rapid branching discharge, ionized haze, short-lived plasma and sharp impact flashes. Avoid static zig-zag tubes and constant bloom.

**Celestial:** ivory-white core, warm gold and midnight contrast; ordered star motes, geometric alignment, radiant beams and subtle gravitational drift. Avoid generic yellow fire and excessive decorative runes.

### Quality bar

- Strong readable silhouette and a clear focal core.
- Physical/material grounding; distinct motion language per school.
- Controlled bloom and translucency; no cluttered particle confetti.
- Readable at the actual isometric camera distance within a fraction of a second.
- Telegraphs and impacts distinguishable by shape and timing, not colour alone.
- Do not obscure enemy silhouettes, ground hazards, target indicators or the Vessel.
- Reactions must visibly combine two schools with a unique hybrid silhouette, not simply overlay two complete effects.

## Framework architecture

Keep gameplay authority separate from VFX presentation.

**Gameplay owns:** cast validity, targeting, collision/hit confirmation, damage, status, Aether, cooldowns, reaction eligibility and Convergence activation.

**VFX owns:** resolving semantic spell/stage events to visual resources, spawning/attaching effects, applying presentation parameters, and cleaning up loops. VFX must never decide targets or apply damage.

Use stable identifiers (Gameplay Tags in Unreal, or a typed enum/resource ID in Godot) rather than display-name string matching. A spell definition should contain:
- stable ID and canonical name
- school
- optional Cast, Charge, Release, Travel, Impact and Aftermath resources
- default intensity, colour, scale and duration parameters
- whether any stage loops and who owns its cleanup
- references/notes for gameplay timing (read-only; gameplay remains authoritative)

Shared parameter contract:
- Intensity (float)
- ImpactScale (float)
- Duration (float)
- ElementColor (linear colour)
- Direction (vector)
- Seed (integer, optional)

Create reusable families rather than one-off duplicated effects:
- emissive energy cores
- flame tongues / embers / smoke
- blood ribbons / droplets / mist
- rock debris / dust / fracture decals
- lightning arcs / ion sparks
- celestial motes / radiant rays / geometric wards
- shared shock rings / ground sigils / impact flashes

Master material families should expose tint, emissive intensity, opacity, noise speed, UV scale, dissolve, distortion and edge intensity. Use school-specific instances and textures so the schools do not look like recolours of one another.

## Implementation sequence

### Phase 0 — inspect first
1. Read the project files and identify the actual active engine and game target.
2. Inspect current spell/ability architecture, asset conventions, camera scale and rendering constraints.
3. Report whether this repository is Godot 4.7.2, Unreal 5.9, or contains distinct targets.
4. Do not change project architecture until the owner confirms the authoritative target if the repository and prior direction conflict.

### Phase 1 — framework prototype
Build the smallest working data-driven effect resolver for the actual engine. It should resolve a spell ID and stage to a visual resource, apply parameters, support attached and world-space effects, and stop persistent loops on cancellation, interruption, death, owner destruction and scene transition.

### Phase 2 — shared art foundation
Create the master materials/shaders and reusable emitter/particle families. Create a preview scene with dark stone, pale stone and rough terrain backgrounds.

### Phase 3 — five vertical slices
Choose one already-approved spell per school from the canonical project data. Build full cast/release/impact/cleanup where relevant. Do not invent spell names or mechanics. Validate in the actual gameplay camera.

### Phase 4 — catalogue expansion
Expand to all approved spells, the ten named reactions and three Convergence abilities using the canonical design source of truth. Reactions and Convergence are separate event definitions, not new schools.

### Phase 5 — optimization and polish
Profile individual spells, overlapping combat, reaction bursts and Convergence. Add High/Medium/Low scalability paths. Capture actual in-engine footage.

## Acceptance criteria

A spell is not complete just because a particle system exists. It must:
- match its school identity and intended silhouette
- have distinct stages where the gameplay design requires them
- read at actual gameplay camera distance
- synchronize impact with confirmed gameplay events
- never own damage, target selection or status logic
- clean up all persistent effects correctly
- have no lingering decals/particles beyond their gameplay duration
- pass overlap/performance testing at the target resolution and device
- include a screenshot or short video from the actual running game

## Claude's required first response

Before implementing anything, report:
1. Which engine and project path are authoritative in this repository.
2. Whether the Unreal 5.9 assumption is wrong for this repo.
3. Which current files/classes/resources own spell casting and VFX.
4. The recommended engine-native framework design.
5. Any owner decision needed before implementation.

After each phase, report changed files, test/build result, real assets created, known limitations, screenshots/video and performance observations.

**Do not call placeholder effects finished. Do not add Water magic. Do not make Void Knight the protagonist. Do not silently alter canon or gameplay mechanics.**
