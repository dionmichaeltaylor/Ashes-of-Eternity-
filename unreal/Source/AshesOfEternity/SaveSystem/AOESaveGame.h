#pragma once

#include "CoreMinimal.h"
#include "Characters/AOEPerspectiveComponent.h"
#include "GameFramework/SaveGame.h"
#include "Progression/AOEProgressionTypes.h"
#include "World/AOEWorldStateTypes.h"
#include "AOESaveGame.generated.h"

USTRUCT()
struct ASHESOFETERNITY_API FAOEPlayerRecord
{
	GENERATED_BODY()

	UPROPERTY(SaveGame)
	FVector Location = FVector::ZeroVector;

	UPROPERTY(SaveGame)
	float ActorYaw = 0.f;

	UPROPERTY(SaveGame)
	FRotator ControlRotation = FRotator::ZeroRotator;

	UPROPERTY(SaveGame)
	EAOEPerspective Perspective = EAOEPerspective::ThirdPerson;

	UPROPERTY(SaveGame)
	float Health = 100.f;

	UPROPERTY(SaveGame)
	float Mana = 100.f;

	UPROPERTY(SaveGame)
	float Stamina = 100.f;

	/** Added in version 2. Older saves load as a level 1 character with no class. */
	UPROPERTY(SaveGame)
	FAOEProgressionRecord Progression;
};

UCLASS()
class ASHESOFETERNITY_API UAOESaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	/** Raise this when the meaning of saved data changes, and add an upgrade step on load. */
	static constexpr int32 CurrentVersion = 2;

	UPROPERTY(SaveGame)
	int32 Version = 0;

	UPROPERTY(SaveGame)
	FString MapName;

	UPROPERTY(SaveGame)
	FDateTime SavedAt;

	UPROPERTY(SaveGame)
	FAOEPlayerRecord Player;

	UPROPERTY(SaveGame)
	TMap<FName, FAOERegionState> Regions;
};
