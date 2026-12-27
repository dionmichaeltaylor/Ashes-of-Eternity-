#pragma once

#include "CoreMinimal.h"
#include "Core/AOEGameSettings.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOEGoreSubsystem.generated.h"

class UAOEGoreProfile;
class UMaterialInterface;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * Turns a blow into blood, and decides how much of it there may be.
 *
 * Three things happen at once. The part you see for a quarter of a second is a filmed splash of liquid,
 * lit by the scene, and a few loose drops: both are particles and cost no collision tests. The part that
 * stays is two or three unseen clots, each of which flies, finds what it lands on and leaves one mark
 * there. One mark is a picture of a hundred drops, so a large fight needs a few dozen of them, not thousands.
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

	/**
	 * A blow that breaks the skin. Direction is the way the blood leaves. Force is 0 for a scratch and 1
	 * for a killing blow. With blood turned off it raises dust instead.
	 */
	void Wound(const UAOEGoreProfile* Profile, const FVector& Location, const FVector& Direction, float Force, bool bSeared = false);

	/** Blood that pumps from a wound in weakening beats, following Source as it moves. */
	void StartBleeding(const UAOEGoreProfile* Profile, USceneComponent* Source, FName Socket, const FVector& LocalDirection, float Seconds);

	/** Spreads from under a body that has stopped moving. */
	void Pool(const FVector& Location, float Size);

	void ThrowChunks(const UAOEGoreProfile* Profile, const FVector& Location, const FVector& Direction, int32 Count, float Size, float Speed);

	/** Drops one whole limb as a physics object. */
	void ThrowLimb(UStaticMesh* Mesh, UMaterialInterface* Material, const FTransform& Transform, const FVector& Velocity);

	/** The wound left on a body where a limb was, for creatures that bring none of their own. */
	UStaticMesh* GetStump();

	/** Keeps the number of bodies lying about under control: the oldest sinks away first. */
	void LayDown(AActor* Body);

	/** The dead and what came off them are carried away at once. For a moment nobody is looking. The stains on the ground stay. */
	void ClearAway();

private:
	struct FClot
	{
		FVector Location;
		FVector Velocity;
		float Size = 20.f;
		float Age = 0.f;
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
	void ThrowClot(const FVector& Location, const FVector& Velocity, float Size);
	void Land(const FClot& Clot, const struct FHitResult& Hit);
	void TickClots(float DeltaTime);
	void TickBleeds(float DeltaTime);
	void TickChunks(float DeltaTime);
	UStaticMeshComponent* TakeChunk();

	/** Holds every pooled component. */
	UPROPERTY(Transient)
	TObjectPtr<AActor> Stage;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMesh>> Remains;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> Stump;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Chunks;

	TArray<float> ChunkAges;
	TArray<FClot> Clots;
	TArray<FBleed> Bleeds;
	TArray<TWeakObjectPtr<AActor>> Bodies;
	int32 NextChunk = 0;
	EAOEGoreLevel LastLevel = EAOEGoreLevel::Full;
	FRandomStream Random = FRandomStream(1847);
};
