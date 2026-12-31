# Greyhaven refinement process

How a zone goes from empty to finished. Every pass ends with a picture, and every picture is compared with the reference photo at full size.
Only Dion can call something finished.

## The loop

1. **Draft.** Small, quick render (960 x 540, about 70 seconds).
2. **Critique.** Put it beside the reference. Write down the worst faults, worst first.
3. **Isolate.** Render the faulty piece alone, close up, in plain light. A fault you can't see clearly can't be fixed.
4. **Fix the method.** If a piece looks wrong twice, change how it is made. Adding noise or detail doesn't rescue a bad shape.
5. **Draft again**, then repeat from step 2.
6. **Full render** only when a draft has no fault you would point out yourself.

## The passes, in order

Do not start a pass until the one before it holds up. Detail can't rescue a bad layout.

| Pass | Question | Passes when |
|---|---|---|
| 1. Camera and layout | Does it read like the photo when tiny? | Landmarks, clear middle and framed edges all match |
| 2. Big shapes | Would it look right in plain grey? | No balloons, tubes, plugged-in parts or repeats |
| 3. Light | Where does the eye go first? | Cold dusk overall, warm pools at fires, hero easy to find |
| 4. Surfaces | Can you tell stone, wood, iron and cloth apart? | Worn edges, dark cracks, wet tops, no two pieces the same |
| 5. People | Are the anatomy and faces right? | Checked front, side, back and face; nothing cuts through |
| 6. Life | Does it feel lived in? | Goods, leaves, grass, rubble, people with a reason to stand there |
| 7. Air and finish | Does distance soften? | Fog, glow and rain present; nothing burnt out or pure black |
| 8. Game screen | Can you still read it? | Interface clear, hero and exits not covered |
| 9. In the game | Does it hold up moving, on the real device? | Frame rate measured on Dion's iPad, not guessed |

## Worked example: what this process has caught so far

| Fault seen | Cause | Fix |
|---|---|---|
| Camera looked down too steeply | Angle guessed | Lowered it until gate and tree matched the photo |
| Bare patches on roofs | Tiles sagged below a flat roof board | Board now sags with the tiles |
| Cobbles like blue bubbles | Domes too tall, sky light too strong | Flatter, darker, muddier stones and a dimmer sky |
| Belt and coat ballooned | Waist measurement included his hands | Hands left out of the measurement |
| Toes showing through boots | Boot copied the bare foot | Boot built on its own shoe shape |
| Tree base like elephant feet | Separate tubes pushed together | One surface: roots twist up and become limbs |
| Tree crown like a hedge | Leaves spread evenly | Wider limbs, leaves in clumps with gaps |

## Still open

- Hero reads slightly small and dark next to the photo.
- Market stall is cut off at the left edge.
- Folk stand still; no walking or working poses.
- Faces are good at game distance, not yet at portrait distance.
- Passes 8 and 9 have not been done. Nothing has run in a game yet.

## Settings

| Use | Command |
|---|---|
| Draft | `./run.sh --w 960 --h 540 --spp 10 --step .05 --leaf 15` |
| Full | `./run.sh --w 1920 --h 1080 --spp 90 --step .03 --leaf 20 --out final` |
| Finish | `python comp.py final final.png` |
| Hero check | `python t_hero.py full`, then `back`, `face` |
| Tree check | `python t_tree.py 0 9 3.6 5` |
