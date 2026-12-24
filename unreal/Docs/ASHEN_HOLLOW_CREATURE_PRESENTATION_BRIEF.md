# Ashen Hollow — Creature Art and Presentation Brief

**Purpose:** turn the existing Ashen Hollow concept direction into a practical approval brief for the first finished creature.  
**Status:** design and review guidance only. Claude owns sculpting, mesh, materials, animation, AI, integration and all creature implementation.  
**Source of truth:** `AshenHollow.md`, the owner's concept sheets and the latest `REVIEW.md`. If this brief conflicts with the concept sheets, the concept sheets lead.

## 1. Identity and non-negotiables

The Ashen Hollow is the first real creature intended to replace the grey stand-ins. It is a corrupted humanoid, not a generic zombie or a conventional armoured soldier.

The second concept sheet leads:
- Tall, hunched silhouette, approximately 2.1 m.
- Bone crown and cowl.
- Violet eyes.
- Long arms and deliberately uneven bone growths.
- Weathered, stone-like skin.
- Layered, torn medieval cloth.

The first sheet's cloth hood and white eyes are secondary exploration, not the lead target.

The creature must feel physically assembled and believable: bone growths emerge from anatomy, cloth hangs from the body and responds to movement, and the cowl frames the head rather than reading as a smooth bald cap. No floating ornaments, bead-like cloth, smooth silver surfaces, orange skin, or cartoon proportions.

## 2. Silhouette and proportions

The silhouette must read immediately from the permanent isometric camera.

- Preserve the tall, forward-hunched posture.
- Make the arms visibly longer than human-normal, but keep their attachment and joint structure plausible.
- Give the bone crown an irregular, asymmetrical outline. Avoid a neat helmet or a symmetrical antler shape.
- Use layered cloth shapes to break up the torso and hips without hiding the limb silhouette.
- Keep the head and shoulders visually distinct from the upper back; the creature should not become one unreadable hump.
- Ensure the feet and lower legs remain readable against dark ground materials.

The creature should still be identifiable when viewed at normal gameplay zoom and when partially surrounded by combat effects.

## 3. Surface and material language

**Skin:** weathered stone-like flesh, with restrained tonal variation, cracks and roughness. It should remain organic rather than becoming literal rock armour. Avoid a uniformly orange or uniformly grey surface.

**Bone:** old, dry, uneven bone growths with natural thickness changes and believable transitions into the body. Avoid polished ivory shine.

**Cloth:** several distinct torn layers with believable thickness, folds, frayed edges and gravity. Cloth should not look like strings of beads or a single smooth shell. Keep its values distinct enough from the body to read in the dark scene.

**Eyes:** violet glow contained within the eye sockets. The glow should be visible at gameplay distance but should not wash out the face or illuminate the whole creature.

The overall material response should fit Greyhaven's dark, damp lighting. Avoid bright white specular glare and excessive emissive bloom.

## 4. Animation and physicality

The motion should feel unsettling, heavy and intentional rather than twitchy or theatrical.

Minimum presentation set from the existing creature brief:
- Idle: restrained breathing and weight imbalance; small, irregular head/shoulder movement.
- Head and shoulder motion: an unsettling scan or tilt that does not become constant fidgeting.
- Slow stalk: forward weight, long-arm movement and controlled foot placement.
- Fast attack: a clear wind-up, committed reach or strike, and readable recovery.
- Hit reactions: local response to the struck area, without losing the creature's overall silhouette.
- Death: a weighted collapse that respects the body's mass and cloth.

Avoid continuous exaggerated sway. At gameplay distance, the attack's start, active moment and recovery must be distinguishable.

The existing project uses C++ pose blending in `AOEAnimInstance`. The open question in `AshenHollow.md` remains: an Animation Blueprint derived from that class may provide an editable asset while retaining the C++ pose work. This brief does not decide or implement that architecture.

## 5. Combat and VFX integration

Creature presentation must reinforce the existing combat rules rather than invent gameplay.

- Fire charring/smouldering should affect the creature's material in a controlled way and remain legible against its base skin.
- Physical blood and wounds belong to Claude's existing wound/mark system. Do not add a separate competing blood effect to the creature.
- Hit response should be local to the hit where possible; avoid full-body flashes that erase material detail.
- Death and impact effects must not obscure the player, other enemies or attack telegraphs.
- Violet eye glow is an identity feature, not a general-purpose hit flash.
- Keep the creature's effects within the current scalable VFX/performance approach.

No new gameplay status, damage behaviour, dismemberment rule or elemental weakness is implied by this brief.

## 6. Camera, readability and performance

The camera is permanently isometric. No camera rotation, alternate angle or cinematic takeover is permitted.

Approval must happen in the actual Greyhaven gameplay camera, not only in a sculpting viewport or close-up render.

Check:
- Full-body silhouette against both dark earth and brighter stone.
- Head/crown and eye readability at normal gameplay zoom.
- Limb separation during the fast attack.
- Cloth and bone intersections during movement.
- Fire/blood VFX overlap during a busy encounter.
- Whether the creature remains readable among multiple enemies.
- LOD/material changes do not destroy the crown, cowl, eye glow or long-arm silhouette.

The owner's PC target remains an i7-4770, 16 GB DDR3 and GTX 1660-class 6 GB GPU. Avoid expensive translucent layers, excessive dynamic lights and needless high-frequency material effects. A visually strong creature must remain practical in a group encounter.

## 7. Approval gates

Do not treat the creature as approved merely because the sculpt or mesh is complete.

1. **Sculpt approval:** correct silhouette, anatomy, bone crown, cowl and cloth layering against the second concept sheet.
2. **Material approval:** skin, bone and cloth read correctly under Greyhaven lighting; eye glow is restrained.
3. **Animation approval:** idle, stalk, fast attack, hit and death all read at gameplay zoom.
4. **Integration approval:** collision, AI and hit reactions work with the real body, not just a grey stand-in.
5. **Combat approval:** fire charring, physical wounds and blood marks coexist without visual clutter.
6. **Performance approval:** capture frame-time data with the creature present alongside a representative group of enemies and active effects.
7. **Owner approval:** provide in-game footage from the fixed camera, including a before/after or concept comparison where useful.

## 8. Review checklist

When reviewing a pushed creature build, report findings in this order:
- **Blocker:** concept mismatch, broken anatomy/attachment, unreadable attack, collision or integration failure.
- **High:** silhouette/material/readability issue visible during ordinary play.
- **Medium:** animation polish, cloth behaviour, effect balance or performance concern.
- **Low:** small surface or presentation refinement.

Every finding should identify the observed scene or asset, the expected result from this brief/concept, and a practical recommendation. Distinguish what is visible in footage from what is only inferred from source code.

**Ownership reminder:** ChatGPT may review and write design documentation. Do not edit Claude-owned creature, animation, FX, combat or Tools implementation files.
