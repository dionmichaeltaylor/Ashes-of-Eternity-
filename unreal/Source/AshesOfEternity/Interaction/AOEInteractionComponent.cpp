#include "Interaction/AOEInteractionComponent.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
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

	// No crosshair in this game: whatever is closest within reach and has something to offer. The rest must not stand in its way.
	TArray<FOverlapResult> Around;
	GetWorld()->OverlapMultiByObjectType(Around, Pawn->GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects), FCollisionShape::MakeSphere(Reach), FCollisionQueryParams(SCENE_QUERY_STAT(AOENearest), false, Pawn));
	AActor* Closest = nullptr;
	double Best = TNumericLimits<double>::Max();
	for (const FOverlapResult& Overlap : Around)
	{
		AActor* Actor = Overlap.GetActor();
		const double Away = Actor ? FVector::DistSquared2D(Actor->GetActorLocation(), Pawn->GetActorLocation()) : 0.0;
		if (Actor && Away < Best && Actor->Implements<UAOEInteractable>() && !IAOEInteractable::Execute_GetInteractionPrompt(Actor, Pawn).IsEmpty())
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
