#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "AOEInteractable.generated.h"

class APawn;

UINTERFACE(BlueprintType)
class ASHESOFETERNITY_API UAOEInteractable : public UInterface
{
	GENERATED_BODY()
};

/** Anything the player can look at and use. Works from C++ and Blueprint. */
class ASHESOFETERNITY_API IAOEInteractable
{
	GENERATED_BODY()

public:
	/** Text shown to the player. Return empty text to hide the prompt and block interaction. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Interaction")
	FText GetInteractionPrompt(const APawn* InstigatorPawn) const;

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Interaction")
	void Interact(APawn* InstigatorPawn);
};
