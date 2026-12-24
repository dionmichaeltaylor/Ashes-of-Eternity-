#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AOECorruptionProfile.generated.h"

class UStaticMesh;

/** Something growing out of the body: a bone spur, tumour, extra jaw or iron driven through flesh. */
USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOECorruptionGrowth
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Growth")
	TObjectPtr<UStaticMesh> Mesh;

	/** Bone or socket to grow from. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Growth")
	FName Socket;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Growth")
	FTransform Offset;

	/** Chance that an individual has this growth, so no two look alike. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Growth", meta = (ClampMin = "0", ClampMax = "1"))
	float Chance = 0.6f;

	/** Random size variation. 0.3 means 70% to 130%. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Growth", meta = (ClampMin = "0", ClampMax = "0.9"))
	float ScaleJitter = 0.3f;
};

/** Everything that appears once corruption passes a threshold. Stages add up. */
USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOECorruptionStage
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stage", meta = (ClampMin = "0", ClampMax = "1"))
	float MinCorruption = 0.25f;

	/** Body distortion: twisted spine, swollen limb, split jaw. Later stages override earlier ones. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stage")
	TMap<FName, float> MorphTargets;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stage")
	TArray<FAOECorruptionGrowth> Growths;
};

/** How one kind of creature mutates. Make one per species, plus one for Malachar's human thralls. */
UCLASS(BlueprintType)
class ASHESOFETERNITY_API UAOECorruptionProfile : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Order from lowest to highest threshold. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Corruption")
	TArray<FAOECorruptionStage> Stages;

	/** Hard limit per creature, to protect the frame budget in crowds. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Performance", meta = (ClampMin = "0"))
	int32 MaxGrowths = 6;

	/** Growths stop drawing beyond this distance. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Performance", meta = (ClampMin = "0", Units = "cm"))
	float GrowthDrawDistance = 4000.f;
};
