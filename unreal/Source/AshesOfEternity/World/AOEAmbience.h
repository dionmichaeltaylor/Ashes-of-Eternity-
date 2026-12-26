#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AOEAmbience.generated.h"

UENUM(BlueprintType)
enum class EAOEMovingAir : uint8
{
	/** Slow smoke from a chimney. */
	Chimney,
	/** Small flames and now and then a spark: candles, lanterns. The nearest light flickers with them. */
	Candles,
	/** Low mist drifting past, and ash in the air, wherever the player is. */
	Mist,
	/** Water off the edge of a roof while it rains, and drops for a good while after. Extent is half the edge. */
	Eaves,
	/** Something burning that should not be: tall flames, thick smoke, sparks on the wind. */
	Fire
};

/** Air that moves. Uses the shared effects, so it never adds a draw call. */
UCLASS()
class ASHESOFETERNITY_API AAOEAmbience : public AActor
{
	GENERATED_BODY()

public:
	AAOEAmbience();
	virtual void Tick(float DeltaTime) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ambience")
	EAOEMovingAir Kind = EAOEMovingAir::Mist;

	/** 1 is as designed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ambience", meta = (ClampMin = "0"))
	float Amount = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ambience")
	FVector Extent = FVector::ZeroVector;

private:
	float Debt = 0.f;
	float SparkDebt = 0.f;
};
