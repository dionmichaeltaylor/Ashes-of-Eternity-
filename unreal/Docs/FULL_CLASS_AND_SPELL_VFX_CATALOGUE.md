# Full Class and Spell VFX Catalogue

**Target:** Unreal Engine 5.9  
**Camera:** permanent isometric action-RPG camera  
**Design source:** `THREE_CLASS_PROGRESSION_AND_ULTIMATES.md`  
**Status:** VFX production specification; not a claim that Niagara assets or gameplay abilities already exist.

This catalogue extends the Fire/Blood Niagara blueprint into the full approved class architecture. It is intentionally data-driven: each ability should select a reusable system family and supply colour, scale, direction, target, charge and intensity parameters. Do not create a completely bespoke Niagara system for every rank of every spell.

## 1. Global visual language

### Class readability
- **Archmage:** supernatural geometry, elemental forces, ritual motifs, spatial distortion and Void Core fragments. Five elemental disciplines must remain visually distinct at a glance.
- **Warrior:** physical force, weapon trails, ground fracture, dust, sparks, metal impacts and readable directional arcs. Avoid magical-looking floating runes unless the ability explicitly calls for them.
- **Archer/Rogue:** thin, fast projectile paths; precision impact marks; restrained poison; stealth distortion and afterimages. Avoid large screen-filling bursts for ordinary attacks.

### Technical standards
- All VFX are presentation only. Hit detection, damage, healing, status, resource spending and crowd-control remain in gameplay code.
- Niagara systems must expose parameters rather than hard-code per-ability colours and scale.
- Every persistent system needs explicit start, update, stop and cleanup paths.
- Effects must survive invalid target, interrupted cast, death, level transition and actor destruction without orphan components.
- Keep the permanent isometric camera; test silhouette, ground contact and enemy readability at actual gameplay zoom.
- Provide low/medium/high scalability and reduced-flash / reduced-shake options.
- No full-screen flashes, long opaque smoke walls or particle counts that obscure telegraphs.
- Use a shared Niagara system registry/data asset keyed by stable ability ID. Do not scatter content paths across ability code.

## 2. Reusable Niagara system families

| Family | Shared systems | Main use |
|---|---|---|
| Cast | `NS_Cast_Hand`, `NS_Cast_Weapon`, `NS_Cast_Ritual` | Hand/staff/weapon activation |
| Projectile | `NS_Projectile_Trail`, `NS_Projectile_Impact`, `NS_Projectile_ChargedImpact` | Bolts, arrows, thrown weapons |
| Beam/tether | `NS_Beam_Continuous`, `NS_Tether_Endpoints`, `NS_Drain_Stream` | Lightning, blood drain, control |
| Ground | `NS_Ground_Ring`, `NS_Ground_Crack`, `NS_Ground_Field`, `NS_Ground_Spikes` | AoE, walls, traps, impacts |
| Area | `NS_Area_Pulse`, `NS_Area_Vortex`, `NS_Area_Storm`, `NS_Area_Prison` | Fields, storms, nova |
| Summon | `NS_Summon_Rise`, `NS_Summon_Idle`, `NS_Summon_Attack`, `NS_Summon_Death` | Guardians and constructs |
| Mobility | `NS_Dash_Trace`, `NS_Blink_Distortion`, `NS_Afterimage`, `NS_Smoke_Exit` | Dodge, blink, stealth |
| Weapon | `NS_Weapon_Slash`, `NS_Weapon_HeavyImpact`, `NS_Weapon_Parry`, `NS_Weapon_Bleed` | Melee attacks and counters |
| Projectile volley | `NS_Arrow_Flight`, `NS_Arrow_Impact`, `NS_Arrow_Volley` | Bow abilities |
| Status | `NS_Status_Burn`, `NS_Status_Bleed`, `NS_Status_Poison`, `NS_Status_Mark`, `NS_Status_Stun` | Persistent readable status |
| Ultimate | `NS_Ultimate_Charge`, `NS_Ultimate_Release`, `NS_Ultimate_Aftermath` | Reusable ultimate staging |

Each family should support:
- `User.PrimaryColor`, `User.SecondaryColor`, `User.Intensity`, `User.Charge`, `User.Duration`, `User.Seed`, `User.Quality`.
- `User.Start`, `User.End`, `User.Direction`, `User.GroundNormal`, `User.Radius`, `User.TargetActor` where applicable.
- A consistent Niagara naming convention and folder layout.
- Niagara component pooling for repeated short-lived effects where safe.

