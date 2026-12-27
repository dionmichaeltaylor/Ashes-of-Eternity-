#pragma once

#include "CoreMinimal.h"
#include "FX/AOESpellVFX.h"

class UAOEFxSubsystem;

/**
 * Three schools that can be seen before they can be cast. No spell uses them yet: which spells they get, what those cost and what they do is for
 * the owner to say. Each is told by how it moves. Earth is heavy, dull and falls down. Lightning is there and gone, and never goes the same way
 * twice. The light of the heavens is slow, straight and exact.
 */
#define AOE_SCHOOL_LOOK(Name) \
	namespace Name \
	{ \
		void Gather(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace); \
		void Release(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M); \
		void Travel(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace); \
		void Impact(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M); \
	}

AOE_SCHOOL_LOOK(AOEEarthLook)
AOE_SCHOOL_LOOK(AOEStormLook)
AOE_SCHOOL_LOOK(AOECelestialLook)

#undef AOE_SCHOOL_LOOK
