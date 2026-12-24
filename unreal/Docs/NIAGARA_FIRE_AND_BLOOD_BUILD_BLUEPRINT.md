# Niagara Build Blueprint: Fire and Blood

Target: Unreal Engine 5.9.0  
Parent code: `FAOESpellVFX` and the existing `UAOEFxSubsystem`  
Purpose: give the Unreal artist/developer a precise, buildable specification for the first high-quality spell VFX pass.

This document is a build blueprint. It does not claim the Niagara assets already exist. Claude should create the assets in the Unreal Editor, compile, run, capture real gameplay and tune them from the permanent isometric camera.

## 1. Non-negotiable art direction

### Fire
Fire should read as combustion, not a smooth orange energy ball:
- A tiny near-white/yellow hot centre, surrounded by saturated orange, then darker red-orange edges.
- Flame tongues stretch backwards along projectile travel and curl at the tail.
- Embers are small, bright, short-lived and have ballistic arcs; they are not large glowing dots.
- Smoke is delayed behind the flame, dark charcoal at the centre and translucent at the edges.
- Charged fire adds volume, heat shimmer and a more forceful ground impact, not just a larger orange sprite.
- Use a restrained light flash. Avoid permanently washing the scene orange.

### Blood
Blood should read as supernatural, dense, viscous and ritualistic, not fire recoloured red:
- Core palette: near-black oxblood `#26030B`, deep crimson `#700817`, saturated blood red `#B51028`, rare hot scarlet `#F04455`.
- Droplets are compact, heavy and irregular. They travel in short arcs, slow sharply, then fall. Avoid long thin spark streaks as the dominant shape.
- Ribbons/tendrils are tapered, curved, twisting and pulsing. Use ribbon geometry with width variation and a noisy edge, not a row of round sprites.
- Fine red motes are secondary accents. Use far fewer than the fire ember count.
- Mist is dark burgundy and low-opacity, used around impacts or the caster's hands. Avoid a giant opaque red cloud.
- Blood drain should visibly travel from target to caster. The direction must be unmistakable.
- Blood capture/tether is a gameplay effect: the VFX must clearly connect caster and target, but must not imply a root/stun if the gameplay ability has not applied one.

## 2. Shared Niagara conventions

Create assets under:
- `/Game/FX/Fire/`
- `/Game/FX/Blood/`
- `/Game/FX/Materials/`
- `/Game/FX/Textures/`

Use Niagara systems with exposed user parameters:
- `User.Strength` (float, default 1, clamp 0.1–2.5)
- `User.Charge` (float, default 0, clamp 0–1)
- `User.ColourPrimary` (Linear Color)
- `User.ColourSecondary` (Linear Color)
- `User.Direction` (Vector)
- `User.Start` and `User.End` (Vector, for tether/drain)
- `User.Seed` (int, deterministic variation)
- `User.Quality` (int: 0 low, 1 medium, 2 high)

Use local-space simulation only for effects attached to hands/staff. World-space for projectiles, impacts and tether segments. All systems must be non-colliding by default; gameplay collision and hit detection stay in C++.

Set scalability:
- Low: 40–50% spawn count, no secondary wisps, no distortion.
- Medium: baseline.
- High: baseline plus secondary wisps, extra ribbon detail and optional distortion.
Never make gameplay readability depend on High quality.

## 3. Fire systems

### NS_Fire_Cast
**Duration:** 0.25–0.4 s, one-shot.
- Emitter A, Hot core: 8–14 particles, sphere radius 4–8 cm, velocity 100–260 cm/s along cast direction, lifetime 0.12–0.22 s, scale 5–11 cm. Material: unlit additive flame core, near-white centre to yellow edge.
- Emitter B, Flame tongues: 10–18 particles, narrow cone ±18 degrees, velocity 220–420 cm/s, drag 3–5, lifetime 0.22–0.38 s, scale 9–24 cm, stretch along velocity. Orange-to-red gradient, soft alpha.
- Emitter C, Embers: 16–28 particles, cone ±55 degrees, velocity 180–650 cm/s, gravity -500 to -900 cm/s², lifetime 0.45–0.9 s, size 0.8–2.5 cm.
- Emitter D, Flash: one short light pulse, 0.08–0.14 s; no shadow casting.

