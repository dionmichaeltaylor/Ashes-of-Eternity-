# Class Ability and Ultimate Presentation Briefs

**Purpose:** translate the approved three-class progression design into a consistent visual/audio/gameplay presentation brief.  
**Implementation owner:** Claude for FX, combat, staff, projectile, animation and Tools.  
**Design/review owner:** ChatGPT.  
**Status:** design brief only. No FX or gameplay assets are created by this document.

Read with `CLASS_AND_ABILITY_DESIGN_REVIEW.md`, `THREE_CLASS_PROGRESSION_AND_ULTIMATES.md`, `BloodAndHits.md` and `Camera.md`.

## 1. Global rules

- Realistic gothic dark fantasy; no cartoon effects.
- Permanent isometric camera only: no rotation, no alternate view, no cinematic camera takeover.
- Preserve player, enemy, boss and telegraph readability at actual gameplay zoom.
- Spell VFX is presentation only. Gameplay owns damage, collision, status, healing, crowd control, targeting and resource costs.
- Physical wound blood and Blood-school magic are separate design domains.
- Every ability needs a readable cast/activation, travel or area shape, impact/result and cleanup.
- Use scalable reusable effect families, not one bespoke Niagara implementation per perk rank.
- Reduced-flash/reduced-shake settings must be respected.
- The player begins in rags. Avoid effects that assume permanent full Void Knight armour.

## 2. Archmage visual identity

Archmage effects should feel deliberate, powerful and supernatural. Five elemental schools must be recognisable by silhouette and motion, not colour alone.

### Fire — Ruin
**Visual grammar:** combustion tongues, hot core, sparks/embers, smoke, heat distortion, ground scorch and expanding heat fronts.

- Offence: Ember Bolt, Infernal Lance, Flame Barrage, Cinderstorm, Pyre, Meteor Fall.
- Control: Flame Sweep, Cinder Trap, Burning Chains, Fire Wall, Infernal Prison.
- Mastery: Kindling, Fuel the Flame, Ashen Momentum, Endless Pyre, World in Flames.
- Ultimate **Cataclysm:** telegraph from above, meteor descent, heavy ground impact, spreading inferno and optional mastery fragments.
- Do not use a generic orange sphere for every spell. Lance is narrow and fast; Pyre is vertical; Wall is continuous; Meteor has a large staged descent and ground response.

### Blood — Sacrifice (design proposal; not currently implemented)
**Visual grammar:** viscous droplets, tapered ribbons, dark crimson/oxblood cores, inward drain flow, pulsing ritual marks. It must not look like red fire or like the physical wound system.

- Offence: Blood Lance, Hemorrhage, Sanguine Nova, Crimson Rend, Bloodstorm, Heartseeker.
- Control: Crimson Chains, Blood Snare, Sanguine Prison, Blood Puppetry (weaker targets only), Crimson Dominion.
- Mastery: Sanguine Appetite, Blood Price, Crimson Resilience, Living Reservoir, Feast of Blood.
- Ultimate **Crimson Ascension:** staged vortex, visible target tethers, damage pulses, successful drain travelling back to caster and a final compressed crimson release.
- Health sacrifice and Blood Debt must be explicit in gameplay/UI. Never imply a gameplay tether, root or drain before the mechanic exists.
- Keep the school proposal pending the Water-vs-Blood owner decision in `Handoff.md`.

### Earth — Creation
**Visual grammar:** angular stone mass, fracture propagation, dust, mineral chips, rising slabs and heavy grounded silhouettes.

- Offence: Stone Shard, Seismic Rupture, Stone Spear, Shatterquake, Crystal Barrage, Worldbreaker.
- Control: Earthen Wall, Grasping Roots, Stone Cage, Stone Guardian, Living Fortress.
- Mastery: Bedrock, Deep Foundations, Shattering Force, Ancient Construction, Unbreakable.
- Ultimate **Worldforged Colossus:** ground breaks, guardian assembles in stages, arrival impact, readable idle/attack states and physical collapse on expiry.
- Distinguish the Earth guardian from Architect Worldforged: Earth is rough natural stone; Architect matter should be precise, geometric and story-specific.

### Lightning — Storms
**Visual grammar:** branching arcs, sharp electrical paths, brief ionised light and ground forks.

