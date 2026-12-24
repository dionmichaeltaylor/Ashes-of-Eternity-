#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "AOESaveSubsystem.generated.h"

/** Moves state between the running game and disk. It owns no game state itself. */
UCLASS()
class ASHESOFETERNITY_API UAOESaveSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static const FString QuickSaveSlot;

	UFUNCTION(BlueprintCallable, Category = "Save")
	bool SaveToSlot(const FString& SlotName);

	/** Restores the player and the world. Loading into a different map is not supported yet. */
	UFUNCTION(BlueprintCallable, Category = "Save")
	bool LoadFromSlot(const FString& SlotName);
};