## 3. Archmage — Fire / Ruin

Palette: hot ivory, yellow, orange, ember red, charcoal smoke. Shape language: tongues, sparks, expanding heat rings, vertical flame columns.

| Ability | VFX direction |
|---|---|
| Ember Bolt | Compact hot-core projectile, tapered flame ribbon and sparse embers; sharp small impact burst. |
| Infernal Lance | Narrow high-speed spear of flame, bright pointed head, compressed wake; piercing impact with a short line scorch. |
| Flame Barrage | Repeated smaller bolts with staggered trails and distinct impact timing; avoid one continuous blob. |
| Cinderstorm | Overhead rotating cloud of cinders, falling streaks and many small ground impacts across a defined radius. |
| Pyre | Ground-targeted vertical flame pillar with a clear circular boundary and pulsing inner column. |
| Meteor Fall | High-altitude ember streak, growing fireball, strong ground contact ring, debris/embers and rising smoke. |
| Flame Sweep | Broad low arc attached to caster/weapon, edge tongues and a ground scorch sweep. |
| Cinder Trap | Low-profile glowing cinder cluster; brief warning pulse before it erupts on trigger. |
| Burning Chains | Several linked flame segments with clear endpoints; each link pulses along the chain. |
| Fire Wall | Continuous vertical flame sheet with a clear floor footprint and turbulent top edge. |
| Infernal Prison | Multiple flame pillars rise around the target boundary; top closes only if gameplay applies containment. |
| Kindling | Small warm ignition pulse on target; subtle burn-status embers. |
| Fuel the Flame | Flame intensifies and briefly draws inward toward caster; readable buff ring. |
| Ashen Momentum | Short ember wake on movement and weapon/spell release. |
| Endless Pyre | Fire ground effects persist longer with a controlled ember cycle; do not enlarge indiscriminately. |
| World in Flames | Mastery overlay: multiple synchronized flame fronts and ember rain, preserving clear safe zones. |
| **Cataclysm (ultimate)** | Staged sequence: sky ignition and target marker; colossal descending meteor; impact flash and expanding ground fracture/heat ring; spreading inferno lanes; secondary fragments only with mastery. Keep player and boss telegraphs visible. |

## 4. Archmage — Blood / Sacrifice

Palette: near-black oxblood, deep crimson, blood red, restrained scarlet highlights. Shape language: viscous droplets, tapered ribbons, pulsing sigils and inward flow. Do not simply tint fire particles red.

| Ability | VFX direction |
|---|---|
| Blood Lance | Dense tapered blood spear with viscous trailing droplets; impact produces directional droplets and dark mist. |
| Hemorrhage | Brief wound pulse and a few heavy droplets per damage tick; no continuous gore spray. |
| Sanguine Nova | Blood gathers tightly around caster, compresses, then expands as a low radial crimson ring and droplet burst. |
| Crimson Rend | Two or three fast curved ribbon cuts following weapon path; dark red impact seam. |
| Bloodstorm | Rotating ring of tapered blood ribbons and droplets around caster; distinct attack pulses. |
| Heartseeker | Thin fast blood needle, narrow dark trail, precise target impact and inward pulse. |
| Crimson Chains | Tapered linked tendrils between endpoints; each link pulses toward target. |
| Blood Snare | Ground sigil with short tendrils rising to ankles; only show restraint if gameplay applies it. |
| Sanguine Prison | Several dark crimson ribbons spiral around target into a cage; leave gaps so silhouette remains readable. |
| Blood Puppetry | Fine tendrils attached to eligible weak target joints; subtle pulsing control lines, not exaggerated gore. |
| Crimson Dominion | Wide ritual ring and several endpoint tendrils to affected enemies; clear boundary and target links. |
| Sanguine Appetite | Small inward-moving droplets/motes when qualifying damage lands. |
| Blood Price | Distinct self-cost pulse at caster, then brighter cast effect; UI must separately show health cost. |
| Crimson Resilience | Tight dark-red shell pulse and a few inward droplets on successful mitigation. |
| Living Reservoir | Slow orbit of a few droplets around caster, increasing density with stored resource. |
| Feast of Blood | Several directional drain streams from valid targets toward caster, terminating at chest/hand focus. |
| **Crimson Ascension (ultimate)** | Dark crimson vortex builds around caster; nearby enemies receive distinct tether ribbons; pulses deal damage; successful hits return vitality visibly along inward streams; final compressed heart-like core bursts into a low ring. Show Blood Debt through UI and a restrained visual meter, not hidden VFX. |

