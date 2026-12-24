#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Info.h"
#include "AOELevelMood.generated.h"

/** One per level: what is heard there, and whether the game opens on its title here. */
UCLASS()
class ASHESOFETERNITY_API AAOELevelMood : public AInfo
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mood")
	FName Music;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mood")
	FName Ambience;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mood")
	bool bOpensOnTitle = false;

protected:
	virtual void BeginPlay() override;

private:
	void Begin();
};
