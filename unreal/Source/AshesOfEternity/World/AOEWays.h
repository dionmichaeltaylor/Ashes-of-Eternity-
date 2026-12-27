#pragma once

#include "CoreMinimal.h"

/**
 * The way round what is in the way: over a coarse grid of steps, each of them felt out with a body. The village has no baked map of where one can walk,
 * and needs none for the few times somebody is held up by a fence.
 */
namespace AOEWays
{
	/** A little lower and slimmer than a man: what he can squeeze past or step over is no wall. */
	ASHESOFETERNITY_API bool IsClear(const UWorld& World, const FVector& From, const FVector& To);

	/** Corner by corner. Ends as near as it could come, when there is no way at all. Tries is how many places it may stand on while looking. */
	ASHESOFETERNITY_API TArray<FVector> Find(const UWorld& World, const FVector& From, const FVector& To, int32 Tries = 2600);

	/** One creature may look for a way in each picture, so that a crowd behind a fence costs no more than one of them. Takes the turn if it is free. */
	ASHESOFETERNITY_API bool TakeTurn();
}
