# Creature Production Accelerator

Use a private copy of a reviewed Blender scene. No network operations, engine
changes or writes to the original scene. Tested with Blender 4.3.2 on Linux.
From this directory, run the independent CPU test first.

    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 --python smoke.py
    blender -b --factory-startup --disable-autoexec /private/artist.blend --python-exit-code 1 --python stage.py -- /private/job.json /private/new-build

Require exit 0 and stage.json. Use a fresh output directory every time. A failed
run may leave partial diagnostics. Never import partial files. example.json
describes a test swatch, which smoke.py builds in memory. Replace all names,
dimensions and thresholds with those of the approved asset.

* Prepare an export copy, authored transforms, metric scale and rest pose checked.
  Make objects selectable, renderable and in the active view layer. Apply modeling
  modifiers on low meshes. Preserve the source with sculpt layers and shape keys.
  One high/low pair per independent atlas. One non-overlapping UV set per low,
  positive normalized deform weights, a single armature and matching ordered
  material slots. Set allow_open only for intentional borders. The audit cannot
  distinguish an allowed seam from a hole or detect every overlap or self-intersection.
* Rig names are arbitrary. Declare parent contracts and contiguous chains for
  each independently controlled limb, jaw, secondary appendage or head.
  List existing action marker names and exact frames. Use the same frame rate,
  source contact and playback mapping as the approved actions. No clips, game
  timings, motion warps or animation events are generated. Export is rest only.
* Supply a materialized high sculpt in register, using diffuse dielectric shaders.
  Tune cage extrusion in scene units per pair. Inspect rays around folds, undercuts
  and separate shells. The Cycles CPU bake produces tangent normals, diffuse color
  without lighting and roughness. Diffuse is unsuitable as metallic base color.
  Author metal, opacity, subsurface and material masks separately. Never infer
  packed channels or flip normal green automatically.
* Keep the first level exactly as in the example. Later ratios are relative to
  LOD0. Optional protect names a vertex group for reduced collapse pressure.
  Optional fold maps deform leaves to immediate parents on that LOD copy only.
  The skeleton stays intact. Check every exported silhouette, UV seam, weight
  transition and material slot. Fold reduces weighted bones, with no measured
  animation evaluation savings. Collision is a bone-local rest bound proposal
  using weights >= 0.5. Approve and fit physics bodies in the editor separately.
* Compare recorded triangle counts, material sections and weighted bones before
  importing. Each part exports its own skeletal FBX per level. The working
  production assets, material graphs, save format and renderer stay unchanged.
