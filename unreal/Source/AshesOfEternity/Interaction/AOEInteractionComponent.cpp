#include "Interaction/AOEInteractionComponent.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Engine/OverlapResult.h"
#include "Enemies/AOEEnemy.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/AOEInteractable.h"
#include "World/AOEFixture.h"

UAOEInteractionComponent::UAOEInteractionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickInterval = 0.05f; // 20 Hz is plenty for a prompt.
}

void UAOEInteractionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	FocusedActor = FindFocus();
}

AActor* UAOEInteractionComponent::FindFocus() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const APlayerController* Controller = Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	if (!Controller)
	{
		return nullptr;
	}

	// No crosshair in this game: whatever is closest within reach and has something to offer, and what he faces counts as closer than what is beside him.
	// At the counter the well is nearer than the merchant behind it. The rest must not stand in its way.
	TArray<FOverlapResult> Around;
	GetWorld()->OverlapMultiByObjectType(Around, Pawn->GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects), FCollisionShape::MakeSphere(Reach), FCollisionQueryParams(SCENE_QUERY_STAT(AOENearest), false, Pawn));
	// Nobody reads a notice board with claws at his back. What lies on the ground can still be picked up.
	bool bFight = false;
	for (TActorIterator<AAOEEnemy> It(GetWorld()); It && !bFight; ++It)
	{
		bFight = It->IsFighting() && FVector::DistSquared2D(It->GetActorLocation(), Pawn->GetActorLocation()) < FMath::Square(1200.0);
	}
	AActor* Closest = nullptr;
	double Best = TNumericLimits<double>::Max();
	for (const FOverlapResult& Overlap : Around)
	{
		AActor* Actor = Overlap.GetActor();
		const FVector To = Actor ? Actor->GetActorLocation() - Pawn->GetActorLocation() : FVector::ZeroVector;
		const double Away = To.Size2D() * (1.35 - 0.65 * FVector::DotProduct(To.GetSafeNormal2D(), Pawn->GetActorForwardVector()));
		if (Actor && Away < Best && !(bFight && Actor->IsA<AAOEFixture>()) && Actor->Implements<UAOEInteractable>() && !IAOEInteractable::Execute_GetInteractionPrompt(Actor, Pawn).IsEmpty())
		{
			Best = Away;
			Closest = Actor;
		}
	}
	return Closest;
}

FText UAOEInteractionComponent::GetFocusedPrompt() const
{
	const AActor* Actor = FocusedActor.Get();
	return Actor ? IAOEInteractable::Execute_GetInteractionPrompt(Actor, Cast<APawn>(GetOwner())) : FText::GetEmpty();
}

bool UAOEInteractionComponent::TryInteract()
{
	// Look again now: the cached focus can be one tick interval old.
	FocusedActor = FindFocus();
	AActor* Actor = FocusedActor.Get();
	if (!Actor || GetFocusedPrompt().IsEmpty())
	{
		return false;
	}
	IAOEInteractable::Execute_Interact(Actor, Cast<APawn>(GetOwner()));
	return true;
}
