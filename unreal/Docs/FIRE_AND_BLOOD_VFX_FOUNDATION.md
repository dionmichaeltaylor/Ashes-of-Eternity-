# Fire and Blood VFX Foundation

Branch: `vfx/fire-blood-foundation`  
Target: Unreal Engine 5.9, project module `AshesOfEternity`.

## Scope

This package adds a reusable C++ presentation layer over the existing `UAOEFxSubsystem`. It is deliberately additive: it does not replace the existing subsystem, change spell damage, implement crowd control, or alter the current Ember Bolt gameplay.

The source currently supports three particle kinds (Flame, Ember, Smoke), instanced material-backed particles and four short-lived point lights. The helpers below stay within that API, so they do not require new plugins or Niagara assets to compile.

## Included source

- `Source/AshesOfEternity/FX/AOESpellVFX.h`
- `Source/AshesOfEternity/FX/AOESpellVFX.cpp`

### Fire helpers

- `FireCast`: release flare and forward sparks.
- `FireImpact`: layered hot burst, radial embers, lingering smoke and flash.

### Blood helpers

- `BloodCast`: crimson gathering/release accent.
- `BloodImpact`: directional droplet burst, suspended motes and dark red mist.
- `BloodTether`: short segmented visual tether; call repeatedly while a separate gameplay tether is active.
- `BloodDrain`: motes moving from victim to caster and a small caster-side accent.

## Integration examples

Include `FX/AOESpellVFX.h` in the relevant spell or projectile implementation.

```cpp
FAOESpellVFX::FireCast(this, StaffTip, AimDirection, Charge);
FAOESpellVFX::FireImpact(this, Hit.ImpactPoint, Hit.ImpactNormal, Charge);

FAOESpellVFX::BloodCast(this, StaffTip, AimDirection, 1.0f);
FAOESpellVFX::BloodImpact(this, Hit.ImpactPoint, Hit.ImpactNormal, 1.0f);

// While a gameplay-owned tether is active:
FAOESpellVFX::BloodTether(this, CasterPoint, TargetPoint, 1.0f);

// On each gameplay-owned drain tick:
FAOESpellVFX::BloodDrain(this, TargetPoint, CasterPoint, 1.0f);
```

These are integration examples, not claims that the effects are already wired into a live spell. Do not call BloodTether every frame without a cadence limit; a practical starting point is 15–25 calls per second, tuned against the particle budget.

## Visual design notes

Blood is not red fire. It should feel viscous, deliberate and ritualistic:
- deep oxblood centre with sparse brighter crimson motes;
- short, heavy droplets rather than long orange-like sparks;
- low, dark mist used sparingly;
- tether pulses travel along a curved path, not a straight laser;
- avoid constant red point lights that flatten the isometric scene.

The current shared particle material may not render all blood shapes convincingly. The helpers establish timing, colour, motion and density using the existing renderer. A dedicated blood droplet / ribbon material and Niagara ribbon emitter are the next visual-quality upgrade.

## Next Niagara asset milestone

Create editor-authored Niagara systems and materials for:
1. NS_Fire_Cast, NS_Fire_ProjectileTrail, NS_Fire_Impact, NS_Fire_ChargedImpact.
2. NS_Blood_Cast, NS_Blood_Impact, NS_Blood_Tether, NS_Blood_Drain.

Use GPU particles only where measured particle counts justify them. Keep close-range blood droplets CPU-side if collision or deterministic event timing is needed. Build a low-cost fallback preset for crowded combat.

## Acceptance checks

- Compile against the exact UE 5.9 project and existing module rules.
- Confirm all four current material paths are available before relying on visuals.
- Run the helper calls in PIE and capture actual screenshots/video.
- Check effects from the permanent isometric camera at 1080p.
- Confirm the helper calls do not change damage, healing, resource costs, hit detection or save data.
- Benchmark simultaneous effects and record frame time; do not claim results without a local run.
