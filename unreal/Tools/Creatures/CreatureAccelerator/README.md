# Creature Production Accelerator

Use a private copy of a reviewed Blender scene. No network operations, engine
changes or writes to the original scene. Tested with Blender 4.3.2 on Linux.
From this directory, run the independent CPU test first.

    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 --python smoke.py
    blender -b --factory-startup --disable-autoexec /private/artist.blend --python-exit-code 1 --python stage.py -- /private/job.json /private/new-build

Require exit 0 and stage.json. Use a fresh output directory every time. Validation and bake failures discard temporary files. An I/O interruption
during final copying can still leave an incomplete directory. Never import partial files. example.json
describes a test swatch, which smoke.py builds in memory. Replace all names,
dimensions and thresholds with those of the approved asset.

* Prepare an export copy, authored transforms, metric scale and rest pose checked.
  Make objects selectable, renderable and in the active view layer. Apply modeling
  modifiers on low meshes. Preserve the source with sculpt layers and shape keys.
  One high/low pair per independent atlas. One non-overlapping UV set per low,
  positive normalized deform weights, a single armature and matching ordered
  material slots. Set allow_open only for intentional borders. The audit cannot
  distinguish an allowed seam from a hole or detect every self-intersection.
  Positive-area UV overlap is checked per atlas and LOD with a 1.2e-7 UV
  projection tolerance for float rounding. Coverage excludes border dilation.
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

## Project contract at 83f133ce

Read STUDIO.md for private input setup. For a same-rig Hollow include this at
the job root (1 cm is a review tolerance, change only with art direction):

    "scaleCheck": {"bodyScale": 0.913, "targetCm": 210, "toleranceCm": 1}

Measure rest-pose low vertices in scene units including the crown. The existing
source is 230 cm, yielding 209.99 cm. Do not apply the gameplay scale in the
sculpt or FBX. Export copies apply the project centimetre convention with an
Armature root. Verify rest matrices, induced root scale, material indices,
tangent sign, vertex colors and retarget pose against the authoritative asset.

Use a fresh private suffix for the isolated character path
/Game/Characters/AshenHollow<Suffix>/SK_AshenHollow. Existing -AOEHollow=3
targets an existing candidate, so leave that path intact. On a local reviewed
build use -AOEHollow=<Suffix> and verify the loaded object path since missing
assets silently fall back. Keep /Game/Characters/AshenHollow/Anims, A_Hollow_
and the existing C++ animation instance. Preserve the leader variant separately.

| Motion | Source contact seconds | WindUp | Active | Recovery |
| --- | ---: | ---: | ---: | ---: |
| AttackClaw | 18/30 | .50 | .18 | .65 |
| AttackLunge | 20/30 | .75 | .25 | .95 |

Source seconds are relative to the clip origin. Account for the action's actual
frame origin and frame rate when mapping pose markers. Playback is MotionHit
divided by WindUp. Do not move source events to match wall-clock lead times.
Leader uses BodyScale 1, 1.35x wind-up and 1.25x recovery. Preserve its attack
and reinforcement logic. No damage, positioning or combat code is patched.

## Rig continuity

Use a pristine, trusted run's stage.json bind object as referenceBind in a new
config. This locks bone names, parent links, connection mode, length, deform flags and 4x4 armature-local
rest matrices (component tolerance 1e-5 in source coordinates). Keep source units
identical. Legacy locks without length or connected still check matrices and
hierarchy only. Refresh from the trusted original rig for full checks. New extension bones require explicit child-to-parent entries under
extensions. A structurally compatible result still requires deformation review.
Do not set the reference from the candidate being evaluated.

For each clip add optional samples (integer frames) alongside events to measure
idle, extreme bends, anticipation, strike, follow-through and recovery. Include
frames for secondary chain extremes. Stage records extrema of posed/rest edge
length ratios and a stretched edge index per LOD. Check corresponding vertices in
Blender. Unnatural bending, drift, sliding and cloth penetration still need a
human review. Use baked actions on an isolated export rig without NLA tracks,
constraints or drivers. Do not interpret this as a retarget solver.

## Optional motion preview

