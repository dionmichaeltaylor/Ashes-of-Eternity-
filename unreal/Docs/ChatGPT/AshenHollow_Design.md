# Ashes of Eternity — Ashen Hollow and Vessel Starting Rags

**Prepared by:** ChatGPT  
**Base:** `unreal/phase-1`  
**Status:** Design proposal for Claude to implement; not tested in Unreal.

## 1. Ashen Hollow — creature reference

### Source alignment

The existing `unreal/Docs/AshenHollow.md` is the design authority for this pass. It identifies the **second concept sheet** as the target: bone crown and cowl, violet eyes, approximately 2.1 m tall. The earlier cloth-hood / white-eye sheet is not the target.

Required characteristics from that brief:
- Human anatomy with deliberate distortion.
- Tall, hunched silhouette and long arms.
- Uneven bone growths, weathered stone-like skin.
- Layered, torn medieval cloth.
- Faint violet eye glow.
- All growths and cloth physically believable and attached.
- Readable at the fixed isometric camera angle.

### Proposed visual construction

**Silhouette:** A once-human adult, unusually tall (target height 210 cm), with a forward-folded upper spine, low hanging shoulders and forearms that reach below the knee. Keep the pelvis, legs and feet recognisably human. The head is slightly forward of the sternum, not oversized.

**Head and crown:** Use a narrow, damaged bone crown grown from the frontal and parietal skull line. It should look like calcified bone that has fused with the skull, not a spiked metal crown. Three to five uneven ridges are enough; avoid a porcupine silhouette. A soot-dark cowl of layered, stiffened cloth hangs from the crown and frames the jaw without hiding the face. Eyes are dim violet, visible as small points from the isometric view; no broad neon glow.

**Skin:** Ash-grey, weathered, stone-like tissue with areas of heat desiccation and fine cracking. The skin should retain pores, folds, tendons and human anatomy. Burnt fissures are sparse, low-intensity and localized around old wounds and pressure points; avoid bright lava channels across the whole body. No random exposed bones or decorative spikes.

**Torso:** Ribcage and clavicles read under thin, damaged skin. One shoulder sits slightly higher than the other. The sternum is compressed and the abdomen drawn inward, suggesting dehydration and heat damage. The shape should remain plausible under cloth.

**Arms and hands:** Long forearms, narrow wrists, prominent tendons and knuckles. Fingers remain human in number and joint arrangement, with nails darkened and worn rather than exaggerated claws. One or two small fused bone plates may interrupt the skin at the elbow or back of the hand; no growth should float or intersect unnaturally.

**Clothing:** Remnants of ordinary medieval village clothing, not armour: a smoke-dark cowl, torn shoulder wrap, uneven waist layers and a few hanging strips. Fabric is stiff, ash-ground and heat-shrunken. Preserve a readable separation between cloth and skin.

**Legs and feet:** Human joint structure, narrow calves, uneven muscle wasting. Feet are bare or minimally wrapped in surviving cloth strips, with believable toes and weight-bearing stance. Do not turn the feet into hooves or talons.

### Isometric readability checks

- Head/cowl and shoulder asymmetry should remain distinct from above.
- Long arms must not merge into the torso silhouette.
- The bone crown should create a small, unmistakable head contour without dominating the outline.
- Violet eyes should be a subtle focal point, not the primary source of light.
- Avoid details that only read in a front-facing close-up.
- Validate at the actual in-game camera distance and lighting; studio turnaround alone is insufficient.

### Required sheet layout

One creature only, neutral standing pose, arms slightly away from the body, neutral grey background, even studio lighting:
1. Front orthographic full-body.
2. Side orthographic full-body.
3. Back orthographic full-body.
4. Head close-up.
5. Hands close-up.
6. Torso close-up.
7. Feet close-up.

All seven views must depict the same proportions, crown, cowl, cloth tears, bone growth placement and skin pattern. No alternate design variants in the same sheet.

## 2. The Vessel — starting outfit reference

### Canon and project constraints

The player character is the **Vessel**. The finished game begins with basic rags, not the Void Knight armour. This is a separate starting outfit and must be swappable with later equipment. Do not include a staff, weapon, shield, armour plates, helmet, jewellery or magical effects in the starting-outfit sheet.

### Proposed visual construction

**Overall read:** A practical, poor, travel-worn set of medieval clothing. It should communicate vulnerability and hardship, not a deliberate fantasy costume or a prisoner uniform.

**Upper body:** A loose, smoke-brown / charcoal-grey linen or coarse-wool tunic with a simple overlapping front, irregular hand repairs and a worn neckline. Sleeves are full length but unevenly rolled or torn at the cuffs. The cloth should hang naturally and reveal no metal or leather armour underneath.

**Lower body:** Plain dark trousers with a relaxed fit, knee wear and visible patch repairs. A simple cloth belt or rope tie holds the waist; no decorated buckle.

**Hands and forearms:** Cloth wraps only where useful for warmth or protection. They should be frayed, dirty and uneven, not combat bracers.

**Feet:** Worn leather ankle boots with simple soles, creases and repair stitching. No greaves, shin guards or reinforced metal toes.

**Palette and material:** Muted charcoal, brown-grey, dusted taupe and faded natural linen. Use varied roughness and fabric weave; avoid a uniform black costume. Dirt should gather at hems, knees, cuffs and seams.

**Silhouette:** Human and unarmoured. Keep the shoulder line soft, waist unstructured and limbs free of hard-surface shapes. The outfit should remain visually distinct from later armour even at the isometric camera distance.

### Required sheet layout

One outfit on one neutral standing human mannequin / Vessel body, arms slightly away from the body, neutral grey background and even lighting:
1. Front orthographic full-body.
2. Side orthographic full-body.
3. Back orthographic full-body.
4. Head / neckline close-up.
5. Hands / wraps close-up.
6. Torso / tunic close-up.
7. Feet / boots close-up.

Keep face, hair, body proportions and clothing construction consistent across all views. The sheet is an outfit reference, not a new protagonist identity.

## 3. Production notes

- These are design specifications, not approved final meshes or textures.
- Claude should compare the creature against `AshenHollow.md` and the owner's existing concept sheets before sculpting.
- Do not add Epic, Fab, Quixel or other licensed source files to the public repository.
- The generated reference imagery is a visual aid only. It does not replace mesh topology, UVs, materials, rigging, LODs or in-game validation.
- **Not tested:** no creature or outfit asset has been imported, rigged, animated or viewed in Unreal as part of this design pass.
