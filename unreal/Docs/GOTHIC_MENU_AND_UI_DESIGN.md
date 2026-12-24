# Gothic menu and UI | The village ledger

**Design proposal, not implemented.** [Review](REVIEW.md) governs runtime claims, [Camera](Camera.md) governs every screen, [bible](ASHES_OF_ETERNITY_STORY_BIBLE.md) links class and equipment authorities. [Asset register](GOTHIC_UI_ASSET_SPECIFICATION.md) owns paths, imports, dependencies and build order. Claude owns runtime work.

## Visual grammar

Take the joinery of the notice board seriously. A short brass pin fastens the active line. Two unequal lengths of rule meet at a repaired joint. The gap marks the current selection in menus, the equipped item in a comparison and the active path in a tree. Repeat this detail at functional points only. Do not make a religion out of the mark. No invented Architect sigils.

Broad charcoal planes, pale ink and iron edges. Warmth comes from touched surfaces. Let the outer corners of a panel carry a single 12 px clipped cut. No frame within a frame, ornament behind prose, polished gold bevel, modern neon, animated embers over text or blackletter body. Deep reds have a blood or injury meaning. The active line uses brass.

### Tokens

All values sRGB. Author colour swatches as sRGB, convert once to linear for engine tint. Opaque text on solid charcoal is the reference pair. Under moving scenes add an opaque local backing if contrast falls below 4.5:1 for normal text or 3:1 for large type and essential outlines.

| Token | Hex | Role and redundant signal |
|---|---|---|
| Coal | #121416 | Page, text plate and shadow |
| Slate | #222A30 | Panel, well and row hover |
| Iron | #59605F | Decorative joint, separator only |
| Parchment | #E9DFC7 | Body and current values |
| Ash | #B8B5AB | Metadata and disabled explanation |
| Brass | #C9A66B | Focus outline plus pin, selected underline |
| Oxblood | #792D37 | Health fill against outlined track, wound icon |
| Rose | #E5A29B | Loss text with minus and down arrow |
| Violet | #B6A1D2 | Mana droplet and optional Core indicator |
| Moss | #A7BF93 | Focus feather, increase text with plus and up arrow |
| Ochre | #D69A60 | Fury axe mark |
| Pewter | #A6B6BE | Stamina dash, passive edge |

**Type proposal.** Cinzel SemiBold for the wordmark 72/88 and page names 36/44. Source Sans 3 Regular 22/30 body, Semibold 26/34 menu and section, 20/26 numbers with tabular figures, 18/24 metadata minimum, 26/34 captions. Sizes are reference pixels / line height. Wordmark tracking +0.06 em, page +0.025, body normal. Title case headings, sentence case actions, no long uppercase except title. Verify coverage and rights before importing. Fit by measured glyph bounds, not assumed point size. Use a locale-appropriate readable fallback before decorative substitutions.

**Geometry.** Coordinates below in reference px from top left, 1920 × 1080, 8 px rhythm with 4 px half steps. Safe rectangle (64,48)–(1856,1032). Panel padding 24, gutters 24, related lines 8 apart, unrelated groups 32. Constrain ultrawide menus to a centred 1920-wide logical stage. Anchor critical HUD to its safe edges. Use one DPI multiplier based on min(width/1920,height/1080) times user scale. Never double-scale a Canvas overlay. At small sizes enforce 16 physical px body, 14 metadata and 40 px interactive target. Switch layout before clipping.

**Responsive rules.** Evaluate available logical width after scaling. Below 1560 collapse comparison into tabs and reflow skill detail to a drawer. Below 1200 use one list or grid at a time, persistent tab strip, scroll-to-focus and a pinned action row. Below 800 logical height reduce decorative space, then scroll content. At magnification, reposition HUD into two groups of four if a 568 px strip cannot fit. Never shrink dialogue to make room. Test 1280×720 through 4K and 125, 150 and 200% UI. At 200% scale use paginated action and detail views where necessary.

## Controls and motion

