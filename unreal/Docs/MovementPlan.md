# Movement: what is wrong, and the plan

24 December 2026. **Built. The owner has seen the first film ("much better than before"). Not yet played by hand.** The result comes first, the plan it followed below. Asked for by the owner: a grounded, weighty, natural warrior, with the approved camera, armour, effects and controls left alone.

## Result

Both columns are the same ten shots, filmed in the game on the owner's PC and measured the same way: how far the ball of a planted foot moves over the ground. `-AOEOldMoves` still plays the old movement, so this can be repeated.

| Slide per planted foot, cm | Before, average | Now, average | Now, worst |
|---|---|---|---|
| Standing | 13.6 | 0.2 | 0 |
| Start and stop | 7.9 | 0.7 | 2 |
| About-turn from standing | 29.0 | 1.3 | 5 |
| About-turns at a run | 11.9 | 3.8 | 16 |
| Corners | 11.3 | 0.9 | 5 |
| Walking | 8.8 | 1.1 | 2 |
| Sprinting | 46.4 | 5.8 | 32 |
| Casting on the move | 37.2 | 3.7 | 28 |
| Casting standing | 10.2 | 1.6 | 3 |
| Dodging | 41.1 | 0.5 | 1 |
| **All, average / typical (median)** | **19.3 / 9.1** | **2.2 / 0.6** | |

| | Before | Now |
|---|---|---|
| To full speed | 0.13 s | 0.20 s |
| To a stop | 0.07 s | 0.23 s |
| Capsule turning | 1080 degrees a second | 620, and the body comes round behind it |
| Head while standing | wanders 63 cm | about 4 cm: breath and a slow shift of weight |
| Frame time, 12 / 24 stand-ins fighting | 13.30 / 13.69 ms | 12.70 / 12.98 ms. No measurable cost. One run each, two builds before the last |

**Targets missed:** the plan said under 3 cm at every speed. The average is above that for sprint starts, about-turns at a run and casting on the move, each because of one bad step.

### How it works

- `AOEMoveLibrary`: 162 recordings cut into 16,738 moments. About eight times a second, and at once when the control changes, it finds the moment whose feet and next 0.7 s fit best. No state machine. This is a small motion matcher of our own, not Epic's plugin.
- `AOEAnimInstance::UpdateMoves`: which recordings suit the pace, stride length against ground speed, and where the body faces.
- `FAOEAnimInstanceProxy`: carries the pose across a change (inertial blending), locks the ball of each foot, takes a small step when a foot is left too far behind, keeps him upright, and swings cape and skirts.
- `AOEStaffComponent`: hips lead a cast, weight goes over the front foot, the staff has weight of its own.
- `AOEMoveConverter` and the `gait` stage: put the recordings on the knight's skeleton, inside Unreal on the owner's PC.
- `Tools/Art/rig_extra.py`: six more cape joints and two toe joints. Shape, normals, texture layout and colours were compared and are the same.

Switched on for the knight only. Enemies move as before. The camera file, input, damage, mana, dodge distance and the moment a spell leaves were not changed.

### The recordings are not here

They are from Epic's Game Animation Sample and are git-ignored. Its Fab page is marked as not for use with AI: the files stay on the owner's PC, only Unreal reads them there, and nobody should copy them off it or into this repository. A clone without the sample uses the older movement.

### Known faults and not tested

- One bad step each in sprint starts, about-turns at a run and casting backwards.
- Small purple glints from the wound can still show through the cape when he stops hard.
- Not played by a person. Gamepad, jumping, being knocked down, steep slopes and stairs not looked at with the new movement.

---

## How it was measured

`-AOEMoveFilm` plays the same ten shots every time through the real controls (standing, start and stop, about-turns, corners, walking, sprinting, casting on the move, casting standing, dodging), films them at 60 pictures a second and writes `Saved/Film/moves.csv` with the place of each foot in every picture. The first run is the "before". Every later version plays the identical course.

## What was found

