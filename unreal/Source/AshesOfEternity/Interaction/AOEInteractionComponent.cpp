#include "Interaction/AOEInteractionComponent.h"

#include "Characters/AOEPerspectiveComponent.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Engine/HitResult.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/AOEInteractable.h"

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

	// Seen from above there is no crosshair: whatever is closest within reach.
	const UAOEPerspectiveComponent* View = Pawn->FindComponentByClass<UAOEPerspectiveComponent>();
	if (View && View->GetPerspective() == EAOEPerspective::Isometric)
	{
		TArray<FOverlapResult> Around;
		GetWorld()->OverlapMultiByObjectType(Around, Pawn->GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects), FCollisionShape::MakeSphere(Reach), FCollisionQueryParams(SCENE_QUERY_STAT(AOENearest), false, Pawn));
		AActor* Closest = nullptr;
		double Best = TNumericLimits<double>::Max();
		for (const FOverlapResult& Overlap : Around)
		{
			AActor* Actor = Overlap.GetActor();
			const double Away = Actor ? FVector::DistSquared2D(Actor->GetActorLocation(), Pawn->GetActorLocation()) : 0.0;
			if (Actor && Away < Best && Actor->Implements<UAOEInteractable>())
			{
				Best = Away;
				Closest = Actor;
			}
		}
		return Closest;
	}

	FVector ViewLocation;
	FRotator ViewRotation;
	Controller->GetPlayerViewPoint(ViewLocation, ViewRotation);

	// Extend the trace by the camera's distance from the body, then check real reach on the hit.
	const FVector PawnLocation = Pawn->GetActorLocation();
	const double TraceLength = Reach + FVector::Dist(ViewLocation, PawnLocation);
	const FVector End = ViewLocation + ViewRotation.Vector() * TraceLength;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEInteraction), false, Pawn);
	FHitResult Hit;
	if (!GetWorld()->SweepSingleByChannel(Hit, ViewLocation, End, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(TraceRadius), Params))
	{
		return nullptr;
	}

	AActor* HitActor = Hit.GetActor();
	const bool bInReach = FVector::Dist(Hit.ImpactPoint, PawnLocation) <= Reach;
	return (HitActor && bInReach && HitActor->Implements<UAOEInteractable>()) ? HitActor : nullptr;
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