## 5. Archmage — Earth / Creation

Palette: slate, granite, warm mineral highlights, muted moss/amber accents. Shape language: angular shards, fractures, dust plumes, rising slabs and heavy silhouettes.

| Ability | VFX direction |
|---|---|
| Stone Shard | Angular shard launches with grit trail; sharp chip burst on impact. |
| Seismic Rupture | Ground fracture travels along a defined line; sequential stone plates lift and collapse. |
| Stone Spear | Narrow rock spike thrusts from ground or hand; dust and small fragments at base. |
| Shatterquake | Wide ground pulse with radial cracks and staggered slab eruptions. |
| Crystal Barrage | Multiple faceted crystals launch in staggered arcs; cool mineral glints, not magical star particles. |
| Worldbreaker | Heavy overhead/ground strike, large fracture fan and delayed debris fall. |
| Earthen Wall | Slabs rise from a continuous footprint with dust at contact; wall collision remains gameplay-owned. |
| Grasping Roots | Stone-root fingers erupt and curl around ground points; only lock targets when gameplay confirms. |
| Stone Cage | Four to six pillars rise around target and connect with stone crossbars. |
| Stone Guardian | Ground cracks, torso/limbs assemble in distinct stages; fragments settle into idle pose. |
| Living Fortress | Multiple defensive slabs assemble into a curved barrier with slow mineral pulse. |
| Bedrock | Brief compact stone shell at caster feet/torso on proc. |
| Deep Foundations | Ground rings and small stabilizing plates; understated passive cue. |
| Shattering Force | Impact adds angular debris and a delayed crack propagation. |
| Ancient Construction | Small runic/mineral assembly sparks around constructs; restrained, not generic spell glyphs. |
| Unbreakable | Dense stone shell pulse with dust shedding under impact. |
| **Worldforged Colossus (ultimate)** | Large ground fracture and staged rise of colossal guardian; dust curtain kept low; guardian silhouette remains clear; arrival slam emits concentric slab ring; idle runes/eye glow; attack uses heavy arm trails and grounded impact; despawn collapses into inert fragments. |

## 6. Archmage — Lightning / Storms

Palette: electric white, cyan, blue-violet with a small warm-white core. Shape language: branching arcs, sharp zigzags, short-lived ionized glow and thin ground forks.

| Ability | VFX direction |
|---|---|
| Spark | Small instant arc from caster to target, minimal particles. |
| Chain Lightning | Main bolt jumps between validated targets with a visible arc per hop and a short endpoint flash. |
| Thunderbolt | Thick vertical strike with pre-strike ground marker, branching contact forks and brief smoke. |
| Arc Discharge | Short radial arcs from caster, each terminating quickly; readable radius ring. |
| Storm Barrage | Repeated strikes with staggered pre-markers and impact timing. |
| Wrath of the Storm | Focused high-energy bolt and a secondary chain arc; charge state thickens branching. |
| Static Field | Low ground field with sparse crawling arcs along boundary; avoid a bright opaque dome. |
| Disrupt | Quick jagged pulse at target and interrupted-cast spark burst. |
| Blink | Brief ionized silhouette collapse at origin and reassembly at destination; no long portal. |
| Storm Cage | Vertical arcs form a readable polygon/cylinder boundary with intermittent connections. |
| Thunderclap | Fast radial ring with a bright front edge and short outward lightning forks. |
| Conduction | Tiny arc jumps between nearby valid targets when proc occurs. |
| Overcharge | Thin arcs gather around hands/weapon and intensify by charge level. |
| Rapid Current | Short movement streaks and fast small arcs on repeated hits. |
| Residual Energy | Fading ground forks remain briefly after discharge. |
| Living Storm | A few orbiting arcs around caster, pulsing in sync with resource. |
| **Wrath of the Storm (ultimate)** | Target area receives visible strike markers; repeated vertical strikes chain to nearby valid enemies; final large discharge creates a radial branching ground network that fades quickly. Boss hit readability and telegraphs take priority over spectacle. |

