# Controller hotbar acceptance
The HUD chooses controller mode when a controller connects, a standardized
joypad button is pressed, or a meaningful stick/trigger axis event arrives. A
touch press/drag restores floating touch controls and the first press is
processed normally. An ambiguous controller name uses standard positional
four-dot face glyphs; recognized Xbox, PlayStation and Nintendo names use their real
physical button labels. No input actions were rebound. Disconnecting the active
device restores touch (or selects another attached device). Native gamepad
movement follows the most recently used device rather than assuming device 0.

Four actual action groups only:
- Basic attack: right shoulder or right trigger (hold).
- Charged cast: west face button (hold, release); actual current school icon,
  charge progress and existing cooldown/cost feedback.
- Evade: south or east face button, existing cooldown.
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
both glyph families and touch fallback. Family identity is simulated because
CI lacks physical controllers. The tests inject real Godot events through
Input.parse_input_event and assert input handling, movement, charged cast,
school selection, dodge, attack held state, touch fallback, and safe-area
layout. Physical iPad M2 Bluetooth pairing and frame performance remain local
acceptance tests.
