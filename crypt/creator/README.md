# Ashes of Eternity — isolated native Vessel creator stage
**Creative review prototype, not campaign integration or production character
selection.** Implements the approved Gothic composition in actual native 3D:
real skinned Vessel in a real ruined sanctuary, live lights/particles, and
native focus/touch/controller review UI. The approved concept image is a
target, not displayed as a static background.

Run from the existing project using exact Godot 4.7.2:
```sh
godot --headless --path crypt --import
godot --path crypt res://creator/creator_stage.tscn
godot --headless --path crypt --script res://creator/creator_stage_smoke.gd
# Real native framebuffer review, on a functioning Vulkan/Metal display:
godot --path crypt --rendering-method mobile --rendering-driver vulkan \
  --resolution 1180x820 --audio-driver Dummy \
  --script res://creator/creator_stage_smoke.gd -- --out="$PWD/out" --motion
```
The native review captures actual male/female selected (if female asset is
present), two time-separated front poses, rotated mesh and 36 independently
rendered motion frames at 12 samples/sec. This is not device FPS or AAA
cinematic fidelity. The smoke runner samples 180 skeletal poses (fixed pelvis
and feet; sampled weighted boot soles) and verifies input event transitions,
actual genuine model swap, live candle and ash transforms, real geometry and
disabled campaign entry.

## Technical / artistic assets
- Exact genuine male `art/VesselRags.glb` from isolated asset commit
  `636a3ed7fc3e4b02978c53895e61738069dd4a26`, SHA256
  `1a963efee44c5d1748f36c7ebf9c5221ce4bc6943549e7cae5f5dcf78c9479fa`, existing
  shared rig, single actual PBR surface, original approved starter-rags direction.
- Authentic female `art/VesselFemaleRags.glb` (R6 verified by separate
  character production at isolated commit b94ad6ecedd016ac5cb31b31c6f74b274e72cb66; SHA256
  `0a6e2164cdab02fec341b608f1a677de7e9bf72de153b68df3572b94b03ab8c0`).
  Button disabled if model absent; actual rig, PBR and weighted sole checks
  before atomic swap. Both appearances are review candidates, not finalized.
- Existing captured idle Motion: `Moves.gd`/moves.bin, CMU mocap per root CREDITS.
  Upright captured idleA reference frame 46, fixed lower-body pose and actual upper-body clip masked/blended with
  small torso breathing and weight shift, modest cached anatomical shoulder/arm relaxation; cached sole contact anchored to
  actual imported weighted geometry. No procedural mesh distortion.
- 877 weathered deterministic masonry pieces (52,396 actual triangles across five
  architectural batches), cut pointed arches and window tracery, beveled
  flagstones, layered stone pillars, ruin debris and true folded cloth forms.
  Existing repo-authorized CC0 rock, Greyhaven burlap/timber and real verified Poly Haven lichen-rock photo-scan normal/albedo/roughness blend. Derivation and original source URL/hash attribution in materials/MATERIAL_PROVENANCE.json.
  No copyrighted game art, no static painted backdrop or duplicated sprites.
- Actual procedural sky through genuine apertures, exterior leafless geometry, shadow-casting window key/directional and spot, constrained
  additional non-shadow local flame clusters, 16 animated candle forms, 44
  moving ash instances, PBR and atmospheric depth. Cost budget still requires
  physical M2 iPad GPU/thermal measurements. No device-performance claim.
- Native class-path review changes button focus and descriptive text only.
  The title follows the owner's requested labels (Archmage pending final).
  Warrior / Archer-Rogue / Archmage class gameplay and differentiated class
  equipment are explicitly not implemented in this isolated stage.
- Genuine appearance review buttons, rotate avatar with screen drag,
  mouse drag or right stick; D-pad up/down reviews class text. Begin Journey
  intentionally disabled until campaign routing and progression are approved.
  Back exits only this standalone preview.

## Outstanding
Owner art approval after real rendered evidence; refinement toward the
reference's photoreal character, stone/weathering, props, composition and
wardrobe selection; eventual exact game save/class/attribute routing and
fully modular equipment; physical iPad responsiveness, controller pairing
and battery/GPU testing. Keep 0.3.1/0.3.2 and Claude's development branch
unchanged; do not merge this experimental scene by default.