### NS_Fire_ProjectileTrail
**Looping while projectile exists.**
- Main flame ribbon: 1 ribbon, spawn 35–55 points/s; width 8–18 cm, taper to zero over final 25% of particle age; length 70–130 cm; use velocity alignment and curl noise.
- Hot-core sprites: 8–14/s, lifetime 0.12–0.2 s, size 6–12 cm.
- Embers: 25–45/s, lifetime 0.35–0.7 s, gravity and drag, small scale.
- Smoke wisps: 5–9/s, lifetime 0.5–0.9 s, dark grey, size 12–30 cm, low opacity.
- Trail must remain behind the projectile; do not spawn ahead of its collision point. Use the projectile velocity for ribbon tangent.

### NS_Fire_Impact
**One-shot, 0.65–1.2 s.**
- Initial flash: 0.06–0.1 s, warm white centre, rapid falloff.
- Ground ring: expanding ring mesh or torus, 0.12–0.22 s, radius 20 to 150 cm depending on charge, flatten to ground plane.
- Flame burst: 24–45 particles, hemispherical/upward-biased cone, velocity 250–650 cm/s, lifetime 0.3–0.65 s, scale 18–60 cm.
- Embers: 40–90, radial/upward cone, gravity, lifetime 0.6–1.2 s.
- Smoke: 8–16, upward, lifetime 1.0–1.8 s, expand and fade.
- Add heat distortion only on High quality and only briefly; avoid full-screen post-process.
- Charge scales radius and spawn count smoothly, not linearly beyond 1.5x.

### NS_Fire_ChargedImpact
Use all impact layers plus:
- delayed secondary ground burst at 0.12–0.2 s;
- two expanding heat rings with different speeds;
- 1–2 larger flame columns, lifetime 0.35–0.55 s;
- debris/embers with a heavier arc;
- camera shake should be subtle and owned by gameplay/camera code, not Niagara.

## 4. Blood systems

### NS_Blood_Cast
**Duration:** 0.35–0.55 s, one-shot.
- Emitter A, Sanguine core: 6–10 compact motes gathered toward a point in front of the palm/staff; lifetime 0.18–0.3 s; deep oxblood with a brighter inner rim.
- Emitter B, Droplets: 8–14 irregular droplets; size 2–6 cm; velocity 80–240 cm/s; gravity -250 to -450 cm/s²; lifetime 0.45–0.8 s. Use mesh particles or a non-uniform sprite with normal/roughness variation.
- Emitter C, Fine motes: 8–16; slower than droplets; lifetime 0.5–0.9 s.
- Optional rune ring: a thin, dark crimson spline/ring that rotates once and breaks into motes. Do not use a generic bright magic circle.

### NS_Blood_Impact
**Duration:** 0.7–1.4 s.
- Primary droplet burst: 18–32 irregular droplets, biased along impact normal; speed 140–420 cm/s; gravity -400 to -750 cm/s²; lifetime 0.5–1.0 s.
- Secondary fine droplets: 10–18, slower, smaller and fewer.
- Mist: 4–8 dark burgundy puffs, lifetime 0.8–1.3 s, low opacity.
- Optional ground decal: dark red irregular stain, 0.5–1.5 s fade, only if the target/material/decal budget allows. No persistent gore decal by default.
- Do not use a bright red point-light flash. A brief dark crimson emissive pulse is enough.

### NS_Blood_Tether
**Persistent while ability is active.**
- One Niagara ribbon from caster socket to target socket; update both endpoints every frame.
- Ribbon width 3–8 cm, taper at both ends, sinusoidal lateral displacement 4–12 cm, noise amplitude 2–6 cm.
- A slow pulse travels from caster to target every 0.45–0.8 s.
- Add 2–4 small droplets travelling along the ribbon toward the target or caster according to ability direction.
- Use deep oxblood base, brighter crimson pulse, low emissive edge.
- On break: ribbon collapses toward caster in 0.15–0.25 s and releases 6–12 motes.
- If Niagara endpoint updates are too expensive, use a spline mesh component for the tether and Niagara only for travelling droplets. Do not fake a tether by spawning a chain of billboard particles.

