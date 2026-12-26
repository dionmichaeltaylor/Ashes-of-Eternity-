#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AOEWardrobeComponent.generated.h"

class USkeletalMesh;
class USkeletalMeshComponent;

/** Where something is worn. Held things keep their own component (the staff): the last two are here so saves already have a place for them. */
UENUM(BlueprintType)
enum class EAOEWearSlot : uint8
{
	Head,
	Chest,
	Hands,
	Legs,
	Feet,
	Back,
	MainHand,
	OffHand,
	Count UMETA(Hidden)
};

/** One thing that can be put on: a mesh on the player's own skeleton. */
USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOEWearable
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wearable")
	FName Id;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wearable")
	FText Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wearable")
	EAOEWearSlot Slot = EAOEWearSlot::Chest;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wearable")
	TSoftObjectPtr<USkeletalMesh> Mesh;

	/** Slots it leaves no room for. What was worn there is not lost, only hidden until this comes off. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wearable")
	TArray<EAOEWearSlot> Covers;

	/** Hair is flattened away under it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wearable")
	bool bHidesHair = false;

	/** A few words for whoever is thinking of buying it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wearable")
	FText Detail;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wearable")
	float Armour = 0.f;

	/** In coins. Nothing means it is not for sale. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wearable")
	int32 Price = 0;
};

/**
 * What the Vessel wears. His body is one mesh; every garment is another on the same skeleton that copies the body's pose,
 * so a garment can be put on, taken off or swapped while he moves, and nothing about how he moves has to know.
 *
 * One garment per slot. What is worn is saved by name.
 */
UCLASS(ClassGroup = "Ashes of Eternity", meta = (BlueprintSpawnableComponent))
class ASHESOFETERNITY_API UAOEWardrobeComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAOEWardrobeComponent();

	/** The body the clothes follow. Dresses him in whatever he already owns, or the rags he starts in. */
	void Initialise(USkeletalMeshComponent* InBody);

	UFUNCTION(BlueprintCallable, Category = "Wardrobe")
	bool Wear(FName Id);

	UFUNCTION(BlueprintCallable, Category = "Wardrobe")
	void TakeOff(EAOEWearSlot Slot);

	UFUNCTION(BlueprintPure, Category = "Wardrobe")
	FName GetWorn(EAOEWearSlot Slot) const;

	/** Everything he has on, added up. */
	UFUNCTION(BlueprintPure, Category = "Wardrobe")
	float GetArmour() const;

	/** Whatever he has once put on is his. */
	bool Owns(FName Id) const { return Owned.Contains(Id); }
	const TArray<FName>& GetOwned() const { return Owned; }
	void SetOwned(const TArray<FName>& Ids) { Owned = Ids; }

	/** For the save file. Setting it replaces everything he has on. */
	TArray<FName> GetRecord() const;
	void SetRecord(const TArray<FName>& Ids);

	/** The clothes a new game begins with. */
	static TArray<FName> StartingRags();
	static const TArray<FAOEWearable>& Catalogue();
	static const FAOEWearable* Find(FName Id);

	DECLARE_MULTICAST_DELEGATE_TwoParams(FOnChanged, EAOEWearSlot, FName);
	FOnChanged OnChanged;

private:
	static constexpr int32 SlotCount = static_cast<int32>(EAOEWearSlot::Count);

	void Show(EAOEWearSlot Slot);
	void ShowAll();

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Body;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> Pieces;

	/** Hair belongs to the body, not to a slot. */
	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Hair;

	FName Worn[SlotCount];
	TArray<FName> Owned;
};
