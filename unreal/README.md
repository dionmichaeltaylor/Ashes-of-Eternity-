# Ashes of Eternity

Open-world dark fantasy action RPG. Unreal Engine 5.9, C++ with Blueprint and data-driven content.

- `Docs/GameSpec.md`: the design specification
- `Docs/DevLog.md`: what is built, what is tested, what comes next

> **This code has not been compiled yet.** Its engine calls were checked by reading the 5.9 source, but the first real build is yours. If it fails, copy the first error from the Output window.

## 1. Install

1. **Unreal Engine 5.9** from the Epic Games Launcher.
2. **Visual Studio 2026** (Community is free). In the installer choose **More > Import configuration** and pick this project's `.vsconfig`.
   - It needs the **MSVC 14.50** toolset. Unreal 5.9 blocks 14.51 because of a compiler bug that corrupts memory.
   - Visual Studio 2022 version 17.14 with MSVC 14.44 also works.
3. **Git** and **Git LFS**.

## 2. Build

1. Unzip to a short path without spaces, such as `C:\Dev\AshesOfEternity`.
2. Right-click `AshesOfEternity.uproject` and choose **Generate Visual Studio project files**. On Windows 11 it is under **Show more options**.
3. Open the generated solution. Set the configuration to **Development Editor** and the platform to **Win64**.
4. Right-click the **AshesOfEternity** project and choose **Build**.
5. Double-click `AshesOfEternity.uproject`. The first launch compiles shaders and is slow.

## 3. Start source control

In the project folder, once it builds:

```
git init
git lfs install
git add .
git commit -m "Phase 0 and Phase 1 foundation"
```

## 4. Test

Press **Play**. A grey-box test arena builds itself, so no level setup is needed.

| Input | Keyboard and mouse | Gamepad |
|---|---|---|
| Move, look | WASD, mouse | Sticks |
| Jump | Space | A |
| Sprint | Left Shift | Left stick click |
| Walk | Left Alt | - |
| Interact | E | X |
| Switch camera | V | D-pad up |
| Quick save, quick load | F6, F7 | - |
| Character screen | K, then arrow keys and Enter | View, D-pad, B |

| Check | Expected |
|---|---|
| Press V while moving | The camera glides between views. Your body is hidden in first person but keeps its shadow |
| Climb the stairs in both views | The camera rises smoothly, with no jolt per step |
| Walk through the low corridor in third person | The camera pulls in and never goes through a wall |
| Break a wall with E, save, rebuild it, load | The wall is broken again |
| Save, stop Play, press Play, load | Position, camera view and walls are restored |
| Use the altar (the cylinder) four times | Two spheres grow spikes gradually. The third, a thrall, is spiked from the start and does not change |
| Use the altar a fifth time | The two spheres heal |
| Look at a limb on one of the three dummies and press E | The limb swells and bursts into chunks and blood. Every third hit cuts it off whole instead |
| Destroy a head or upper leg | The dummy dies, gives experience, and is whole again after 5 seconds |
| Type `AOE.Gore 1`, then `AOE.Gore 0` | Less blood, then none. Limbs still come off |
| Press K on a new game | The game pauses and ten classes are listed. Enter chooses one |
| Type `AOE.GiveXP 3000`, press K | Attribute and perk points to spend. Health grows with Vitality |
| Type `AOE.GiveSkillXP Blood 5000` | Deeper Blood perks unlock |
| Save, restart Play, load | Class, level, points and perks come back |

## 5. Import the world

The land is in `SourceArt/World`. Import the Forsaken Valley first. It is small, and it is the first playable area.

1. **File > New Level > Empty Open World** for Eryndor, or **Empty Level** for the other two. Save it with the exact name from the table.
2. Switch to **Landscape** mode, choose **New**, then **Import from File**, and pick that map's `Heightmap.png`.
3. Enter these values, then press **Import**.

| Level name | Size | Location X, Y, Z | Scale X, Y, Z | Section size | Sections per component |
|---|---|---|---|---|---|
| ForsakenValley | 2 x 2 km | 0, 0, 10000 | 100, 100, 100 | 63 x 63 quads | 2 x 2 |
| Eryndor | 8 x 8 km | 0, 0, 40000 | 200, 200, 200 | 63 x 63 quads | 2 x 2 |
| Aetherdeep | 2 x 2 km | 0, 0, 0 | 200, 200, 100 | 63 x 63 quads | 2 x 2 |

4. Add a sky with **Window > Env. Light Mixer**.
5. **Tools > Execute Python Script**, and pick `Tools/place_world.py`. It adds named markers, bridges, lakes and the sea.
6. For Aetherdeep, also import `Ceiling/SM_CaveCeiling.fbx` with **Combine Meshes** off, and place every piece at 0, 0, 0.

The land is bare grey at first. `Layers` holds one mask per ground type (grass, forest floor, moss, mud, rock, sand, snow, ash) for a landscape material made with Megascans. `Foliage` shows where trees, dead trees, grass and crystals belong. `Corruption.png` shows how far the corruption has spread.

**Gore pieces** are in `SourceArt/Gore`: 13 meshes sharing one material, plus six blood splashes. Import them, then list them in a Data Asset of type `AOEGoreProfile`. Until then the game uses plain red shapes.

## 6. Measure performance

Editor numbers are not valid results. Close the editor and run the game on its own, adjusting the paths:

```
"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "C:\Dev\AshesOfEternity\AshesOfEternity.uproject" -game -windowed -ResX=1920 -ResY=1080
```

Open the console with the ` key:

```
AOE.Benchmark 30 baseline
AOE.SpawnDebris 200
AOE.Benchmark 30 debris200
```

Move around during each run. Results are added to `Saved/Benchmarks/benchmarks.csv`. For 60 FPS, `P99Ms` should stay under 16.67. This arena is nearly empty, so a pass here is a starting line, not proof of the final target.

## Code layout

`Source/AshesOfEternity/`

| Folder | Contents |
|---|---|
| Core | Game mode, player controller, input bindings |
| Characters | Player, camera perspectives, health/mana/stamina |
| Characters/Corruption | Mutation system for wildlife and thralls |
| Combat/Gore | Limb damage, cutting and bursting, blood and chunks |
| Progression | Classes, levels, skills and perks. Balance lives in `AOEProgressionTable.inl` |
| Interaction | Look-and-use system |
| World | World state: object records, region corruption |
| SaveSystem | Save file format, save and load |
| UI | Placeholder HUD |
| Testing | Arena, test objects, benchmark. Not for shipping |

**To give an enemy corruption:** add an `AOECorruptionComponent` to it, then create a Data Asset of type `AOECorruptionProfile` with its mutation stages. Its material reads corruption (0 to 1) from Custom Primitive Data slot 0, and a per-individual random value from slot 1.
