# Build status: version 0.4 (branch `areas`)

What is in the game, checked against `GREYHAVEN_AND_FORSAKEN_CHAPEL_BUILD_SPEC.md`.
Everything marked complete has been played through by an automatic test in the real game. Nothing in this version has been run on an iPad by the author.

## Complete
- **Greyhaven:** arrival lane, farmstead, green with well, board and stalls, Elira's cottage, east road, windmill, ruins on the rise. Villagers walk, work, look at you and talk; cows, sheep, pigs and a horse graze.
- **Quest and Ashfall:** find Tam, fight for him, bring him home; bell, turning sky, spreading fire, evacuation, three waves, escape to the chapel. You can return to the burnt village.
- **Forsaken Chapel:** forest track, broken wall and gate, courtyard, facade, nave, side room, shrine, stair to the crypt. Enemies are standing about and notice you.
- **The Choir of One:** four attacks with warnings, two calls for help, and a window when its voice breaks.
- **Twenty spells**, each with its own effect, cost, wait, staff movement and sound; learnt along the way. All are open from the start in The Crypt on the menu.
- **Saves:** place, story, spells learnt, element, settings.
- **Sound:** five pieces of music, three background beds, effects. All made in code (`tools/audio/sound.py`).

## Partly done
- **Knight's movement:** acceleration, braking, leaning, turning on the spot, breathing, hips against shoulders, feet held to the ground and to slopes, plates that trail. The walk, run, falls and hit reactions are recorded human motion (CMU); the staff, leaning and foot placement are computed. It is not motion capture made for this character.
- **Villagers** have two lines each at most and no faces to speak of up close.
- **Enemies** go round obstacles by feel; there is no real path finding.
- **Balance** has only been judged by a test that plays with endless mana.

## Not done
- Gear, inventory, skill trees and levels in this version of the game.
- Spoken voices.
- Merchants do not trade.
- The story after the shrine.

Recorded motion: mocap.cs.cmu.edu, created with funding from NSF EIA-0196217.
