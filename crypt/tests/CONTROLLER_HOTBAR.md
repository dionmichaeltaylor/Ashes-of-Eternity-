# Controller hotbar acceptance
The HUD chooses controller mode when a controller connects, a standardized
joypad button is pressed, or a meaningful stick/trigger axis event arrives. A
touch press/drag restores floating touch controls and the first press is
processed normally. An ambiguous controller name uses standard positional
four-dot face glyphs; recognized Xbox, PlayStation and Nintendo names use their real
physical button labels. Touch and keyboard actions are unchanged. The four face buttons are now the controller combat actions; the south face button is basic attack, east is evade, west is charged cast and north is school switch. Right shoulder/trigger are reserved rather than hidden aliases; left shoulder keeps NPC contact. A controller change clears held input and release ownership. If the separate menu-navigation build is integrated, its capture hook gates joypad gameplay input and cancels unfinished controller charge without spending mana. Touch and keyboard remain separate. Disconnecting the active
device restores touch (or selects another attached device). Native gamepad
movement follows the most recently used device rather than assuming device 0.

Compact revision: four icon slots are centred in a 264 × 84 design-pixel
rail (2.3% of the 1180 × 820 viewport; smaller when the safe area requires it).
There are no persistent tutorial cards or device headings. The cryptic presentation uses blackened iron, oxidised bronze, quiet violet inner etching and pale bone glyphs; the spell icons supply the strongest colours. Anticipation and
cooldown are represented by a progress arc, dark wipe and remaining seconds;
actual lack of Aether or the Blood-health guard desaturates the charged slot.
The selected school jewel has five size-coded positional pips independent of colour, and separate
face-button/D-pad glyphs. Touch UI is unchanged.

Four actual action groups only:
- Basic attack: south face button (tap or hold).
- Charged cast: west face button (hold, release); actual current school icon,
  charge progress and existing cooldown/cost feedback.
- Evade: east face button, existing cooldown.
- Magic school: north face button/next d-pad right, previous d-pad left.
Context NPC interaction retains left shoulder with matching glyph/name and
moves above the centered bar. Character/Mastery remain non-pausing and their
existing controls remain unchanged. This is not an eight-equipped-spell or
40-spell implementation. No placeholder slot falsely claims an ability.

Tests (Godot 4.7.2 after asset import):
```sh
godot --headless --path crypt --script res://tests/controller_hotbar_smoke.gd
xvfb-run -a -s "-screen 0 1280x900x24" godot --path crypt --rendering-method mobile --rendering-driver vulkan --resolution 1180x820 --audio-driver Dummy --script res://tests/controller_hotbar_smoke.gd -- --out="$PWD/out"
```
The optional second command captures actual native framebuffer screenshots of
Xbox, PlayStation, Nintendo, generic fallback glyphs, all five schools,
charge/cast/dodge cooldown, resource shortage and touch fallback. Family identity is simulated because
CI lacks physical controllers. The tests inject real Godot events through
Input.parse_input_event and assert input handling, held/tap attack cadence, simultaneous inputs, device switch and disconnect, movement, charged cast,
school selection, dodge, attack held state, touch fallback, and safe-area
layout. Physical iPad M2 Bluetooth pairing and frame performance remain local
acceptance tests.

For faster isolated UI acceptance (no 3D world, same production draw function,
real imported fonts/icons and simulated controller identity/state):

```sh
xvfb-run -a -s "-screen 0 1280x900x24" godot --path crypt --rendering-method mobile --rendering-driver vulkan --resolution 1180x820 --audio-driver Dummy --script res://tests/controller_hotbar_ui_review.gd -- --out="$PWD/out-ui"
```

This produces full 1180×820 native framebuffer captures and their exact
unscaled 300×104 hotbar crops. They are explicitly **UI-only review**, not
gameplay footage or physical device testing. The separate smoke test checks
actual Player state and inputs.
