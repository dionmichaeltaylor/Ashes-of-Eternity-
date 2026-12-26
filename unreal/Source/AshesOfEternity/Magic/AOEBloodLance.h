#pragma once

#include "CoreMinimal.h"
#include "FX/AOESpellVFX.h"
#include "GameFramework/Actor.h"
#include "AOEBloodLance.generated.h"

class UAOESpellDefinition;
class UStaticMeshComponent;

/** A spear of hardened blood. It goes through whoever is in its way, weaker each time, and what it opened goes on bleeding. */
UCLASS()
class ASHESOFETERNITY_API AAOEBloodLance : public AActor
{
	GENERATED_BODY()

public:
	AAOEBloodLance();

	/** Charge runs from 0 for a plain throw to 1 for a full one. */
	static AAOEBloodLance* Throw(UWorld* World, AActor* Caster, const UAOESpellDefinition& InSpell, const FVector& From, const FVector& Direction, float InCharge, float InPower, float InBurstBonus);

	virtual void Tick(float DeltaTime) override;

private:
	void Pierce(const FHitResult& Hit);
	void Break(const FVector& At, const FVector& Normal, bool bFlesh);

	UPROPERTY(VisibleAnywhere, Category = "Spell")
	TObjectPtr<UStaticMeshComponent> Lance;

	UPROPERTY(Transient)
	TObjectPtr<const UAOESpellDefinition> Spell;

	FAOESpellTrace Trace;
	TArray<TWeakObjectPtr<AActor>> Run;
	FVector Way = FVector::ForwardVector;
	float Speed = 0.f;
	float Charge = 0.f;
	float Power = 1.f;
	float BurstBonus = 0.f;
	float Age = 0.f;
	bool bFirstTick = true;
	bool bBroken = false;
};
