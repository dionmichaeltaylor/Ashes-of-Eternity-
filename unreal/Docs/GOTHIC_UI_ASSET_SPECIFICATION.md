# Gothic UI | Asset register and Unreal handoff

**Proposed, unbuilt.** Claude owns production. [Screen spec](GOTHIC_MENU_AND_UI_DESIGN.md) defines exact states, colours, type, sizes and responsive priorities. [Camera](Camera.md), [Review](REVIEW.md) and [bible](ASHES_OF_ETERNITY_STORY_BIBLE.md) control camera, build state and class restrictions. [Layout plate](GOTHIC_LAYOUT.svg) is a source drawing at reference size. It is neither a screenshot nor an import asset. All sample values are illustrative.

## Existing integration points

| Repository evidence | Keep or adapt | Gap |
|---|---|---|
| [AOEHUD.cpp](../Source/AshesOfEternity/UI/AOEHUD.cpp) | Canvas title, reticle, vitals, enemy bars, level and menu drawing | Press-any-button title lacks the six-action flow. Replace a layer only when its successor owns input and paint. No doubled bars. |
| [AOECharacterMenu.cpp](../Source/AshesOfEternity/UI/AOECharacterMenu.cpp) | Existing row navigation, perks, attributes, gore choice and localized text | Legacy combined paths do not define the approved class model. Gate replacement on data conversion. |
| [AOEGameSettings.h](../Source/AshesOfEternity/Core/AOEGameSettings.h) | One Off/Reduced/Full enum | Other control storage requires implementation and readback. |
| [Save subsystem](../Source/AshesOfEternity/SaveSystem/AOESaveSubsystem.cpp), [v2 record](../Source/AshesOfEternity/SaveSystem/AOESaveGame.h) | QuickSave, timestamp, version and map checks. World state applied before player. | Indexing, migration, gear, eight abilities and cross-map load must be verified or built. A map mismatch currently fails. |
| Review, [Handoff](Handoff.md), [LFS](../.gitattributes) | Local lane and existing imported audio candidates | Confirm rights and contents locally. No approved UI kit, modular starter pawn, premium font package or complete widget suite assumed. |

## Production inventory

