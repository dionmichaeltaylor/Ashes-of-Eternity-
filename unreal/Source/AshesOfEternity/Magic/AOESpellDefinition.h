#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Progression/AOEProgressionTypes.h"
#include "AOESpellDefinition.generated.h"

/** How a spell reaches its target. Each new way of casting is one more value and one more actor. */
UENUM(BlueprintType)
enum class EAOESpellDelivery : uint8
{
	/** Flies until it meets something. */
	Projectile,
	/** Flies through whoever is in its way. */
	Lance,
	/** Everything in front of him within reach. */
	Blade,
	Arrow
};

/**
 * One spell, as data. The staff reads this and nothing else, so a new spell in a delivery that
 * already exists needs no code.
 */
UCLASS(BlueprintType)
class ASHESOFETERNITY_API UAOESpellDefinition : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** The first Fire attack, built in code so the game runs before any asset exists. */
	static UAOESpellDefinition* CreateEmberBolt(UObject* Outer);

	/** The plain attacks of the other two weapons. They are not spells, but they are the same kind of thing: a movement, a cost and what comes of it. */
	static UAOESpellDefinition* CreateSwordCuts(UObject* Outer);
	static UAOESpellDefinition* CreateBowShot(UObject* Outer);

	/** The second spell and the first of the Blood school: thrown, it runs through several and leaves them bleeding. */
	static UAOESpellDefinition* CreateBloodLance(UObject* Outer);

	/** By this it is saved, chosen, and told apart from other attacks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell")
	FName Id;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell")
	EAOESkill School = EAOESkill::Pyromancy;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell")
	EAOESpellDelivery Delivery = EAOESpellDelivery::Projectile;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0"))
	float AetherCost = 0.f;

	/** Aether earned when it lands, the first time. See FAOEAetherRewards. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0"))
	float AetherReturn = 0.f;

	/** Extra Aether spent on a full charge. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0"))
	float ChargeCost = 25.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0"))
	float Damage = 20.f;

	/** What a full charge multiplies the damage by. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "1"))
	float ChargeDamage = 3.2f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0", Units = "cm"))
	float BlastRadius = 110.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0", Units = "cm/s"))
	float Speed = 1700.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0", Units = "s"))
	float Lifetime = 1.6f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0", Units = "s"))
	float BurnSeconds = 2.5f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0", Units = "s"))
	float BleedSeconds = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0", Units = "cm/s"))
	float Push = 260.f;

	/** How far a blade reaches, and half the angle it sweeps. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "0", Units = "cm"))
	float Reach = 215.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell", meta = (ClampMin = "5", ClampMax = "180", Units = "deg"))
	float Arc = 68.f;

	/** Staff movements, taken in turn. Names are in AOEStaffMoves.cpp. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Staff")
	TArray<FName> Moves;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Staff")
	FName ChargedMove = TEXT("CastDown");

	/** How quickly this school casts. 1 is the speed each movement was written at. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Staff", meta = (ClampMin = "0.2"))
	float Pace = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	FLinearColor Colour = FLinearColor(1.f, 0.40f, 0.11f);
};
