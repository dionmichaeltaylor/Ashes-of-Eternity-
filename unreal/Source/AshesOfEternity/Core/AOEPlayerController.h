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

	/** Shows the title over the world and plays its music. Any button begins. */
	void ShowTitle(FName MusicAfterwards);

	/** On: the mouse moves a cursor over the world. Off: it turns the camera. */
	void SetCursorAim(bool bOn);
	/** Where the cursor is, in pixels. False when it is outside the window or there is none. */
	bool GetCursor(FVector2D& OutPixels) const;
	/** The camera comparison plays itself, so it brings its own cursor. */
	TOptional<FVector2D> ScriptedCursor;

protected:
	virtual void SetupInputComponent() override;

	/** Optional. Leave empty to use the built-in bindings. */
	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TObjectPtr<UAOEInputConfig> InputConfig;

private:
	void DismissTitle();
	FName AfterTitle;

	void QuickSave();
	void QuickLoad();

	void ToggleMenu();
	void MenuLeft() { MoveMenu(-1, 0); }
	void MenuRight() { MoveMenu(1, 0); }
	void MenuUp() { MoveMenu(0, -1); }
	void MenuDown() { MoveMenu(0, 1); }
	void MenuConfirm();
	void MoveMenu(int32 PageStep, int32 RowStep);
	UAOEProgressionComponent* GetProgression() const;
};