### NS_Blood_Drain
**Looping in short pulses during drain ticks.**
- Spawn 5–9 motes at victim socket, move along a curved path toward caster socket over 0.25–0.5 s.
- Motes accelerate during first half and slow into caster.
- Use 1–3 small droplets and 4–6 tiny motes per pulse, not a continuous opaque stream.
- At caster, particles spiral inward and vanish into hand/chest focus; never fly past the caster.
- Use a visible directional flow and a distinct impact accent when healing/resource restoration actually occurs.

### NS_Blood_Vortex
**Ultimate-scale, 2.5–4 s staged effect.**
1. Inward draw: 0.4–0.7 s, loose droplets and motes spiral toward a low centre.
2. Compression: 0.5–0.8 s, ribbon coils tighten, mist darkens, centre becomes almost black oxblood.
3. Release: 0.15–0.25 s, radial crimson ring and droplet shockwave.
4. Aftermath: 0.8–1.5 s, a few droplets fall, motes fade, no lingering opaque fog.
The gameplay ability must own enemy pull, damage, stun and timing. VFX only visualises those results.

## 5. Materials

### M_FX_Fire_Flipbook
- Unlit, translucent/additive or alpha-composite depending on texture.
- Flipbook animation with soft edge alpha; use emissive gradient and particle colour.
- Avoid pure white over large areas; preserve the hottest centre only.
- Expose emissive strength and opacity.

### M_FX_Ember
- Unlit additive, small soft core with a hard bright centre.
- Particle colour multiplied by age fade; no huge bloom.
- Velocity-aligned option for streaking embers.

### M_FX_Smoke
- Alpha-composite translucent, soft depth fade, no additive blend.
- Dark charcoal fire smoke; burgundy blood mist variant.
- Use soft noise and slow expansion.

### M_FX_Blood_Droplet
- Prefer a small mesh particle with a dark red body, narrow bright specular highlight and roughness variation.
- If sprite-based, use an irregular silhouette, not a perfect circle; velocity stretch should be modest.
- Alpha-composite, lit or carefully faked lighting; avoid additive-only because blood is not light.

### M_FX_Blood_Ribbon
- Niagara ribbon material, alpha-composite, tapered edge mask, low emissive rim, dark opaque centre.
- Use panner/noise for subtle internal flow; avoid high-frequency flicker.

## 6. Isometric readability and composition

The project camera is fixed isometric. Effects must be designed from that view:
- Keep the impact centre visible; don't fill the full screen with smoke.
- Keep bright values near the spell core and contact point.
- Use vertical silhouettes for fire columns and earth-like future effects; blood tether should read as a clear diagonal connection.
- Do not let ribbons obscure enemy health bars or player silhouette for long.
- Keep ground rings flat and wide enough to read at gameplay zoom.
- Use colour-blind-friendly shape differences: Fire = tongues/embers; Blood = droplets/ribbons; don't rely on hue alone.
- Avoid strobing and rapid full-screen flashes; provide intensity reduction and flash-reduction options.

## 7. Integration with current C++

The new `FAOESpellVFX` helpers are a transitional fallback using current `UAOEFxSubsystem` Flame/Ember/Smoke particle pools. They establish effect timing and intent, but cannot produce true ribbon geometry or physically convincing droplets by themselves.

When Niagara assets exist:
- Keep the helper API as the single entry point or replace internals behind the same API.
- Add Niagara component/system references to spell definitions or a central data-driven VFX registry.
- Do not hardcode content paths in every spell.
- Use soft object references and load/caching policy appropriate to the project.
- Stop/destroy looping systems on ability end, death, interruption, target invalidation and world teardown.
- Avoid spawning a new system every tick; reuse attached components for persistent effects.
- Keep visual helpers separate from damage and resource logic.

## 8. Required proof before merge

1. Open the project in UE 5.9 and compile.
2. Create each system in Editor and save all assets.
3. Run each effect from the permanent isometric camera.
4. Test Fire projectile trail, Fire impact and charged impact.
5. Test Blood cast, impact, tether, drain and vortex.
6. Test effects against both light and dark enemy materials and Greyhaven ground.
7. Test 3, 8 and 15 simultaneous spell effects.
8. Capture real Unreal gameplay video and screenshots.
9. Record average and 99th-percentile frame time at 1080p on the target PC.
10. Verify gameplay damage, hit detection, healing and resource costs are unchanged by presentation code.

Do not mark this complete based on a render preview alone. The effect must be visible in the actual playable build.