## 7. Archmage — Celestial / Eternity

Palette: deep indigo, cool white, pale cyan, restrained violet and star-gold accents. Shape language: orbital paths, geometric lensing, star points, curved gravitational arcs.

| Ability | VFX direction |
|---|---|
| Starfall | Small star projectiles descend in staggered arcs with bright pinpoint impacts. |
| Astral Spear | Narrow luminous spear with a curved star-dust wake; precise impact bloom. |
| Gravity Collapse | Small lensing sphere compresses inward, pulls motes toward centre, then collapses. |
| Comet Strike | Dense comet body with cool tail and a ground impact crater ring. |
| Astral Rupture | A thin spatial seam opens, flashes, then closes with a radial distortion pulse. |
| Nova of Eternity | Expanding layered starburst with a bright core and curved orbital fragments. |
| Gravity Well | Ground-centered lensing ring and inward particle drift; visual pull direction clear. |
| Astral Shield | Thin curved translucent shell with star points at impact locations; avoid full opaque bubble. |
| Comet Dash | Brief comet trail behind player and small starburst at destination. |
| Spatial Prison | Geometric planes form a cage around target; planes pulse at edges. |
| Event Horizon | Dark centre with thin luminous lens ring and inward-bending star motes. |
| Starborn | Tiny orbiting star motes and cool rim light while active. |
| Gravitational Focus | Small inward orbit cue around caster/target. |
| Astral Efficiency | Brief low-intensity star pulse on qualifying cast. |
| Cosmic Echo | Delayed translucent afterimage of a spell trajectory, not a second damaging hit unless gameplay says so. |
| Alignment Mastery | Orbital ring gains a second aligned track at threshold. |
| **Nova of Eternity (ultimate)** | Singularity forms with curved lensing distortion; enemies are pulled only if gameplay applies pull; orbital fragments accelerate; a large cool-white cosmic explosion resolves outward, leaving a short-lived starfield ring. |

## 8. Void Core / Original Vessel

Palette: near-black, deep violet, cold white and restrained electric purple. Shape language: fractured plates, orbiting armour shards, inward/outward energy flow and spatial cracks. Preserve the established Void Knight / Living Vessel identity.

| Ability | VFX direction |
|---|---|
| Void Pulse | Close-range expanding dark ring with a bright violet-white rim and outward debris motes. |
| Core Resonance | Core/armour fragments pulse in sync with elemental cast; no separate screen overlay. |
| Void Absorption | Incoming magic bends into the Core; thin inward arcs and brief plate glow. |
| Shattered Armour | Existing armour fragments separate and orbit with clear attachment/orbit paths; never replace modular equipment meshes. |
| Void Convergence | Two or more elemental trails bend into a single dark centre, then release combined edge colour. |
| Core Overload | Core brightens, plates orbit faster, short spatial cracks and controlled energy leak. |
| Eternal Vessel | Armour fragments lift/orbit, Void energy expands in staged pulses, final close-range Void Pulse. |
| Sovereign Core | High-tier persistent Core pattern with additional orbit layer and controlled ground shadow. |
| **Eternal Vessel (ultimate)** | Character-focused transformation: Core ignition, plate separation, orbit acceleration, expanding Void field, empowered equipped spell accents, then a final Void Pulse. Camera remains isometric; player silhouette remains readable. |

## 9. Architect powers — seven story-gated trees

These are separate from ordinary elemental spell schools. Use the relevant fragment's own shape language.

### Heart of Creation — Aethros
| Ability | VFX direction |
|---|---|
| Restoration | Soft gold-green light gathers at wound points and closes inward; avoid generic green healing fog. |
| Growth | Roots/vines emerge in controlled arcs from ground cracks; leaves and motes sparse. |
| Living Construct | Organic stone/wood forms assemble in stages with luminous growth seams. |
| **Genesis Reborn** | Battlefield restoration pulse expands from caster; damaged ground regains subtle life; living constructs rise at validated summon points. |

### Crown of Dominion — Orathis
| Ability | VFX direction |
|---|---|
| Telekinetic Grasp | Thin force plane and subtle target outline; target movement remains gameplay-owned. |
| Dominion Barrier | Layered angular translucent planes with a clear boundary and impact ripples. |
| Construct Control | Fine force lines connect caster to controlled construct; no puppet strings on unrelated actors. |
| **Absolute Dominion** | Eligible enemies lift with visible force field, pause briefly, then slam on gameplay timing; ground impacts vary by target mass. |

