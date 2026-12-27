#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "World/AOESurface.h"
#include "AOEMarksSubsystem.generated.h"

class UDecalComponent;
class UMaterialInterface;

UENUM(BlueprintType)
enum class EAOEMark : uint8
{
	/** Fell more or less straight down. */
	Spatter,
	/** Thrown: long, and pointing the way it flew. */
	Streak,
	/** Spreads slowly from under a body. */
	Pool,
	/** On a wall, with drips. */
	Run,
	/** Burnt ground, glowing for a while. */
	Scorch,
	/** Broken ground: cracks that run out from the middle. */
	Crack,
	/** A figure of light laid on the ground, gone in a moment. */
	Lattice
};

/**
 * Everything that blows and spells leave on the scenery, as decals with a fixed ceiling.
 *
 * Marks spread, dry and fade. When there are too many the oldest fade early instead of vanishing, and
 * a place that is already covered is wetted again instead of getting another layer, because layers over
 * each other are what makes decals slow. All blood shares one material: each decal's colour value
 * carries how far it has spread, how dry it is, what it lies on and how solid it is.
 */
UCLASS()
class ASHESOFETERNITY_API UAOEMarksSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAOEMarksSubsystem* Get(const UObject* WorldContext);

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual void Deinitialize() override;

	/**
	 * Along is the way it flew. Size is half its width in cm. Spread and Seconds are how long it takes to
	 * reach full size and how long it stays.
	 */
	void Add(EAOEMark Kind, const FVector& Location, const FVector& Normal, const FVector& Along, float Size, EAOESurface Surface, float Spread, float Seconds);

	/** Takes all blood away, for when the player turns it off. */
	void ClearBlood();

	int32 GetCount() const { return Marks.Num(); }

private:
	struct FMark
	{
		int32 Slot = 0;
		float Age = 0.f;
		float Spread = 0.1f;
		float Life = 30.f;
		float NextLook = 0.f;
		int32 Code = 0;
		float Dry = 0.f;
		float DrySeconds = 25.f;
		EAOEMark Kind = EAOEMark::Spatter;
		FVector Location = FVector::ZeroVector;
		float Size = 0.f;
	};

	UDecalComponent* TakeDecal(int32& OutSlot);
	void Release(int32 Index);
	void Show(const FMark& Mark) const;

	UPROPERTY(Transient)
	TObjectPtr<AActor> Stage;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UDecalComponent>> Decals;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> Blood;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> Scorch;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> Crack;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> Lattice;

	/** Oldest first. */
	TArray<FMark> Marks;
	TArray<int32> Free;
	FRandomStream Random = FRandomStream(4099);
	bool bLooked = false;
};
