#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AOEInteractionComponent.generated.h"

/** Finds the interactable under the crosshair. Behaves the same in both camera perspectives. */
UCLASS(ClassGroup = (AOE), meta = (BlueprintSpawnableComponent))
class ASHESOFETERNITY_API UAOEInteractionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAOEInteractionComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Uses the focused object. Returns false when nothing is in focus. */
	UFUNCTION(BlueprintCallable, Category = "Interaction")
	bool TryInteract();

	UFUNCTION(BlueprintPure, Category = "Interaction")
	FText GetFocusedPrompt() const;

protected:
	/** Reach measured from the character, not the camera, so third person gains no advantage. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Interaction", meta = (ClampMin = "0", Units = "cm"))
	float Reach = 250.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Interaction", meta = (ClampMin = "0", Units = "cm"))
	float TraceRadius = 12.f;

private:
	AActor* FindFocus() const;

	TWeakObjectPtr<AActor> FocusedActor;
};