### Veil of Death — Morvath
| Ability | VFX direction |
|---|---|
| Soul Sight | Thin spectral outlines and small soul wisps on revealed targets. |
| Spectral Form | Caster silhouette becomes translucent with trailing soul fragments; preserve readable silhouette. |
| Life Drain | Dark spectral stream travels from target to caster and terminates at chest/hand focus. |
| **Requiem of Souls** | Multiple spectral streams drain valid targets; spectral figures briefly manifest behind the caster and dissolve after the final pulse. |

### Eye of Eternity — Nyxara
| Ability | VFX direction |
|---|---|
| Reveal | Brief lens sweep from caster across scene; hidden targets gain subtle outline. |
| Weakness Mark | Small precise sigil/reticle anchored to target weak point. |
| Foresight | Thin future-position afterimage or trajectory preview, no misleading gameplay telegraph. |
| **Omniscient Revelation** | Scene receives a short scanning pulse; threats and weak points mark in sequence; empowered strikes resolve only on valid gameplay targets. |

### Hand of Matter — Tharion
| Ability | VFX direction |
|---|---|
| Shape Terrain | Ground grid seam and selected terrain section rises/lowers in a clear boundary. |
| Matter Barrier | Angular slabs assemble with dust and mineral edge glow. |
| Construct Forge | Plates and fragments rotate into a stable construct silhouette. |
| **Worldforged** | Large formations assemble from ground, join into a colossal construct, then activate with a heavy ground pulse. Distinguish from Earth guardian through geometric precision and metallic/matter seams. |

### Hourglass of Eternity — Elyndra
| Ability | VFX direction |
|---|---|
| Slow Time | Thin circular temporal field with slowed motes crossing boundary. |
| Displacement | Target silhouette briefly shears into offset temporal copies, then re-aligns. |
| Temporal Echo | A short delayed afterimage repeats a visual movement trace; no duplicate hit unless gameplay defines it. |
| **The Frozen Moment** | Temporal ring expands; eligible enemies/projectiles visibly suspend; brief clock-sand particles hold; temporal strikes resolve in sequence as time resumes. |

### Soul of Creation — Original Vessel
| Ability | VFX direction |
|---|---|
| Architect Convergence | Multiple distinct Architect motifs orbit the Core, each identifiable by its shape. |
| Reality Fracture | Thin spatial cracks reveal restrained light behind the world surface. |
| Sovereign Manifestation | Armour fragments, force planes, spectral motes and matter seams converge into one controlled pattern. |
| **Sovereignty** | Multi-stage convergence of Architect motifs into a single reality-altering strike; preserve target telegraphs and player silhouette; no indiscriminate full-screen whiteout. |

## 10. Warrior — physical VFX library

Shared Warrior palette: steel-white sparks, dust, muted weapon-specific accent colours. Impacts should feel heavy and grounded. Fury is a warm red/orange pulse, not a full magical aura.

### Guardian — Sword and Shield
| Ability | VFX direction |
|---|---|
| Shield Bash | Compact shield-face spark and short ground shock ring. |
| Parry / Counter | Sharp metallic contact spark, brief directional arc and counterattack trail. |
| Shield Wall | Subtle defensive edge around shield, small impact ripples on blocks. |
| Defensive Stance | Restrained Fury/guard pulse around feet and shield rim. |
| **Iron Dominion** | Shield slam creates wide low shockwave and ground dust; a short protective shell pulse follows; counterattacks receive crisp metallic arcs. |

### Destroyer — Great Weapons
| Ability | VFX direction |
|---|---|
| Heavy Cleave | Broad weapon-aligned trail with dust wake and heavy contact sparks. |
| Armour Breaker | Concentrated impact flash and short armour-fragment sparks at hit point. |
| Ground Slam | Weapon-ground contact crater ring, dust column and radial debris. |
| Executioner's Strike | Overhead arc and delayed contact shock; target hit reaction must match gameplay. |
| **Executioner's Judgment** | Colossal overhead strike, ground fracture fan, expanding shockwave and falling debris; no prolonged camera takeover. |

