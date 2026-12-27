#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Interaction/AOEInteractable.h"
#include "AOEResident.generated.h"

class UAOEAnimInstance;

UENUM(BlueprintType)
enum class EAOEResidentRole : uint8
{
	/** Hammers at the anvil. */
	Smith,
	/** Stands behind the counter. */
	Merchant,
	/** Strolls the lane, stops, goes under a roof when it pours or when there is trouble. */
	Villager,
	/** Keeps the tavern's step swept. */
	Keeper,
	/** Sits at the table in the square over a mug. */
	Labourer
};

/**
 * Someone who lives here. Has a trade, not a name: names belong to the owner of the story.
 *
 * Works by one looping movement, turns the head to whoever comes close, and is never a target: creatures only ever look
 * for the player. The dress is the same kind of separate garment the Vessel wears.
 */
UCLASS()
class ASHESOFETERNITY_API AAOEResident : public ACharacter, public IAOEInteractable
{
	GENERATED_BODY()

public:
	AAOEResident();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Resident")
	EAOEResidentRole Work = EAOEResidentRole::Villager;

	/** Only the merchant has something to offer, and only once it is safe to stand there. */
	virtual FText GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn) override;

	bool IsSheltering() const { return bSheltering; }

	/** Let out while there is still fighting: he comes out at the first of these places, runs along the rest, and is indoors again after the last. */
	void RunFor(const TArray<FVector>& Along);

private:
	void Dress();
	/** Nobody is out of doors while the village is being fought over. */
	void ComeOut(bool bOut);
	void Wear(const TCHAR* Who, const TCHAR* Part);
	void Regard(float DeltaTime);
	void Strike();
	/** The sounds of quieter work: the besom on the stones, the mug on the boards. */
	void Murmur();
	void Stroll(float DeltaTime);
	bool IsThereTrouble();
	UAOEAnimInstance* GetAnimation() const;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> Pieces;

	TArray<FVector> Way;
	FVector Shelter = FVector::ZeroVector;
	bool bHasShelter = false;
	bool bSheltering = false;
	int32 Next = 0;
	int32 Step = 1;
	float Pause = 2.f;
	float Look = 0.f;
	float TroubleTick = 0.f;
	bool bTrouble = false;
	FVector TroubleAt = FVector::ZeroVector;
	float LastWork = 0.f;
	bool bOut = true;
	void TickRun(float DeltaTime);
	TArray<FVector> Run;
	float RunLife = 0.f;
	FTransform Post;
};
