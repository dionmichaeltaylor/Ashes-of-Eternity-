#pragma once

#include "CoreMinimal.h"

/** The beginning of the game, by name. All of it is kept by UAOEWorldStateSubsystem, so it is saved with everything else. */
namespace AOEStory
{
	inline const FName Greyhaven = TEXT("Greyhaven");
	/** He has got up. */
	inline const FName Awake = TEXT("Awake");
	/** The leader of the attack is dead. Greyhaven is still a ruin, but it is his to come back to. */
	inline const FName Freed = TEXT("Freed");

	/** False while a film or a measurement plays that has nothing to do with the story: those want the village as it is afterwards, with nobody attacking it. */
	ASHESOFETERNITY_API bool IsTold();

	/** True until the film of the beginning has its camera running, so that he does not wake before it. Always false in play. */
	ASHESOFETERNITY_API bool& IsHeld();

	/** The village as a film wants it seen, whatever has happened in the game: free, or taken. Nobody else sets this, and it is never saved. */
	ASHESOFETERNITY_API TOptional<bool>& Stage();

	/** Whether Greyhaven looks and lives as a free village. For what stands and walks in it; whoever keeps the story asks Has. */
	ASHESOFETERNITY_API bool LooksFree(const UObject* WorldContext);

	ASHESOFETERNITY_API bool Has(const UObject* WorldContext, FName Milestone);
	ASHESOFETERNITY_API void Set(const UObject* WorldContext, FName Milestone);
}
