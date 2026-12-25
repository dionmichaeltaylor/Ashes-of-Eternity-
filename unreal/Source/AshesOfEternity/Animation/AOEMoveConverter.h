#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AOEMoveConverter.generated.h"

class UAnimSequence;

/**
 * Editor only. Puts a movement recorded on Epic's mannequin onto the knight's own skeleton.
 *
 * Every joint keeps the turn it had away from its resting pose, limbs are measured along their own
 * direction, and then the legs are bent so each foot is exactly where the recording had it, scaled to
 * his height. The way he travels stays in the root bone, where AOEMoveLibrary reads it.
 */
UCLASS()
class ASHESOFETERNITY_API UAOEMoveConverter : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Fills Target, an empty sequence on the knight's skeleton. Returns one line describing what was made. */
	UFUNCTION(BlueprintCallable, Category = "AOE|Editor")
	static FString Convert(UAnimSequence* Source, UAnimSequence* Target);
};