The existing AOEMoveConverter, AOEMotionSet and AOEAnimInstance remain the
production path. For private custom-rig review in Blender 4.3.2:

    blender -b --factory-startup --disable-autoexec /private/fk.blend --python-exit-code 1 --python motion.py -- /private/mapping.json /private/preview.blend

A synthetic mapping.json example follows.

    {"source":"RigA","target":"RigB","action":"Bend","name":"Preview","fps":24,
     "mapping":{"Root":"Root","Mapped":"Tip"}}

Map destination bone to source bone with complete matching parent chains.
Use independent export armatures sharing the same forward/up convention, rest
axes calibrated and object rotation/scale applied. Unlink shared actions on
duplicated armatures before renaming bones or Blender can rewrite source
curves. Supply an isolated FK action with rotations and optional root-bone
translation only. Inspect the resulting private copy. It samples original
integer frames, transfers rotation deltas in armature space, preserves marker
frames and leaves extra chains at rest. No automatic foot pinning, IK, twist
distribution, anatomical inference, extra limb motion or root stride scaling.
Author missing controls separately. Reject mismatched contacts and drift.

## Optional custom skeleton and module preparation

    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 --python prepare_smoke.py
    blender -b --factory-startup --disable-autoexec /private/art.blend --python-exit-code 1 --python prepare.py -- /private/prep.json /private/new

Use a rest-pose mesh with applied transforms and existing artist weights. The
tool duplicates the armature and modules, binds only the copies and renames
declared source vertex groups. It never estimates anatomy or weights. Example
input (synthetic coordinates, replace with measured local joint positions):

    {
      "rig":"Rig", "exportRig":"ExportRig", "maxInfluences":4,
      "extensions":[
        {"name":"Offset","parent":"Root","head":[1,0,0.5],"tail":[1,0,1],
         "connected":false,"rollRadians":0.1,"deform":true}
      ],
      "parts":[
        {"source":"PanelA","output":"LowA","groups":{"Anchor":"Root"},
         "allowOpen":true,"padding":0.02},
        {"source":"PanelB","output":"LowB","groups":{},"allowOpen":true}
      ],
      "joins":[
        {"left":"LowA","right":"LowB","leftGroup":"Join","rightGroup":"Join",
         "gapCm":0.01,"weightDelta":0.001}
      ]
    }

List parents before children. No bone count, symmetry or connected-only
assumption. Set connected only when head equals parent tail. Use independent
roots under the common rig root for offset limbs. Omit padding to keep existing
UVs. Providing it rebuilds the duplicate's UVs using marked seams and repacks
islands with fractional spacing. Repaint or rebake after UV changes. Inspect
the copy's seam pairing and deformation rather than welding nearby anatomy.
Join groups use membership weight >= 0.5. The audit requires one-to-one rest
positions within gapCm and checks all deform influences across each pair.
Repeat seam inspection after simplification. Automatic independent decimation
can break module boundaries. Supply artist-authored LODs when seams drift.

The output is prepared.blend plus preflight.json. Keep original objects as a
private backup. Exclude them from capture and use the export names in stage.py.
Linked libraries with a read-only Armature object may require a localized
backup name before export.

To enforce matching seams in the bake/export worker too, add joins to the
stage config. Use the same fields as prep.json but set left and right to
**part IDs** instead of Blender object names. Every joined level must have
both groups, coincident boundaries and compatible weights. A failed check discards the draft before publication. This assumes synchronized
LOD switching. If modules switch independently, review mixed levels as well.

Where an automatic reduction breaks a seam replace its entry with
{"ratio":1,"authored":"ArtistLow1"}. Use a hand-built lower triangle mesh
with the same UV layout, armature and ordered material references. The ratio
of 1 means preserve the authored geometry. Each successive mesh must still
have fewer triangles. Verify transition regions on moving, lit geometry.

## Geometry guard test

    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 --python guard_smoke.py

The synthetic skinned fork round-trips two independent offset branches.
The audit rejects disconnected face fans even when intentional borders are
allowed. Apply scale on private mesh and armature copies, check parent world
transforms and inspect winding before export. Mirrored, singular, sheared or
unapplied scales are rejected. If a mirror modifier is needed for construction,
resolve it on a copy and verify actual asymmetry before binding. Use JSON
booleans and a finite tolerance smaller than the target height. The 0.913
source multiplier belongs in scaleCheck and in native code, never baked twice.
