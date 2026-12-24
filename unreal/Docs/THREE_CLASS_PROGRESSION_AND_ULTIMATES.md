# Ashes of Eternity — Three-Class Progression & Ultimate Ability Specification

**Status:** Design baseline for implementation planning  
**Target project:** Unreal Engine 5.9, `unreal/phase-1`  
**Design branch:** `design/three-class-progression`  
**Version:** 1.0

## 1. Purpose and scope

This document establishes the playable class architecture, progression rules, skill-tree structure, class resources, specializations, and ultimate-ability requirements for *Ashes of Eternity*.

It is a design specification, not evidence that these systems are implemented or tested. Preserve existing Unreal gameplay, camera, environment, combat, and character work. Do not replace working systems simply to fit this document. Audit existing code and assets first, then propose an incremental implementation plan.

## 2. Canonical class architecture

There are three playable classes:

1. **Archmage** — the only class with the five full elemental disciplines, Void Core progression, and Architect powers.
2. **Warrior** — weapon-specialized melee combatant with Fury.
3. **Archer/Rogue** — one agile class with Marksman and Assassin specializations, using Focus.

### Naming and lore clarification

The playable magic class is named **Archmage**, replacing “Void Knight” as the class label. The protagonist's established identity, appearance, and lore as the original Living Vessel / Void Knight remain intact. “Archmage” describes the gameplay class, not a retcon of the character's identity.

The Archmage alone can wield the full elemental disciplines and Architect powers. Warrior and Archer/Rogue do not gain those systems through ordinary equipment or skill investment.

## 3. Shared progression rules

- Character level cap: **100**.
- Active ability slots: **8** for every class.
- Respec: paid, using in-game currency.
- All five Archmage elemental disciplines are available from the beginning; powerful nodes are gated by investment and progression.
- Skill points: proposed baseline of one point per level from levels 2–100 (99 standard points). This is a starting economy for prototyping and balancing, not a final immutable number.
- Attribute points are a separate progression currency.
- Story milestones, quests, and Architect fragments may grant unique unlocks or mastery access.
- Do not make core class progression permanently missable.
- Players can equip any compatible unlocked abilities within their class and specialization restrictions.
- Weapon and specialization restrictions must be validated by the equipment/ability system, not only hidden in UI.

### Shared attributes

| Attribute | Primary effects |
|---|---|
| Strength | Physical damage and heavy-weapon effectiveness |
| Agility | Attack speed, movement and evasion |
| Vitality | Maximum health and physical resistance |
| Intelligence | Spell power and magical damage |
| Willpower | Resource capacity/regeneration and magical resistance |
| Attunement | Elemental effectiveness and Architect power |

Attribute scaling must be class-aware and balanced. Avoid one attribute becoming universally optimal.

### Ability slot and input rules

- Eight configurable active ability slots.
- Weapon basic attacks, dodge/evade, potions and consumables are separate from the eight ability slots.
- Players may rearrange abilities outside combat.
- Controller and keyboard/mouse must both be supported.
- Show resource costs, cooldowns, cast/activation state, and unavailable requirements clearly.
- Only one equipped ultimate at a time unless a future design decision explicitly changes this.

## 4. Archmage

**Combat identity:** versatile spellcaster, elemental combinations, battlefield control, high-impact magical attacks.  
**Primary resource:** Mana. Specialized Void abilities may additionally use Void energy or a Core Overload state.  
**Core fantasy:** a mortal vessel carrying powers that can alter the laws of the world.

### 4.1 Elemental disciplines

Each discipline has three branches: Offence, Control, and Mastery. Each discipline has a distinct resource mechanic and one signature ultimate.

#### Fire — Ruin

**Mechanic: Heat / Combustion.** Fire abilities apply Heat. At a threshold, the target combusts, taking burst damage and potentially spreading the effect.

- Offence: Ember Bolt, Infernal Lance, Flame Barrage, Cinderstorm, Pyre, Meteor Fall.
- Control: Flame Sweep, Cinder Trap, Burning Chains, Fire Wall, Infernal Prison.
- Mastery: Kindling, Fuel the Flame, Ashen Momentum, Endless Pyre, World in Flames.
- **Ultimate: Cataclysm** — calls down a colossal meteor, followed by a spreading inferno. Mastery can add fragments or secondary combustion.

