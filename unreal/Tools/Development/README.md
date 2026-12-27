# Development Accelerator 1.0 — measurement first
Target actual UE 5.9 project on unreal/phase-1; Windows development PC. Additive tooling only. No changes to game code, rendering, existing launcher, engine config, maps, assets, shader cache, or main. Local PowerShell/UE execution pending. No claim of faster build until measured.

## Known baseline (Dec 24, 2026; historical, not current)
DevLog.md reports owner's i7-4770, GTX 1660 Ti 6 GB, 16 GB RAM, Windows 10, UE5.9.0, MSVC 14.44. 1080p lane 12.35 ms average (~81 FPS); 12 stand-ins fighting 13.44 ms (~74 FPS); combat P99 15.04 ms (99% under), worst 35.9 ms. Later single slow frames up to 47 ms noted. These are runtime results on earlier content, not build timing. No current build/import/shader duration or current runtime CSV tracked in inspected branch. Existing launcher estimates first build 10–40 minutes, not measured evidence.

## Step 1: baseline before changing anything
From unreal/ directory in Windows PowerShell:
    powershell -NoProfile -File Tools/Development/accelerate.ps1 -Mode Baseline
Close editor normally first. Resolve UE install using registry, AOE_UE_ROOT or -EngineRoot. Baseline runs existing Unreal Build Tool target once as-is and 3 consecutive unchanged builds (not a cold clean build). It does not delete caches or introduce a code edit. Record first build and median warm no-op separately. Run the unchanged existing import workflow only for a genuinely necessary named setup stage, with a backup of relevant native assets; measure process wall time and retain SetupLog.txt. Do NOT reimport solely to benchmark. Record launch-to-playable with stopwatch, not launch dispatch duration. Record machine/config, commit, editor state, memory pressure, cache state, shader jobs, stage and source asset counts. Never clear DDC for a benchmark.
    powershell -NoProfile -File Tools/Development/accelerate.ps1 -Mode Report
Collect Saved/DevelopmentBenchmarks/development.csv and per-run UBT logs. Runtime: run AOE.Benchmark 30 greyhaven_baseline in game, and repeat same route/settings for combat and opening; no invulnerability or filming workload unless deliberately measuring it. 3 repeats per scenario; record Saved/Benchmarks/benchmarks.csv. Existing subsystem disables FPS cap/vsync while sampling and restores them. Compare identical camera, resolution, screen percentage and scene state. P99 frame time is not identical to 1% low.

## Step 2: accelerated iteration
- Content-only edit: keep editor open when possible; import only changed source assets using approved scoped importer and staging paths. Avoid C++ build/engine restart.
- C++ edit: use compatible Live Coding in editor when appropriate; full conventional incremental build for reflected types, layout changes, or unsupported changes. Close editor normally before conventional build.
- Existing compiled game: explicit quick launch, no compilation or import. This bypasses UBT freshness checks by design; use only after verifying binaries/content:
    powershell -NoProfile -File Tools/Development/accelerate.ps1 -Mode QuickPlay
- Incremental build:
    powershell -NoProfile -File Tools/Development/accelerate.ps1 -Mode Build
- Keep local DDC/Zen on fast SSD; never purge it by default. Inspect UBT and ShaderCompileWorker logs before tuning. Keep UBT unity/PCH defaults initially; on 16 GB avoid excessive parallelism and paging. Measure before changing UBT settings; UBA may already be enabled. No changes to GPU quality to accelerate development. Full build/cook/package remains separate, use existing verified UE workflow.

## Step 3: asset change planner
From unreal/ directory, standard Python only:
    py Tools/Development/asset_changes.py plan --root Tools/Art/GreyhavenOpeningKit/Refinement3 --snapshot Saved/DevelopmentBenchmarks/r3-approved-v1.json --recipe r3-import-v1
Initially all files will be new. Group sources by dependent mesh/material/texture and inspect actual Unreal Asset Registry paths; do not auto-delete missing sources, skip assets that are missing from UE, or overwrite approved assets. Existing setup_project.py explicitly replaces existing assets/settings; avoid bulk setup on approved content. For unchanged import recipe and verified native assets, skip unchanged files. Changes to recipe/version require revalidation of all. Record an immutable NEW snapshot only after actual import + review succeeds:
    py Tools/Development/asset_changes.py record --root Tools/Art/GreyhavenOpeningKit/Refinement3 --snapshot Saved/DevelopmentBenchmarks/r3-approved-v1.json --recipe r3-import-v1 --verified
Next pass plan against previous receipt; record next receipt with a new filename. This is a source change planner, not an automatic importer or proof of dependency closure.
    py -m unittest discover -s Tools/Development -p "test_asset_changes.py"

## Step 4: compare
Repeat warm no-op builds and comparable content-only / code-only tasks. Record as-is vs revised workflow total time, separate startup/ready, UBT, import, shader compile, test/capture. Use same cache state, hardware, settings, workload and content for comparisons. Compare medians over at least 3 runs; record failures. QuickPlay only measures process dispatch in script, NOT launch-to-playable. Include QA and local evidence. Do not claim a speedup from skipping work that baseline needed. Current tools are additive and not run in Windows/UE here.
