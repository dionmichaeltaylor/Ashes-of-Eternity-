# Movement: what is wrong, and the plan

24 December 2026. **Proposal. Nothing about how the knight moves has been changed yet.** Asked for by the owner: a grounded, weighty, natural warrior, with the approved camera, armour, effects and controls left alone.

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
