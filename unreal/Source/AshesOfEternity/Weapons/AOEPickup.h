#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/AOEInteractable.h"
#include "Weapons/AOEWeaponKind.h"
#include "AOEPickup.generated.h"

class USphereComponent;
class UStaticMeshComponent;

/** A weapon lying on the ground. Only the one his class fights with can be taken, and only while his hands are empty. */
UCLASS()
class ASHESOFETERNITY_API AAOEPickup : public AActor, public IAOEInteractable
{
	GENERATED_BODY()

public:
	AAOEPickup();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	virtual FText GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pickup")
	EAOEWeaponKind Weapon = EAOEWeaponKind::Sword;

private:
	bool IsHis(const APawn* Pawn) const;

	UPROPERTY(VisibleAnywhere, Category = "Pickup")
	TObjectPtr<USphereComponent> Reach;

	UPROPERTY(VisibleAnywhere, Category = "Pickup")
	TObjectPtr<UStaticMeshComponent> Piece;

	float Glint = 0.f;
};
