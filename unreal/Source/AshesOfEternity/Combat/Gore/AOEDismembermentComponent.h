#pragma once

#include "CoreMinimal.h"
#include "Combat/Gore/AOEGoreProfile.h"
#include "Components/ActorComponent.h"
#include "AOEDismembermentComponent.generated.h"

class UMeshComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FAOELimbLostSignature, FName, Limb, EAOELimbFate, Fate, bool, bFatal);

/**
 * Lets a body be cut and blown apart, one limb at a time.
 *
 * Every limb has its own damage. Steady damage cuts it off. One huge hit makes it burst.
 * Gameplay listens to OnLimbLost: a lost crusher arm ends its slam attack, a lost leg means crawling.
 *
 * Works on a skeletal mesh by bone name, or on separate meshes tagged with the bone name.
 */
UCLASS(ClassGroup = (AOE), meta = (BlueprintSpawnableComponent))
class ASHESOFETERNITY_API UAOEDismembermentComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAOEDismembermentComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/**
	 * Damages the limb that owns HitBone. Direction is the way the blow travels.
	 * BurstBonus comes from the attacker's perks: 0.25 makes limbs burst 25% more easily.
	 */
	UFUNCTION(BlueprintCallable, Category = "Gore")
	void DamageLimb(FName HitBone, float Damage, FVector Direction, float BurstBonus = 0.f, bool bSeared = false);

	/** Removes a limb outright, whatever its remaining damage. */
	UFUNCTION(BlueprintCallable, Category = "Gore")
	void DestroyLimb(FName Limb, EAOELimbFate Fate, FVector Direction);

	UFUNCTION(BlueprintPure, Category = "Gore")
	bool IsLimbAttached(FName Limb) const;

	/** The limb that a bone belongs to, or None for the torso. */
	UFUNCTION(BlueprintPure, Category = "Gore")
	FName FindLimbForBone(FName Bone) const;

	/** Puts every limb back. For pooled enemies and tests. */
	UFUNCTION(BlueprintCallable, Category = "Gore")
	void Restore();

	void SetProfile(UAOEGoreProfile* InProfile) { Profile = InProfile; }
	const UAOEGoreProfile* GetProfile() const { return Profile; }
	FVector GetLimbLocation(FName Limb) const;

	UPROPERTY(BlueprintAssignable, Category = "Gore")
	FAOELimbLostSignature OnLimbLost;

protected:
	/** Empty uses the standard humanoid limb list. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore")
	TObjectPtr<UAOEGoreProfile> Profile;

	virtual void BeginPlay() override;

private:
	struct FSwelling
	{
		FName Limb;
		FVector Direction;
		float Age = 0.f;
		FVector BaseScale = FVector::OneVector;
	};

	void Finish(const FAOELimbDefinition& Definition, EAOELimbFate Fate, const FVector& Direction);
	void HideLimb(const FAOELimbDefinition& Definition, bool bHide) const;
	void AddStump(const FAOELimbDefinition& Definition, const FTransform& Wound);
	FTransform GetLimbTransform(const FAOELimbDefinition& Definition) const;

	/** The separate mesh tagged with this bone name, for bodies without a skeleton. */
	UStaticMeshComponent* FindPart(FName Bone) const;
	USkeletalMeshComponent* FindSkeleton() const;

	TMap<FName, float> DamageTaken;
	TMap<FName, EAOELimbFate> Fates;
	TArray<FSwelling> Swellings;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Stumps;
};
