# Ashen Hollow — Fight Sheet

**Enemy role:** Common early-game melee stalker  
**Design status:** Proposed tuning values for implementation review; not tested.  
**Camera:** Fixed isometric. All warnings must be legible from the approved camera without camera movement.

## Combat identity

A once-human, ash-corrupted villager. It is slow to notice the player, deliberate when approaching, then dangerous at close range. It should feel physically heavy and damaged rather than fast, acrobatic or supernatural. Its threat comes from commitment and reach, not speed spam.

## Awareness and movement

| State | Rule | Timing / value |
|---|---|---:|
| Idle | Slow breathing, small head and shoulder movement; no constant twitching | Loop |
| Notice | Player enters clear sight range; head turns and shoulders settle toward target | 0.35 s reaction |
| Hearing | Sprint, dodge or staff cast can attract it if nearby and not blocked by major geometry | 650 cm radius |
| Sight | Forward cone; line of sight required | 900 cm, 110° cone |
| Investigate | Walk to last seen / heard position if target is lost | 1.2 s pause at point |
| Approach | Slow, uneven walk toward player | 150 cm/s |
| Chase | Faster but still weighted walk; no sprinting | 260 cm/s |
| Attack range | Choose an attack only when distance and facing are valid | Swipe 180 cm; lunge 260 cm |
| Lost target | Search briefly, then return to its home area | 3.0 s search; 6.0 s return |

**Turning:** The torso and head lead slightly; feet follow with short corrective steps. Do not rotate the whole body instantly. Avoid strafing while facing the player.

## Attack A — Raking swipe

| Phase | Time | Player-readable cue |
|---|---:|---|
| Telegraph / wind-up | 0.50 s | Creature plants its rear foot, draws the right shoulder and arm back; low dry inhalation. A narrow ground arc marks the swipe path. |
| Active strike | 0.18 s | One horizontal rake across a short forward arc. Damage only during this window. |
| Recovery | 0.65 s | Arm follows through, torso over-rotates slightly, then returns to guard. No immediate second hit. |
| **Total** | **1.33 s** | |

**Range:** 180 cm.  
**Damage target:** 10 baseline before player defence.  
**Warning:** Ground arc appears at the start of wind-up and remains visible until the active strike begins. The arc must be visible from the fixed isometric view and must not resemble a spell AoE.

## Attack B — Hunched lunge

| Phase | Time | Player-readable cue |
|---|---:|---|
| Telegraph / wind-up | 0.75 s | Creature drops its head, pulls both shoulders back and compresses at the hips. A short forward lane is scraped into ash / dirt; a rough throat growl signals commitment. |
| Active strike | 0.25 s | One committed forward lunge and two-handed body / forearm impact. Damage only during the active window. |
| Recovery | 0.95 s | Creature lands low, braces with one hand, then hauls itself upright. It cannot turn sharply during recovery. |
| **Total** | **1.95 s** | |

**Range:** 180–260 cm.  
**Damage target:** 18 baseline before player defence.  
**Warning:** A narrow, ground-hugging lane indicator shows the lunge direction for the full 0.75 s wind-up. It must not extend behind the creature or track the player after commitment.

## Attack selection and fairness

- Use the swipe when the player is inside 180 cm and roughly in front.
- Use the lunge when the player is 180–260 cm away and the creature has a clear lane.
- Do not start either attack if the player is behind the creature or the lane is obstructed.
- After an attack, enforce at least 0.35 s before another attack can begin, in addition to the listed recovery.
- Once wind-up begins, lock the attack direction. Do not rotate the warning to follow the player.
- Telegraphs should use restrained ash displacement, cloth / body movement and a muted ground mark. No bright neon circles, giant red decals or particle explosions.
- Only one attack should be active at a time. Multiple Ashen Hollows should stagger attack starts to avoid unavoidable overlap.

## Hurt and death

| Event | Timing | Response |
|---|---:|---|
| Light hit | 0.25 s | Local flinch at struck area; small torso recoil. Does not cancel a committed attack. |
| Heavy / stagger hit | 0.70 s | Breaks wind-up if received before the active frame; larger stagger and delayed recovery. |
| Death | 1.80 s | Knees buckle, weight falls forward / sideways, then the body settles. No dramatic explosion or disintegration. |
| Corpse hold | 8.0 s target | Remains in the world, then may be cleaned up by game rules. |

## Baseline tuning targets

| Property | Target |
|---|---:|
| Health | 100 |
| Walk | 150 cm/s |
| Chase | 260 cm/s |
| Sight | 900 cm |
| Hearing | 650 cm |
| Swipe range | 180 cm |
| Lunge range | 260 cm |
| Swipe damage | 10 |
| Lunge damage | 18 |

These are starting balance values, not existing project stats. Claude should expose them as data / tuning parameters rather than hard-coding them into animation logic.

## Implementation checklist

- [ ] Idle, notice, investigate, approach, chase, attack, hurt, death states.
- [ ] Sight uses line of sight; hearing uses authored noise events.
- [ ] Two attacks have distinct animation, telegraph and active collision windows.
- [ ] Collision / damage is active only during the attack window.
- [ ] Attack direction locks at wind-up start.
- [ ] Telegraph readability checked in the actual isometric camera.
- [ ] Multiple enemies do not overlap attacks unfairly.
- [ ] Animation hit reactions do not cause foot skating or snap the root.
- [ ] Tested on Claude's PC; record build, map, frame rate and observed results.

**Not tested:** No AI, collision, animation, telegraph or damage implementation has been run as part of this design sheet.
