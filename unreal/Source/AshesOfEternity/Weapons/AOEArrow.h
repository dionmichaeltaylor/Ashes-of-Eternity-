#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AOEArrow.generated.h"

class UAOESpellDefinition;
class UStaticMeshComponent;

/** One arrow. It drops a little on the way, and stays in whatever it hits. */
UCLASS()
class ASHESOFETERNITY_API AAOEArrow : public AActor
{
	GENERATED_BODY()

public:
	AAOEArrow();

	/** Charge runs from 0 for a quick shot to 1 for a full draw. */
	static AAOEArrow* Loose(UWorld* World, AActor* Archer, const UAOESpellDefinition& Shot, const FVector& From, const FVector& At, float InCharge, float InPower, float InBurstBonus);

	virtual void Tick(float DeltaTime) override;

private:
	void Land(const FHitResult& Hit, bool bBody);

	UPROPERTY(VisibleAnywhere, Category = "Arrow")
	TObjectPtr<UStaticMeshComponent> Shaft;

	UPROPERTY(Transient)
	TObjectPtr<const UAOESpellDefinition> Shot;

	FVector Velocity = FVector::ZeroVector;
	float Charge = 0.f;
	float Power = 1.f;
	float BurstBonus = 0.f;
	bool bFirstTick = true;
	bool bLanded = false;
};
