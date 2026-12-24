#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AOEVoidCoreComponent.generated.h"

class UAOEAnimInstance;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USkeletalMeshComponent;

/**
 * What is behind the broken breastplate.
 *
 * It holds the torn plates in the air, breathes slowly while he is still, draws them in and throws
 * them outwards with strong magic, and lights the inside edges of the armour. The depth of the hole
 * itself is in the material M_VoidCore; this only tells it how hard the void is beating.
 */
UCLASS(ClassGroup = (AOE), meta = (BlueprintSpawnableComponent))
class ASHESOFETERNITY_API UAOEVoidCoreComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAOEVoidCoreComponent();

	void Initialise(USkeletalMeshComponent* InMesh);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** A kick outwards: 1 is a hit taken, 3 a spell let go, 5 a great one. */
	UFUNCTION(BlueprintCallable, Category = "Void")
	void Surge(float Strength);

	/** Held power, 0 to 1. The plates stay drawn apart while it lasts. */
	UFUNCTION(BlueprintCallable, Category = "Void")
	void SetCharge(float InCharge) { Charge = FMath::Clamp(InCharge, 0.f, 1.f); }

	UFUNCTION(BlueprintPure, Category = "Void")
	float GetPulse() const { return Pulse; }

protected:
	virtual void OnUnregister() override;

	/** How far the plates travel at full force. */
	UPROPERTY(EditAnywhere, Category = "Void", meta = (Units = "cm"))
	float Reach = 13.f;

	UPROPERTY(EditAnywhere, Category = "Void")
	FLinearColor LightColour = FLinearColor(0.36f, 0.16f, 1.f);

	/** Small dark stones that keep circling him. */
	UPROPERTY(EditAnywhere, Category = "Void", meta = (ClampMin = "0", ClampMax = "64"))
	int32 StoneCount = 22;

private:
	struct FPlate
	{
		FName Bone;
		/** Away from the heart, in component space. */
		FVector Out;
		FVector Axis;
		float Rate = 1.f;
	};

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Mesh;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Materials;

	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Stones;

	TArray<FPlate> Plates;
	TArray<TPair<FName, FTransform>> Offsets;
	TArray<FTransform> StoneTransforms;
	FVector Drag = FVector::ZeroVector;
	FVector DragVelocity = FVector::ZeroVector;
	float Apart = 0.f;
	float ApartVelocity = 0.f;
	float Charge = 0.f;
	float Pulse = 0.f;
	float Life = 0.f;
};
