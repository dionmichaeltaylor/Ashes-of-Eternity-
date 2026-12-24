#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AOEMotionSet.generated.h"

class UAnimSequence;

/**
 * Every recorded movement one skeleton owns, by plain name: Idle, Walk, Run, CastThrust and so on.
 *
 * LoadFolder() finds them by naming convention, so a new enemy needs a folder of animations and no
 * other setup. Make a Data Asset of this type only to choose movements by hand.
 */
UCLASS(BlueprintType)
class ASHESOFETERNITY_API UAOEMotionSet : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Folder such as /Game/Characters/VoidKnight/Anims, prefix such as A_VK_. */
	static UAOEMotionSet* LoadFolder(UObject* Outer, const FString& Folder, const FString& Prefix, TConstArrayView<FName> Names);

	UAnimSequence* Find(FName Name) const;
	bool IsEmpty() const { return Motions.IsEmpty(); }

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Animation")
	TMap<FName, TObjectPtr<UAnimSequence>> Motions;
};