#### Blood — Sacrifice

**Mechanic: Blood Debt.** Blood spells build Blood Debt. Certain abilities sacrifice health for stronger effects; successful attacks and recovery effects can repay some debt. Clearly communicate health costs and avoid creating unavoidable death loops.

- Offence: Blood Lance, Hemorrhage, Sanguine Nova, Crimson Rend, Bloodstorm, Heartseeker.
- Control: Crimson Chains, Blood Snare, Sanguine Prison, Blood Puppetry (weaker targets only), Crimson Dominion.
- Mastery: Sanguine Appetite, Blood Price, Crimson Resilience, Living Reservoir, Feast of Blood.
- **Ultimate: Crimson Ascension** — a crimson vortex damages nearby enemies, empowers Blood spells, and restores some vitality through successful attacks while generating substantial Blood Debt.

#### Earth — Creation

**Mechanic: Fortification.** Earth abilities build Fortification, strengthening defensive effects and selected constructs.

- Offence: Stone Shard, Seismic Rupture, Stone Spear, Shatterquake, Crystal Barrage, Worldbreaker.
- Control: Earthen Wall, Grasping Roots, Stone Cage, Stone Guardian, Living Fortress.
- Mastery: Bedrock, Deep Foundations, Shattering Force, Ancient Construction, Unbreakable.
- **Ultimate: Worldforged Colossus** — a colossal stone guardian rises, creates an arrival impact, draws enemy attention, and attacks for a limited duration.

#### Lightning — Storms

**Mechanic: Charge.** Lightning attacks build Charge, improving selected abilities and enabling a discharge at high Charge.

- Offence: Spark, Chain Lightning, Thunderbolt, Arc Discharge, Storm Barrage, Wrath of the Storm.
- Control: Static Field, Disrupt, Blink, Storm Cage, Thunderclap.
- Mastery: Conduction, Overcharge, Rapid Current, Residual Energy, Living Storm.
- **Ultimate: Wrath of the Storm** — repeated lightning strikes bombard a target area, chain between enemies, and culminate in a major discharge.

#### Celestial — Eternity

**Mechanic: Alignment.** Celestial abilities build Alignment, strengthening selected effects at higher thresholds.

- Offence: Starfall, Astral Spear, Gravity Collapse, Comet Strike, Astral Rupture, Nova of Eternity.
- Control: Gravity Well, Astral Shield, Comet Dash, Spatial Prison, Event Horizon.
- Mastery: Starborn, Gravitational Focus, Astral Efficiency, Cosmic Echo, Alignment Mastery.
- **Ultimate: Nova of Eternity** — creates a singularity that pulls enemies inward before releasing a large cosmic explosion.

### 4.2 Void Core tree

The Void Core is unique to the Archmage and central to the protagonist's visual and mechanical identity.

- Void Pulse — close-range Void shockwave.
- Core Resonance — improves elemental spell effectiveness.
- Void Absorption — absorbs a portion of incoming magical damage, subject to balance.
- Shattered Armour — armour fragments provide an offensive/defensive effect.
- Void Convergence — improves elemental interactions.
- Core Overload — temporarily amplifies magical output.
- Eternal Vessel — major Core transformation.
- Sovereign Core — high-tier Void mastery.

**Ultimate: Eternal Vessel.** The Core opens to full potential; armour fragments separate and orbit, Void energy expands, and equipped spells are temporarily enhanced. The sequence ends in a powerful Void Pulse. It must have a defined duration, clear resource/cooldown rules, and readable gameplay.

### 4.3 Architect powers

Architect powers are unlocked through the seven Ebon Reliquary fragments and story progression. They are not ordinary elemental spells and must preserve established lore.