- Offence: Spark, Chain Lightning, Thunderbolt, Arc Discharge, Storm Barrage, Wrath of the Storm.
- Control: Static Field, Disrupt, Blink, Storm Cage, Thunderclap.
- Mastery: Conduction, Overcharge, Rapid Current, Residual Energy, Living Storm.
- Ultimate **Wrath of the Storm:** clear strike markers, repeated bolts, validated chain targets and a final radial ground discharge.
- Chain arcs must visibly connect only valid targets. Do not let lightning VFX invent extra gameplay hits.

### Celestial — Eternity
**Visual grammar:** orbital paths, star points, gravitational lensing, curved spatial arcs and cool luminous cores.

- Offence: Starfall, Astral Spear, Gravity Collapse, Comet Strike, Astral Rupture, Nova of Eternity.
- Control: Gravity Well, Astral Shield, Comet Dash, Spatial Prison, Event Horizon.
- Mastery: Starborn, Gravitational Focus, Astral Efficiency, Cosmic Echo, Alignment Mastery.
- Ultimate **Nova of Eternity:** singularity, inward pull only when gameplay confirms, accelerating orbital fragments and outward cosmic release.
- Keep the palette distinct from Lightning: Celestial is curved, orbital and spatial; Lightning is angular, branching and abrupt.

### Void Core
**Visual grammar:** near-black centre, violet/cold-white edge, fractured armour plates, controlled orbiting fragments and spatial cracks.

- Void Pulse: compact outward ring and dark energy edge.
- Core Resonance: subtle pulse in sync with elemental casts.
- Void Absorption: incoming energy visibly bends inward.
- Shattered Armour: existing modular plates orbit; do not bake armour into the body.
- Void Convergence: elemental trails bend into one dark core.
- Core Overload: faster orbit, stronger core pulse and restrained spatial cracks.
- Eternal Vessel: staged transformation with armour separation and empowered spell accents.
- Sovereign Core: high-tier orbit layer and restrained persistent signature.
- Ultimate **Eternal Vessel:** ignition, plate separation, orbit acceleration, controlled field, empowered spell phase and final Void Pulse.

### Architect powers (story-gated)
These powers must have their own visual grammar, not generic elemental recolours.

| Power / ultimate | Presentation brief |
|---|---|
| Heart of Creation — **Genesis Reborn** | Restoration wave, growth motifs and living constructs assemble at validated points. |
| Crown of Dominion — **Absolute Dominion** | Force planes and target lift/hold/slam on gameplay timing. |
| Veil of Death — **Requiem of Souls** | Spectral silhouettes and directional soul-drain streams return to caster. |
| Eye of Eternity — **Omniscient Revelation** | A scanning lens pulse reveals threats/weak points, followed by valid empowered strikes. |
| Hand of Matter — **Worldforged** | Precise matter formations assemble into a colossal construct; distinct from rough Earth stone. |
| Hourglass of Eternity — **The Frozen Moment** | Temporal field expands, eligible actors/projectiles suspend, then strikes resolve as time resumes. |
| Soul of Creation — **Sovereignty** | Multiple Architect motifs converge around the Core into one controlled reality-altering release. |

## 3. Warrior visual identity

Warrior effects should feel physical, weighty and weapon-led. Fury can have a warm pulse but should not make the Warrior look like an elemental caster.

| Specialization | Core ability language | Ultimate |
|---|---|---|
| Guardian / Sword & Shield | Shield-face impact, parry sparks, defensive ripples, short counter arcs | **Iron Dominion:** shield slam, low shockwave, protective pulse and empowered counter trails |
| Destroyer / Great Weapons | Broad heavy weapon arcs, ground fracture, dust, armour-breaking contact sparks | **Executioner's Judgment:** colossal overhead strike, fracture fan and shockwave |
| Berserker / Dual Wield | Paired alternating trails, fast combo arcs, spinning dust ring, Fury pulses | **Bloodstorm:** rapid paired spinning assault, moving dust ring and finishing cross-cut |
| Ravager / Axe | Wide cleave arcs, wound accent, disruption spark and execution impact | **Headsman's Reckoning:** long line cleave, ground split and wounded-target execution accent |

