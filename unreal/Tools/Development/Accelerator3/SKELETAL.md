# Optional skeletal bridge for Accelerator 3

**Local editor trial only.** Tested with real Blender FBXs and a simulated
Unreal API. No UE 5.9 editor execution or packaged build has been verified.
Use a disposable, clean, local project copy, never an active production editor.
Leave Accelerator2 unchanged. Its static FBX option is incompatible with skinning.
This bridge targets /Game/AOE_SkeletalReview/<batch>, independent of A2 texture
staging. It intentionally creates a separate test skeleton per part. No existing
skeleton, materials, animations, physics or game assets should be assigned.

## 1. Prepare and review a private plan

Use a newly validated, positive-height export with the current Accelerator 3
worker and original dependencies available locally. Complete the bind, scale,
deformation and material review in CreatureAccelerator first. From this
directory, with a separate Python environment, substitute actual local paths:

    python creature.py D:/Private/job.json --cache D:/Private/cache --out D:/Private/run1
    python skeletal_plan.py D:/Private/run1/report.json D:/Private D:/Private/cache Trial01 D:/Private/plan1.json

The plan writer needs only the standard library. Keep the plan, source,
cache, reports, receipt and approval evidence outside Content and Git.
Do not load untrusted FBXs or third-party plans. Hashes detect source changes,
not ownership or authenticity. The source root is the directory containing
job.json. Use the cache parent, not the individual SHA-named child. The
planner rebuilds the dependency identity and checks the original inputs,
worker outputs, hierarchy, deform bones, slot order, level sequence, file
hashes and FBX binary signature. It does not parse FBX skinning data.

Inspect every mapping, including manual higher levels. Reserve a unique batch.
Record the emitted SHA256. Any regenerated report or dependency drift requires
rechecking the plan. There is no wildcard import or implicit project scan.
Names are case-insensitive for collision checks.

## 2. Dry run in a disposable 5.9 editor

Confirm the existing editor Python tools are available. Do not change
project configuration to enable this trial. Close other writers. Set these
process environment variables before opening the scratch editor, or use
its Python console to set os.environ. Use absolute paths throughout.

| Variable | Example |
| --- | --- |
| AOE_SK_PROJECT | D:/Scratch/unreal/AshesOfEternity.uproject |
| AOE_SK_REPORT | D:/Private/run1/report.json |
| AOE_SK_ROOT | D:/Private |
| AOE_SK_CACHE | D:/Private/cache |
| AOE_SK_PLAN | D:/Private/plan1.json |
| AOE_SK_RECEIPT | D:/Private/dry1.jsonl |
| AOE_SK_MODE | dry |

Execute skeletal_editor.py as a Python file inside that editor. Default mode
is dry. The adapter checks running engine minor version, exact project path,
EngineAssociation, Content location, rederived plan and destination vacancy,
then constructs and reads back explicit task options. It issues no import on
dry run. Missing APIs, settings, registry evidence or occupied paths stop
execution. A preflight error may happen before the receipt is opened.
Read the exclusive JSON Lines receipt. Require preflight_only and inspect
the intended files, target packages, bone list and slots. Do not treat a
preflight as an editor import test.

## 3. Optional LOD0 trial

Only after local review, set AOE_SK_MODE to trial, AOE_SK_SHA256 to the reviewed
digest and AOE_SK_RECEIPT to a fresh path. Re-execute the same script in the
same disposable project. It requests FbxFactory, FBXIT_SKELETAL_MESH,
geometry plus skinning, a fresh skeleton, no animations, no morphs, no
textures/material generation, no physics generation and no replacement or
saving. Only the first FBX per part is submitted. Checkpoint records precede
each task. No automatic retries or importer substitutions occur.

The active importer may override options. In particular Interchange may ignore
destination_name. Never assume a dry run guarantees routing. The trial checks
actual paths, skeletal type, exact isolated skeleton path, ordered imported
slots, bone names and parents, populated LOD0 and unexpected bindings. Stop on
any anomaly. Success ends with unsaved_lod0_review_required. This status
describes the requested save policy. Inspect actual dirty packages and disk
changes because importer behavior may differ. Do not Save All.

## 4. Inspect higher levels and verify references

Check bone roll, reference pose matrices, tail offsets, physical height, root
scale, socket alignment, skin deformation, slot assignments and tangent basis
against Blender and the approved rig. The adapter checks the mesh hierarchy,
not exact bind matrices. It does not retarget animation or select a shared
skeleton. Append each manual_append file to its indicated mesh at the next
empty LOD index only. Never replace a populated level. The editor API for LOD
import is asynchronous, so this bridge leaves append operations to local
review. Check triangle counts and transitions manually.

After approval in the scratch project, save just the new test meshes and
skeletons, reopen, and wait for registry completion. Set AOE_SK_MODE to
verify with the same SHA and another new receipt. Verification does not
import. It requires exactly the expected mesh and skeleton packages, the
correct skeleton links, no outside referencers, no outside dependencies
except /Engine and /Script, expected bone hierarchy and slot order, matching
LOD counts and positive vertex counts. An unavailable registry result is a
blocker. Inspect dynamic loads, indirect references and unsaved work separately.
registry_and_mesh_checks_only does not imply promotion, gameplay compatibility,
art approval or target GPU performance.

## Recovery

Clear AOE_SK_MODE and AOE_SK_SHA256 immediately after each trial. If a call
fails, preserve the receipt and inspect partial results. A missing final status
means incomplete. Do not retry into that batch. Close the dedicated scratch
session without saving unapproved work. Retain evidence and revert only the
isolated scratch copy using its original snapshot. There is no script-side
delete or rollback. Use a fresh batch after diagnosis.

## API basis and regression

Checked the experimental [Epic 5.9 Python index](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/?application_version=5.9)
and these specific versioned references.

* [AssetImportTask](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AssetImportTask?application_version=5.9),
  [AssetTools](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AssetTools?application_version=5.9),
  [FbxImportUI](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/FbxImportUI?application_version=5.9),
  [FbxSkeletalMeshImportData](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/FbxSkeletalMeshImportData?application_version=5.9)
* [SkeletalMeshEditorSubsystem](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/SkeletalMeshEditorSubsystem?application_version=5.9),
  [SkeletalMeshEditorBoneInfo](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/SkeletalMeshEditorBoneInfo?application_version=5.9),
  [SkeletalMaterial](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/SkeletalMaterial?application_version=5.9),
  [AssetRegistry](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AssetRegistry?application_version=5.9)

Run python -m unittest -v test_skeletal or python regression.py D:/Private/logs1
with the normal Accelerator 3 prerequisites. The integration fixture creates an
upright synthetic swatch with Blender, performs a real A3 build and exercises
the plan CLI. Its editor methods use Python doubles exclusively. These tests
cannot prove the installed importer's settings, save behavior or generated paths.
