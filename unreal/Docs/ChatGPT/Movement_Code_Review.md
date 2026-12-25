# Movement and Staff Code Review

**Reviewed ref:** `unreal/phase-1`  
**Review date:** 24 December 2026  
**Scope:** `Animation/AOEAnimInstance.cpp`, `Animation/AOEMoveLibrary.cpp`, `Weapons/AOEStaffComponent.cpp`  
**Method:** Static source review only. No Unreal build, runtime reproduction or hand-play test was performed by ChatGPT. All findings below are **not tested**.

No source files were modified. This is a review only.

## Findings

### 1. Animation and staff clocks discard elapsed time above 50 ms

**Files / lines**
- `Animation/AOEAnimInstance.cpp:783-804`
- `Weapons/AOEStaffComponent.cpp:235-237`
- `Weapons/AOEStaffComponent.cpp:290` (movement advances using the capped Step passed from TickComponent)

**Observation:** Both update functions replace the real frame delta with `Min(DeltaTime, 0.05f)`. The animation action clock, movement matcher, staff wait/face timers, charge and staff movement therefore advance by no more than 50 ms per rendered frame.

**Trigger:** Cause a frame hitch or run below 20 FPS (for example, a 100 ms frame).

**Effect:** At 10 FPS, the animation and staff clocks advance roughly 0.05 s for each 0.10 s of game time. Staff release timing and animation timing can fall behind world time, potentially changing the relationship between the staff hit frame and other gameplay events.

**Confidence:** Confirmed from source arithmetic; runtime impact not tested.

**Review suggestion (no rewrite):** Decide whether the cap is intended to protect procedural springs only. If so, keep a separate uncapped elapsed-time accumulator for action/cooldown/charge clocks and substep only unstable spring integration. Validate hit timing after a forced hitch.

### 2. First staff combo move skips array element zero

**File / lines:** `Weapons/AOEStaffComponent.cpp:247-250`; initial value `Combo = 0` in `AOEStaffComponent.h:111`.

**Observation:** On an attack, the code increments `Combo` before indexing `Spell->Moves[Combo]`. Starting from the declared initial value of zero, the first attack selects index 1 whenever the array contains two or more moves.

**Trigger:** Start a fresh character with a spell whose `Moves` array has at least two entries, then perform the first attack.

**Effect:** `Moves[0]` is skipped on the first attack; the sequence begins with the second entry and wraps to the first only on a later combo.

**Confidence:** Confirmed source behavior. Whether this is a defect depends on the intended combo order; the array declaration and initialization suggest it should be checked.

**Review suggestion (no rewrite):** Confirm expected first move with the spell author. If index zero is intended, initialize the combo cursor to the last element or select before incrementing.

### 3. Failed charged-move lookup can leave a charged payload queued

**File / lines:** `Weapons/AOEStaffComponent.cpp:103-110` and `141-157`.

**Observation:** `ReleaseCharge` copies `Charge` into `Loaded`, then calls `StartMove(Spell->ChargedMove, Spell->Pace)`. If that move name is missing, `StartMove` logs and returns after setting `Move` to null. `Loaded` is not cleared and no release can occur for that failed move. A later successful staff movement can eventually call `Release()` with the stale `Loaded` value.

**Trigger:** Configure a spell with a missing / misspelled `ChargedMove`, charge it, release it, then perform a normal attack.

**Effect:** The subsequent successful release can inherit the previous charge value. Depending on projectile implementation, this may incorrectly apply charged power or effects without a corresponding valid charged animation.

**Confidence:** Confirmed failure-path logic; not tested in Unreal.

**Review suggestion (no rewrite):** Validate the named movement before spending charge or assigning `Loaded`; clear charge payload on a failed start.

### 4. Motion search can make short non-loop clips unselectable

**File / lines:** `Animation/AOEMoveLibrary.cpp:357-358`.

**Observation:** For every non-looping clip, candidate search stops at `Clip.Num - RoundToInt(0.35 * PerSecond)`. At 30 samples/second, a clip with 11 or fewer moments (approximately 0.33 seconds or shorter) produces `Last <= 0`, so the candidate loop executes zero times. Such a clip can be loaded and logged but can never be selected by `Search`.

**Trigger:** Include a non-looping start, stop or turn clip at or below roughly 0.33 seconds in the motion set and request its movement kind.

**Effect:** The short clip is silently unavailable to the motion matcher. If it is the only suitable clip for a transition, the intended transition cannot be selected.

**Confidence:** Confirmed from source arithmetic; whether the current motion set contains a clip in this duration range is not tested.

**Review suggestion (no rewrite):** Log clips excluded by this cutoff and use a duration-aware end margin (or allow the final valid sample when a clip is shorter than the margin).

### 5. Motion search has no explicit fallback when no candidate is found

**File / lines:** `Animation/AOEMoveLibrary.cpp:373-379`; caller `Animation/AOEAnimInstance.cpp:1082-1098`.

**Observation:** `Search` returns false when it cannot find a candidate. The caller leaves the current `MoveClip` unchanged. For a non-looping clip, `UpdateMoves` later clamps `MoveTime` to `Length - 0.001f` (around line 1129), so if a transition search fails at the end of a clip, the current pose can remain pinned near its final frame while subsequent searches continue to fail.

**Trigger:** Construct a motion set with no eligible candidate for the requested `Among` flags, or make all candidate clips unavailable through the short-clip cutoff above; then reach the end of a non-looping clip.

**Effect:** The body can hold the last frame instead of transitioning to a safe idle / fallback pose.

**Confidence:** Confirmed control flow; runtime reproduction not tested.

**Review suggestion (no rewrite):** Add a safe fallback policy for exhausted searches (e.g. known idle, or a logged diagnostic and controlled reset). Ensure it does not cause a snap.

## Not reported as bugs

- The permanent camera is not part of this review and must remain untouched.
- The foot-lock system deliberately releases a planted foot when the leg is over-stretched or the character is moved externally; that is not automatically a defect.
- Full-body action layers disable the foot lock through `Body.bLock`; this may be intentional for dodge / fall / full-body casts and needs animation review rather than an automatic code change.
- No claims are made about actual foot-slide magnitude, visual pose quality or gamepad behavior. Those require Claude's build and capture.

## Recommended reproduction order for Claude

1. Add a temporary 100 ms hitch while walking, charging and releasing a staff action; compare staff hit time to animation and projectile timing.
2. Log the first three selected `Spell->Moves` indices from a clean spawn.
3. Temporarily misspell `ChargedMove` in a test-only spell asset and verify `Loaded` is cleared / does not affect the next attack.
4. Log all non-loop motion clips whose length is <= 0.35 s; confirm if any required start/stop/turn clip is excluded.
5. Force an unavailable move category and verify the current non-looping clip does not remain frozen at its last frame.

**No rewrites or code changes are included in this review.**
