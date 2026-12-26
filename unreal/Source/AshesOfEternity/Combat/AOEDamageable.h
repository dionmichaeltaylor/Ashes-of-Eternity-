#pragma once

#include "CoreMinimal.h"
#include "Progression/AOEProgressionTypes.h"
#include "UObject/Interface.h"
#include "AOEDamageable.generated.h"

/** One blow, whoever it came from. Sword, spell and claw all speak this. */
USTRUCT(BlueprintType)
struct FAOEHit
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	float Damage = 0.f;

	/** The way the blow travels, in world space. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	FVector Direction = FVector::ForwardVector;

	/** Where it landed, in world space. Zero when nobody knows, as with a blast from the side. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	FVector Point = FVector::ZeroVector;

	/** Speed given to the target, in cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	float Push = 0.f;

	/** Knocks an ordinary target off balance whatever its poise. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	bool bStagger = false;

	/** Keeps burning for this long afterwards. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	float BurnSeconds = 0.f;

	/** Keeps bleeding for this long afterwards. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	float BleedSeconds = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	FName Bone;

	/** How much more easily limbs burst: 0.25 is a quarter more. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	float BurstBonus = 0.f;

	/** The skill that grows from landing this. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	EAOESkill School = EAOESkill::None;

	/** Which attack it was. The same one again and again earns less and less Aether. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	FName Attack;

	/** What landing it is worth to whoever dealt it, before that. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit")
	float Aether = 0.f;

	TWeakObjectPtr<AActor> Source;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class UAOEDamageable : public UInterface
{
	GENERATED_BODY()
};

class ASHESOFETERNITY_API IAOEDamageable
{
	GENERATED_BODY()

public:
	virtual void ReceiveHit(const FAOEHit& Hit) = 0;
	virtual bool IsAlive() const = 0;
	/** Where to aim: the chest, not the feet. */
	virtual FVector GetAimPoint() const = 0;
};
