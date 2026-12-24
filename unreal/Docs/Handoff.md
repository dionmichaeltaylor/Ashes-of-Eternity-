# Handoff: Unreal Phase 1

Read this first in a new session. Last reconciled 24 December 2026.

> **Status reconciliation required:** this file contains older Phase 1 build/import claims that conflict with the newer `REVIEW.md`. Treat `REVIEW.md` as the newer status report where they disagree, and reconcile this handoff against the actual current branch/build before relying on it.

> **Camera, permanent (owner, 24 December 2026):** one isometric camera, no rotation, no other view, everywhere. See `Camera.md`.

## Rules that stand
- PC-first Unreal Engine 5.9.0 C++ project, in `unreal/` on branch `unreal/phase-1`.
- The Godot/iPad game (branches `main`, `crypt`, `areas`, `rpg`) stays intact. It is paused, not dropped.
- Never overwrite, reset or commit to `chatgpt/greyhaven-chapel-design`.
- Realistic gothic, never cartoony. Its own identity; do not copy Diablo. No concept art shown as gameplay.
- Do not say something works unless it was built and run. The repository is public: the story outline stays out of it unless the owner asks.
- The current Void Knight/Archmage appearance is a temporary demo/test look, not the fixed final player appearance. The finished game starts the player in basic rags. Equipped armour, weapons, cloaks and accessories must visibly change the character; see `EQUIPMENT_APPEARANCE_AND_VISUAL_PROGRESSION.md`.
- Keep the base body separate from modular equipment. The exposed Void Core may remain a character/lore feature, but the demo chest armour, helmet, cape and floating plates must not be baked into the permanent base body.
- Push to GitHub at every step and keep `Docs/REVIEW.md` current: the owner has it reviewed elsewhere.

## State
| Part | State |
|---|---|
| C++: movement, dodge, camera, staff, Ember Bolt, Void Core, Husk enemy, HUD, title, audio, saves, perks | Written. All 72 files pass a clang syntax and type check against 5.9 headers. Never linked, never run in Unreal |
| `Build and Open.bat` | Written, never run |
| Void Knight mesh, 4K maps, 12 animations; staff mesh and maps | Exported to `SourceArt`, checked in Blender, not imported |
| Husk animations (10) | Exported, not imported |
| Menu theme | `SourceArt/Audio/menu.wav` |
| Husk body | Not made. The recordings fit the skeleton of `crypt/art/HuskMan.glb`; sculpting tools are in `tools/enemies` |
| Greyhaven, other sounds as WAV | Not converted. Sources: `crypt/art/greyhaven.*`, `crypt/audio/*.ogg` |
| `Tools/setup_project.py` (imports art, builds materials and the map) | Not written, though log messages in the code mention it |

`SourceArt` binaries are **not on GitHub**: the build workspace could not reach Git LFS storage. The owner has them as `AshesOfEternity-SourceArt.zip`.

## Paths the code expects
- `/Game/Characters/VoidKnight/SK_VoidKnight`, `.../Anims/A_VK_*`, `.../M_Obsidian`; slots `M_VoidKnight`, `M_VoidCore` (scalar `Pulse`)
- `/Game/Characters/Husk/SK_Husk`, `.../Anims/A_Husk_*` (material scalars `Burn`, `HitFlash`)
- `/Game/Weapons/Staff/SM_Staff` (material scalar `Heat`)
- `/Game/FX/M_FxFlame`, `M_FxEmber`, `M_FxSmoke`: six per-instance floats (age, seed, R, G, B, strength)
- `/Game/Audio/<name>`: menu, fire, staff, hit, hurt, gore, blast, mud0-2, moan0-2, armour0-1 (the armour sounds do not exist yet)

Exported characters: X is his left, Y forward, Z up, centimetres. The mesh is turned -90 degrees in the character. Normal maps are DirectX.

## Controls
WASD move, mouse look, Shift sprint, Space jump, left mouse attack (hold), right mouse charge and release, Left Ctrl dodge, E interact, K character screen.

## Next
1. First real build on the owner's PC; fix what breaks.
2. Write `setup_project.py`; import the knight and staff; build the materials, with real depth in the Void Core.
3. Husk body, then Greyhaven, then sounds.
4. Milestone report: implemented, files changed, compiled, tested, known issues, next.

## Owner's PC
i7-4770, 16 GB DDR3, GTX 1660 class with 6 GB. Unreal 5.9.0. Visual Studio with MSVC 14.44 (VS 2022) or 14.50 (VS 2026); 5.9 refuses 14.51.

## Resolved owner decisions
- The Archmage's five full elemental disciplines are Fire, Blood, Earth, Lightning and Celestial. Blood is approved; Water is not part of this locked five-discipline list.
- The playable classes are Archmage, Warrior and Archer/Rogue. See `THREE_CLASS_PROGRESSION_AND_ULTIMATES.md`.
- The Void Knight name and Original Living Vessel lore remain valid character identity; Archmage is the playable class label.
