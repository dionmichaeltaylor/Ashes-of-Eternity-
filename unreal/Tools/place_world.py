"""Adds named markers and water to an imported Ashes of Eternity landscape.

In Unreal: open the level, then Tools > Execute Python Script, and pick this file.
It works out which map to use from the level name: Eryndor, ForsakenValley or Aetherdeep.
Running it again replaces what it placed before.
"""
import json
import os

import unreal

DATA = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "SourceArt", "World")
FOLDER = "WorldLayout"

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as handle:
        return json.load(handle)


def finish(actor, label, group):
    actor.set_actor_label(label)
    actor.set_folder_path(FOLDER + "/" + group)


def marker(name, group, x, y, z):
    actor = actors.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(x, y, z))
    finish(actor, name, group)


def water(name, x, y, z, width, depth):
    plane = unreal.load_asset("/Engine/BasicShapes/Plane")
    actor = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z))
    actor.static_mesh_component.set_static_mesh(plane)
    actor.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    actor.set_actor_scale3d(unreal.Vector(width / 100.0, depth / 100.0, 1.0))
    finish(actor, name, "Water")


for old in actors.get_all_level_actors():
    if str(old.get_folder_path()).startswith(FOLDER):
        actors.destroy_actor(old)

if "Aetherdeep" in level:
    for room in load("cave.json")["rooms"]:
        marker(room["name"], "Places", (room["x"] - 1008) * 100, (room["y"] - 1008) * 100, room["z"] * 100)
else:
    # Map positions are kilometres from the north-west corner of Eryndor.
    valley = "Forsaken" in level
    centre = (3.25, 5.20) if valley else (4.032, 4.032)
    half = 1.008 if valley else 4.032

    def place(entry):
        return (entry["x"] - centre[0]) * 100000, (entry["y"] - centre[1]) * 100000

    def inside(entry):
        return abs(entry["x"] - centre[0]) <= half and abs(entry["y"] - centre[1]) <= half

    data = load("places.json")
    for group in ("sites", "bridges"):
        for entry in filter(inside, data[group]):
            x, y = place(entry)
            marker(entry["name"], group.capitalize(), x, y, entry["z"] * 100)
    for index, lake in enumerate(filter(inside, data["lakes"])):
        x, y = place(lake)
        water("Lake %02d" % (index + 1), x, y, lake["z"] * 100, lake["w"] * 100, lake["h"] * 100)
    if not valley:
        water("Sea", 0, 0, 0, 2400000, 2400000)

unreal.log("World layout placed for " + level)
