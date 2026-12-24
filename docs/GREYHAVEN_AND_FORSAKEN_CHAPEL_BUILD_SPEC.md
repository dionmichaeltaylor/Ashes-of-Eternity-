# Ashes of Eternity — Greyhaven & Forsaken Chapel Build Specification

**Purpose:** shared implementation target for the first two connected playable areas.
**Status:** design specification; not a claim that these features are already implemented.
**Target project:** `crypt/` (Godot 4.7.2, native iPad project).
**Preservation rule:** retain the existing Void Knight, custom motion system, staff choreography, five-school magic renderer, enemy bodies, FX pools and touch HUD. Extend them; do not replace them wholesale.

## 1. Experience goals

**Reuse before rebuilding:** the repository README and level plan describe an existing browser valley in `game/`, including a ruined village, forest, river, roads and multiple locations. Audit that version before authoring new environment content. Identify reusable meshes, textures, layout data, spell behaviour and encounter ideas, then port or adapt suitable material into `crypt/` with correct Godot resource paths and mobile budgets. Do not assume browser assets are directly compatible; validate imports and licensing/credits.

The first two areas should feel like the opening of one coherent dark-fantasy action RPG, not two disconnected arenas.

- **Greyhaven** is warm, ordinary and inhabited before the Ashfall. The player should have time to notice people, routines, animals and small details worth protecting.
- **The Forsaken Chapel** is older, quiet, overgrown and increasingly supernatural. It changes the emotional register from home and community to mystery and danger.
- Both areas share one player, controls, combat, inventory/progression state, quest state and save identity.
- Build a compact, dense vertical slice. Do not inflate the map with empty terrain to claim open-world scale.

## 2. Greyhaven — opening area

### Visual composition

Use the established Greyhaven concept as the benchmark: realistic third-person action-RPG framing, muddy farm track, timber cottages and barns, fenced fields, livestock, wildflowers, windmill, distant ruins and a warm late-day sky with an ominous red cast developing toward the horizon.

Suggested spatial layout:

1. **Arrival lane:** muddy path enters between fields; windmill is a distant landmark and visual navigation anchor.
2. **Farmstead:** barn, fenced livestock, crop rows, tools, water trough and a farmer NPC.
3. **Village green:** cottages around a modest shared space, well or notice board, merchant stall and villagers.
4. **Elira's cottage:** recognizable quest destination and a calm conversation space.
5. **North/east trail:** visible route out toward the chapel valley; initially readable but not over-signposted.
6. **Distant threat line:** ridge/treeline where smoke, silhouettes and warning signals can later appear.

Keep sightlines legible. Use landmarks and path composition rather than relying only on floating markers.

### Ambient life

Implement a small number of convincing reusable behaviours rather than dozens of inert NPCs:

- Villagers walk between a few authored points, pause, look around and resume.
- Farmers use simple work loops near crops or livestock.
- Livestock idle, graze and occasionally move within fenced areas.
- NPCs turn toward the player when approached and use short, non-blocking ambient dialogue.
- Keep navigation and animation inexpensive on iPad.

### Opening beats

1. Player arrives in a peaceful Greyhaven.
2. Player can explore and speak with Elira.
3. First quest introduces a practical village task (for example, checking a missing farmhand or delivering a needed item); keep the tone human and grounded.
4. A distant bell/warning and smoke interrupt the routine.
5. Villagers react; ambient audio and lighting shift.
6. The Ashfall begins. Use a staged sequence with clear player control boundaries, fire/smoke effects and enemy pressure. Do not require a long unskippable cinematic.
7. Player escapes or is overwhelmed according to the existing story plan; transition to the next playable sequence without discarding state.

**Narrative guardrail:** Greyhaven is in Valtheria. Keep the opening focused on the settlement and its people. Do not prematurely explain the Seven Architects, the Vessel or Morvath.

## 3. The Forsaken Chapel — second area

### Visual composition

The chapel should feel like a place that has been abandoned for generations and then disturbed by something recently.

- Forest approach with a clear winding trail.
- Broken stone boundary wall and collapsed gate.
- Overgrown courtyard with roots and wildflowers.
- Ruined gothic chapel facade, broken arches and weathered stone.
- Interior nave with shafts of light, dust/mist and selective magical illumination.
- Side chamber or crypt passage for a short optional discovery.
- Shrine chamber as the main objective.
- A return route or clear exit so the area is navigable rather than a dead-end arena.

Use a restrained palette: damp stone, moss, muted greens, cold blue-grey shadows and controlled violet/celestial accents. Keep the shrine visually distinct without flooding the whole level with purple light.

### Encounter flow

1. Forest approach teaches that enemies can be detected before they engage.
2. Courtyard contains a small patrol encounter with room to manoeuvre.
3. Chapel interior introduces tighter combat and environmental cover.
4. Optional side chamber rewards exploration with lore or a useful item.
5. Shrine chamber contains a stronger named enemy / mini-boss with readable telegraphs.
6. After the encounter, the player interacts with the shrine and receives a first meaningful ability unlock or upgrade.
7. The shrine provides a restrained clue about one Architect, not a full exposition dump.

Do not make every enemy a damage sponge. Give the mini-boss a distinct silhouette, attack rhythm, vulnerability window and readable recovery.

## 4. Animation direction

The native project already has custom motion-capture fitting and procedural staff/body movement. Improve the existing pipeline rather than swapping in unrelated animation clips.

### Locomotion

- Blend idle, walk, jog/run, start, stop and turn states with no hard pose snaps.
- Preserve natural stride cadence and foot contact; avoid foot sliding where feasible.
- Rotate the torso and shoulders with the direction change, not only the root.
- Add subtle idle breathing and weight shifts; keep them restrained.
- Ensure movement follows the camera's horizontal direction if a freely rotating third-person camera is introduced.
- Test on slopes and uneven ground; keep the feet planted and body upright.

