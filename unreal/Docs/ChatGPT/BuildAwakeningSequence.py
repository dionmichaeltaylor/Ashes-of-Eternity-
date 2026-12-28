"""Awakening benchmark 001: editor-only Sequencer construction candidate.
Run in Unreal 5.9 Python console AFTER preparing the dedicated staging map.
Creates one new sequence asset. Does not spawn or modify gameplay actors/maps.
No external assets, no automatic publishing, no rendering or runtime integration.
"""
import unreal

MAP_SUFFIX = "/Greyhaven_Cinematic_Awakening"
PACKAGE = "/Game/Cinematics/Benchmarks"
NAME = "LS_Awakening_001"
FPS = 24
SHOTS = (
    ("AOE_Awakening_Hand", 0, 72, 85.0),
    ("AOE_Awakening_Eyes", 72, 144, 85.0),
    ("AOE_Awakening_Awareness", 144, 240, 50.0),
)

def build():
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = editor.get_editor_world()
    if not world or not world.get_path_name().split(".")[0].endswith(MAP_SUFFIX):
        raise RuntimeError("Open the dedicated Greyhaven_Cinematic_Awakening staging map, not gameplay.")
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    cameras = []
    for label, start, end, lens in SHOTS:
        found = [a for a in actors if a.get_actor_label() == label]
        if len(found) != 1 or not isinstance(found[0], unreal.CineCameraActor):
            raise RuntimeError("Expected exactly one CineCameraActor named " + label)
        camera = found[0]
        actual = camera.get_cine_camera_component().get_editor_property("current_focal_length")
        if abs(actual - lens) > 0.1:
            raise RuntimeError("Set the focal length of " + label + " to " + str(lens))
        cameras.append((camera, start, end))
    path = PACKAGE + "/" + NAME
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        raise RuntimeError("Sequence already exists. Use a new version name; never overwrite.")
    if not hasattr(unreal.MovieSceneSequenceExtensions, "get_binding_id"):
        raise RuntimeError("Sequencer Python binding API unavailable. Verify local engine version.")
    # New asset only. Save after all tracks have been created and checked.
    sequence = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        NAME, PACKAGE, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    if not sequence:
        raise RuntimeError("Could not create Level Sequence.")
    try:
        sequence.set_display_rate(unreal.FrameRate(numerator=FPS, denominator=1))
        sequence.set_playback_start(0)
        sequence.set_playback_end(240)
        cut_track = sequence.add_track(unreal.MovieSceneCameraCutTrack)
        for camera, start, end in cameras:
            binding = sequence.add_possessable(camera)
            section = cut_track.add_section()
            section.set_range(start, end)
            section.set_camera_binding_id(
                unreal.MovieSceneSequenceExtensions.get_binding_id(sequence, binding))
        sections = cut_track.get_sections()
        ranges = sorted((s.get_start_frame(), s.get_end_frame()) for s in sections)
        if ranges != [(0,72), (72,144), (144,240)]:
            raise RuntimeError("Unexpected shot ranges: " + str(ranges))
        if not unreal.EditorAssetLibrary.save_loaded_asset(sequence):
            raise RuntimeError("Could not save sequence.")
    except Exception:
        unreal.log_error("Awakening sequence incomplete. Inspect new asset; no automatic deletion.")
        raise
    unreal.LevelSequenceEditorBlueprintLibrary.open_level_sequence(sequence)
    unreal.log("Created 240-frame awakening camera-cut sequence. Character performance, camera motion, sound and rendering remain manual.")

if __name__ == "__main__":
    build()
