# Production Packet 016 — Greyhaven: Liberated Village and Permanent Hub

**Priority:** High — accepted canonical direction  
**Project:** Ashes of Eternity  
**Target:** Unreal Engine 5.9, existing C++ project  
**Implementation owner:** Claude on the owner's PC  
**Design / review owner:** ChatGPT  
**Implementation branch:** `unreal/phase-1`

## 1. Canonical direction

Greyhaven is not a disposable tutorial village. It is the game's permanent central hub and the Vessel's home base throughout the campaign.

Greyhaven begins as a threatened settlement. The opening sequence introduces the village and its people while an immediate hostile presence makes normal village life impossible. Once the player clears the immediate enemy threat, Greyhaven is liberated and becomes the functioning central hub. It remains a place the player returns to between expeditions.

The hub can evolve as the campaign advances: residents return or become available, services open, and the settlement visibly improves. These developments must be tied to approved story/progression milestones, not invented lore.

This packet formalizes the accepted design direction. It does not authorize new plot, named characters, factions, quests, or world geography.

## 2. Required staged experience

### Stage A — Threatened Greyhaven

- Preserve the established Greyhaven opening and existing starting-area footprint.
- Present the village as unsettled / threatened through existing approved art, NPC behaviour, sound, lighting and enemy placement.
- Keep existing opening-area functionality and onboarding intact.
- Do not invent a specific attack history or explain the cause of the threat unless that information already exists in approved canon.

### Stage B — Liberation trigger

- Identify the actual gameplay objective / encounter condition that represents clearing the immediate enemy presence.
- Inspect existing quest, objective, world-state and save architecture before implementation.
- Do not create a parallel progression framework if an existing system can own the state.
- Define one authoritative, saveable Greyhaven liberation state.
- Trigger liberation only when the approved encounter/objective condition is genuinely satisfied. Do not use a timer, arbitrary player proximity, or a debug-only shortcut as the shipping trigger.
- Ensure the trigger is idempotent: re-entering, reloading or receiving duplicate events must not replay the transition or duplicate rewards/NPCs.

### Stage C — Liberated central hub

After liberation:
- Greyhaven becomes a safe, functioning hub for ordinary non-combat activity.
- Merchant and blacksmith services from Packet 006 become available according to their implemented prerequisites.
- Residents and daily routines from Packet 007 can occupy the village and respond to the new state.
- The player can return to Greyhaven from later game areas using the project's approved travel/level flow; do not invent fast travel if no such system exists.
- Existing storage, rest, interaction and equipment systems may be exposed if they already exist. Do not invent full systems as hidden scope.
- Combat readability and the permanent isometric camera remain unchanged.

### Stage D — Campaign evolution

- Support future milestone-driven changes to the hub without hard-coding story content into unrelated systems.
- Candidate change categories: resident availability, service availability, repaired / improved set dressing, ambient activity, and approved dialogue availability.
- Use data/configuration or the existing progression architecture where practical.
- Keep future milestone IDs / conditions unresolved until approved story progression data is available. Do not invent act names, quest names, characters, or unlock rewards.
- Changes should be persistent across save/load and consistent when the player revisits Greyhaven.

## 3. Technical investigation before implementation

Inspect and report on existing:
- `AOEWorldStateSubsystem` and `AOEWorldStateTypes`
- `AOESaveGame` and `AOESaveSubsystem`
- quest / objective / progression classes and any current encounter completion events
- level travel / return-to-hub flow
- NPC spawn, persistence and interaction systems
- merchant / blacksmith implementation from Packet 006 and resident systems from Packet 007, if available

Do not assume a class or feature exists merely because its name appears above. Report the actual classes, data and ownership boundaries found.

Before changing code, provide a concise architecture proposal identifying:
1. The authoritative liberation state and its owner.
2. The exact encounter/objective event that sets it.
3. How NPCs and services query the state.
4. How state is saved and restored.
5. How later milestone-driven hub changes will be represented.
6. Any missing prerequisite that blocks implementation.

## 4. Visual and experiential requirements

- The change from threatened settlement to liberated hub must be perceptible in gameplay, not only represented by a hidden boolean.
- Use existing environment assets and current map bounds. No map expansion.
- Convey the change through appropriate NPC presence/routines, shop availability, ambience and approved set-dressing changes.
- Avoid an abrupt cinematic or forced camera change. Preserve player control and the permanent isometric camera.
- Do not make the village feel magically rebuilt in one instant. Prefer a clear liberation transition followed by gradual, milestone-driven improvements.
- Do not make Greyhaven invulnerable to every possible future story event; future threats are a story-design question and must remain unresolved until approved.

## 5. Dependencies and scope boundaries

- Coordinate with Packets 006–015. Packet 015 is the initial starting-area integration gate; this packet adds the long-term hub lifecycle and persistence requirements.
- Packet 006 owns merchant / blacksmith service implementation.
- Packet 007 owns NPC routines and daily life.
- Packets 008–013 own weather, world response, layout, interactables, sound and lighting.
- Packet 014 owns opening-area onboarding.
- This packet owns the hub's liberation state, lifecycle, persistence, and integration contract. It must not duplicate the systems owned by those packets.
- Do not change the camera, expand the map, add unapproved lore, or replace gameplay with a cinematic.
- Do not create placeholder systems and report them as complete.

## 6. Acceptance criteria

1. The current opening Greyhaven experience remains playable and consistent with approved canon.
2. A real, approved gameplay condition transitions Greyhaven from threatened to liberated.
3. The transition is safe against duplicate execution and behaves correctly on save/load.
4. Liberated-state NPC and service availability integrates with the existing systems rather than duplicating them.
5. The player can leave and return through the existing supported travel flow, with hub state preserved.
6. Future hub changes have a documented extension point, but no unapproved story milestones are invented.
7. The change is visible in recorded in-game footage.
8. Build and runtime tests are performed on the owner's PC; results are reported accurately.

## 7. Required Claude report

- Architecture findings and the classes / assets inspected.
- Proposed state owner, trigger, persistence and extension mechanism.
- Files changed and commit SHA.
- Unreal version and build result.
- Test steps for liberation, duplicate trigger handling, save/load, leaving and returning.
- Before/after gameplay footage or screenshots.
- Known issues, blockers and anything not tested.

**Do not claim this packet is complete until the liberation transition and persistence have been run in Unreal and supported by footage.**