| Fragment / Architect | Tree focus | Signature ultimate |
|---|---|---|
| Heart of Creation — Aethros | Healing, restoration, growth, living constructs | **Genesis Reborn** — creation energy restores the battlefield and manifests living constructs |
| Crown of Dominion — Orathis | Telekinesis, barriers, enemy/construct control | **Absolute Dominion** — lifts and forcefully slams eligible enemies |
| Veil of Death — Morvath | Souls, spectral form, life drain | **Requiem of Souls** — spectral energy drains enemies and manifests spirits |
| Eye of Eternity — Nyxara | Perception, weaknesses, hidden knowledge | **Omniscient Revelation** — reveals and marks threats, then resolves a sequence of empowered strikes |
| Hand of Matter — Tharion | Terrain, matter, constructs | **Worldforged** — massive formations assemble into a colossal construct |
| Hourglass of Eternity — Elyndra | Time manipulation, displacement | **The Frozen Moment** — suspends eligible enemies/projectiles, then resolves temporal strikes |
| Soul of Creation — Original Vessel | Combined Architect mastery | **Sovereignty** — converges Architect powers into a reality-altering attack |

Each Architect tree is smaller than an elemental tree: proposed three active abilities, three passives, and one signature mastery/ultimate. Architect progression is story-gated. Do not place Morvath inside Malachar or imply Morvath is reincarnated as the protagonist.

## 5. Warrior

**Combat identity:** durable, physical frontline combatant with weapon-specific mastery.  
**Primary resource:** Fury, generated through attacks, successful blocks/parries, taking damage, and combat actions. Powerful abilities consume Fury.  
**Magic restriction:** no full elemental disciplines, Void Core, or Architect powers.

### 5.1 Weapon specialization locks

The Warrior chooses a weapon specialization. Advanced abilities and capstones are restricted to the selected path. Changing paths requires a paid specialization respec. Basic equipment use may be broader, but advanced skill access must respect the specialization.

Four paths:

1. **Sword and Shield — Guardian:** defence, blocking, parrying, counters, protection.
   - Signature ultimate: **Iron Dominion** — shield slam creates a defensive shockwave; Warrior gains strong protection and empowered counterattacks.
2. **Great Weapons — Destroyer:** two-handed weapons, heavy attacks, stagger and armour breaking.
   - Signature ultimate: **Executioner's Judgment** — colossal overhead strike fractures the ground and emits a shockwave.
3. **Dual Wield — Berserker:** fast combos, aggressive movement, sustained damage and Fury generation.
   - Signature ultimate: **Bloodstorm** — rapid spinning assault with enhanced movement and finishing strikes.
4. **Axe Mastery — Ravager:** cleaves, wounds/bleed effects, disruption and execution attacks.
   - Signature ultimate: **Headsman's Reckoning** — devastating line cleave with bonus damage against wounded targets and eligible execution presentation.

### 5.2 Warrior progression branches

- **Weapon Mastery:** selected weapon's attacks, combos, counters, specialist abilities and capstone.
- **Warfare:** Charge, War Cry, Whirlwind, Shieldbreaker, Ground Slam, Relentless Assault, Executioner's Strike, War Incarnate.
- **Endurance:** Iron Constitution, Hardened Armour, Second Wind, Defiance, Unbreakable, Battle Hardened, Last Stand.

The shared Warfare/Endurance abilities must be implemented so they complement all four weapon paths without erasing their identities.

## 6. Archer / Rogue

**Combat identity:** agile tactical fighter specializing in ranged precision or close-range assassination.  
**Primary resource:** Focus, generated by precision hits, critical hits, successful evasion, marked-target attacks and maintaining combat momentum.  
**Magic restriction:** no full elemental disciplines, Void Core, or Architect powers.

This is one class with two specializations, not two separate classes.

### 6.1 Marksman

Ranged specialist using bows and precision attacks.

- Precision Shot — accurate high-damage arrow.
- Quick Draw — rapid arrow release.
- Piercing Shot — passes through multiple enemies.
- Mark the Prey — marks target for increased damage.
- Rain of Arrows — area projectile attack.
- Explosive Arrow — explosive impact.
- Deadeye — temporary critical/accuracy enhancement.
- Phantom Volley — powerful multi-arrow attack.
- **Ultimate: Heaven's Judgement** — magically empowered arrow initiates a large targeted rain of precision arrows; marked targets receive bonus strikes.

Mastery: critical chance, projectile speed, penetration, Focus efficiency, range, multi-target damage.

### 6.2 Assassin

Close-range specialist using daggers, stealth, mobility, critical attacks and status effects.

