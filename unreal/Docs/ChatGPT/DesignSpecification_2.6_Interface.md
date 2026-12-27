# Design Specification 2.6 — Interface and interaction design

Status: design proposal for owner review; no runtime implementation or approval implied.
Engine: UE 5.9 C++; use existing Slate/UMG architecture after audit.
Authority: owner decisions, current unreal/Docs/REVIEW.md and Handoff.md. Claude owns implementation. No changes to Claude-owned source.

## Visual system
Original handcrafted gothic editorial identity: charcoal #18191C, stone #363737, antique silver #B9B5AA, brass #96805E, ivory #E2DDD2 (proposed tokens). Fire #D77937, Blood #A82D48, Earth #9B8D69, Lightning #819CE1, Celestial #DDD2AA. Color is redundant with icon, text and shape. No Water discipline. Typography: licensed readable serif display and sans body; no illegible decorative body copy. Design at 1920x1080, 8px spacing base, scalable type and safe margins. Create original icons at 24/48/96 source sizes with stroke consistency and distinct silhouettes. Restrained metal/stone textures, bespoke panel corners, no repeated ornamental frames or unnecessary bloom. AI reference images are mood exploration only; no asset copied from another game or unlicensed source.

## Screen specifications
HUD: health, class resource, eight assignable slots, cooldown/availability, buffs/debuffs, target/boss health, reaction feedback, contextual prompts. Aether is one shared resource, not five school pools. Never hide essential warnings. Exploration HUD deemphasis is optional and returns on combat. No camera changes.
Inventory: equipment silhouette/character preview, categorized item grid, comparison pane; show actual equipped gear and class compatibility, item rarity text plus icon treatment, stat deltas, source and restrictions. Audit current eight-slot wardrobe against earlier proposed ten slots; do not add slots until owner resolves. No durability unless approved.
Character: base/effective stats and modifier breakdown; show meaningful cap and eligibility information without double counting. Preview is not an authoritative mutation.
Abilities: eight assignable slots, ability list filtered by class/discipline/weapon, cost/cooldown/restrictions, clear conflict resolution. Keyboard/mouse and controller parity. Changes only through validated gameplay API.
Mastery: five disciplines x three branches x 21 nodes = 315 proposed nodes. Shared 60 points, Advanced threshold 6, Major threshold 14, keystone requires 20 prior branch points and costs 5. Reconcile exact node definitions and prerequisites; no auto-unlock from visual tier access. Display unavailable reasons, dependency lines, costs, preview, confirm/respec. No individual node purchase implied by the concept preview. Ascendancy: distinct class-specific screen, separate currency, four paths/class; exact allocation schedule remains proposal.
Saved builds: unlimited named builds, validate dependencies and equipment ownership, apply atomically outside combat per approved rules; rollback on failure.
Merchant/crafting: item list, stock, price, funds, compare, clear transaction result; no optimistic currency mutation, no duplicate confirmation. Reuse existing services. Crafting features remain proposals until approved.
Journal: objective states, discovered facts, historical record, quest navigation; no invented lore. Bestiary/codex: discovery gates, observed facts. Map: only approved geography, existing isometric camera unchanged.
Dialogue: readable speaker and response choices, input focus, no invented morality meter. Main/pause: Continue only if valid save; settings, exit confirmation, safe navigation. Death/load: explicit checkpoint result and recoverable errors. No unapproved penalties.
Settings/accessibility: remapping, controller glyphs, text scaling, contrast, reduced motion, subtitles, effect intensity where supported, volume categories. All feedback not color-only. Respect existing settings and platform constraints.

## Interaction contract
One active modal owner. Back closes innermost modal first and restores prior focus. Input context transitions must not leak combat actions into menus. Prevent click-through, repeated purchase, reentrant actions. Tooltips accessible by focus and pointer; dynamic content wraps. Async loading, empty, unavailable and error states explicitly designed. No mandatory hover. Confirm irreversible transactions and costly respec; distinguish cancel from commit. Do not pause or alter simulation policy without owner agreement.

## Technical boundaries
Audit current AOEHUD/AOECharacterMenu and Slate/UMG dependencies first. C++ gameplay owns validated state and transactions; presentation subscribes to change events and stable IDs. No duplicated progression/resource state or per-frame polling of all items/nodes. Virtualize large lists; lazily construct inactive tabs. Cache static art, use texture atlases where appropriate, avoid unnecessary render targets and expensive widget effects. Save UI preferences separately from authoritative gameplay state, version migrations. Reuse existing interaction, equipment and save systems. Do not change map footprint, camera or active Claude source. 
Prototype order: audit > tokens/icons > HUD > inventory/equipment > ability loadout > Mastery/Ascendancy > merchant/journal > settings > full validation. Visual quality before expanding functionality.

## Acceptance
1920x1080 GTX 1660 Ti 6GB /16GB RAM target 60fps; compare menu closed/open and large trees, record CPU/GPU/frame-time distribution, no claimed performance without test. Verify keyboard/mouse and controller focus, back behavior, 720p/1080p/1440p scaling, long text, color independence, missing items, save/reload, interrupted transactions, repeated input, mixed disciplines, disabled ability states. Real UE screenshots and footage mandatory; concept art is not implementation evidence. Report branch SHA, build/runtime evidence, measured performance, defects, untested areas. Owner final approval.
