# Production Packet 004 — Equipment That Appears on the Vessel

**Priority:** High  
**Type:** Design and implementation investigation  
**Owner:** Claude implements on the owner's PC; ChatGPT reviews the design and evidence.  
**Depends on:** Packet 002's character asset/import findings. This packet may be investigated in parallel, but do not implement over an unresolved character pipeline.

## Goal

Establish the smallest reliable foundation for equipment to change the Vessel's visible appearance. Equipped armour, helmets, weapons and off-hand items must be represented on the character in the world, not only as inventory icons or stats. The opening character is the Vessel in basic rags. The menu's Void Knight look is not the starting outfit and is not canonical story identity.

## Non-negotiable constraints

- Preserve the permanent isometric camera and the existing movement, casting and dodge behaviour.
- Do not rewrite movement or animation systems.
- Do not add new lore, item names, rarity lore or story claims.
- Do not import Fab/Epic/Quixel assets into this public repository.
- Keep body, clothing and equipment modular. Do not bake the starting rags or later armour permanently into one character mesh.
- Do not create visual clipping as a shortcut. Gear must fit the existing skeleton and silhouette.
- Do not claim runtime success without a local Unreal test.

## First: inspect and report

Before coding, inspect the current player character, skeleton, mesh import path, materials, inventory/equipment data, save format and character-screen implementation. Identify existing reusable classes and exact files. Report:
1. Which class owns equipped-item state?
2. How item definitions are represented today.
3. Whether equipment is already persisted in saves.
4. How the character mesh and material instances are assembled.
5. Whether weapon attachment sockets exist and which are used.
6. Which source files are Claude-owned under `Docs/REVIEW.md`.

Do not invent a second inventory/equipment system if one already exists.

## Proposed slot contract

Treat these as design slots, not a demand to implement every slot immediately:

| Slot | Visible result |
|---|---|
| Head | Helmet, hood, crown or no item |
| Chest | Tunic, robe, cuirass or other torso layer |
| Hands | Gloves, bracers or wraps |
| Legs | Trousers, greaves or other leg layer |
| Feet | Boots |
| Back | Cape, cloak or pack |
| Main hand | Staff, sword or other held weapon |
| Off hand | Shield, focus or other held item |

The first playable baseline needs only the starting rags and the existing staff. Implement the data contract so additional slots can be added without redesigning the player.

## Visual assembly rules

- Keep the body mesh and clothing/equipment pieces independently replaceable.
- All wearable meshes must use the player's existing skeleton where practical. If a separate skeleton is unavoidable, document the retarget/attachment plan before proceeding.
- Use named sockets for held items; do not hard-code world offsets in tick.
- Equipment visibility must be driven by equipped state, not by menu state.
- Unequipping a slot must restore the appropriate underlying body/clothing layer.
- Avoid duplicate surfaces occupying the same space. Define an explicit layer/visibility rule for each slot.
- Preserve the existing material quality and dark-fantasy realism. No bright placeholder colours in an approval build.
- Helmet/hood changes must visibly affect the head silhouette. Weapon swaps must visibly change the held weapon.
- Do not add cloth simulation unless it is stable and affordable on the target PC.

## Starting outfit acceptance

The Vessel starts in:
- coarse, worn medieval tunic;
- simple trousers;
- cloth belt;
- forearm/hand wraps;
- worn boots;
- no armour plates, no helmet, no cape, no Void Knight identity.

The outfit should read as practical, poor and weathered, not as clean peasant cosplay. Keep seams, hems and fabric thickness believable at the approved isometric camera distance. No exposed modern fasteners or decorative fantasy armour.

## Implementation sequence

1. Complete the inspection report and identify current asset/skeleton constraints.
2. Establish or confirm equipment-slot data and save persistence using existing project patterns.
3. Implement only the minimum modular visual assembly needed for the starting outfit and staff.
4. Add one controlled test swap for a visibly different head or chest item, using an existing local asset if available. If no suitable asset exists, report the blocker; do not fabricate a finished asset from a placeholder.
5. Verify equip, unequip, save, load, and visual result.
6. Capture gameplay footage from the permanent isometric camera.

## Acceptance checks

- The starting outfit is visible in-world and is not the menu armour.
- At least one equipment change visibly changes the character in-world.
- Equipment state survives save/load if the current save architecture supports it; if not, document the exact gap and propose the smallest migration.
- Held staff remains correctly attached during idle, walk, run, cast and dodge.
- No obvious clipping in idle, walk, run, turn, dodge and casting shots.
- No changes to camera, map bounds, movement timing, spell release timing or combat balance.

## Evidence required

Record exact branch/commit, files changed, build result, Unreal version, test steps, save/load outcome, screenshots/short footage, clipping observations and anything not tested.

**This packet defines the visual equipment contract. It does not approve a final armour design or author new canon.**