- Backstab — bonus damage from behind.
- Shadowstep — rapid repositioning.
- Venom Blade — poison weapon attacks.
- Smoke Bomb — concealment and breaks enemy targeting where appropriate.
- Marked for Death — increases damage against a target.
- Twin Fang — rapid dual-dagger attack.
- Vanish — temporary stealth.
- Execution — attack against vulnerable enemies.
- **Ultimate: Thousand Cuts** — afterimages rapidly attack marked enemies; Assassin reappears behind the primary target for a final strike.

Mastery: stealth duration, critical damage, poison effectiveness, evasion, movement and execution bonuses.

### 6.3 Shared Survival branch

- Evasive Roll — improved dodge.
- Hunter's Trap — restrains enemies.
- Poison Trap — applies poison in an area.
- Survival Instinct — reveals nearby threats.
- Fleet Footed — improves movement after evasion.
- Predator's Patience — improves damage after remaining undetected.

Both specializations can use the shared Survival branch. Specialization respec changes access to advanced Marksman/Assassin nodes, not the player's class identity.

## 7. Ultimate ability standard — mandatory across all classes

Every specialization must have a distinctive ultimate. Ultimates are a core design requirement, not optional visual polish.

### Ultimate inventory

| Class / path | Ultimate |
|---|---|
| Archmage — Fire | Cataclysm |
| Archmage — Blood | Crimson Ascension |
| Archmage — Earth | Worldforged Colossus |
| Archmage — Lightning | Wrath of the Storm |
| Archmage — Celestial | Nova of Eternity |
| Archmage — Void Core | Eternal Vessel |
| Archmage — Architect powers | One signature ultimate for each of the seven powers |
| Warrior — Guardian | Iron Dominion |
| Warrior — Destroyer | Executioner's Judgment |
| Warrior — Berserker | Bloodstorm |
| Warrior — Ravager | Headsman's Reckoning |
| Archer/Rogue — Marksman | Heaven's Judgement |
| Archer/Rogue — Assassin | Thousand Cuts |

### Presentation requirements

Every ultimate needs:
- Unique activation and character animation.
- Distinct sound signature and audio build-up.
- High-quality VFX, lighting, particles and impact presentation.
- Readable enemy hit reactions: stagger, knockback, interruption or death as appropriate.
- Appropriate ground/environment aftermath where feasible.
- A clear gameplay role and balanced damage/control profile.
- A mastery upgrade that changes or substantially enhances the ultimate.
- A legendary modifier path that can alter its behaviour.

### Camera, readability and accessibility

- Use brief camera emphasis, not prolonged loss of player control.
- Preserve the approved isometric gameplay camera and its smooth follow/zoom/occlusion behaviour.
- Avoid camera changes that hide enemies or make combat unreadable.
- Provide reduced camera shake, reduced flashes and reduced screen effects options.
- Bosses may resist hard crowd control, but should not be blanket-immune to ultimate damage.
- Avoid excessive screen-filling effects that obscure combat telegraphs.

### Ultimate progression

Each ultimate has:
1. Base unlock.
2. Mastery upgrade.
3. Optional legendary modifier(s).

Legendary modifiers should change behaviour, not merely add a percentage damage bonus. Example: Cataclysm's meteor can split into secondary fragments; Heaven's Judgement can focus extra arrows on marked targets.

## 8. Equipment and affixes

Equipment supports builds and spell/ability behaviour.

Examples:
- Archmage: elemental bonuses, reduced Blood Debt, stronger constructs, additional Lightning chains, Celestial range, Void resource efficiency.
- Warrior: Great Weapon stagger, shield counter Fury, Dual Wield wound effects, Axe armour damage.
- Archer/Rogue: Focus on critical hits, bow penetration, dagger backstab damage, poison duration, stealth movement.

Legendary items may modify abilities substantially. Equipment must not bypass class restrictions or grant the full elemental/Architect system to non-Archmage classes.

## 9. Respec policy

- Individual node refunds have a modest currency cost.
- Full tree resets cost more.
- Warrior weapon path changes require a paid weapon-specialization respec.
- Archer/Rogue can switch Marksman/Assassin through paid specialization respec.
- Archmage can redistribute elemental and Void Core investments; story-earned Architect fragments remain unlocked.
- No class change after character creation.
- Do not create irreversible skill traps or permanently missable core nodes.

## 10. Build archetypes to support