### Berserker — Dual Wield
| Ability | VFX direction |
|---|---|
| Twin Combo | Two distinct fast trails with alternating hand colours/angles. |
| Whirlwind | Circular paired weapon ribbons with a clear outer radius and brief dust lift. |
| Relentless Assault | Stacked short weapon trails and Fury pulses on confirmed hits. |
| Frenzy | Faster, brighter but still thin trails; avoid a permanent opaque aura. |
| **Bloodstorm** | Rapid spinning assault with layered dual trails, moving dust ring and finishing cross-cut; use physical red steel accents, not Blood-school tendrils. |

### Ravager — Axe Mastery
| Ability | VFX direction |
|---|---|
| Cleave | Wide axe arc and low dust wake. |
| Wound | Small dark-red edge flash and restrained bleed droplets on confirmed wound. |
| Disrupt | Sharp impact spark and short radial stagger ring. |
| Execution | Heavy axe descent with target-centered impact and brief ground crack. |
| **Headsman's Reckoning** | Long line cleave with strong axe trail, ground split along attack lane and distinct wounded-target execution accent. |

Shared Warrior abilities:
- **Charge:** low dust wake, weapon trail and strong contact burst.
- **War Cry:** expanding low-frequency ring and short chest/shoulder pulse; no giant glowing glyph.
- **Whirlwind:** weapon trail family reused with spin speed and radius parameters.
- **Shieldbreaker:** concentrated shield/armour impact sparks and fracture lines.
- **Ground Slam:** reusable heavy ground impact.
- **Relentless Assault:** short confirmed-hit trails, not constant particles.
- **Executioner's Strike:** reusable heavy execution arc.
- **War Incarnate:** controlled Fury aura, weapon trail intensification and heavy footfall dust.

## 11. Archer/Rogue — Marksman

Palette: natural steel/wood, pale feather-white, subtle amber precision accents. Arrow paths must be thin and fast.

| Ability | VFX direction |
|---|---|
| Precision Shot | Narrow fast arrow trail, tiny air wake, sharp impact spark. |
| Quick Draw | Short bowstring snap and rapid arrow trail; minimal muzzle flash. |
| Piercing Shot | Thin penetrating trail; each confirmed target gets a small pass-through spark. |
| Mark the Prey | Precise target reticle/mark anchored above weak point; no large floating icon in world. |
| Rain of Arrows | Many thin descending paths with staggered ground impacts; keep safe zones readable. |
| Explosive Arrow | Small arrow trail, clear contact flash, compact radial debris burst. |
| Deadeye | Brief eye/reticle focus and subtle weapon highlight; avoid screen vignette. |
| Phantom Volley | Several afterimage arrows form behind bow, then launch in a clear staggered fan. |
| **Heaven's Judgement** | Empowered arrow rises/marks target zone; precision arrow rain lands in distinct waves; marked targets receive focused additional arrows. Use a bright but brief final strike. |

## 12. Archer/Rogue — Assassin

Palette: charcoal, muted violet, restrained poison green. Shape language: thin cuts, smoke folds, short afterimages and precise target marks.

| Ability | VFX direction |
|---|---|
| Backstab | Very short dual slash trails at target rear; compact impact spark. |
| Shadowstep | Silhouette collapses into dark motes at origin and reforms behind target; no long portal. |
| Venom Blade | Thin poison sheen on blade, small droplets on confirmed hit, subtle poison-status pulse. |
| Smoke Bomb | Ground-hugging smoke puff expands quickly then thins; maintain visibility at isometric zoom. |
| Marked for Death | Small dark-violet target mark and brief inward pulse on application. |
| Twin Fang | Two narrow crossing dagger trails, rapid paired impact accents. |
| Vanish | Caster silhouette fades into a few dark motes; reappearance has a short edge shimmer. |
| Execution | Thin decisive slash arc and short hit-stop accent; no excessive gore. |
| **Thousand Cuts** | Multiple short-lived afterimages appear around marked targets; thin rapid slash trails land in sequence; Assassin reappears behind primary target for final strike. Gameplay owns teleport, hit count and damage. |

