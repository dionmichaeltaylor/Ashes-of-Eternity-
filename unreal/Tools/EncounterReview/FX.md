# Layer concurrency study

From this directory run python pools.py layers.json. The CLI reads
EAOEFxKind and MaxParticles, MaxStrokes, MaxPieces and MaxLights directly
from ../../Source/AshesOfEternity/FX/AOEFxSubsystem.{h,cpp}. Use --fx for a
separate source checkout. The synthetic fixture exercises all five families.
It makes no claims about live spell costs.

Represent each overlapping burst, ribbon segment group or persistent layer by
a half-open [startMs, startMs + lifetimeMs) interval in a shared scenario,
with cost per copy. Include lingering marks and environmental effects only
where they consume these pools. Reserve capacity for unrelated combatants by
including their demand. Repeated per-frame spawns need separate intervals or
a measured conservative peak. Set flags on optional flashes and gore. Provide
at least one visible Gather warning per family after filtering. Inspect the
four combinations of gore and reduced flash. Exit 1 signals missing warnings
or a pool overrun. Exit 2 means the source or input could not be read.

Author anticipation and charge under Gather, cast under Release, flight under
Travel and impact, linger and environmental reaction under Impact. Existing
AOESpellVFX retains ownership. Lightning maps to the Storm school. Preserve
UAOEFxSubsystem cleanup, the existing gore subsystem, any stricter player
preference and camera-readable motion. Treat blood as liquid with connected
sheets, separating strands and drops. Keep a silhouette cue when gore is off.
Prefer existing gas flipbooks for fire and grounded debris for Earth. Budget
short selective strokes for lightning and thin controlled shapes for celestial.
Use small opaque or masked silhouettes where suitable and inspect actual
shader cost, overdraw, dynamic lights and projected coverage from gameplay.

This sweep checks authored occupancy, not allocation order, physical realism,
visibility, GPU time or automatic fallback behavior. It does not enforce
gore-system caps or install Niagara. The separate v1 effects budget is for
optional emitter planning. Profile the existing renderer before replacing it.