- Standard action 320 × 56, compact 160 × 48, icon hit area 48² with 24² drawing. Idle transparent, hover Slate wash, keyboard/pad focus 2 px Brass inset plus left pin, selected persistent bottom rule and check, pressed 2 px downward displacement, disabled Ash label with lock and explicit reason. Focus can inspect disabled rows without invoking them. Destructive confirmations default to Cancel.
- Mouse, keyboard and controller share one logical focus. Arrows/D-pad navigate geometry, Enter/south accepts, Escape/east backs up one layer, shoulders change tabs, triggers page lists, wheel scrolls hovered area. Rebindable prompts use action IDs. Move focus on actual pointer motion, never on a stationary cursor after pad input. Restore last valid object ID per screen. Trap focus inside a modal and return it to its invoker. Provide click alternatives to drag, hold and hover.
- Hover 90 ms, focus visible immediately, down 60 ms, panel fade and 8 px rise 160 ms ease-out, back 120 ms, tooltip 250 ms mouse / immediate focus, modal 140 ms. Reduced motion removes displacement, pulse and trails. No loop on an inactive control. No camera animation or full-screen blur.
- Caption region centred x960, bottom y800 above HUD, width ≤1080. Two lines per cue, 12 × 20 padding, black backing 85% default with opaque option. Speaker label and optional sound descriptions. At enlarged sizes reserve additional rows above the bar or paginate cues with the localized timing sheet. Caption colour never identifies a speaker alone.

## Main menu and new run

Use existing Greyhaven lane at dusk at its natural fixed view with the player already in rags for the finished new-run presentation. Live idle wind, warm lantern, cool ruts. No character orbit, separate menu camera or story progression. Fall back to solid Coal while streaming or on load failure. Never show a temporary Knight as the starting outfit. Title left x112 y144, maximum width 900. Put a charcoal wash behind the left 45%, falling away before the walkable path. Menu x112 y348, six 400 × 64 rows on 72 pitch. Detail x112 y820, two short lines. Build/version bottom right.

| Action | Behaviour and failure path |
|---|---|
| Continue | Focus first when a valid compatible save exists. Show class if known, level, map and local save time. Load latest valid record. Explain missing, newer, unreadable or unavailable map. Never silently start over. |
| New Game | Default if no valid run. Choose class, review resource and locking rule, confirm “Begin in Greyhaven” only if location approved, otherwise “Begin”. Preserve old run. If a real overwrite is required show slot identity and explicit separate confirmation before writing. |
| Load Game | List supported slots newest first with timestamp, map, class, level, validity. Show only real slots, initially QuickSave when available. Corrupt entries remain inspectable. Loading a different map requires a verified travel-and-restore flow. Until then explain the restriction. |
| Settings | Open last category, return focus here. Available before the opening. |
| Credits | Scrollable contributor and licence groups, pause scrolling on input, no fabricated names. |
| Quit | Confirm exit, default Cancel. In a running session offer Return to title separately and warn about unsaved changes when dirty. |

Opening presentation uses the same title style centred at y24% and a 160 ms small location label transition. During the sequence the only persistent interaction is the skip affordance bottom right. Pause and accessibility remain reachable. After the opening retire the menu wash and restore gameplay HUD once.

## Combat HUD

Protect the middle 50% of width and 44% of height from persistent panels. Only a short interaction line or transient aim marker enters this area. Ground warnings win over damage decoration.

