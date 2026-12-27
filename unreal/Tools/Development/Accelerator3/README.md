# Accelerator 3 — creature builds

Reuse accelerate.ps1 for native build timing and Accelerator2 for its editor
inventory and texture staging. This extension caches the Blender stage and
reruns source and budget checks on every invocation. No engine dependency.

From this directory with Python 3.12, Blender 4.3.2 and a virtual environment:

    python -m pip install -r ../../TextureReview/requirements.txt
    python -m unittest -v test_build
    python creature.py /private/job.json --cache /private/cache --out /private/report01 --prepare

Set --blender to a specific executable if needed. The test accepts BLENDER in
the environment. It runs the actual smoke fixture, FBX round trip, CLI and
Accelerator2 prepare_import.py. The example is synthetic. Use
../../Creatures/CreatureAccelerator/README.md and STUDIO.md to author the
private scene and stage config. Replace all example data. Review flipGreen on
a known tangent test before trusting the batch. Use unique batch and output
names. No file here loads a private mesh into Unreal.

* Put scene, config and **every** external dependency below the job directory.
  Prefer packed resources. Declare linked libraries, image files and upstream
  revision records explicitly. Blender reports unpacked file images and linked libraries on
  cold builds. Undeclared files in that report block cache publication. Freeze
  image sequences and UDIM inputs before building. Explicitly track external
  simulations, scripts and other indirect dependencies the scanner cannot see.
  Use separate trusted caches per machine and Blender installation. The key
  covers input content, worker, runner and Blender version. A changed dependency
  rebuilds the entire scene. Preserve a damaged cache for investigation.
* Declare one atlas resolution per part. Supply local author, provenance and
  rights evidence. Review is read-only. A warning for non-power-of-two inputs
  requires a local streaming/mipmap check. Diffuse requires a dielectric
  material review. These bakes are intermediate inputs to artist finishing.
  Do not replace custom packed material channels. Review the original atlas
  conventions with HollowProductionR2/audit_maps.py where applicable.
* Set project-specific per-LOD limits. Sections approximate material work,
  unique weighted bones omit unweighted parent evaluation. Byte estimates
  assume full mip chains with RGBA8 or 16-byte 4x4 blocks. No platform
  alignment, residency prediction, actual compression or shader costs. Reused
  files are charged per entry for conservative budgeting. Duplicate groups
  compare exact bytes. Confirm streaming pool pressure, overdraw and draw
  calls locally with a crowd, effects and normal gameplay audio.
* Exit 0 indicates checks passed, 1 indicates review findings, 2 indicates
  an input or build failure. Keep the immutable cache until staging is done.
  --prepare creates a hash-locked Accelerator2 **texture-only** plan after
  passing checks. Review it with the existing dry-run path. The FBX inventory
  is for manual skeletal review. Accelerator2 static_fbx would lose the rig.
  Never promote on a green report alone.

## Runtime evidence on the target PC

Use separate labels for the same fixed-camera route on the same machine and
build settings. Ensure native 1920x1080 with screen percentage 100 and no
dynamic scaling, upscaler or editor session. In a development game console
run AOE.Benchmark 30 Baseline three times and AOE.Benchmark 30 Candidate
three times with the staged variant. The subsystem warms for two seconds and
temporarily removes frame limits. Repeat separately for quiet, crowd, close
combat and streaming cases. Keep labels unique per case. From this directory:

    python performance.py ../../../Saved/Benchmarks/benchmarks.csv Baseline Candidate

Accelerator2 already compares medians. This adds native resolution and run
count requirements plus individual run checks to catch hitches hidden by a
median. Exit 1 flags observed candidate misses or unavailable GPU data, 2
means invalid evidence. 0 means no observed flags, never a performance
guarantee. Worst and p99 values have 0.01 ms source precision. Miss rates
are rounded to one decimal. MemoryMB is process memory, not GPU residency.
Review actual texture streaming and GPU traces separately. No synthetic
timing fixture represents game performance.

## Editor inventory loop

Use Accelerator2/unreal_inventory.py inside the editor with AOE_INVENTORY_ROOT
set to /Game and AOE_INVENTORY_OUT set to a new private path outside Content.
Verify the report folder from --prepare before importing anything:

    python inventory.py /private/report01 /private/before.json

Resolve any hash drift and choose an unoccupied batch. Use Accelerator2's
unreal_stage_import.py with AOE_IMPORT_PLAN pointing to plan.json and
AOE_IMPORT_RECEIPT set to a new private JSON file. Leave AOE_IMPORT_APPLY
unset for dry-run. Only after independent approval, a separate editor run
with a new receipt and AOE_IMPORT_APPLY=YES stages the textures. Do this
before adding any meshes because that tool refuses an existing destination.

Import each LOD0 manually as SK_<part> under the indicated batch directory,
using a disposable skeleton. Add the additional FBXs as LODs on that mesh.
Verify transforms, topology, physics and animation with the art team.
Export a new registry inventory to a different path, then run:

    python inventory.py /private/report01 /private/after.json --imported

The report flags missing or wrong classes and external referencers. Inspect
extra packages such as skeletons and physics assets. Registry snapshots do
not prove source provenance, shared dependency safety, bone compatibility,
LOD contents, unsaved state or runtime loading. Verify texture settings
and all importer-generated packages in the editor. No automatic skeletal
import is enabled. The current Accelerator2 FBX automation handles static
meshes only and the active 5.9 importer requires local confirmation.

## Integrated regression

Run from this directory in a checkout containing the existing Accelerator2
prepare_import.py and baseline engine source files. Requires standalone Python
3.12, g++ (tested with 14.2), Blender 4.3.2 and the two review dependencies.
Use a fresh virtual environment. Put blender and g++ on PATH or set BLENDER
to an absolute executable path. Keep generated data outside the repository.

    python -m pip install -r ../../TextureReview/requirements.txt -r ../../EncounterReview/requirements.txt
    python regression.py /private/new-log-directory

Read results.json and individual logs. Any nonzero return code fails the run.
The studio integration renders only neutral test geometry. The build test also
executes smoke.py and the actual A2 plan writer. No UE install, Git push,
external generation service or project asset input is required. This tests
offline logic only. Preserve the source and reports when diagnosing a failure.
