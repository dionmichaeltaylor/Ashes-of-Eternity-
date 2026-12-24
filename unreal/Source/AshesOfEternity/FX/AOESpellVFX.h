#pragma once

#include "CoreMinimal.h"

#include "CoreMinimal.h"

class UObject;

/**
 * Reusable first-pass spell presentation built on the project's existing FX subsystem.
 *
 * These helpers are presentation only. They do not apply damage, heal, pull, root, or capture
 * targets. Gameplay remains owned by the spell/ability implementation.
 */
class ASHESOFETERNITY_API FAOESpellVFX
{
public:
	/** Small fire muzzle flare and forward sparks when a staff spell is released. */
	static void FireCast(const UObject* WorldContext, const FVector& Origin, const FVector& Direction, float Charge = 0.f);

	/** Fireball impact: hot centre, radial sparks, lingering smoke and a brief light pulse. */
	static void FireImpact(const UObject* WorldContext, const FVector& Origin, const FVector& Normal, float Charge = 0.f);

	/** Sanguine cast: crimson motes gather around the casting point and launch forward. */
	static void BloodCast(const UObject* WorldContext, const FVector& Origin, const FVector& Direction, float Strength = 1.f);

	/** Blood impact: dark red burst, suspended droplets and a short-lived mist cloud. */
	static void BloodImpact(const UObject* WorldContext, const FVector& Origin, const FVector& Normal, float Strength = 1.f);

	/**
	 * Draws a segmented, animated-looking blood tether from Start to End using short-lived motes.
	 * Call repeatedly while the gameplay tether is active. This does not implement the tether logic.
	 */
	static void BloodTether(const UObject* WorldContext, const FVector& Start, const FVector& End, float Strength = 1.f);

	/** A blood-drain accent at the victim, suitable for a gameplay-owned drain tick. */
	static void BloodDrain(const UObject* WorldContext, const FVector& VictimPoint, const FVector& SourcePoint, float Strength = 1.f);
};