Shared Warfare/Endurance abilities:
- Charge: ground-hugging dust wake and confirmed contact burst.
- War Cry: low expanding ring and short chest/shoulder pulse.
- Whirlwind: circular weapon trails with readable radius.
- Shieldbreaker: concentrated armour/shield contact sparks.
- Ground Slam: reusable heavy ground impact.
- Relentless Assault: short trails on confirmed hits.
- Executioner's Strike: heavy execution arc and impact.
- War Incarnate: intensified weapon trails and footfall dust, not a screen-filling aura.

## 4. Archer/Rogue visual identity

Fast, precise, restrained and readable. Ordinary attacks should not fill the screen.

### Marksman
- Precision Shot: narrow high-speed arrow path and precise impact.
- Quick Draw: bowstring snap and rapid arrow.
- Piercing Shot: continuous narrow path with per-target confirmed pass-through accent.
- Mark the Prey: small anchored target mark.
- Rain of Arrows: staggered thin descending paths and distinct ground impacts.
- Explosive Arrow: clear contact point and compact radial debris.
- Deadeye: short focus/reticle cue, no heavy screen vignette.
- Phantom Volley: staged afterimage arrows and staggered launch.
- Ultimate **Heaven's Judgement:** empowered marker arrow followed by waves of precision arrows; extra strikes on marked valid targets.

### Assassin
- Backstab: short rear-position slash arcs and compact impact.
- Shadowstep: silhouette collapse and reassembly at destination.
- Venom Blade: restrained poison sheen and droplets only on confirmed hits.
- Smoke Bomb: ground-hugging smoke that thins quickly and preserves visibility.
- Marked for Death: small dark-violet anchored mark.
- Twin Fang: two crossing dagger trails.
- Vanish: fade into sparse dark motes, then brief reappearance shimmer.
- Execution: decisive narrow slash and short impact hold.
- Ultimate **Thousand Cuts:** several afterimages, rapid slash sequence on marked targets and final reappearance behind primary target.

### Shared Survival
- Evasive Roll: short dust/cloth trace.
- Hunter's Trap: low-profile trap opening and snap.
- Poison Trap: compact trigger burst and low poison mist.
- Survival Instinct: subtle scan ring and threat markers.
- Fleet Footed: brief footfall streaks after evasion.
- Predator's Patience: restrained outline/eye cue while undetected.

## 5. Status effect readability

| Status | Visual cue |
|---|---|
| Burn / Heat | Small flame tongues/embers, intensity follows gameplay stacks |
| Bleed / physical wound | Claude's surface/body wound system; controlled droplets and wound-local marks |
| Blood Debt | UI-first indicator plus subtle caster pulse; design proposal only |
| Fortification | Brief mineral shell/ground pulse |
| Charge | Small branching arcs tied to charge value |
| Alignment | Thin orbital ring and star points |
| Poison | Muted green edge/mist, low opacity |
| Marked | Consistent small target mark |
| Stun / interrupt | Short contact ring and directional hit reaction |
| Stealth | Silhouette distortion and opacity shift |
| Fury | Warm short pulse on gain/spend |
| Focus | Precision glint on qualifying hit only |

## 6. Ultimate structure

Every ultimate should use four design beats:
1. **Telegraph:** clear anticipation and target/area information.
2. **Activation:** character animation and unique sound/VFX signature.
3. **Resolution:** gameplay event drives damage/control/heal and the matching visual event.
4. **Aftermath:** effects taper quickly enough for the next combat beat.

Mastery upgrades should change the visual or mechanical behaviour, not merely increase particle count. Legendary modifiers should alter behaviour (for example, meteor fragments, marked-target arrow focus, a guardian follow-up slam), with corresponding VFX parameter variants.

## 7. Approval and implementation gate

This brief is ready for review, not implementation approval for every listed ability. Before a new school or ultimate enters the game, confirm:
- Its design is approved.
- Its gameplay mechanic and target rules exist or are separately scheduled.
- Its class/specialization eligibility is defined.
- Its animation and audio requirements are known.
- Claude has a feasible implementation plan within the existing FX and combat architecture.
- Performance and accessibility constraints are respected.

Claude owns creation and integration of the actual effects. ChatGPT should review Claude's pushed implementation and evidence, not edit the implementation files.