| | Measured in the game | Cause |
|---|---|---|
| Idle | Head travels about 60 cm every four and a half seconds, feet drift 17 cm | The recording itself. He folds over like something undead. Not frozen, but wrong |
| Run, 500 cm/s | Each planted foot slides about 16 cm | A light jog recorded at 297 cm/s, played 1.7 times too fast |
| Sprint, 780 cm/s | 31 cm a step, worst 100 cm. The lowest foot moves at 467 cm/s when it should stand still | Leg speed is capped at 2 strides a second, which covers 474 cm/s. The sprint recording exists and is only used for the dodge |
| Casting on the move | 51 cm a step, worst 113 cm. Feet travel as fast as he does | The cast replaces three quarters of the leg movement, and the only walk there is goes forwards, whichever way he is going |
| Starting | Full speed in 0.13 s | Acceleration 3400, no first step |
| Stopping | Standing in 0.07 s | Braking and friction together, no braking step |
| Turning | 1080 degrees a second: right round in 0.17 s | The capsule spins and the body goes with it. No planted foot |
| Cape and robe | Rigid | The knight has three cape bones and four robe bones. No Unreal code moves them |

## Is the present architecture good enough?

**Building the pose in code is not the problem, and stays.** It is a supported way to do it, it is cheap, it can be reviewed as text, and it already does the staff grip, slopes and flinches well. An Animation Blueprint would play the same recordings with the same faults.

**What is built on top of it is too simple.** It has three getting-about recordings and mixes them by speed. It needs:

1. A chooser that knows starting, stopping, turning and which way he is travelling, not only how fast.
2. Inertial blending: the old movement carries on and dies away, instead of two poses being averaged.
3. Feet that lock where they land until they lift.
4. Legs and upper body that are separate while casting.
5. Springs for cape, robe and shoulder plates.

**Unreal's Motion Matching was considered.** It is the strongest answer for hundreds of recordings. Not proposed now: he needs about forty, its C++ entry points in 5.9 are marked experimental or already deprecated, and it expects a pose history from an animation graph. Nothing here closes that door: the same recordings would feed it later.

## The work

**Stage A: what can be done with what is here**

- Replace the idle: upright and guarded, slow breathing, a shift of weight every few seconds, feet still.
- Use walk, jog, run and sprint each near its own recorded speed. Lengthen the stride to fit the ground instead of hurrying the legs. Remove the cap.
- Lock planted feet.
- Legs keep working during casts. Hips turn towards the way he is going, up to 50 degrees, and the walk runs backwards when he backs away.
- Cape and robe on damped springs, kept off the legs. Shoulders and staff follow a moment late. Small.
- Start in about 0.25 s, stop in about 0.25 s, about-turn in about 0.35 s, each with a lean and a braking or driving foot. **The first frame still answers the control. A dodge or a cast cuts any of it short at once.**
- Casts: hips load before the shoulders, weight goes over the front foot as the spell leaves, and the recovery is slower than the strike. The moment the spell leaves does not move.

**Stage B: real starts, stops and turns**

- About forty recordings: starts, stops on either foot, turns of 90 and 180 degrees both standing and running, turning on the spot, backwards and sideways walking, two idles.
- Fitted to the knight's skeleton by script. Then weight is added: lower hips, wider stance, slower shoulders.

## What is needed

| | From | State |
|---|---|---|
| Stage A | Recordings already in the project | Nothing needed |
| Stage B | Epic's free Game Animation Sample, from Fab | **The owner has to add it, as with the village sample.** Must not go in this public repository |
| Toe joints | A small re-export of the knight's skeleton. Armour does not change | Optional. Without them the boot stays flat as the heel lifts |
| Two more cape chains | The same re-export | Optional. Without them the cape swings and trails but cannot ripple across its width |

## How it will be judged

- The same ten shots, before and after, side by side.
- Planted feet slide under 3 cm a step at every speed. Now 16 to 51.
- No more than 0.3 ms added. Now 13.7 ms with 24 enemies on the GTX 1660 Ti.
- Camera file untouched. Controls, damage, mana, dodge distance and the moment each spell leaves unchanged.
- Enemies keep their present movement. They share this class, so everything new is switched on for the knight only.
