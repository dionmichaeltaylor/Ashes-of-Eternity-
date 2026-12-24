#include "Core/AOEGameMode.h"

#include "Characters/AOECharacter.h"
#include "Core/AOEPlayerController.h"
#include "UI/AOEHUD.h"

AAOEGameMode::AAOEGameMode()
{
	DefaultPawnClass = AAOECharacter::StaticClass();
	PlayerControllerClass = AAOEPlayerController::StaticClass();
	HUDClass = AAOEHUD::StaticClass();
}
