#pragma once

#include "CoreMinimal.h"
#include "AOEWorldStateTypes.generated.h"

UENUM(BlueprintType)
enum class EAOEStructuralState : uint8
{
	Intact,
	Damaged,
	Destroyed,
	UnderConstruction,
	Rebuilt
};

/**
 * What the world remembers about one object.
 *
 * A record exists only once something has changed. No record means "as the level designer left
 * it", so an untouched continent costs nothing to save.
 */
USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOEObjectRecord
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category = "World State")
	EAOEStructuralState State = EAOEStructuralState::Intact;

	/** 1 is undamaged, 0 is rubble. Doubles as progress while under construction. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category = "World State")
	float Integrity = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category = "World State")
	FName OwnerFaction;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category = "World State")
	FName SettlementId;

	/** Quest consequences attached to this object. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category = "World State")
	TArray<FName> QuestFlags;
};

USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOERegionState
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, SaveGame, Category = "World State")
	TMap<FGuid, FAOEObjectRecord> Objects;

	/** 0 is healthy land, 1 is fully corrupted. Drives wildlife mutation. */
	UPROPERTY(BlueprintReadOnly, SaveGame, Category = "World State")
	float Corruption = 0.f;

	/** What has happened here for good, by name: a fight won, a village freed. Added in save version 4. */
	UPROPERTY(BlueprintReadOnly, SaveGame, Category = "World State")
	TArray<FName> Milestones;
};
