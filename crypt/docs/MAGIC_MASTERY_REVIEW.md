# Native iPad review: Blood and Mastery

## Scope and authority

This is an isolated native Godot prototype pass, not final combat balance or a verified iPad performance claim. The Five Schools are Fire, Blood, Earth, Lightning, Celestial. Index 1 is now Blood, not Water/frost. No new school or unrelated ability rules were introduced.

- Actual Blood basic: two (or three fan) scene-lit physical occult-liquid spears with tapered ribbons, existing prototype projectile speed/lifetime/damage. Confirmed targets take damage; old chill/freeze application is removed. The prototype is not a final bleed/vitality-return implementation.
- Actual charged Blood attack: Sanguine Burst (candidate presentation name from the design catalogue) replaces Drowning Frost. Targeted radial tendril effect, one hit per eligible target, old radius/damage multiplier retained as prototype tuning. No freezing, false restraint, recursive damage, persistent terrain changes, or unconfirmed healing. The earlier **proposed** 6%-maximum-HP sacrifice is used for testing; **10% max-HP floor is mandatory**. Basic does not sacrifice health. Actual cost and floor are rechecked at execution. Final spell data requires owner approval.
- Physical Blood art: custom low-poly original liquid spear; non-emissive StandardMaterial, separately batched scene-lit alpha-blended ribbon shader, bounded short ballistic droplets pooled and recycled. No red light or additive Blood glow. Gore toggle reduces secondary droplets while leaving the core spell readable. Injury gore remains the combat FX system's responsibility.
- Outdoor bounds: derive visual culling and projectile lifetime bounds from current room bounds rather than fixed old crypt dimensions. Blood observes gameplay's optional clear-attack-line collision callback when available.

## Mastery review

The content comprises the 315 previously drafted node names/effects from the five-school Mastery & Ascendancy Bible (Fire 63, Blood 63, Earth 63, Lightning 63, Celestial 63). Each node is explicitly proposed. No draft numerical effect is applied to live gameplay, and this screen does not grant real character or campaign progression.

The planner implements the established architecture: 60 shared review points, 3 branches x 21 nodes per school, 7 foundation/7 advanced/6 major/1 keystone; 6/14/20 branch investment gates; 5-point keystone purchase; at most one active keystone per discipline. Node-specific 1/2/3-point costs are prior draft values, not final production economy. Duplicate nodes, malformed saved selections, over-cap allocation, and refunds that would strand dependencies are rejected. Reset is a free **preview** reset, not a production respec price.

The screen is a separate review UI: select school, branch, node; read proposed effect, allocate/refund/reset review points. Review selection persists independently in `user://mastery_review_v1.json`. No live stats or combat state changes, no pausing, no health-triggered closure. Explicitly open/close via the Mastery HUD button or K keyboard shortcut; gameplay continues underneath. Only an explicit other menu open may close the panel. Touch/mouse blockers keep the panel's controls from also casting.

## Local proof (Godot 4.8 headless)

After project import, the following commands succeeded on the isolated branch:

```
godot --headless --path crypt --check-only --script res://scripts/magic.gd
godot --headless --path crypt --check-only --script res://scripts/mastery_data.gd
godot --headless --path crypt --check-only --script res://scripts/mastery_menu.gd
godot --headless --path crypt --script res://tests/blood_magic_smoke.gd
godot --headless --path crypt --script res://tests/mastery_rules.gd
godot --headless --path crypt --script res://tests/mastery_ui_smoke.gd
```

Blood smoke: 16 pass assertions. Mastery rules: 16 pass assertions. Mastery UI: 9 pass assertions. Godot reported an existing one-ObjectDB-instance shutdown warning on actual scene test exit, without test failure. Headless does not verify rendered quality, actual device performance, or user acceptance. Test on final merged branch and on iPad before describing the system as finished.

No change to the active Unreal development tree. No final gameplay modifier wiring, new skill prices, paid services, or external asset use. The Blood icon is an original vector source (`tools/magic/blood_icon.svg`) exported at 256px into the native HUD.
