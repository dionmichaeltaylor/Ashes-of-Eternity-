#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AOEGoreProfile.generated.h"

class UMaterialInterface;
class UStaticMesh;

UENUM(BlueprintType)
enum class EAOELimbFate : uint8
{
	Attached,
	/** Cut cleanly. The whole limb falls. */
	Severed,
	/** Blown apart. Nothing is left but chunks and bone. */
	Burst
};

/** One body part that can be cut off or blown apart. */
USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOELimbDefinition
{
	GENERATED_BODY()

	/** Name used by gameplay, such as "LeftArm". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Limb")
	FName Limb;

	/** First bone of the limb. Losing it removes every bone below it too. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Limb")
	FName Bone;

	/** The limb this one hangs from. Empty for limbs attached to the torso. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Limb")
	FName ParentLimb;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Limb", meta = (ClampMin = "1"))
	float MaxDamage = 60.f;

	/** The creature dies when it loses this limb. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Limb")
	bool bFatal = false;

	/** Rough size, used to place blood and scale chunks. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Limb", meta = (ClampMin = "1", Units = "cm"))
	float Radius = 8.f;

	/** Dropped when the limb is severed. Without one, chunks are used instead. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look")
	TObjectPtr<UStaticMesh> SeveredMesh;

	/** Torn flesh and bone that caps the wound left on the body. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look")
	TObjectPtr<UStaticMesh> StumpMesh;

	/** Placement of the stump, relative to where the limb was attached. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look")
	FTransform StumpOffset;

	/** Optional morph target that swells the limb just before it bursts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look")
	FName SwellMorph;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look", meta = (ClampMin = "0", ClampMax = "16"))
	int32 ChunkCount = 6;
};

/** How one kind of body comes apart. Make one per species. */
UCLASS(BlueprintType)
class ASHESOFETERNITY_API UAOEGoreProfile : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Limb list for the thrall skeleton: head, arms and legs, upper and lower. */
	void SetupHumanoid();

	const FAOELimbDefinition* FindLimb(FName Limb) const;

	/** List parents before their children. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore")
	TArray<FAOELimbDefinition> Limbs;

	/** Meat, bone shards and organs thrown when a limb bursts. Empty uses plain shapes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore")
	TArray<TObjectPtr<UStaticMesh>> ChunkMeshes;

	/** Material used on ChunkMeshes. Empty keeps each mesh's own. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore")
	TObjectPtr<UMaterialInterface> ChunkMaterial;

	/** Blood splashes projected on the ground and walls. Empty uses flat discs. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore")
	TArray<TObjectPtr<UMaterialInterface>> BloodDecals;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore")
	FLinearColor BloodColour = FLinearColor(0.16f, 0.004f, 0.006f);

	/** A limb bursts instead of being cut when one hit exceeds this share of its MaxDamage. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0.1"))
	float BurstThreshold = 1.4f;
};
