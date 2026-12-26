#pragma once

#include "CoreMinimal.h"
#include "Weapons/AOEWeaponKind.h"

/** One moment of a staff movement. */
struct FAOEStaffKey
{
	/** Seconds from the start. */
	float Time;
	/** Middle of the staff, in cm. X is his left, Y is forward, Z is up, from the ground between his feet. */
	FVector Middle;
	/** The way the staff points, from its foot to its head. */
	FVector Direction;
	/** 0 is one hand, 1 is both. */
	float BothHands;
	/** Turn of the body to the left, in radians. */
	float Twist;
	/** Lean forward, in radians. */
	float Lean;
};

struct FAOEStaffMove
{
	FName Name;
	float Length;
	/** When the spell leaves. */
	float Hit;
	/** The recorded movement that goes with it, for the legs and hips. */
	FName Body;
	/** Where in that recording the blow lands, in seconds. */
	float BodyHit;
	TArray<FAOEStaffKey> Keys;
};

/**
 * How each weapon moves. Written for the staff, and read a little differently for the others:
 * a sword's Middle is its grip and its Direction the blade, and BothHands brings his left hand to the pommel;
 * a bow's Middle is where his left hand holds it, its Direction runs up the limbs, and BothHands is how far it is drawn.
 * Every movement is a path for the staff itself; the hands follow the staff and
 * never the other way round, which is what keeps it from looking like a sword.
 */
namespace AOEStaffMoves
{
	ASHESOFETERNITY_API const FAOEStaffMove* Find(FName Name);

	/** How he carries it when he is doing nothing. */
	ASHESOFETERNITY_API const FAOEStaffKey& Rest(EAOEWeaponKind Kind = EAOEWeaponKind::Staff);

	/** Passes smoothly through every key without stopping at any of them. */
	ASHESOFETERNITY_API FAOEStaffKey Sample(const FAOEStaffMove& Move, float Time, EAOEWeaponKind Kind = EAOEWeaponKind::Staff);
}