| Element | Reference rectangle or anchor | States |
|---|---|---|
| Active bank | x676 y872, 8 × 64², 8 gap, total 568 | Stable indices 1–8, input glyph below icon inside backing, empty recessed socket. Clockwise cooldown veil with seconds, cost shortfall with resource mark, silence with crossed glyph. No resorting. |
| Vital rails | x676 y952 w568 h20, resource x724 y980 w472 h12, stamina x772 y1000 w376 h8 | Preserve centre alignment and brass endpoints from current HUD. HP trail decays over 350 ms. Optional current/max text sits beside rails. Mana/Violet, Fury/Ochre, Focus/Moss with distinct symbols. Stamina remains separate. No speculative Core bar. |
| Utility | Left of bank x508 and x580, right x1260, y880, 56² | Basic attack, evade and consumable outside active slots. Show actual charge/cooldown. Collapse labels before overlapping. |
| Status | x64 y64, 40² on 48 pitch | Two rows of six, harmful first, then expiry. Stack count, duration edge and overflow +N opens detail on pause. Never move a focused item when it expires. |
| Enemy | Above visible bounds, ordinary 88 × 6, focus 144 × 10 | Cull occluded enemies. Prioritize current target and recent damage, cap at 12 bars. Target gets broken brackets and readable name. Boss top centre x640 y60 w640 h20 reserves status clearance. No offscreen health leak. |
| Context | Clear space nearest projected player, prefer 64 px below feet | Nearest valid interaction, actual binding then verb and target. Clamp to safe area, lift above captions. Show denial reason once. No stale E after remap. |
| Damage | Directional 36 px edge tick, 220 ms | Optional numbers, aggregate same-target damage over 150 ms, pool max 16. No full-screen red flash. Reduced flashes uses steady ticks and number only. Existing charge indicator stays near aim, separate from cooldown. |

When tight, utility becomes a labelled secondary row. Captions, boss health and player safety take priority over floating text. Offer a pad bank modifier plus four face actions per bank only after input conflicts with evade and interact are resolved. Display both banks and emphasize the held one. Never consume a dodge because a modifier was released mid-press.

## Character and equipment

Header y64, tab line y128, columns y184–936, footer y968. Left x64 w496 shows class, selected specialization, level /100, XP and available points. Group actual provider statistics by offence, defence, resources and attributes. Expand a row for base, equipment, temporary effects and total. Distinguish absent data from zero. Right x1360 w496 is a two-column paper doll, 72² slots with names. Pair Head/Shoulders, Chest/Back, Hands/Belt, Legs/Feet and Main hand/Off hand. Hide unsupported belt/accessory positions. Explicitly mark two-hand occupancy and class constraints.

Keep x584–1336 clear for the actual pawn at existing zoom, pose and heading. No SceneCapture or duplicate preview pawn. Pause safely outside combat if supported. A proposed temporary cosmetic override applies only to the visible modular sections, never inventory or stats. Label “Preview”, revert on cancel, focus loss, death, travel or failed commit. If the pawn drifts behind a panel, the rig is unavailable or a safe preview cannot be isolated, use a flat slot diagram with silhouette icons and explain preview availability. Never rotate or recenter the camera. Show worn rags in unequipped body slots. Confirmed changes update visuals, stats and item ownership atomically.

## Inventory and comparison

At wide layout left x64 w808, middle x896 w456, right x1376 w480. Start at y184. Category strip All / Arms / Armour / Supplies / Materials with data-driven membership. Grid origin (88,280), ten columns × seven visible rows of 68² cells on 76 pitch. Scroll virtual rows, no implied capacity. Sort by type, name, quality or newest with item ID as stable tie-break. Preserve selection through filtering or choose nearest surviving cell. Show capacity only if defined.

Item tile uses silhouette, stack bottom right, equipped pin upper left, rarity marks below and locked overlay for unusable items. Proposed rarity ladder Common / Fine / Rare / Relic uses one to four nicks plus text and Ash / Moss / Violet / Brass. Bind real tiers when approved. Quality is a separate labelled value from the provider. Never invent a percentage. Blade, folded cloth, stoppered flask and bundled rods distinguish categories without colour.

Middle card order: item name, type and slot, tier and quality, requirements, base stats, affixes, flavour, actions. Right shows currently equipped item with aligned units. Delta = proposed total minus current total, always show sign and whether lower is better. Account for both displaced items on a two-hand swap. No empty-slot comparisons against fictitious gear. Show “No item equipped”. Long cards scroll with actions pinned. Equip, Unequip, Compare, Use and Cancel only where supported. For full bags or invalid class leave both sides intact and explain. No discard or sale without a separate validated action. Offer keyboard move-to-slot and confirm as alternatives to dragging.

