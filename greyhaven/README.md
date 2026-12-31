# Greyhaven scene

Builds the town square of Greyhaven from code and path-traces it from the fixed game camera. Work in progress; nothing here is approved as final.

Every model is shaped by these scripts. People start from the MakeHuman base body (CC0).

## Run it

Needs Python 3.13 and git.

    python -m venv ../v
    ../v/bin/pip install bpy numpy scipy pillow OpenEXR
    git clone --depth 1 https://github.com/makehumancommunity/makehuman ../mh
    ./run.sh --w 960 --h 540 --spp 12 --step .05 --leaf 26   # quick draft, about 1 to 2 minutes
    ../v/bin/python comp.py t t.png                          # finished picture

Set `MAKEHUMAN` to use a MakeHuman checkout kept somewhere else, and `PY` to use another Python.

| Script | Job |
|---|---|
| `lib.py` | Stone, beam and branch shapes; the layered material |
| `kit.py` | Walls, houses, roofs, props, fires, tree |
| `town.py` | Layout, ground, lights, people, camera, render |
| `comp.py` | Fog, flames, glow, rain, colour |
| `body.py` | MakeHuman body, bones, posing |
| `people.py` | Faces, expressions, clothes, armour, hair, weapons |
| `studio.py`, `t_body.py`, `t_hero.py` | Close-up checks of characters |
