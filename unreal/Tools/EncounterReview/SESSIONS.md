# Combat authoring and deterministic rehearsal

This is a standalone C++17 model outside Source. It does not spawn actors or
change any production timings. From EncounterReview after installing requirements:

    python compile_profile.py example.json profile.json /private/trial.hpp
    g++ -std=c++17 -Wall -Wextra -Werror -pedantic test_encounter.cpp -o session_test
    ./session_test
    python -m unittest -v

The profile test uses g++ on PATH. Include the generated header with this
directory on the compiler search path. Call aoe_review::make_Trial() for the
example, then construct Session and check ready(). Use a distinct ID per
encounter and increment revision on any change. The factory references
validated attack timings directly. Keep combat numbers authoritative in
FAOEEnemyAttack. Do not round-trip a partial review packet into an asset.

* Combine Melee, Ranged, Charge, Caster, Summoner, Ambush, Heavy and Elite tags
  as needed. Movement, damage reaction, stagger, death and mutation entries
  reference host profiles. These IDs do not implement new AI or animations.
  Author ordered attack ID sequences per phase. Repeat an ID for a repeat.
  The host owns targeting, eligibility, cooldown and movement.
* Call begin once. Feed monotonically decreasing health basis points through
  damageTo. Crossing multiple thresholds emits each intermediate phase and
  reinforcement/environment hook once in order. Death cancels outstanding
  cues, skips remaining waves and emits completion once. Current policy cancels
  an attack at phase change. This is for rehearsal only. Do not replace the
  native leader's modifiers or half-health logic. Handle re-entry after leaving
  an arena externally. start checks radial distance only at attack start.
* start returns time-zero cues. advance takes elapsed seconds, dispatches all
  crossed timestamps once in order and never auto-starts another attack.
  Contact, Recover and Ready are boundaries, never damage commands.
  Cancel, Recover and Finish should also retire owned presentation effects.
  Bind posture and weapon warnings to the animation's anticipation. Use
  direction, charge, audio, projectile and impact hooks where appropriate.
  The reduced-flash and gore flags filter cues at start. Retain at least one
  unconditional visual lead at warningStart. Validate visibility, occlusion
  and audio timing from the fixed camera. The model cannot measure readability.
* Save only between attacks after committing all hook effects. Persist the
  State fields by name alongside the applied event ledger. No pointers or
  raw struct bytes. Restore into a fresh session and reconstruct presentation
  from the snapshot without replaying intro, reinforcements or rewards. Reject
  stale revisions and settle in-flight fights using a reviewed host policy.
  Mid-attack persistence and integration with gameplay saves are out of scope
  for this standalone evaluator. AOE save version 4 remains unchanged.

The regression driver exercises ten isolated synthetic session IDs against the
same timing fixture. It makes no claim of ten authored bosses or runtime tests.
