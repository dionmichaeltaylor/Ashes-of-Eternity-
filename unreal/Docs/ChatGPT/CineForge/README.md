# Ashes CineForge 0.2 — Unreal bridge handoff for Claude

**Scope:** exact reusable source from the private CineForge 0.2 package, plus a deliberately sanitized three-shot awakening benchmark. This public branch excludes the private full 14-shot/150-second screenplay, campaign lore, voice recording, voice fingerprint, generated media and review artifacts. Obtain the private production archive directly from the owner when authorized; never publish it here. Do not infer historical canon or lock proposals from this example.

The local Python coordinator and ingest pipeline passed six original and nine bridge fixture checks before transfer. Tests use generated test patterns and simulated render receipts; they do not validate Unreal API calls, real assets, acting or visual quality. The original procedural terrain renderer is included for technical experimentation only; its output was rejected for insufficient visual quality. Do not import it into the game. No finished cinematic exists.

## First task: awakening benchmark

Work in the local UE 5.9 project on the owner's PC, without modifying active gameplay source. The existing AOEOpening state machine, title, class selection, starter weapon acquisition and permanent isometric gameplay view are authoritative. This benchmark is an independent 10-second test, not the new game opening. See Docs/ChatGPT/AwakeningBenchmark001.md and Docs/Opening.md. Keep local generated media, private data and licensed source assets out of Git.

1. Copy this directory outside the repository into e.g. C:\CineForge. Python 3.10+, ffmpeg and ffprobe on PATH, Pillow for fixtures. Run:
   - python tests/test_pipeline.py
   - python tests/test_bridge.py
   - python cineforge.py --project benchmark status
2. In UE 5.9, enable Python Editor Script, Sequencer Scripting and Movie Render Queue as required. Create/save a dedicated staging map under /Game/Cinematics/Staging/Greyhaven_Cinematic_Awakening. Use actual field geometry, Vessel body and starting rags, presentation-only actors, neutral cinematic game mode, no HUD, gameplay state or services. Hair, eyes, face rig, cloth, and close-up asset quality must be inspected. Do not invent a replacement protagonist. Original or properly licensed assets only.
3. Create CineCameraActors CF_A01_CAM, CF_A02_CAM, CF_A03_CAM and corresponding unattached end markers CF_A01_END, CF_A02_END, CF_A03_END. Lens 85/85/50mm; configure 16:9 filmback, focus, exposure, start/end transforms. Save the map. A01 hand 0–72, A02 eyes 72–144, A03 awareness 144–240; exclusive ends, 24fps. Real authored hand movement, blink, gaze and breathing are required; cameras alone are not acceptable. No score or narration.
4. In the Unreal Python console:
       import sys
       sys.path.insert(0, r'C:\CineForge\unreal_bridge')
       import build_from_plan
       build_from_plan.run(r'C:\CineForge\benchmark\project.json', ['A01','A02','A03'], version=1)
   Optional performances mapping points to actual saved per-shot performance sequences with exact duration, no camera cuts. Review each generated sequence. If local API or channel checks fail, stop and inspect the installed engine API; do not remove safety checks blindly. Incomplete new sequence assets must be inspected; retry with new version, never auto-delete or overwrite.
5. Copy benchmark/bindings.template.json to benchmark/bindings.json; fill actual saved map and sequence object paths, source revision and performance description. Stage review must be genuine. For A01, example proposed path /Game/Cinematics/Sequences/LS_A01_v001.LS_A01_v001. Queue a preview:
       python bridge.py --project benchmark queue A01 --profile preview --bindings benchmark/bindings.json
   In UE console import render_job and run render_job.run with the exact returned job.json path. Do not alter live MRQ queue. The worker expects PNG frames frame.000000.png onward plus success receipt. If naming/settings differ, correct and retry with a new job; never fake receipts or duplicate missing frames.
6. After successful render:
       python bridge.py --project benchmark collect ACTUAL_JOB_ID
       python review_media.py benchmark/jobs/ACTUAL_JOB_ID/review.mp4 benchmark/jobs/ACTUAL_JOB_ID/review_evidence
   Repeat preview for A02, A03. Preview 960x540; master 1920x1080, 24fps. Queue master only after stage review. A master is a pending-review take. Inspect full playback at native scale and individual frames. Review JSON must contain reviewer, notes, rights_evidence and checks (canon, identity, continuity, acting, physics, lighting, composition, artifacts, rights; all explicit pass/fail). Then:
       python cineforge.py --project benchmark review A01 T001 review.json
   Use actual take ID. Import original/licensed ambience via import-audio with rights, source-profile and reviewer; export only after all shots and audio are accepted:
       python cineforge.py --project benchmark export awakening_v001.mp4
7. Return actual ten-second MP4, source map/sequence revisions, review frames, technical checks and any engine errors to the owner privately. Do not claim AAA quality until actual footage is approved. Keep original voice profile intact and ask the owner for the private package when moving to full prologue. Do not substitute narration.

## Design constraints
Single local writer; no automatic autonomous asset generation, facial animation or aesthetic approval. UE-specific scripts have not been run in UE 5.9. Verify installed APIs (camera transform channels, sequence extensions, MRQ queue, callbacks, exact output naming). Do not overwrite existing maps or assets. Real-time gameplay remains separate, 1080p60 target. Offline 1080p24 baseline, 4K only after profiling. Render receipts and source/rights declarations are attestations, not proof of all dependencies. No changes to gameplay, save files, engine settings or build system in this commit.

## References
- https://dev.epicgames.com/documentation/en-us/unreal-engine/python-scripting-in-sequencer-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/movie-render-pipeline-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MoviePipelineQueueSubsystem?application_version=5.7