Each brace choice expands to a distinct file. Filename stem is the asset name and stable lookup key. All paths relative to **/Game/UI/** unless absolute. Unless marked existing above, everything in these tables **needs creation**. No import or licence clearance is claimed. Resolve all new art and sounds as original project commissions with written distribution rights. Log creator, date, source file, applicable licence, permitted platforms, changes and attribution. No third-party game art, tracing, copied UI or redistribution of local Unreal samples. Keep source masters off the public repo until rights and LFS capacity are checked. Filename patterns below are production requests only.

### Import profiles

| Code | Format, transparency, import and materials |
|---|---|
| A | Original vector master, export straight-alpha RGBA8 PNG with 4 px transparent gutter, white shapes and antialiased edges. Transparent RGB edge-dilated. UserInterface2D compression, UI group, sRGB on for colour RGB, clamp, bilinear, no mips for fixed-scale chrome. Tint via Slate brush. No baked shadows. |
| B | Same PNG pipeline as A with authored colour and alpha, disable sRGB only for data masks. Provide mips for art reduced below half size and inspect fine edges. Use linear alpha. |
| C | Single-channel grayscale 8-bit PNG, opaque data, sRGB off, grayscale compression, clamp, no mips. UI-domain material reads red. |
| D | Native .uasset created in editor. No source import, fixed pixel dimensions or alpha channel. Widget uses transparent root and screen-spec sizes. Materials UI domain translucent unless specified. |
| E | Static TTF, runtime composite font with lazy glyph caching. No alpha or texture import. Verify kerning, numerals and actual localized glyph repertoire. |
| F | Original PCM WAV mono 48 kHz 24-bit, no alpha, resolution in samples, no material. Sound Wave, nonspatial UI group, trim DC/clicks, load short cues on menu entry. |

| Filename | Destination | Profile and source dimensions | Function, detail and dependencies |
|---|---|---|---|
| T_Panel.png | Art/Chrome/ | B 192² | Slate opaque body, 24 px nine-slice on each edge, 12 px corner cuts at delivery. Slate Box margin 0.125. Keep centre clean. |
| T_Paper.png | Art/Chrome/ | B 512² | Opaque matte warm paper for board reading only. Low contrast grain, no lettering. Coal text. |
| T_{Pin,Joint,Notch,Check,Lock,Arrow,DoubleRule}.png | Art/Chrome/ | A 96² | Fastener, broken rule, rarity marks, confirmation, restriction, delta and mastery. 24 px display, 2 px minimum stroke. Mirror only directional arrows. |
| T_{Scrim,EdgeTick,Cooldown}.png | Art/Masks/ | C 256² | Horizontal falloff, injury direction and radial progress. Feed UI materials below. Scrim stretches under title, never across whole screen during play. |
| T_{Health,Mana,Fury,Focus,Stamina,Core}.png | Art/Vitals/ | A 128² | Heart cleft, suspended drop, axe bit, fletching, running dash and hollow centre. Render 32². Core conditional on real data. |
| T_{Head,Chest,Shoulders,Hands,Legs,Feet,Back,Belt,MainHand,OffHand}.png | Art/Gear/ | A 192² | Distinct empty sockets. Helmet brow, breastplate, paired caps, gauntlet, joined greaves, boots, mantle, clasp, hilt, shield. Render 48². |
| T_{Arms,Armour,Supplies,Materials,Unknown}.png | Art/Items/ | A 192² | Blade, folded cloth, flask, bundled rods, sealed square. Category or missing art fallback. No false rarity. |
| T_Item_{ItemId}.png | Art/Items/ | B 256² per approved ID | Isolated authored item, 12% clear perimeter, dark outline and pale top edge, no baked tier. Export from approved art after item registry exists. |
| T_{Archmage,Warrior,ArcherRogue}.png | Art/Classes/ | A 384² | Split staff tip, shield boss, bow crossing a short blade. Render 96², no armour promise or protagonist portrait. |
| T_{Active,Passive,Ultimate,Unrevealed}.png | Art/Skills/ | A 192² | Open square, ring, cut octagon, closed plain seal. No invented mythology. |
| T_Skill_{AbilityId}.png | Art/Skills/ | B 256² per approved ID | Single silhouette on transparent ground, no text, rarity or cost. Use class presentation briefs and approved registry. No Blood/Water or unrevealed art in early builds. |
| T_{Buff,Debuff,Stack,Silence,Evade,Consume,Attack,Interact}.png | Art/HUD/ | A 128² | Up barb, down barb, layers, barred mouth, step, flask, strike and open hand. 32². Distinguish buffs and harm without hue. |
| T_{Key,Mouse,PadFace,PadShoulder}.png | Art/Input/ | A 128² | Blank generic keycaps and button silhouettes, dynamic binding text. No vendor marks. |
| Cinzel-SemiBold.ttf | Fonts/Display/ | E scalable | Proposed display face. Source Google Fonts Cinzel family, verify exact distribution and retain its OFL and copyright. Obtain licensed static instance or generate permitted instance subject to naming terms. |
| SourceSans3-{Regular,Semibold}.ttf | Fonts/Body/ | E scalable | Proposed Adobe Source Sans 3 distribution. Verify release, OFL and bundled notices before shipping. Include locale-specific fallback review. |
| UI_{Focus,Accept,Back,Equip,Reject}.wav | /Game/Audio/UI/ | F 70/130/110/220/140 ms respectively | Dry paper brush, pin press, shelf withdrawal, leather clasp and muted stop. Gate focus to one per 80 ms, no repeated hover on stationary input. No music. |

Design icons on a 24-unit grid with 2-unit stroke and at least 2 units negative space. Test native output at 24, 32 and 48 px on Coal and Slate. Make the sharpest recognition edge face upper left for item art. Never embed a translated label or key in an image. Wordmark is live type. No bespoke 3D preview or prerendered scene asset.

### Native asset manifest (D)

| File | Destination | Responsibility and prerequisites |
|---|---|---|
| F_Gothic.uasset, DA_GothicStyle.uasset | Style/ | Composite font, colours, brushes, spacing, scale and motion presets. Needs licensed faces and chrome. |
| M_UI_{Scrim,Damage,Cooldown}.uasset | Materials/ | One mask sample per pass. Scrim uses width and opacity, Damage uses direction and intensity, Cooldown compares radial mask to normalized remaining time. No scene texture, blur or world shader. |
| WBP_{Root,Action,Modal,Tooltip,Tab,KeyHint,Caption}.uasset | Common/ | Layers, focus restoration, localized actions and input glyphs. Depend on style, bindings and cue timing. |
| WBP_{Main,ClassChoice,Load,Credits,Pause}.uasset | FrontEnd/ | Menu stack, valid save descriptors, licence data and safe pause policy. |
| WBP_{Vitals,ActionBank,Status,Target,Prompt,CombatText}.uasset | HUD/ | Attribute and action events, projected anchors, pooled transient entries. Keep existing Canvas projection where practical. |
| WBP_{Character,PaperDoll,Inventory,ItemTile,Compare}.uasset | Equipment/ | Inventory transactions, slot mapping, live pawn preview with reversible override, flat fallback. |
| WBP_{Paths,Tree,Node,SkillDetail,Respec}.uasset | Progression/ | Validated graph, discovery filtering, ability bindings and economy preview. |
| WBP_{Settings,SettingRow,Rebind,KeepVideo}.uasset | Settings/ | Provider-backed rows, staged snapshots, conflict resolution and timed rollback. |
| WBP_{OpeningTitle,Location,Skip}.uasset | Opening/ | [Storyboard](OPENING_CINEMATIC_STORYBOARD.md) events. Reuse Common/Caption and Modal. |
| ST_Gothic.uasset | Text/ | Localized visible text, missing-data reasons, button and caption labels. Match cue IDs in opening data. |

## Integration contract and sequence

1. **Baseline.** Capture existing Canvas and font scale at 720p and 1080p. Confirm project dependencies before introducing UMG. Slate/SlateCore appearing in Review does not establish UMG wiring. Keep a rollback switch per replaced layer. Confirm sequence overlay draws above Canvas. Set ownership once for every layer.
2. **Root and data.** Suggested layer order world HUD 0, context 10, menus 20, tooltip 30, captions 40, modal 50. Suppress paused speech before a covering modal. One focus stack and one action router. Bind localized text, input-device changes, scale and reduced motion before artwork. Disable gameplay actions under consuming panels and clear held input on exit. Never advance a fight behind an apparently paused screen.
3. **Front end and settings.** Require slot ID, version, map, timestamp, validity, reason, optional class and level. Confirm supported map load before advertising Continue. Apply reversible settings against snapshots. Validate unplugged controllers, no saves, bad saves and failed writes.
4. **HUD and sequence.** Data events provide current/max attributes, resource kind, actual action IDs, start/end clocks, costs, charges, lock reason, target visibility and status expiry. Guard zero maxima. Update time labels only on visible changes. Reserve per-frame work for projection and actual animated fills. Never rebuild the whole hierarchy on damage. Validate skip and subtitle timing before committing to VO.
5. **Gear proof.** One head or chest swap and one weapon. Stable instance ID, slot, class, required tags, occupied slots, visual reference, stats, tier, quality, affixes, stack, version. Request compare preview from gameplay. Confirm using the same snapshot version. On change, reject stale results and refresh. Commit only after validation. Save, reload and inspect pawn, idle, dodge and cast. Then fill out slot coverage.
6. **Skills.** Stable class, path, node ID, rank/cap, prerequisite IDs, discovery flag, unlock source, point balance, indexed loadout and transaction quote. Check acyclic prerequisites and missing IDs on load. Revalidate currency, restrictions and dependent removals in gameplay. Never deduct in widgets. Preserve story unlocks on refund. Test all three classes before content expansion.
7. **Finish.** Virtualize inventories and long lists, pool floating numbers, invalidate static branches, stream detail art by selected item and release on close. Never preload all future trees. Avoid full-screen translucent layers over the moving world. No always-on capture or tick-bound progress text.

## Evidence for sign-off

Proposed 1080p targets on i7-4770, 16 GB, GTX 1660-class 6 GB. Compare identical lane runs, UI hidden vs visible. Combat HUD incremental p95 ≤0.75 ms game thread and ≤0.75 ms GPU, resident UI textures ≤64 MiB during play and ≤128 MiB in menus. Target total p95 ≤16.67 ms. Measure first open separately and investigate hitches over 33.3 ms. Use Unreal Insights, Slate statistics and graphics captures. Supply traces, screenshots and remaining failures. These are budgets, not measurements.

| Exercise | Pass condition |
|---|---|
| New run, Continue, failed load, quit cancellation | No unintended overwrite, current map and input recover, locked choices explain why |
| 720p, 1080p, 1440p, 4K, 16:10, ultrawide, 200% scale, 35% longer strings | No clipped primary action or unreadable prompt. Focus scrolls into view. Captions clear combat and title. |
| Keyboard only, mouse only, pad only, remap, hot unplug | All actions reachable with visible focus and correct glyph, no click-through, no stale input |
| Busy fight, 8 cooldowns, 12 bars, 16 numbers, status overflow | Warnings and player remain visible. No pooled entry leaks or colour-only states. No hidden target reveal. |
| Two-hand swap, full pack, preview cancel, class violation, save/load | No duplicated gear, residual preview, lost item or invalid stat delta. Camera unchanged. |
| Node refund, paid path change, insufficient balance, double submit | One valid debit or none. Story unlocks remain. Slot holes explicit. Class immutable. |
| Gore Off, reduced flashes, no shake, muted audio, high contrast | Settings survive restart. Same gore value across pages. Text alternatives and hit feedback still usable. |

Open decisions: licensed fonts and locale list, final item IDs, tiers, economy, playable entry map, save-slot policy, controller bindings and second school. Do not create production assets for unapproved identities or rules.
