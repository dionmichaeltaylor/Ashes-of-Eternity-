# Native Vessel creation and controller menus
New Game instantiates a real skinned character in an isolated live 3D preview
viewport before entering Greyhaven. The campaign owns confirmation and save
state; cancelling leaves the current equipped model and checkpoint untouched.
The creator alone is never the gameplay loop.

- Male: exact existing campaign VesselRagsHeroR7.glb (owner reviewed starter
  rags, original assets).
- Female: original verified rags candidate VesselFemaleRags.glb from prior
  isolated character production. SHA256
  0a6e2164cdab02fec341b608f1a677de7e9bf72de153b68df3572b94b03ab8c0.
  One PBR surface and original shared mocap skeleton. Its HUD portrait is a
  crop/alpha silhouette from its actual prior Godot 4.7.2 creator render,
  not a generated or copied game icon.
- Preview geometry and lighting from previously verified native creator.
  Uses original masonry geometry and CC0 real stone blend (source URLs,
  derivation and SHA256 in materials/MATERIAL_PROVENANCE.json).
- CMU mocap and fonts retain existing CREDITS terms. No assets from Diablo.
- Only the existing staff-combat Vessel build is playable. The Warrior and
  Archer/Rogue class paths are previewable descriptions but cannot start a
  campaign. This does not implement class-specific progression.
- Preview occupies its own World3D; root 3D rendering is disabled only while
  creator visible, then restored. This avoids drawing a hidden second world.

Controller navigation: D-pad or left-stick directional focus, south face
button selects, east face button returns, right stick rotates the creator.
Xbox A/B and PS cross/circle display contextual hints. In the game View/Share
opens Character, Menu/Options opens Mastery. LB/L1 already interacts with
residents and remains unchanged. Menus consume controller combat inputs but
do not pause time, block incoming damage or implement invulnerability. After
close, controller buttons/stick return to neutral before gameplay resumes.
Touch/mouse remain supported.

Save migration adds only vessel_appearance; missing/invalid data defaults to
the exact existing male starting rags model. New Game resets Greyhaven
progress only when campaign actually begins. Confirmed female uses her real
runtime rig and portrait and persists through checkpoint recovery/Continue.

Tests (exact Godot 4.7.2):
  godot --headless --path crypt --import
  godot --headless --path crypt --script res://tests/controller_creator_smoke.gd
  godot --path crypt --rendering-method mobile --rendering-driver vulkan \
    --resolution 1180x820 --audio-driver Dummy \
    --script res://tests/controller_creator_smoke.gd -- --out=/tmp/creator_native
The synthetic standardized InputEventJoypadButton and JoypadMotion tests drive
actual entry/menu/preview/campaign/saving, but cannot prove physical controller
pairing, pairing-specific buttons, iPad renderer performance or thermal behavior.
