# Ashes of Eternity Development Accelerator 2.0 — production control center
UE5.9, active unreal/phase-1. Additive; no gameplay, visual settings, production assets, original build scripts or main changes. This is executable source tooling, not an installed Unreal plugin. Python/Windows/UE integration not executed here. Pure JS core checks executed (CORE_TEST_EVIDENCE.json). See older Tools/Development/README.md for baseline commands.

## Start
From unreal directory, Python 3.10+ with tkinter and Node 18+ installed:
    py Tools/Development/Accelerator2/dashboard.py
Dashboard is a local desktop app, not a native Unreal UI. It launches one job at a time, with terminal output. QuickPlay dispatch returns before game exits; close game before another heavy task. Use existing engine detection or select explicit UE root. No automatic imports or process kills. Optional UE session-local menu: run register_editor_menu.py in editor Python, after setting required environment vars; native menu APIs must be verified locally.

## Source production
Install existing requirements into the chosen Python environment. Set AOE_PYTHON to its executable (dashboard sets it automatically), optionally AOE_PYTHON_ENV_ID to fingerprint local dependency/config changes.
    node Tools/Development/Accelerator2/test_core.mjs
    node Tools/Development/Accelerator2/pipeline.mjs plan
    node Tools/Development/Accelerator2/pipeline.mjs run r3-materials r3-meshes
Run without IDs selects all tasks. Inspect plan before running. Five recipes generate 44 PBR maps, 4 cobble maps, 15 R3 material maps, six R3 meshes and six VFX3 masks. Only source outputs under Saved/Accelerator2/artifacts; no approved native asset replacement. Cache key hashes file contents, tool version, recipes, runner, core, dependencies and selected Python library versions. Output hashes must match; missing/modified existing output requires review and move aside, not destructive rebuild. Failed staging retained. Lock serializes runner jobs; if interrupted and lock remains, verify process ended before manually removing lock. Content-addressed receipts support historical fingerprints. Generator count checks are not artistic quality gates. Existing licensed scans or hand-authored assets may be superior. VFX3 masks remain candidates only; owner rejected existing five-school prototype looks.

## Guarded staged import
Use selected PNG and single static FBX source only. OBJ: inspect in Blender, correct orientation/scale/UV, create LODs and export one static FBX per source asset. No automatic character/animation/skeletal/complex material import. Prepare a selected list based on import_list.example.json:
    py Tools/Development/Accelerator2/prepare_import.py --list path/to/list.json --source-root path/to/textures --batch R3Review01 --out Saved/Accelerator2/R3Review01.plan.json
Use absolute path environment variables AOE_IMPORT_PLAN and AOE_IMPORT_RECEIPT (new path outside Content). In UE editor Python run unreal_stage_import.py via runpy.run_path with run_name='__main__'. Default dry-run. After reviewing dry-run, set AOE_IMPORT_APPLY=YES and NEW receipt path; run again. No overwrite; unique /Game/AOE_Staging batch required. Rechecks source hashes and exact resulting paths; validates asset types and texture settings. UE Interchange may ignore destination_name or FBX options, in which case stop and inspect, use approved importer; do not bypass checks. Failure can leave staged partial assets, never automatic deletion. Material instances, assignments, skeletal imports, UV/lightmap, LOD, collision, visual review and promotion remain explicit local steps. Asset importer APIs require local smoke test with disposable texture and single FBX. Use no-overwrite approved scoped workflow; existing setup_project.py replaces assets/settings.
    Set AOE_INVENTORY_OUT to a new absolute JSON path outside Content; AOE_INVENTORY_ROOT optional /Game scope. Run unreal_inventory.py inside editor Python. Registry referencers are not exhaustive of dynamic references. Never delete based on report alone.

## Benchmarks and QA
Use baseline tool from Accelerator1 before any tuning. No current measured speedup. For runtime use existing AOE.Benchmark and matched scene/settings. Copy evidence CSVs before comparing. 
    py Tools/Development/Accelerator2/compare_benchmarks.py runtime --before path/before.csv --after path/after.csv --before-label baseline --after-label revised
Use development mode for equivalent Phase labels and successful runs. Three samples per group recommended; compare identical workload/cache/hardware. P99 is not 1% low. Optional Pillow image_compare.py before.png after.png --out NEW_DIR creates difference and side-by-side, not a quality verdict.
Read qa_matrix.json: reuse existing film flags and normal playable checks. Film writes fixed filenames and may manipulate test saves. Use isolated test checkout/profile with backed-up saves; no automation that touches owner save. Film is not proof of ordinary gameplay. Archive evidence with commit, map, state, class, visual settings and hardware. Preserve current high-quality assets, 1080p/60 FPS target, isometric camera and approved story. Use production_queue.json as dependency/approval guide; no invented mechanics.

## Claude integration order
1. Run pure checks, baseline and source plan. Execute a single generation recipe twice; confirm unchanged cache hit. Modify a disposable source copy or output to verify invalidation. Do not touch production assets.
2. Validate UE inventory and staged importer in disposable batch; check errors, compression, material slots and exact native paths. Stage one R3 texture and one validated FBX; compare with existing.
3. Use dashboard for code/asset-only iterations; keep editor open for supported changes. Preserve DDC/Zen, unity/PCH defaults, measure parallel compile pressure on i7-4770/16GB. No GPU quality cuts. Explore UBA/BuildGraph/Horde only after actual bottleneck evidence and a separate opt-in.
4. Parallelize logically via workstreams and branch ownership; serialize heavy jobs on 16GB PC. Prefer licensed professional base meshes, scans and simulation VFX where superior; document terms and keep restricted source assets out of shared repo.
5. Implement real data-driven authoring using existing systems; do not introduce duplicate quest/combat engines or unapproved rules. Quality first: five approved premium VFX benchmarks before spell library expansion; preserve functional renderer until replacement validated. No new Water school.
6. Complete QA matrix, document baseline vs after, failures, asset inventory and footage. Never claim production-ready or speed gain without evidence. Do not merge main.
