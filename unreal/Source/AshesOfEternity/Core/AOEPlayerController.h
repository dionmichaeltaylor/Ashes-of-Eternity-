#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "AOEPlayerController.generated.h"

class UAOEInputConfig;
class UAOEProgressionComponent;

/** Owns input configuration and actions that do not belong to a body, such as saving. */
UCLASS()
class ASHESOFETERNITY_API AAOEPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	/** The assigned config, or the code-built default when none is assigned. */
	UAOEInputConfig* GetInputConfig();

	/** The character screen, open or shut. */
	void ToggleMenu();
	void OpenShop();

	/** Shows the title over the world and plays its music. Any button begins. */
	void ShowTitle(FName MusicAfterwards);
	/** What is heard while nothing else asks for music. */
	void PlayLevelMusic();
	void SetLevelMusic(FName Music) { AfterTitle = Music; }

	/** Does nothing, on purpose: no input may ever turn the camera. */
	virtual void UpdateRotation(float DeltaTime) override {}

	/** Notes whether a pad or the keyboard was touched last, so the screen names the right buttons. */
	virtual bool InputKey(const FInputKeyEventArgs& Params) override;
	bool IsUsingPad() const { return bUsingPad; }

	/** Where the cursor is, in pixels. False when it is outside the window or there is none. */
	bool GetCursor(FVector2D& OutPixels) const;
	/** A film plays itself, so it brings its own cursor. */
	TOptional<FVector2D> ScriptedCursor;

protected:
	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;
	virtual void PlayerTick(float DeltaTime) override;

	/** Optional. Leave empty to use the built-in bindings. */
	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TObjectPtr<UAOEInputConfig> InputConfig;

private:
	void DismissTitle();
	void Escape();
	FName AfterTitle;
	bool bUsingPad = false;

	void QuickSave();
	void QuickLoad();

	void MenuLeft() { MoveMenu(-1, 0); }
	void MenuRight() { MoveMenu(1, 0); }
	void MenuUp() { MoveMenu(0, -1); }
	/** With the menu closed, it puts away the line for new players. */
	void MenuDown();
	void MenuConfirm();
	void MoveMenu(int32 PageStep, int32 RowStep);
	UAOEProgressionComponent* GetProgression() const;
};
