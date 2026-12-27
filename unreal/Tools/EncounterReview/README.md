# Offline encounter review

Use one JSON packet per simultaneous load scenario. All identifiers and quantities
in example.json are synthetic test inputs. Copy the file outside the repo for
private design work. Use schema.json (Draft 2020-12) for editor completion.
Run the CLI for cross-record checks. No engine, network or project writes during validation.

From unreal/Tools/EncounterReview with standalone Python 3.12 in an activated virtual environment:

    python -m pip install -r requirements.txt
    python validate.py example.json
    python -m unittest -v test_validate

Expect OK and exit 0. Change budget.particles to 299 for a failing smoke test
(300 exceeds 299). Exit 1 indicates schema or design errors, 2 indicates input
or usage errors. Diagnostics go to stderr. Use ordinary decimal values in seconds
(adjusted exponents within ±100). IDs are case-sensitive within their collection.
Keep IDs distinct even after case folding if manually mapping to Unreal names.

## Reviewing a packet

* Compare the capitalized fields with FAOEEnemyAttack in
  ../../Source/AshesOfEternity/Enemies/AOEEnemyDefinition.h. This subset does
  not replace UAOEEnemyDefinition. MotionHit is the source clip contact time,
  independent of WindUp. The animation rate uses MotionHit / WindUp.
  Range and MinRange are cm, Arc is a half-angle in degrees. Require positive
  MotionHit and a nonempty distance band here as authoring safeguards.
* Measure warningStart and warningEnd from wind-up entry. The warning must
  cover first contact at WindUp with at least minimumLead seconds of notice.
  For a full wind-up cue use start 0 and minimumLead equal to WindUp.
  Active zero permits instant contact. Review subsequent Active and Recovery
  timing against AOEEnemy.cpp in play. Check cue visibility at gameplay zoom.
* Link each attack to a proposed cue via effect. For optional Niagara planning,
  enter peak simultaneous instances per effect across all sources, including
  lingering effects. Each row counts once, even if unused or referenced twice.
  Sum instances and multiply each row's emitter and live particle estimates by
  its instances before summing. Budgets are inclusive and author-supplied.
  This conservative estimate cannot predict GPU time, overdraw or actual peaks.
* Use a local state graph per quest. A terminal has no exits. Every state must
  be reachable and have a route to a terminal. Loops with exits are valid.
  This does not prove conditions are satisfiable. Review any milestone mapping
  separately against World/AOEStory.h and UAOEWorldStateSubsystem. Reversible
  states need explicit design review before mapping to persistent milestones.

## Unreal boundary

Baseline 83f133ceaf4255faadd15ae5363948a89cce910f associates the project with
UE 5.9. Niagara is neither explicitly listed in the project plugins nor a
direct dependency in AshesOfEternity.Build.cs. Leave FAOESpellVFX
Gather/Release/Travel/Impact and UAOEFxSubsystem tick and teardown intact.
No import, runtime hooks, save changes or asset resolution. Unreal 5.9 build,
editor import and profiling remain unverified. Existing CompileCheck and asset
audits cover separate concerns.

Additional standalone rehearsals with independent entry points:

* [SESSIONS.md](SESSIONS.md) covers the C++17 evaluator and profile compiler.
* [QUESTS.md](QUESTS.md) covers event replay and seven-slot validation.
* [FX.md](FX.md) covers renderer pool bounds and accessibility variants.
* [Accelerator 3](../Development/Accelerator3/README.md) runs all checks.
