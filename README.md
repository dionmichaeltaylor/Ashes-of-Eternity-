# Ashes of Eternity: The Forsaken Valley

A top-down, open-world dark fantasy action RPG for iPad, playable in the browser with touch, a controller, or keyboard and mouse.

**Content warning:** strong gore and body horror. Gore can be reduced or turned off in the options.

## Two versions

- **`crypt/`** is the new one, a native iPad app made with Godot 4.7.2. It starts with one room, the entrance to the Chapel Crypt. Every change builds an unsigned IPA, which appears on the [Releases](../../releases) page. Open the folder in Godot 4.7.2 to look inside.
- **`game/`** is the first browser version, with the whole valley, kept for trying out spells and balance.

## Play the browser version on your computer

    cd game
    python3 -m http.server 8000

Then open http://localhost:8000.

## What is in it

- An open valley with a ruined village, forest, river, roads and nine places to find
- Three dungeons that are different every time
- Four schools of magic (blood, fire, void, earth): 17 spells and 87 skills
- Staves, gear and 27 relics that change how spells work
- Mutated thralls, a Split Stag and the Herd, whose limbs can be cut off or burst
- Motion-captured movement for every human body

## Where things are

| Folder | What it holds |
| --- | --- |
| `game/` | The game itself. Nothing needs building. |
| `game/m/`, `game/t/` | Models, textures and motion data |
| `tools/` | Scripts that made the motion data, the crypt and its light, and the start menu |
| `LEVELS.md` | The plan, one level at a time |
| `CREDITS.md` | Where outside material came from |
