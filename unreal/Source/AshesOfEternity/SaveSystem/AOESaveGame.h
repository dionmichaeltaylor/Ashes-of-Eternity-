#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Progression/AOEProgressionTypes.h"
#include "Weapons/AOEWeaponKind.h"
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

	/** The player's own zoom. Older saves also held a view and a look direction; both are ignored now. */
	UPROPERTY(SaveGame)
	float CameraDistance = 1850.f;

	UPROPERTY(SaveGame)
	float Health = 100.f;

	UPROPERTY(SaveGame)
	float Aether = 100.f;

	UPROPERTY(SaveGame)
	float Stamina = 100.f;

	/** Added in version 2. Older saves load as a level 1 character with no class. */
	UPROPERTY(SaveGame)
	FAOEProgressionRecord Progression;

	/** What he has on, by name. Added in version 3. Empty in older saves, which load in the starting rags. */
	UPROPERTY(SaveGame)
	TArray<FName> Worn;

	/** The rest was added in version 4. Older saves have the staff in his hands and nothing in his purse. */
	UPROPERTY(SaveGame)
	TArray<FName> Owned;

	UPROPERTY(SaveGame)
	int32 Coins = 0;

	UPROPERTY(SaveGame)
	EAOEWeaponKind Weapon = EAOEWeaponKind::Staff;

	/** The spell he had ready, by its Id. Older saves have none, and load with Ember Bolt. */
	UPROPERTY(SaveGame)
	FName Spell;
};

UCLASS()
class ASHESOFETERNITY_API UAOESaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	/** Raise this when the meaning of saved data changes, and add an upgrade step on load. */
	static constexpr int32 CurrentVersion = 4;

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
