#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AOEFireProjectile.generated.h"

class UAOESpellDefinition;
class UPointLightComponent;
class USphereComponent;

/** Two flames wound round each other. They burst on the first thing they meet, and it goes on burning. */
UCLASS()
class ASHESOFETERNITY_API AAOEFireProjectile : public AActor
{
	GENERATED_BODY()

public:
	AAOEFireProjectile();

	/** Charge runs from 0 for a plain bolt to 1 for a full one. */
	static AAOEFireProjectile* Launch(UWorld* World, AActor* Caster, const UAOESpellDefinition& Spell, const FVector& From, const FVector& Direction, float Charge, float Power, float BurstBonus);

	virtual void Tick(float DeltaTime) override;

protected:
	UPROPERTY(VisibleAnywhere, Category = "Spell")
	TObjectPtr<USphereComponent> Shape;

	UPROPERTY(VisibleAnywhere, Category = "Spell")
	TObjectPtr<UPointLightComponent> Light;

private:
	void Explode(const FHitResult& Hit);
	/** Someone standing inside the reach of the staff is still hit, instead of the bolt appearing behind them. */
	bool HitAlongTheStaff();

	UPROPERTY(Transient)
	TObjectPtr<const UAOESpellDefinition> Spell;

	FVector Velocity = FVector::ZeroVector;
	FVector LastFlame[2] = { FVector::ZeroVector, FVector::ZeroVector };
	float Charge = 0.f;
	float Power = 1.f;
	float BurstBonus = 0.f;
	float Age = 0.f;
	float TrailDebt = 0.f;
	bool bSpent = false;
	bool bFirstTick = true;
};