These are target playstyles, not hard-coded classes:

- Archmage: Infernal Cataclysm, Crimson Sovereign, Worldforged Warden, Astral Tempest, Void Convergence.
- Warrior: Guardian, Destroyer, Berserker, Ravager.
- Archer/Rogue: Deadeye Marksman, Area Volley Marksman, Shadow Assassin, Venom Assassin.

All must remain viable for ordinary campaign and endgame content. Balance against common enemy and boss encounters.

## 11. Data-driven Unreal implementation direction

Prefer data-driven definitions rather than hardcoding each ability's logic. Audit current project architecture first and reuse existing components where appropriate.

Suggested conceptual data types:
- `ClassDefinition`: class identity, starting attributes, resource, equipment rules.
- `SkillTreeDefinition`: nodes, prerequisites, point costs, specialization.
- `AbilityDefinition`: ability ID, class/path restrictions, resource cost, cooldown, range, damage/effect tags, animation/VFX/audio references.
- `SpecializationDefinition`: weapon or combat path, restrictions, signature ultimate.
- `ResourceComponent`: Mana/Void state, Fury, Focus.
- `EquipmentAffixDefinition`: stat and ability modifiers.
- `ArchitectProgression`: fragment unlocks and story gates.
- `RespecService`: refunds, costs and validation.

Use stable IDs for nodes and abilities. Save-game serialization must tolerate later content additions and balance changes. Keep numerical tuning in data assets/configuration rather than scattered C++ constants where practical.

## 12. Implementation sequence

Do not attempt to implement the entire content catalogue in one pass.

1. Audit existing Unreal code, character classes, input, combat, resources, animation and UI. Report what already exists and what can be reused.
2. Define shared class/ability data structures and save-compatible IDs.
3. Implement class selection/identity and shared level/skill-point system.
4. Implement Warrior weapon specialization and Fury loop.
5. Implement Archer/Rogue Focus loop and Marksman/Assassin switching.
6. Implement Archmage Mana, five elemental disciplines and Void Core progression.
7. Add Architect fragment unlocks and story-gated progression.
8. Implement one representative ultimate per class path first, then remaining ultimates.
9. Build skill-tree and ability-loadout UI.
10. Add equipment affixes, spell interactions, mastery and legendary modifiers.
11. Balance all classes against the same encounter suite.

For each milestone:
- Compile the Unreal project.
- Run the actual game in Unreal.
- Capture genuine in-engine footage/screenshots.
- Test keyboard/mouse and controller paths.
- Test save/load and respec.
- Record measured performance and known defects.
- Update the development log accurately.

Do not claim a system is implemented, compiled, or tested unless the result is verified. Do not substitute concept images or generated cinematic material for actual gameplay evidence.

## 13. Open balance decisions

The following are intentionally not final until tested:
- Exact skill-point costs and node prerequisites.
- Attribute point award cadence and scaling curves.
- Mana/Fury/Focus regeneration rates and caps.
- Ability damage, cooldown, range and resource cost values.
- Ultimate charge requirements and duration.
- Number and strength of legendary modifiers.
- Whether some ultimate effects require line of sight or have boss-specific scaling.

Prototype representative abilities first and balance against actual encounter data. Avoid inventing final numbers before combat pacing and enemy health/damage are established.

## 14. Acceptance criteria

The class progression foundation is ready for review when:
- All three classes can be selected and saved correctly.
- Each class has its own resource loop.
- Warrior weapon specialization restrictions work in gameplay.
- Archer/Rogue can switch between Marksman and Assassin via paid respec.
- Archmage has all five disciplines available from the beginning.
- Non-Archmage classes cannot access elemental or Architect powers.
- Skill points, prerequisites, loadouts and paid respec persist through save/load.
- Eight active ability slots work with keyboard/mouse and controller.
- Each specialization has a functional, visually distinctive ultimate.
- Ultimates respect the approved isometric camera and accessibility settings.
- Build and test evidence is recorded accurately.

---

**Design principle:** The Archmage should feel like a vessel of extraordinary cosmic power; the Warrior should feel like a mortal master of arms; the Archer/Rogue should feel like a lethal specialist defined by precision, mobility and cunning. They must play differently, remain viable, and each have spectacular signature ultimates.
