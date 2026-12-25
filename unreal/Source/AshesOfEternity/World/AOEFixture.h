#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/AOEInteractable.h"
#include "AOEFixture.generated.h"

class APointLight;
class USphereComponent;
class UStaticMesh;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EAOEFixtureKind : uint8
{
	/** The bucket goes down, fills, and comes up. */
	Well,
	/** The coals brighten and throw sparks, three breaths, and settle. */
	Bellows,
	/** Nothing has been put up yet. */
	Board
};

/**
 * Something in the village that answers when it is used: seen, heard, and back as it was afterwards.
 * Gives nothing and takes nothing. The rest of it, the stones and the posts, belongs to the scenery.
 */
UCLASS()
class ASHESOFETERNITY_API AAOEFixture : public AActor, public IAOEInteractable
{
	GENERATED_BODY()

public:
	AAOEFixture();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	virtual FText GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn) override;

	bool IsBusy() const { return Since >= 0.f; }

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fixture")
	EAOEFixtureKind Kind = EAOEFixtureKind::Board;

	/** The bucket. The actor stands where its rope leaves the drum. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fixture")
	TObjectPtr<UStaticMesh> Moving;

	/** How far down the bucket hangs at rest, and at the water. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fixture", meta = (Units = "cm"))
	float Rest = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fixture", meta = (Units = "cm"))
	float Deep = 62.f;

	/** Where the coals are, seen from here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fixture")
	FVector Coals = FVector::ZeroVector;

private:
	void Well(float Before);
	void Bellows(float Before, float DeltaTime);

	UPROPERTY(VisibleAnywhere, Category = "Fixture")
	TObjectPtr<USphereComponent> Reach;

	UPROPERTY(VisibleAnywhere, Category = "Fixture")
	TObjectPtr<UStaticMeshComponent> Piece;

	UPROPERTY(VisibleAnywhere, Category = "Fixture")
	TObjectPtr<UStaticMeshComponent> Rope;

	TWeakObjectPtr<APointLight> Fire;
	float FireBase = 0.f;
	/** Seconds since it was used; below zero at rest. */
	float Since = -1.f;
	float Blown = 0.f;
	float SparkDebt = 0.f;
};
