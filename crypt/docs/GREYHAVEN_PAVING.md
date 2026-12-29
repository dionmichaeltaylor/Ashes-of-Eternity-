# Greyhaven paving review

Isolated route study based on d493291. The gameplay entry remains main.tscn.
GreyhavenWorld owns the scene and surface cache. GreyhavenRelief provides the
unchanged terrain and ground query. Greyhaven paving builds 201 chipped stones
in 10 m cells, with no extra lights, colliders, textures or shadow draws.
The worn tops range from 8 mm below to 14 mm above gameplay ground at vertices. Check interiors
for terrain intersections in the native shots. Siege, controller, HUD, actor,
save and quest logic remain unchanged. No expansion before independent review.

## Asset manifest

Original procedural geometry, local seed 728917. GH_Slate reuses SlateFace
albedo, OpenGL normal and ORM maps from Rob Tuytel, Poly Haven, CC0 1.0,
https://polyhaven.com/a/rock_01 . Source dimensions, transforms and credits
are recorded in art/greyhaven/town_r6/PROVENANCE.json. No new asset downloads.

## Reproduction

Use Godot 4.7.2 stable ed1daf0bf. Import crypt, then run the headless
tests/greyhaven_paving_smoke.gd with and without -- --paving-baseline.
Run tests/greyhaven_surface_relief_review.gd with Mobile Vulkan, 1180x820,
fixed FPS 60 and -- --shots --out=/absolute/path. Repeat with --paving-baseline
for the terrain control or --surface-relief-baseline for the flat fallback.
Review the well arc, tavern fan, lane seams, contact and actor readability.
The fallback profiles are controls within the new binary.

## Device gate

After approval only, export the reviewed crypt tree with matching iOS templates
and Xcode signing. On M2 iPad Air log 2 minutes cold launch and shader warmup,
6 minutes siege, 4 minutes town circuits, 3 minutes inventory, save and reload,
then 5 minutes sustained combat. Measure CPU/GPU p50/p95/p99 against 16.67 ms,
texture and resident memory, thermal state, draw calls, primitives, particles
and shadow lights with Instruments and Metal captures. Check safe areas, HUD
at native scale, touch chords, PS5/Xbox focus and damage while menus stay open.
Repeat input scripts at 30/60/120 Hz separately from device refresh.

## Second pass

The first native review (52446983067) showed the well disappearing under
its frame cutaway. Preserve the low rim, water and boards when the frame
fades. Test the actual square camera and original surface identities.
Stop the courses inside the gate throat, wear down the edges and break
the line in traffic. The well apron now hugs the stone drum.
