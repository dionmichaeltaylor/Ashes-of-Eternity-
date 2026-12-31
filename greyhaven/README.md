# Greyhaven scene

Builds the town square of Greyhaven from code and path-traces it from the fixed game camera. Work in progress; nothing here is approved as final.

Every model is shaped by these scripts. People start from the MakeHuman base body (CC0).

## Run it

Needs Python 3.13 and git.

    python -m venv ../v
    ../v/bin/pip install bpy numpy scipy pillow OpenEXR scikit-image
    git clone --depth 1 https://github.com/makehumancommunity/makehuman ../mh
    ./run.sh --w 960 --h 540 --spp 10 --step .05 --leaf 15   # quick draft, about 1 to 2 minutes
    ../v/bin/python comp.py t t.png                          # finished picture

Set `MAKEHUMAN` to use a MakeHuman checkout kept somewhere else, and `PY` to use another Python.

| Script | Job |
|---|---|
| `lib.py` | Stone, beam and branch shapes; the layered material |
| `kit.py` | Walls, houses, roofs, props, fires, tree |
| `oak.py` | The old tree, grown as one surface |
| `town.py` | Layout, ground, lights, people, camera, render |
| `comp.py` | Fog, flames, glow, rain, colour |
| `body.py` | MakeHuman body, bones, posing |
| `people.py` | Faces, expressions, clothes, armour, hair, weapons |
| `studio.py`, `t_body.py`, `t_hero.py`, `t_tree.py` | Close-up checks |
| `hud.html`, `hud.js` | Game interface picture (needs Node and Playwright) |
| `fastkit/fastkit.py` | Clean, commented starter version of the modelling method; runs on its own |

See `REFINEMENT.md` for how a scene is taken from draft to finished.
