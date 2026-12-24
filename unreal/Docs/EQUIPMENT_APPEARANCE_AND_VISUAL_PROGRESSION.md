# Equipment appearance and character visual progression

**Status:** Approved owner direction; implementation specification.
**Target:** Unreal 5.9 project, permanent isometric camera.
**Relationship:** Complements `THREE_CLASS_PROGRESSION_AND_ULTIMATES.md` and `THREE_CLASS_IMPLEMENTATION_HANDOFF.md`.

## Owner-approved direction

The current Void Knight / Archmage model and appearance are temporary demo presentation. They are not the final fixed player-character design and must not become a hard-coded identity or permanent outfit.

The player's visible appearance must respond to equipped gear. Finding and equipping an item should be capable of changing the character's silhouette, materials, colour palette, detail and weapon presentation in the actual game.

This is a core RPG requirement, not a later cosmetic extra.

## Player visual composition

Separate the character into three layers:

1. **Base character:** The underlying playable body, proportions, skeleton, skin and class identity. It should not contain the demo armour as inseparable geometry.
2. **Equipment appearance:** Visible meshes/materials driven by the items currently equipped.
3. **Cosmetic overrides:** Optional appearance choices that can be independent of an item's gameplay stats, subject to clear transmog/unlock rules.

Do not confuse a class's visual identity with one mandatory outfit. Classes and specializations should have recognizable design languages, but players must be able to build varied appearances through equipment.

## Visible equipment slots

Plan for modular, independently changeable slots where the asset pipeline supports them:

- Head / helmet
- Chest / torso
- Shoulders
- Hands / gloves
- Legs
- Feet / boots
- Back / cloak, mantle or other back item
- Main-hand weapon
- Off-hand weapon / shield where supported
- Belt and visible accessories / ornaments where supported

Not every item needs a unique mesh in every slot. Some items can use material variants, attachments, or combined meshes. The important requirement is that the equipped item's visual contribution is represented on the character, rather than being only a stat entry in inventory.

Weapons must be visibly equipped and have sensible held, sheathed, stowed or casting presentation for the relevant class and animation state.

## Class and specialization visual identity

- **Archmage:** Robes, layered spell armour, arcane metals, ritual garments, elemental/Architect motifs and staff-focused silhouettes. Heavy armour is still possible if designed as a real equipment family.
- **Warrior:** Armour weight, shields, weapon harnesses, plate/leather combinations and silhouettes should support Guardian, Destroyer, Berserker and Ravager identities.
- **Archer/Rogue:** Layered leather, practical field gear, bows/quivers and lighter silhouettes, with Marksman and Assassin variations.

These are art-direction anchors, not rigid restrictions. Do not make every character of a class look identical.

## Demo appearance handling

- Keep the current demo Void Knight/Archmage appearance available as a development reference and temporary starting outfit if useful.
- Do not bake its chest opening, floating armour fragments, helmet, cape or staff into the permanent base body.
- Those elements may later become a specific named armour set, cosmetic, class starting set or lore-related visual effect if deliberately approved.
- The exposed Void Core is a character/lore feature that can be represented independently from the chest armour. Armour should be able to cover, frame, expose or interact with it according to the design of each item.
- New armour must not be forced to inherit the demo's black/purple palette or silhouette.

## Technical implementation direction

First inspect the current character Blueprint, skeletal mesh, skeleton, animation blueprint, equipment/inventory code, save record and asset import conventions. Do not assume a particular mesh-merging or attachment approach before inspecting the actual assets.

Prefer a data-driven equipment definition with stable item IDs and fields such as:

- Equipment slot and compatible class/specialization constraints.
- Gameplay stats, affixes, rarity and upgrade data (where applicable).
- Visual mesh or modular part reference.
- Material/texture overrides and optional tint parameters.
- Socket attachment data for weapons, shields, cloaks and accessories.
- Animation or presentation tags where required.
- Optional cosmetic identity / transmog reference.

The equipment system should own equipped-item state. A visual equipment component (or a similarly clean extension of the existing character/equipment architecture) should translate that state into visible mesh parts, materials and attachments. Keep gameplay stats and visual assembly related through the item definition but independently testable.

Use the project's existing Unreal conventions and avoid introducing a parallel inventory/equipment framework if one already exists.

### Asset and runtime considerations

- Prefer modular skeletal meshes that share a compatible skeleton where practical.
- Use attachment sockets for weapons, shields and suitable accessories.
- If mesh merging, leader-pose components or another optimization is appropriate, choose based on the actual assets and profiling.
- Avoid unnecessary per-frame work. Rebuild visuals when equipment or cosmetic state changes.
- Define sensible fallbacks for missing meshes/materials so an item cannot make the character invisible or break the game.
- Support LODs, material instance reuse and memory-conscious asset loading.
- Keep silhouette and readability strong from the approved isometric camera distance.
- Ensure armour does not visibly clip badly during the supported locomotion, casting, dodge and combat animations.

## Persistence and gameplay rules

- Save stable equipped item IDs and cosmetic override IDs, not transient mesh object references.
- On load, resolve item definitions and rebuild the character's visible equipment.
- Equipping/unequipping must update both gameplay stats and appearance consistently.
- Validate slot compatibility and class restrictions in gameplay code, not only in UI.
- Do not allow a cosmetic override to bypass gameplay restrictions or grant stats.
- If transmog is implemented, clearly separate the item's source stats from its displayed appearance and preserve ownership/unlock validation.
- Missing or retired item IDs must resolve safely through a migration/fallback path.

## Implementation sequence

1. **Audit:** Identify current character mesh setup, skeletal assets, sockets, animation blueprint, equipment/inventory data, save integration and any existing modular character work.
2. **Foundation:** Define stable equipment slots and item visual data in the existing item architecture.
3. **One end-to-end proof:** Implement one visible head or chest equipment swap plus one weapon swap, including equip/unequip, stat update, save/load and isometric readability.
4. **Modular coverage:** Add the remaining armour slots and class-specific weapon/back attachments as assets become available.
5. **Cosmetic layer:** Add cosmetic overrides/transmog only after ordinary equipment visuals and persistence are reliable.
6. **Content production:** Build coherent armour families, class/spec variants, material tiers and distinctive rare/legendary sets.

Do not mass-produce placeholder armour just to fill every slot. A small number of high-quality, visually distinct sets is preferable.

## Acceptance criteria

- Equipping a different visible armour item changes the in-game character's appearance.
- Equipping a different weapon changes the visible weapon and correct attachment/holding presentation.
- Different slots can be changed without resetting unrelated equipment.
- Appearance updates immediately after equip/unequip and reconstructs correctly after save/load.
- Gameplay stats remain correct and independent from cosmetic overrides.
- The demo Void Knight appearance is not hard-coded as the only player appearance.
- The current isometric camera keeps the equipment readable at gameplay distance.
- Supported animations do not produce unacceptable clipping or broken attachments.
- Build and runtime results are verified in Unreal; record actual evidence and known limitations. Do not claim this system is implemented until these checks pass.

## Required audit response

Before implementation, report exact source and asset paths for the current character mesh, animation setup, equipment/inventory and save systems. Recommend the smallest safe integration with the existing code. If the project currently has no real modular character assets, state that clearly and identify the first asset requirements rather than pretending the visual system is complete.