## Classes and skills

Class choice shows three cards 480 × 416 on 504 pitch centred, one selected at a time. Give resource, weapon or magic access and a sample ultimate. A second step states “Your class is permanent. You can change your specialization for currency.” Cancel returns to choice. Existing saves never enter selection solely because their class field is empty.

Progression workspace x64 w320 path list, x408 w904 tree, x1336 w520 inspector, y184–936. Tree cells 88², nodes 64², spacing ≥24. Keyboard traversal follows prerequisites vertically and siblings horizontally. Scroll selected node into view. Offer an equivalent ordered list. Hover/focus shows name, rank, cost, actual resource, cooldown, equipment, prerequisites with navigation, next effect and slot assignment. Hide unrevealed names and descriptions even from search, narration and tooltips.

| Class | Navigation and gates |
|---|---|
| Archmage · Mana | Elements → Fire/Ruin, pending school, Earth/Creation, Lightning/Storms, Celestial/Eternity. Do not expose an unapproved school. Separate Void Core → Eternal Vessel. Architects → seven story-gated trees in the bible's association table, one per fragment. Conceal identities until revealed. |
| Warrior · Fury | Sword and Shield → Guardian → Iron Dominion. Great Weapons → Destroyer → Executioner's Judgment. Dual Wield → Berserker → Bloodstorm. Axe Mastery → Ravager → Headsman's Reckoning. Only selected advanced path available. |
| Archer/Rogue · Focus | Marksman → Heaven's Judgement. Assassin → Thousand Cuts. Shared Survival remains accessible to both. One class. |

Locked = padlock and dashed edge. Available = open notch and cost. Learned = pin and solid edge. Max = double rule and rank. Slotted = numbered tag. Ultimate = 80² chamfered node, passive = circle, active = square. If an assignment displaces another action, show both and require confirmation. Preserve indices when a skill is refunded.

**Respec modal.** Node, tree and specialization scopes show currency balance, price, remainder, refunded points, dependent removals, invalidated gear and slot numbers. Revalidate on confirm. No partial debit. Disable with explicit reason if insufficient or locked. Preserve earned fragment unlocks, class and eligible shared investment. Example layout copy “Reset Guardian?” / “Slots 2 and 5 will be empty.” only when the preview actually returns those slots. Never hardcode a price.

## Settings

Two panes x64 w376 and x464 w1392, y184–936. 56 px rows with control, current value and help. Footer Apply / Cancel / Reset category. Stage changes, preview reversible ones, restore on cancel. Video changes require Keep within 15 s or revert on timeout or focus loss. Persist through the settings provider independently of run saves.

| Category | Proposed controls |
|---|---|
| Display | Monitor, window mode, resolution and refresh from supported modes, VSync, frame cap, brightness with black-level pattern, safe bounds |
| Graphics | Presets and custom texture, view distance, shadow, foliage, particles, antialiasing and resolution scale. Start with measured PC baseline. No unsupported high-cost toggles. |
| Audio | Master, music, ambience, effects, dialogue and UI sliders 0–100, mute on focus loss, dialogue preview if licensed |
| Controls | Rebind by action and device, duplicate conflict resolution, restore defaults, stick dead zone, aim assistance where supported, hold/toggle and skip alternative |
| Gameplay | Target bars, damage numbers, interaction help, tutorial hints, gore Full / Reduced / Off using existing settings. Reduced permits severing, Off removes wounds and limb loss. No school selector here. |
| Accessibility | UI 80–200%, caption toggle, size, backing, speaker and sound labels, high contrast, non-colour symbols, reduced motion, reduced flashes, reduced camera shake including zero, gore shortcut to same setting. Opening shake always zero. |

Keep unavailable controls disabled with reason or omit them. Never report a persisted value before successful write. The same options must be reachable with no save present. Implementation order, failure cases and acceptance tests follow in the asset register.
