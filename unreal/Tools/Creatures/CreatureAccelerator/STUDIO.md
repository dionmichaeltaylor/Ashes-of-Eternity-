# Private artist handoff

**Input request.** Supply the director-approved second Ashen Hollow sheet and
aligned front, side, rear and three-quarter crops, usage evidence, original rig
and CC0 base copy, current and R2 posed meshes or comparable captures, action
library with approved event frames and a calibrated gameplay camera. The
earlier sheet differs. Do not fill missing views by guessing. Keep all of
these files outside Git. No specific body proportions are assumed.

## Set up the studio

From this directory with Blender 4.3.2 and host Python 3.12 + Pillow 13:

    python -m unittest -v test_studio
    blender -b --factory-startup --disable-autoexec /private/base.blend --python-exit-code 1 --python reference.py -- /private/guides.json /private/work
    blender -b --factory-startup --disable-autoexec /private/work/artist.blend --python-exit-code 1 --python capture.py -- /private/views.json /private/run1
    python compare.py concept.png current.png r2.png candidate.png board.png

Set BLENDER to the executable path for the test if absent from PATH.
Copy guides.template.json locally. Pixel coordinates start top left. Mark
top of crown, foot ground line, central vertical axis and each landmark [x,y].
Leave obscured points null. Measure from feet to crown. Use 230 cm on the source rig and
210 cm for the nominal gameplay-space report (BodyScale 0.913). For other
families supply both heights explicitly. Record the height convention consistently across
views. The tool aligns vertical spans and places the central axis on the
origin. Review landmarks.json for divergent heights, then resolve conflicts
with the artist. Select named landmarks via Outliner to reveal hidden guides.
Three-quarter is a projected tracing reference, unsuitable for inferring depth.
Custom rigs can override landmarks and collections with lists of names.
Images stay linked. Preserve originals and keep the work file private.

Populate views.template.json with actual visible mesh names, world-space centers,
view directions from subject toward camera position, orthographic spans in scene
units and frames. Defaults assume metres, Z up, facing -Y. Use the same spec,
pose and screen occupancy for every comparable variant. Capture adds a key
light, disables denoising and renders transparent clay and surface PNGs. Restrict
input to one visible view layer without camera cuts, instancers or hidden parents.
The studio is for form checks. Add close-ups for open and closed hands and face.
Use the actual project camera and lighting for final isometric captures. Supply
four real matched inputs in the shown order. The contact sheet preserves aspect
within panels but does not register images. Never infer fidelity from a resized
panel. The test renders Blender's stock cube only to exercise file handling.

## Sculpt review passes

1. Keep the original mesh and skeleton untouched. Duplicate into named Sculpt
   collections. At low subdivision use Grab and Elastic Deform on large planes.
   Check the silhouette at gameplay size from three orthographic angles. Relate
   rib cage and pelvis first, then scapula, clavicle, elbow, wrist and knee.
   Move joint centers with segment lengths. Check opposing forearm planes and
   tendon paths before adding surface detail.
2. Mask joints. Build secondary volumes along fascia with Clay Strips, then
   flatten selectively. Vary rib pitch, exposure and thickness. Connect broad
   chest bands at credible attachment points. Place crown roots against the
   skull mass, taper into bone plates, distinguish broken porous interior from
   smooth cortical edges. Check asymmetric transitions in profile.
3. Establish orbit, cheek, brow, nose bridge, jaw and lips before eyelids and
   teeth. Preserve violet eyes. Form palm and knuckle arcs, opposing thumb and
   articulated fingers with claws rooted at distal digits. Check a closed grip.
   Give hood, wrappings and bindings real thickness, tension points, overlapping
   panels and gravity folds. Separate leather, cloth, bone, skin and exposed tissue
   by roughness and response under moving light before adding fine grain.
4. After silhouette review use Multires on stable topology. Hand-route facial,
   shoulder, elbow, knuckle and knee loops. Verify joint folds under deformation.
   Pack non-overlapping, padded, consistent-density UV islands with extra space
   for focal areas. Split casting groups to keep fingers, crown and wraps from
   projecting into adjacent shells. Review normals, seams and cage misses.
5. Test idle, weighted gait, crouch, anticipation, execution, follow-through,
   recovery, hit, stagger, secondary motion and death. Compare original contact
   frames and timing at 60 fps. Require artist review of anatomy, silhouette,
   material separation, motion, concept likeness and combat readability plus
   local profiling before any promotion. Leave existing assets in use.

For modular mutations match seam loops and weights on both sides. Use explicit
per-variant parent contracts, asymmetric attachment groups and additional deform
chains. Inspect shoulder and elbow extremes separately. For fused quadrupeds
provide a custom single root with independent head, jaw, leg and tendril chains.
Preserve antler clearance, gait phasing, mouth deformation and fused weight
transitions. Never assume a humanoid retarget is valid for those chains.

## Material swatches

Use a separate private studio file with reviewed swatches, identical surface
curvature, UV scale and a fixed pose. The views template includes a neutral and
a cooler low-light setup. Keep light direction, energy, world color, exposure,
view transform and framing identical across revisions. Disable scene animation
of lighting. Replace example regions with measured fully opaque rectangles on
each material. Add the following field to one or more view entries (coordinates
are left, top, exclusive right and bottom in output pixels):

    "regions": {"skin":[20,20,60,60], "bone":[80,20,120,60], "fabric":[140,20,180,60]}

Run capture.py then python swatch.py /private/run1. Compare median luminance,
5th and 95th percentiles, black fraction, any-channel clipping and pairwise
median differences across surface renders. Readings are from sRGB-decoded
display PNGs, not physical reflectance. Inspect the images at matching zoom.
Similar bone and skin brightness may require distinct roughness, pore scale,
subsurface treatment or color variation. Check that folds remain legible at
dusk before increasing albedo. Do not optimize a numeric separation target
or declare a material approved because a metric changed.

## Silhouette measurement

For quantitative review use full-resolution, registered, equally sized masks
for the same pose and camera. Trace the approved concept by hand. Supply
grayscale PNGs (white foreground) or transparent RGBA renders. Example:

    {"views":[{"id":"front","concept":"approved.png","current":"live.png",
      "r2":"r2.png","candidate":"trial.png","regions":{"detail":[10,10,50,60]}}]}

Run python silhouette.py /private/masks.json. Boxes use exclusive right and
bottom edges. Mark the actual crown, shoulder, chest openings, hands and
hem. The script never auto-aligns a bad pose or changes framing. Check
intersection-over-union, missing/excess foreground and row-wise lateral
edge offsets in pixels. Empty unions return null. Edge offsets use only
shared foreground rows. A missing limb may have zero shared rows. Inspect
area and outlines together. Lighting, internal anatomy and motion require
separate evidence. Do not convert these values into artistic approval.
