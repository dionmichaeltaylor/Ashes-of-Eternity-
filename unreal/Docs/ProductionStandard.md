# The permanent production quality directive

Given by the owner on 27 December 2026, 11:21. It stands above every other brief on this branch. His words:

> Effective immediately, successful technical implementation does not constitute successful production. Our objective is to create a professionally presented, original dark fantasy ARPG, not an impressive technical demonstration.

**Mandatory standards**

- Never describe an asset as finished merely because it imports, renders, animates or functions.
- Approved concept art is the visual production target, not loose inspiration.
- Do not simplify approved designs for implementation convenience without authorization.
- Do not mistake procedural complexity for artistic quality.
- Do not lower the visual standard simply to complete more assignments.
- Do not independently approve your own creative work.
- Never conceal unfinished features behind favourable camera angles, lighting or selective screenshots.

**Method.** Before a major asset is produced, show that the chosen method can reach the required quality. If the method keeps giving inferior results, change the method. Automation should raise productivity without lowering quality.

**Evidence for every significant asset**

1. The exact approved reference
2. The actual result
3. Matched comparisons side by side
4. Close-up and gameplay-distance views
5. A candid assessment of the discrepancies
6. Technical and performance validation
7. Remaining defects and corrective actions

Creative approval belongs to Dion. ChatGPT and Dot provide independent creative review.

**Benchmarks.** Nothing is scaled up until the matching benchmark is approved.

1. One Ashen Hollow that convincingly matches the original approved concept
2. One premium Fire spell and one premium Blood spell
3. A short, independently rendered cinematic sequence that does not resemble normal gameplay footage
4. Greyhaven's siege as a substantial, engaging, village-wide liberation mission

**Complete** means: function, artistic quality, gameplay experience and performance verified, and the creative approvals obtained. Anything below the target is reported as unfinished.

## Where things stand

State words used in this repository from now on: **runs** (no faults found by tests), **in review** (evidence delivered, waiting for the owner), **approved** (the owner said so, with the date), **below target** (the method is being changed).

| Benchmark | State, 27 December, 13:00 | What is wrong with the present one | New method |
|---|---|---|---|
| Ashen Hollow | Below target | Upright king's crown instead of torn bone swept back; bare skull instead of the draped, beaked mask; body without wrung, sinewy flesh; claws, wraps and skirt weaker than the sheet. Three sculpts by code missed it | Rebuilt from the sheet's own front, side and back by an image-to-3D model (open licence), then cleaned and fitted to the present skeleton by hand. **Blocked: the generator needs the owner's key, entered on his PC** |
| Fire: Ember Bolt | Below target | Boils in balls, one flat brightness, no direction, smoke hides the target | Fire that burns only where fuel meets air (`Tools/Art/fx/fire4.c`), thrown in tongues from the point it strikes. First version filmed in the game: directed tongues and a dark-to-hot core, but the edges turned pink over lit ground, the charged blast hid the hero and flames on the ground looked like candles. All three corrected in the code, not filmed yet |
| Blood: Blood Lance | Below target | A thin dark smear | One body of liquid with ropes, threads and drops (`Tools/Art/fx/blood4.c`). First version filmed in the game: reads as liquid in flight, but too bright and flat, like paint. Corrected in the code, not filmed yet |
| Cinematic | Below target | Too much of it is the game seen from closer by | Rendered apart from the game, picture by picture, with its own lens, light, air and shutter (`Testing/AOECineSubsystem`). Compiles, has never been run |
| Siege | Below target | One short fight in the square | A mission through the whole approved village (`SiegeMission.md`, design waiting for the owner). First version played from start to finish by a test player as Warrior in under two minutes and the door was never touched: too easy. Larger waves written, not played yet |
