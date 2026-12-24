#pragma once

#include "CoreMinimal.h"
#include "Characters/Corruption/AOECorruptionComponent.h"
#include "Combat/Gore/AOEGoreProfile.h"
#include "Engine/TimerHandle.h"
#include "GameFramework/Actor.h"
#include "Interaction/AOEInteractable.h"
#include "World/AOEWorldStateTypes.h"
#include "AOETestActors.generated.h"

class UAOEDismembermentComponent;
class UAOEPersistentObjectComponent;
class UInstancedStaticMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** A wall that can be broken and rebuilt. Proves that changes survive save and load. */
UCLASS()
class ASHESOFETERNITY_API AAOETestWall : public AActor, public IAOEInteractable
{
	GENERATED_BODY()

public:
	AAOETestWall();

	virtual void PostInitializeComponents() override;
	virtual FText GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn) override;

	UPROPERTY(VisibleAnywhere, Category = "Test")
	TObjectPtr<UAOEPersistentObjectComponent> Persistence;

protected:
	UPROPERTY(VisibleAnywhere, Category = "Test")
	TObjectPtr<UStaticMeshComponent> Mesh;

private:
	UFUNCTION()
	void HandleStateApplied(const FAOEObjectRecord& Record);
};

/** Raises the region's corruption one step per use, then cleanses it. */
UCLASS()
class ASHESOFETERNITY_API AAOETestBlightAltar : public AActor, public IAOEInteractable
{
	GENERATED_BODY()

public:
	AAOETestBlightAltar();

	virtual FText GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn) override;

protected:
	UPROPERTY(VisibleAnywhere, Category = "Test")
	TObjectPtr<UStaticMeshComponent> Mesh;
};

/** A blocked-out creature that sprouts spikes, standing in for real mutated art. */
UCLASS()
class ASHESOFETERNITY_API AAOETestCorruptible : public AActor
{
	GENERATED_BODY()

public:
	AAOETestCorruptible();

	/** Call between deferred spawn and finish. */
	void Setup(EAOECorruptionSource Source, int32 Seed);

protected:
	UPROPERTY(VisibleAnywhere, Category = "Test")
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY(VisibleAnywhere, Category = "Test")
	TObjectPtr<UAOECorruptionComponent> Corruption;

	UPROPERTY()
	TObjectPtr<UStaticMesh> SpikeMesh;
};

/**
 * A blocked-out body that comes apart. Each use bursts or cuts the limb the player is looking at.
 * Killing it gives experience, so it also tests levelling. It rebuilds itself after a few seconds.
 */
UCLASS()
class ASHESOFETERNITY_API AAOETestGoreDummy : public AActor, public IAOEInteractable
{
	GENERATED_BODY()

public:
	AAOETestGoreDummy();

	virtual FText GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Test")
	TObjectPtr<UStaticMeshComponent> Torso;

	UPROPERTY(VisibleAnywhere, Category = "Test")
	TObjectPtr<UAOEDismembermentComponent> Dismemberment;

private:
	UFUNCTION()
	void HandleLimbLost(FName Limb, EAOELimbFate Fate, bool bFatal);

	void Rebuild();

	TWeakObjectPtr<APawn> LastAttacker;
	FTimerHandle RebuildTimer;
	int32 HitCount = 0;
	bool bDead = false;
};

/** Builds a grey-box course: open floor, stairs, ramp, low corridor and the test objects. */
UCLASS()
class ASHESOFETERNITY_API AAOETestArena : public AActor
{
	GENERATED_BODY()

public:
	AAOETestArena();

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Test")
	TObjectPtr<UInstancedStaticMeshComponent> Blocks;

private:
	/** Centre and size in centimetres. */
	void AddBlock(const FVector& Centre, const FVector& Size, const FRotator& Rotation = FRotator::ZeroRotator);
};
