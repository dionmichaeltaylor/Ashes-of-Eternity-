#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AOEHomecoming.generated.h"

class AAOEAmbience;
class APointLight;

/**
 * Greyhaven before and after. While the village is taken its windows are dark, its doors are boarded and its chimneys cold.
 * When it is freed, what the attack left behind makes way for the same things stood up again, and then the lights come on, one
 * house after another, outwards from here. This stands at the tavern's door.
 *
 * It finds what it needs by tag: "Taken" and "Back" are the two pieces that are never there together, "TakenSolid" and
 * "BackSolid" what blocks the way in each, and "Homely" every lamp and every breath of smoke that needs somebody at home.
 * The windows themselves are told by the shared value "Homely" and work out from their own place when to light.
 */
UCLASS()
class ASHESOFETERNITY_API AAOEHomecoming : public AActor
{
	GENERATED_BODY()

public:
	AAOEHomecoming();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaTime) override;

	/** How far the last house is. The materials are made with the same number: see setup_project.py. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Homecoming", meta = (ClampMin = "1", Units = "cm"))
	float Reach = 2600.f;

	/** From the first window to the last. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Homecoming", meta = (ClampMin = "0.1", Units = "s"))
	float Seconds = 16.f;

	/** 0 while the village is taken, 1 when every light is on. */
	float GetHomely() const { return Homely; }

	/** This part of the village is free before the rest: the lamps and the smoke this far round a place come on and stay on. */
	void Keep(const FVector& Round, float Far, bool bSoftly);

private:
	void Turn(bool bNowFree, bool bAtOnce);
	void Shine();
	/** 0 to 1 for a lamp this far away. */
	float LitAt(float Share) const;
	void Settle();

	struct FLamp
	{
		TWeakObjectPtr<APointLight> Lamp;
		float Full = 0.f;
		float Share = 0.f;
		/** The forge's fire has a master of its own: the bellows. It is only shown or hidden here. */
		bool bForge = false;
		/** It burns whatever happens, and has come this far with it. */
		bool bKept = false;
		float Come = 0.f;
	};
	struct FBreath
	{
		TWeakObjectPtr<AAOEAmbience> Air;
		float Full = 1.f;
		float Share = 0.f;
		bool bKept = false;
	};
	TArray<FLamp> Lamps;
	TArray<FBreath> Breaths;
	TArray<TWeakObjectPtr<AActor>> Taken;
	TArray<TWeakObjectPtr<AActor>> Back;
	TArray<TWeakObjectPtr<AActor>> TakenSolids;
	TArray<TWeakObjectPtr<AActor>> BackSolids;
	/** Would close round somebody who stands there now. They wait until he has moved. */
	TArray<TWeakObjectPtr<AActor>> Waiting;
	FDelegateHandle Replaced;
	float Homely = 1.f;
	bool bFree = true;
};
