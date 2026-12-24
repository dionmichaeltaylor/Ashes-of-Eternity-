#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOEGoreSubsystem.generated.h"

class UAOEGoreProfile;
class UDecalComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** What the player allows on screen. Set with the console variable AOE.Gore. */
enum class EAOEGoreLevel : uint8
{
	/** Limbs still come off, with no blood or chunks. */
	Off,
	/** Less blood, fewer chunks. */
	Reduced,
	Full
};

/**
 * Owns all blood and body parts in the world, so the cost is capped however many enemies die at once.
 *
 * Blood drops are simple moving points drawn in one batch. Chunks are pooled physics objects.
 * When a pool is full the oldest item is reused, so a fight can never add unlimited work.
 */
UCLASS()
class ASHESOFETERNITY_API UAOEGoreSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static EAOEGoreLevel GetGoreLevel();

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual void Deinitialize() override;

	/** Throws drops in a cone. Speed is in cm/s. */
	void SprayBlood(const UAOEGoreProfile* Profile, const FVector& Location, const FVector& Direction, int32 DropCount, float Speed, float ConeDegrees);

	/** Blood that pumps from a wound in weakening beats, following Source as it moves. */
	void StartBleeding(const UAOEGoreProfile* Profile, USceneComponent* Source, FName Socket, const FVector& LocalDirection, float Seconds);

	void ThrowChunks(const UAOEGoreProfile* Profile, const FVector& Location, const FVector& Direction, int32 Count, float Size, float Speed);

	/** Drops one whole limb as a physics object. */
	void ThrowLimb(UStaticMesh* Mesh, UMaterialInterface* Material, const FTransform& Transform, const FVector& Velocity);

private:
	struct FDrop
	{
		FVector Location;
		FVector Velocity;
		float Size = 1.f;
		float Age = 0.f;
	};

	struct FSplat
	{
		FTransform Transform;
		/** 0 to 1. Splats spread out instead of appearing in one frame. */
		float Growth = 0.f;
	};

	struct FBleed
	{
		TWeakObjectPtr<USceneComponent> Source;
		TWeakObjectPtr<const UAOEGoreProfile> Profile;
		FName Socket;
		FVector LocalDirection;
		float Duration = 0.f;
		float Age = 0.f;
		float NextBeat = 0.f;
	};

	bool EnsureStage();
	void AddSplat(const FVector& Location, const FVector& Normal, float Size);
	void TickDrops(float DeltaTime);
	void TickSplats(float DeltaTime);
	void TickBleeds(float DeltaTime);
	UStaticMeshComponent* TakeChunk();

	/** Holds every pooled component. */
	UPROPERTY(Transient)
	TObjectPtr<AActor> Stage;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> DropMesh;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> SplatMesh;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> BloodMaterial;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> FallbackChunk;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Chunks;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UDecalComponent>> Decals;

	/** The most recent creature's decals, used for the drops in flight. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInterface>> DecalMaterials;

	TArray<FDrop> Drops;
	TArray<FSplat> Splats;
	TArray<FBleed> Bleeds;
	TArray<FTransform> DropTransforms;
	int32 NextSplat = 0;
	int32 NextChunk = 0;
	int32 NextDecal = 0;
	FRandomStream Random = FRandomStream(1847);
};
