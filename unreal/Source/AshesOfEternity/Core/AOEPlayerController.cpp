#include "Core/AOEPlayerController.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Characters/AOECharacter.h"
#include "Core/AOEInputConfig.h"
#include "Core/AshesOfEternity.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Progression/AOEProgressionComponent.h"
#include "SaveSystem/AOESaveSubsystem.h"
#include "UI/AOEHUD.h"
#include "World/AOEStory.h"

UAOEInputConfig* AAOEPlayerController::GetInputConfig()
{
	if (!InputConfig)
	{
		InputConfig = UAOEInputConfig::CreateDefault(this);
	}
	return InputConfig;
}

void AAOEPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	const UAOEInputConfig* Config = GetInputConfig();
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		Subsystem->AddMappingContext(Config->MappingContext, 0);
	}

	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(InputComponent);
	if (!Input)
	{
		UE_LOG(LogAOE, Error, TEXT("Enhanced Input is not the default input component. Check Config/DefaultInput.ini."));
		return;
	}
	// Through the plain input component: "any key at all" is not a game action, so Enhanced Input has no word for it.
	InputComponent->BindKey(EKeys::AnyKey, IE_Released, this, &AAOEPlayerController::DismissTitle);
	InputComponent->BindKey(EKeys::Escape, IE_Pressed, this, &AAOEPlayerController::Escape).bExecuteWhenPaused = true;
	Input->BindAction(Config->QuickSave, ETriggerEvent::Started, this, &AAOEPlayerController::QuickSave);
	Input->BindAction(Config->QuickLoad, ETriggerEvent::Started, this, &AAOEPlayerController::QuickLoad);
	Input->BindAction(Config->Menu, ETriggerEvent::Started, this, &AAOEPlayerController::ToggleMenu);
	Input->BindAction(Config->MenuLeft, ETriggerEvent::Started, this, &AAOEPlayerController::MenuLeft);
	Input->BindAction(Config->MenuRight, ETriggerEvent::Started, this, &AAOEPlayerController::MenuRight);
	Input->BindAction(Config->MenuUp, ETriggerEvent::Started, this, &AAOEPlayerController::MenuUp);
	Input->BindAction(Config->MenuDown, ETriggerEvent::Started, this, &AAOEPlayerController::MenuDown);
	Input->BindAction(Config->MenuConfirm, ETriggerEvent::Started, this, &AAOEPlayerController::MenuConfirm);
}

void AAOEPlayerController::ShowTitle(FName MusicAfterwards)
{
	AfterTitle = MusicAfterwards;
	if (AAOEHUD* HUD = GetHUD<AAOEHUD>())
	{
		HUD->SetTitleShown(true);
		SetIgnoreMoveInput(true);
		SetIgnoreLookInput(true);
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayMusic(this, TEXT("menu"), 1.5f);
	}
}

void AAOEPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	const APawn* Hero = GetPawn();
	const AAOEHUD* HUD = GetHUD<AAOEHUD>();
	if (Hero && PlayerCameraManager && !(HUD && HUD->IsFilmShown()))
	{
		// Heard from where he stands. From the camera, eighteen metres up, everything near him was faint and came from the middle.
		const FRotator Look = PlayerCameraManager->GetCameraRotation();
		SetAudioListenerOverride(nullptr, Hero->GetActorLocation() - Look.Vector() * 320.0, Look);
	}
	else
	{
		ClearAudioListenerOverride();
	}
}

void AAOEPlayerController::PlayLevelMusic()
{
	if (UAOEAudioSubsystem* Audio = AfterTitle.IsNone() ? nullptr : UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayMusic(this, AfterTitle, 4.f);
	}
}

void AAOEPlayerController::BeginPlay()
{
	Super::BeginPlay();
	// The mouse is always a cursor over the world. The screen draws its own.
	bShowMouseCursor = true;
	CurrentMouseCursor = EMouseCursor::None;
	FInputModeGameAndUI Mode;
	Mode.SetHideCursorDuringCapture(false);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockInFullscreen);
	SetInputMode(Mode);
}

bool AAOEPlayerController::GetCursor(FVector2D& OutPixels) const
{
	if (ScriptedCursor.IsSet())
	{
		OutPixels = ScriptedCursor.GetValue();
		return true;
	}
	double X = 0.0;
	double Y = 0.0;
	if (!bShowMouseCursor || !GetMousePosition(X, Y))
	{
		return false;
	}
	OutPixels = FVector2D(X, Y);
	return true;
}

bool AAOEPlayerController::InputKey(const FInputKeyEventArgs& Params)
{
	// A stick at rest still sends tiny values, so it has to be pushed before it counts.
	if (!Params.Key.IsAnalog() || FMath::Abs(Params.AmountDepressed) > 0.35f)
	{
		bUsingPad = Params.IsGamepad();
	}
	return Super::InputKey(Params);
}