Shared Survival:
- **Evasive Roll:** brief dust/cloth trail at ground contact.
- **Hunter's Trap:** low-profile metal/rope trap opening and snap; clear footprint.
- **Poison Trap:** small ground canister/needle burst and low poison mist.
- **Survival Instinct:** subtle expanding scan ring and brief edge markers on detected threats.
- **Fleet Footed:** short footfall streaks after evasion, no persistent aura.
- **Predator's Patience:** restrained dark outline/eye glint while undetected; do not reveal the player to enemies visually.

## 13. Status and reaction visual rules

| Status | Presentation |
|---|---|
| Burn / Heat | Small flame tongues and embers attached to valid body sockets; intensity follows stack/threshold. |
| Blood Debt | UI-first indicator plus subtle dark crimson pulse at caster; never obscure health. |
| Bleed | Occasional small droplets on confirmed ticks; low frequency. |
| Fortification | Brief stone/mineral shell pulse on gain/mitigation. |
| Charge | Small arcs around caster/weapon, intensity tied to charge value. |
| Alignment | Thin orbit ring and star points, threshold-driven. |
| Poison | Muted green edge/mist, small bubbles only at high intensity. |
| Marked | Clear small target reticle or anchored sigil; consistent across classes. |
| Stun / Interrupt | Short impact ring and directional body spark; no prolonged star halo. |
| Stealth | Silhouette distortion and opacity shift, not a large smoke cloud. |
| Fury | Short warm red/orange pulse on gain/spend and heavy attack. |
| Focus | Small clean precision glint on qualifying hit; do not show on every arrow. |

## 14. Ultimate production template

Each ultimate needs a data definition containing:
- Stable ability ID and class/specialization/tree restriction.
- Activation, charge, release and aftermath system references.
- Animation montage and audio event references.
- Targeting/area indicator references.
- Duration, radius and intensity parameters.
- Gameplay-owned damage/control/heal/resource behaviour.
- Camera emphasis request (duration/intensity), subject to accessibility settings.
- Mastery and legendary modifier overrides.
- Cancellation/cleanup policy.

Each ultimate should be implemented in four stages:
1. **Telegraph:** clear warning and anticipation; player retains control where design requires.
2. **Activation:** character animation and spell/weapon signature.
3. **Resolution:** gameplay event triggers impact/strikes/constructs.
4. **Aftermath:** particles and sound taper without obscuring the next encounter beat.

## 15. Asset build order

Build and validate in this order to reduce dependencies:
1. Shared materials: fire flipbook, ember, smoke, blood droplet mesh, blood ribbon, stone, lightning arc, celestial star, void distortion, weapon spark, arrow trail, poison, stealth.
2. Shared system families: cast, projectile, impact, ground ring/crack, tether/beam, dash/afterimage, status.
3. Five Archmage disciplines and Void Core.
4. Warrior weapon families and four ultimates.
5. Marksman and Assassin families and two ultimates.
6. Seven Architect trees and ultimates.
7. Mastery/legendary variants as parameter overrides.
8. Integrate audio, animation notifies, gameplay events and quality settings.

## 16. Performance and QA matrix

Test each family at low/medium/high quality and test simultaneous effects:
- 3, 8 and 15 active spell/ability effects.
- 1, 3 and 5 simultaneous persistent beams/tethers.
- One ultimate plus ordinary combat effects.
- Multiple enemies with burn/bleed/poison/mark status.
- Dark and bright environments, indoor and outdoor Greyhaven.
- Permanent isometric camera at gameplay zoom and maximum supported zoom-out.
- Keyboard/mouse and controller.
- Reduced flash, reduced shake and low-effects settings.

Measure frame time, GPU/CPU cost, Niagara component count, overdraw and memory. Avoid claiming a budget is met without profiler capture. On Low, reduce spawn rate and disable distortion/ribbon secondary layers while preserving ability shape and gameplay information.

## 17. Delivery and evidence

For each implemented system:
- Save the actual Niagara system, emitter and material assets in the project.
- Register the asset under its stable ability ID.
- Compile the project in UE 5.9.
- Trigger it in actual playable gameplay.
- Capture genuine in-engine footage and screenshots from the approved camera.
- Record whether the effect is prototype, integrated, tested or approved.
- Document any manual editor steps that could not be automated.

**Important:** this catalogue defines the intended VFX for all named abilities in the approved design. It does not claim the abilities themselves, Niagara assets, animations, audio or gameplay logic already exist. Claude should build and validate incrementally, and report exactly what is real in the project.
