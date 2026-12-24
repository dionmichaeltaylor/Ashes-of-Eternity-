#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameUserSettings.h"
#include "AOEGameSettings.generated.h"

/** What the player allows on screen. */
UENUM(BlueprintType)
enum class EAOEGoreLevel : uint8
{
	/** No blood, no wounds, no lost limbs. A blow raises dust instead, so it can still be read. */
	Off,
	/** About a third of the blood, gone sooner. Limbs are cut but never burst. */
	Reduced,
	Full
};

/** Choices kept between games, beside the engine's own screen settings, in GameUserSettings.ini. */
UCLASS()
class ASHESOFETERNITY_API UAOEGameSettings : public UGameUserSettings
{
	GENERATED_BODY()

public:
	static UAOEGameSettings* Get();

	/** The console variable AOE.Gore wins when it is 0, 1 or 2. It is for testing. */
	EAOEGoreLevel GetGoreLevel() const;

	UFUNCTION(BlueprintCallable, Category = "Settings")
	void SetGoreLevel(EAOEGoreLevel Level);

private:
	UPROPERTY(Config)
	int32 GoreLevel = 2;
};
