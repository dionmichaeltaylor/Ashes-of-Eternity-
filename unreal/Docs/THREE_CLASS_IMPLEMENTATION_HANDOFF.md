# Implementation handoff — three-class progression

**Target branch:** `unreal/phase-1`  
**Design source:** `Docs/THREE_CLASS_PROGRESSION_AND_ULTIMATES.md`  
**Status:** Audit and implementation planning request. No gameplay code is changed by this handoff.

## Owner direction

Proceed with the approved three-class architecture:

- **Archmage** replaces Void Knight as the playable class label. Preserve the protagonist's Void Knight / Original Living Vessel lore and visual identity.
- **Warrior** has locked weapon specializations: Sword & Shield / Guardian, Great Weapons / Destroyer, Dual Wield / Berserker, Axe / Ravager.
- **Archer/Rogue** is one class with Marksman and Assassin specializations plus shared Survival.
- Only Archmage accesses the five full disciplines (Fire, Blood, Earth, Lightning, Celestial), Void Core and the seven Architect powers.
- Level cap 100, eight active ability slots, paid respec.
- Every specialization and every Archmage discipline/Core/Architect tree has a distinctive flashy ultimate.

## Audit findings from the current branch

The existing code should be extended, not discarded. The current Unreal branch already contains:

- `Progression/AOEProgressionTypes.h`: attribute, skill, perk, class and save-record types.
- `Progression/AOEProgressionCatalogue.cpp` and `AOEProgressionTable.inl`: existing class/perk catalogue.
- `Progression/AOEProgressionComponent.h/.cpp`: class choice, XP, attributes, skill XP, perk purchase and stat calculation.
- `Magic/AOESpellDefinition.h/.cpp`: data-driven spell definition foundation.
- `Characters/AOEAttributeSet.h/.cpp`: GAS attributes.
- `Characters/AOEVoidCoreComponent.h/.cpp`: existing Void Core component.
- `Characters/AOECharacter.h/.cpp`: current player character and combat/input integration.
- Existing staff, fire projectile, combat, save and HUD systems.

### Important conflicts to resolve before implementation

1. Existing progression types currently describe six attributes as Strength, Agility, Intelligence, Vitality, Endurance and Willpower. The approved design uses Strength, Agility, Vitality, Intelligence, Willpower and Attunement. Propose a save-compatible migration; do not silently rename or drop saved attributes.
2. Existing `FAOEClassDefinition` says class skills are starting points, never limits, and comments that any class can learn every skill/perk. This conflicts with the approved class restrictions and weapon specialization locks.
3. Existing skill enum includes Swords, Bows, Staffs, Blood, Dark, Storm, Pyromancy, Earth, Celestial, Survival and Sorcery. Map/retire legacy entries deliberately. Preserve existing saves where possible.
4. Existing table and DevLog mention ten classes, 119 perks and a Sorcerer/Sorcery system. These are not the approved final class architecture. Audit every existing class/perk before deciding what can be mapped, retained as generic passives, or deprecated.
5. Existing spell definition supports projectile delivery only and the existing implementation has Ember Bolt. Do not imply the full spell catalogue is implemented.
6. Existing Architect/fragment progression must be reconciled with save data and lore. Story unlocks must not be converted into ordinary skill-point purchases.
7. Existing DevLog/Handoff/REVIEW contain older class and magic directions. Update documentation only after verified code/build changes; preserve accurate historical notes and clearly mark superseded decisions.

## Required first milestone: audit report and architecture proposal

Before writing code, inspect the complete relevant source and report:

- Current class IDs, class selection flow and saved class data.
- Existing perk catalogue, requirements and effects.
- Skill XP and character XP progression behaviour.
- Current save format/version and migration constraints.
- Existing GAS attributes/resources and how Mana/Health/Stamina are used.
- Staff/spell casting and how new ability delivery types can be added.
- Existing input mapping and HUD/character screen.
- Existing combat, damage, status, animation and VFX hooks.
- What can be reused, what needs extension, and what genuinely needs replacement.

Then propose the smallest safe implementation sequence. Do not replace the progression component or save system wholesale without a concrete compatibility reason.

## Implementation milestone order

### Milestone A — shared class foundation

- Add explicit canonical class IDs: `Archmage`, `Warrior`, `ArcherRogue`.
- Enforce class skill/ability eligibility in gameplay code, not just UI.
- Add specialization identity and paid respec rules.
- Establish class resource ownership: Archmage Mana (plus Void-specific state), Warrior Fury, Archer/Rogue Focus.
- Add eight-slot ability loadout data and save/load support.
- Keep class choice stable after creation; no class switching.

### Milestone B — Warrior and Archer/Rogue framework

- Warrior weapon specialization locks and Fury loop.
- Archer/Rogue Marksman/Assassin selection, shared Survival and Focus loop.
- Make respec costs and validation authoritative in the progression component/service.
- Add test coverage for prohibited skill/ability purchases and invalid equipment.

### Milestone C — Archmage framework

- Keep Fire, Blood, Earth, Lightning and Celestial disciplines.
- Implement discipline mechanics as separate, testable systems.
- Preserve and extend the existing Void Core component.
- Add story-gated Architect progression with stable fragment IDs.
- Non-Archmage characters must not gain these abilities via gear or generic perk paths.

### Milestone D — ultimates

Start with one representative ultimate per class path to prove the framework, then expand:
- Guardian, Destroyer, Berserker, Ravager.
- Marksman, Assassin.
- Fire, Blood, Earth, Lightning, Celestial, Void Core.
- Seven Architect ultimate signatures.

Ultimate definitions must support charge/activation, cooldown or resource rules, animation, VFX, audio, targeting, damage/control effects, camera emphasis and accessibility settings. Do not hardcode all effects into one monolithic class. Use data-driven definitions and reusable effect/activation components where suitable.

## Quality gates

For each milestone:

- Compile against the project's actual Unreal 5.9 setup.
- Run the actual game and verify the feature in-engine.
- Test save/load, invalid purchases, respec, class restrictions and all eight ability slots.
- Verify the approved permanent isometric camera remains unchanged.
- Test controller and keyboard/mouse where relevant.
- Capture genuine gameplay footage/screenshots.
- Record measured performance and known issues.
- Update `Docs/REVIEW.md`, `Docs/DevLog.md` and `Docs/Handoff.md` only with verified results.

Do not claim compile, runtime, animation, VFX or balance success without actual evidence. Keep visual quality high and preserve current Greyhaven/camera/combat work.

## Deliverables for the first response

1. A concise source audit with exact file paths and current behaviour.
2. A conflict/migration table for existing class IDs, skill IDs, attributes, perks and save records.
3. A recommended C++/data-asset architecture that fits existing code.
4. A milestone plan with the first smallest compilable implementation.
5. Any blocking questions for the owner, limited to decisions that cannot be safely inferred.

**Do not begin broad content implementation until the audit and migration plan are clear.**
