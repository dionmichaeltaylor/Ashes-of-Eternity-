# Class and Ability Design Review

**Review basis:** `Docs/REVIEW.md`, `Docs/Handoff.md`, `Docs/Camera.md`, `Docs/BloodAndHits.md`, and the existing progression/spell design on `design/three-class-progression`.  
**Target:** Unreal Engine 5.9, `unreal/phase-1`.  
**Owner:** design and review only. Claude owns implementation of FX, Combat/Gore, fire projectile, staff and Tools.

## 1. Scope and ownership

This document is design guidance only. It does not modify or supersede Claude-owned source, assets, scripts or systems.

ChatGPT-owned work:
- Class, specialization and ability design.
- Equipment and progression design.
- New documentation and implementation briefs under `unreal/Docs/` on a separate branch.
- Review of Claude's later pushes against the current owner decisions and acceptance criteria.

Claude-owned work:
- `FX/`
- `Combat/Gore/`
- `World/AOESurface.*`
- `Animation/AOEAnimInstance.*`
- `Enemies/AOEEnemy.*`
- `Magic/AOEFireProjectile.*`
- `Weapons/AOEStaffComponent.*`
- `Tools/`

Do not edit or reimplement those areas. Do not cherry-pick or merge the earlier `vfx/fire-blood-foundation` branch over Claude's newer work. Its useful ideas may be retained as design references only, especially the single spell-VFX entry point and distinct blood-magic visual language.

## 2. Source-of-truth hierarchy

1. Current owner decisions recorded in `Docs/REVIEW.md`, `Docs/Handoff.md` and `Docs/Camera.md`.
2. Current project source and verified gameplay, as reported in the latest `REVIEW.md`.
3. Approved design documents, including `THREE_CLASS_PROGRESSION_AND_ULTIMATES.md`.
4. Earlier concepts and unmerged branches, which are proposals only.

If two documents conflict, do not silently merge them. Record the conflict and ask for an owner decision where it affects player-facing design.

## 3. Current verified project baseline

The latest review reports:
- Unreal 5.9.0 build works on the owner's PC.
- The setup/import script has built the knight, staff, animations, fire/ember/smoke materials, sounds and Greyhaven map.
- Greyhaven dusk scene and the fixed isometric camera have been seen running.
- Walking, casting, charging and dodging have been seen working through real input actions.
- Fire projectile/staff and FX are Claude-owned and currently under visual polish.
- The first lane is running in Unreal; its visual polish is not yet owner-approved.
- No human has yet played the build by hand; controller testing is outstanding.
- The finished player starts in basic rags, so body and armour must be separate, swappable pieces.

These facts are a baseline, not a claim that every feature in the design documents is implemented.

## 4. Class architecture — design proposal to preserve

The three-class design branch defines:
- **Archmage:** elemental disciplines, Void Core and story-gated Architect powers.
- **Warrior:** weapon-specialized melee with Guardian, Destroyer, Berserker and Ravager paths.
- **Archer/Rogue:** one class with Marksman and Assassin paths plus shared Survival.

This is a design target, not current implementation. Existing progression code, legacy class/skill IDs, saved data and UI must be audited before any implementation changes.

### Class identity constraints
- Class restrictions must be enforced by gameplay validation, not UI visibility alone.
- Weapon specialization restrictions must be authoritative.
- Equipment must not bypass class or story unlock restrictions.
- Eight active ability slots are the design target; basic attacks, dodge and consumables remain separate.
- The permanent isometric camera is non-negotiable. No ability, ultimate, cutscene or execution may switch camera modes or rotate it.

### Resource identities
- Archmage: Mana, with Void Core-specific state.
- Warrior: Fury.
- Archer/Rogue: Focus.

Resource loops need clear generation/spend rules, caps, feedback and UI. Do not invent final balance values before combat testing.

## 5. Spell and ability delivery architecture