### Combat

- Add anticipation before impact and follow-through after impact.
- Distinguish light attack, heavy/charged cast, dodge, hit reaction, stagger and recovery.
- Avoid interrupting every attack with locomotion input; define clear cancel windows.
- Enemies need readable wind-up, attack, recovery and stagger poses.
- Keep root motion / procedural movement consistent with collision and hit detection.

### Staff

The staff is a magical conduit, not a sword. Preserve the existing two-handed keyframed choreography. Casting should use whole-body coordination: feet establish balance, hips and torso rotate, shoulders guide the staff, hands maintain believable spacing. Elemental casting gestures can vary, but avoid arbitrary spinning for every spell.

### Void Knight signature

Preserve the exposed Void Core, shattered breastplate, floating fragments, violet/blue inner light, obsidian motes, enclosed helmet and dark maroon cape. Fragment motion should lag and settle subtly during locomotion, then separate/pulse during powerful casting. Avoid constant high-amplitude jitter.

## 5. Elemental ability targets

The native magic system already defines Fire, Water, Earth, Lightning and Celestial. Use data-driven definitions where practical, and reuse the existing projectile/ribbon/well/FX infrastructure. The list below is a target catalogue, not permission to create 20 cosmetic copies. Each shipped ability must have a distinct gameplay function, telegraph, cost/cooldown, impact response and readable VFX.

| School | Ability | Gameplay identity |
|---|---|---|
| Fire | Ember Bolt | Fast single-target projectile; reliable basic ranged attack. |
| Fire | Flame Arc | Short-range sweeping cone; rewards positioning. |
| Fire | Inferno | Charged area burst; clear wind-up and high cost. |
| Fire | Burning Ground | Temporary hazard zone; area denial, not permanent terrain damage. |
| Water | Tidal Shot | Focused water projectile with moderate impact/knockback. |
| Water | Frost Bind | Applies a short slow or freeze buildup; bosses resist full lockout. |
| Water | Water Veil | Brief defensive mitigation window. |
| Water | Rushing Tide | Forward-moving wave that displaces lighter enemies. |
| Earth | Stone Lance | Heavy piercing projectile with strong stagger. |
| Earth | Earthen Wall | Temporary cover/obstacle; must clean itself up safely. |
| Earth | Root Snare | Ground-targeted restraint with clear warning tell. |
| Earth | Shatterquake | Close/medium area impact with a visible ground pulse. |
| Lightning | Arc Bolt | Very fast projectile with low travel-time uncertainty. |
| Lightning | Chain Spark | Jumps between a limited number of nearby targets. |
| Lightning | Stormstep | Short directional dash with brief recovery; avoid invulnerability abuse. |
| Lightning | Thunderclap | Close-range discharge with a clear radius and strong stagger. |
| Celestial | Starfall | Marked area receives a small sequence of falling projectiles. |
| Celestial | Astral Lance | Focused piercing beam/projectile. |
| Celestial | Gravity Well | Pulls ordinary enemies toward a point; bosses have reduced displacement. |
| Celestial | Astral Shield | Temporary barrier that absorbs a defined amount of damage. |

### First-area spell pacing

- Greyhaven: teach one basic ranged spell and one defensive or utility spell. Do not overwhelm the opening with the full catalogue.
- Chapel: introduce a control spell, an area spell and the shrine reward.
- Keep the other spells discoverable/unlocked later; don't force all 20 into the opening hour.

### Mobile performance

- Pool transient projectiles and particles.
- Cap chain targets and active ground hazards.
- Avoid excessive real-time lights and transparent overdraw.
- Give every temporary construct/effect a deterministic lifetime and cleanup path.
- Add quality scaling for particle counts and light effects.

## 6. Shared gameplay systems

Minimum shared state between the two areas:

- Player health, mana and selected element.
- Inventory and equipment.
- Ability unlocks and cooldown/resource state as appropriate.
- Quest flags and objective progress.
- World event state (including whether the Ashfall sequence has occurred).
- Current area and player spawn/return point.

Use stable IDs for NPCs, interactables, quests, shrines and important world objects. Do not serialize transient particles, pooled projectiles or disposable debris.

## 7. Definition of done

A feature is complete only when it is connected to the playable game and can be exercised.

### Greyhaven
- Player can enter, move around and reach the farmstead/village landmarks.
- At least one NPC interaction and one quest objective work.
- At least one ambient-life behaviour is visible.
- Ashfall sequence can be triggered and produces a meaningful state change.
- Player can leave via a clear route/transition.

### Forsaken Chapel
- Player can travel there from Greyhaven.
- Courtyard and interior are navigable.
- At least one patrol encounter and one named stronger encounter work.
- Shrine interaction works and produces a real reward/state change.
- Optional exploration discovery is present.

### Shared
- Existing staff combat and five-school selection remain functional.
- New abilities are actually castable and affect gameplay.
- Movement/combat animations blend without obvious state breakage.
- Save/load preserves the tested shared state.
- Godot import/parse checks pass; report clearly if device testing has not occurred.

## 8. Implementation priorities if time is limited

1. Playable Greyhaven layout and navigation.
2. Reliable player locomotion and existing combat integration.
3. One complete Greyhaven quest and Ashfall trigger.
4. Playable chapel layout and shrine encounter.
5. A small set of polished new spells across multiple schools.
6. Animation blending and staff casting improvements.
7. Remaining ability catalogue and ambient polish.

A coherent, tested vertical slice is more valuable than a large checklist of incomplete features.
