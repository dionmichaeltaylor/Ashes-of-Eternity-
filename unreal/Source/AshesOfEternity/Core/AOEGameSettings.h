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

	/** The short lines for a first-time player. Turning them on again starts them from the beginning. */
	UFUNCTION(BlueprintPure, Category = "Settings")
	bool IsGuidanceShown() const { return bGuidance; }

	UFUNCTION(BlueprintCallable, Category = "Settings")
	void SetGuidanceShown(bool bShown);

	/** Kept with the settings, not with a saved game: it is the player who learned it, not the character. */
	bool HasLearned(int32 Lesson) const { return (Learned & (1 << Lesson)) != 0; }
	void SetLearned(int32 Lesson);

	/** Spells light the scene up less, and let it go more slowly. */
	UFUNCTION(BlueprintPure, Category = "Settings")
	bool IsFlashReduced() const { return bReducedFlash; }

	UFUNCTION(BlueprintCallable, Category = "Settings")
	void SetFlashReduced(bool bReduced);

	/** What is said in a film is written under it too. */
	UFUNCTION(BlueprintPure, Category = "Settings")
	bool AreCaptionsShown() const { return bCaptions; }

	UFUNCTION(BlueprintCallable, Category = "Settings")
	void SetCaptionsShown(bool bShown);

	/** The whole screen, without a frame, or a window of 1920 by 1080. */
	bool FillsScreen() const { return GetFullscreenMode() != EWindowMode::Windowed; }
	void SetFillsScreen(bool bFill);

private:
	UPROPERTY(Config)
	bool bCaptions = true;

	UPROPERTY(Config)
	bool bReducedFlash = false;

	UPROPERTY(Config)
	bool bGuidance = true;

	UPROPERTY(Config)
	int32 Learned = 0;

	UPROPERTY(Config)
	int32 GoreLevel = 2;
};