The current spell data foundation supports Projectile delivery and Ember Bolt. Do not treat it as a complete spell framework.

Recommended design direction (for future implementation planning, not a request to change Claude-owned code):
- Stable ability IDs independent of display names.
- A data definition for delivery, targeting, costs, cooldown, range, animation, audio, VFX reference, gameplay effect and class/path eligibility.
- Delivery families: projectile, instant hit, beam/tether, ground-targeted area, self/weapon buff, dash/blink, summon/construct, persistent field and ultimate sequence.
- Gameplay effects remain separate from presentation. Niagara must never determine hit, damage, healing, crowd control or resource changes.
- Reusable VFX families should be configured by data rather than one hard-coded effect per ability.
- Persistent effects require lifecycle rules for interruption, death, invalid target, end of ability and world teardown.

The exact C++ integration belongs to Claude when it touches his owned systems. ChatGPT can review the design and resulting changes without editing those files.

## 6. Blood: two distinct systems

The current `BloodAndHits.md` describes wounds and gore caused by any attack. That is not the same as Blood magic.

- **Wound/gore blood:** physical hit presentation, surface marks, wounds, droplets, body reactions and gore settings. Claude owns this implementation.
- **Blood magic:** a proposed Archmage discipline in the three-class design, with Blood Debt, health-sacrifice mechanics, tethers, drain and Crimson Ascension. It does not yet exist in the current game.

Do not conflate them in naming, code, VFX, UI or testing. Blood magic's inclusion remains subject to the owner's final resolution of the older Water-vs-Blood school conflict recorded in `Handoff.md`. Until confirmed, treat Blood magic as a design proposal only. The physical wound/gore system remains independent either way.

## 7. Ultimate quality bar

Every specialization and approved Archmage tree should have a signature ultimate. Each ultimate design must specify:
- Gameplay role and valid targets.
- Telegraph, activation, resolution and aftermath.
- Damage/control/healing/resource rules (gameplay-owned).
- Animation and sound signature.
- VFX family and composition brief.
- Camera/readability constraints.
- Mastery upgrade and optional behaviour-changing legendary modifier.
- Cancellation, interruption and cleanup.
- Reduced-flash and reduced-shake behaviour.

Do not use long camera takeovers, rotate the camera, obscure the player, or hide boss telegraphs. The visual standard is realistic gothic dark fantasy, never cartoony.

## 8. Equipment and visual progression

The player starts in basic rags. The body and armour must be modular and swappable. Equipment design should specify:
- Slot and compatibility rules.
- Mesh attachment/socket requirements.
- Visibility and clipping rules for cape, shoulder, torso, forearm, gloves, belt, legs and boots.
- Weapon class compatibility.
- Stat/affix behaviour and class restrictions.
- Save/load identity and missing-asset fallback.
- How appearance changes are tested from the fixed isometric camera.

Do not bake the test Void Knight armour into the permanent body mesh. Preserve the protagonist's lore and silhouette while allowing a rags-to-endgame visual progression.

## 9. Review checklist for Claude pushes

When Claude updates the project, review only the pushed evidence and source:
1. Does it respect the permanent isometric camera?
2. Does it preserve current working movement, casting, charging, dodge and Greyhaven work?
3. Does it respect the class ownership restrictions?
4. Does it distinguish physical wound blood from Blood magic?
5. Are player and enemy silhouettes and combat telegraphs readable?
6. Are equipment pieces modular rather than baked into the body?
7. Are performance claims backed by actual profiler measurements on the stated hardware?
8. Are compile/runtime claims backed by a real UE 5.9 build/run?
9. Are untested features clearly labelled?
10. Does `Docs/REVIEW.md` remain accurate and current?

## 10. Explicit non-goals for this branch

- No edits to C++ source, Blueprints, materials, Niagara assets, meshes, animations, sound assets or Tools.
- No implementation of gameplay systems.
- No claim that a design is built, compiled, integrated or tested.
- No merge of this branch without owner approval.