void AAOEPlayerController::MenuDown()
{
	AAOEHUD* HUD = GetHUD<AAOEHUD>();
	if (HUD && !HUD->GetMenu().IsOpen() && HUD->GetGuidance().Dismiss())
	{
		return;
	}
	MoveMenu(0, 1);
}

void AAOEPlayerController::DismissTitle()
{
	AAOEHUD* HUD = GetHUD<AAOEHUD>();
	if (!HUD || !HUD->IsTitleShown())
	{
		return;
	}
	HUD->SetTitleShown(false);
	SetIgnoreMoveInput(false);
	SetIgnoreLookInput(false);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayMusic(this, AfterTitle, 4.f);
	}
}

UAOEProgressionComponent* AAOEPlayerController::GetProgression() const
{
	const AAOECharacter* Knight = Cast<AAOECharacter>(GetPawn());
	return Knight ? Knight->GetProgression() : nullptr;
}

void AAOEPlayerController::ToggleMenu()
{
	AAOEHUD* HUD = GetHUD<AAOEHUD>();
	const UAOEProgressionComponent* Progression = GetProgression();
	if (!HUD || !Progression || HUD->IsFilmShown())
	{
		return;
	}
	if (HUD->GetShop().IsOpen())
	{
		HUD->GetShop().Close();
		SetPause(false);
		return;
	}
	HUD->GetMenu().Toggle(*Progression);
	// The world freezes while choosing, so reading a perk is never punished.
	SetPause(HUD->GetMenu().IsOpen());
}

void AAOEPlayerController::Escape()
{
	AAOEHUD* HUD = GetHUD<AAOEHUD>();
	const UAOEProgressionComponent* Progression = GetProgression();
	if (!HUD || !Progression || HUD->IsFilmShown() || HUD->IsTitleShown())
	{
		return;
	}
	if (HUD->GetShop().IsOpen() || HUD->GetMenu().IsOpen())
	{
		ToggleMenu();
		return;
	}
	HUD->GetMenu().ToggleOptions(*Progression);
	SetPause(true);
}

void AAOEPlayerController::OpenShop()
{
	AAOEHUD* HUD = GetHUD<AAOEHUD>();
	if (HUD && !HUD->GetMenu().IsOpen())
	{
		HUD->GetShop().Open();
		SetPause(true);
	}
}

void AAOEPlayerController::MoveMenu(int32 PageStep, int32 RowStep)
{
	AAOEHUD* HUD = GetHUD<AAOEHUD>();
	if (HUD && HUD->GetShop().IsOpen())
	{
		if (RowStep != 0)
		{
			HUD->GetShop().MoveRow(RowStep);
		}
		return;
	}
	const UAOEProgressionComponent* Progression = GetProgression();
	if (!HUD || !Progression || !HUD->GetMenu().IsOpen())
	{
		return;
	}
	if (PageStep != 0)
	{
		HUD->GetMenu().MovePage(PageStep);
	}
	if (RowStep != 0)
	{
		HUD->GetMenu().MoveRow(RowStep, *Progression);
	}
}

void AAOEPlayerController::MenuConfirm()
{
	AAOEHUD* HUD = GetHUD<AAOEHUD>();
	if (AAOECharacter* Hero = HUD && HUD->GetShop().IsOpen() ? Cast<AAOECharacter>(GetPawn()) : nullptr)
	{
		HUD->GetShop().Confirm(*Hero);
		return;
	}
	UAOEProgressionComponent* Progression = GetProgression();
	if (HUD && Progression && HUD->GetMenu().IsOpen())
	{
		const bool bNobodyYet = Progression->GetRecord().ClassId.IsNone();
		// Once he has said who he is, there is something to be getting on with.
		if (HUD->GetMenu().Confirm(*Progression) && bNobodyYet && !Progression->GetRecord().ClassId.IsNone())
		{
			ToggleMenu();
		}
		if (HUD->GetMenu().IsLeaving())
		{
			UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
		}
	}
}

void AAOEPlayerController::QuickSave()
{
	if (!AOEStory::Has(this, AOEStory::Awake))
	{
		return; // There is nothing of him to save yet.
	}
	const bool bSaved = GetGameInstance()->GetSubsystem<UAOESaveSubsystem>()->SaveToSlot(UAOESaveSubsystem::QuickSaveSlot);
	if (AAOEHUD* HUD = GetHUD<AAOEHUD>())
	{
		HUD->ShowMessage(bSaved ? TEXT("Game saved") : TEXT("Save failed - see the Output Log"));
	}
}

void AAOEPlayerController::QuickLoad()
{
	const bool bLoaded = GetGameInstance()->GetSubsystem<UAOESaveSubsystem>()->LoadFromSlot(UAOESaveSubsystem::QuickSaveSlot);
	if (AAOEHUD* HUD = GetHUD<AAOEHUD>())
	{
		HUD->ShowMessage(bLoaded ? TEXT("Game loaded") : TEXT("Could not load - see the Output Log"));
	}
}
