#include "Testing/AOEKeysTest.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Characters/AOECharacter.h"
#include "Core/AOEGameSettings.h"
#include "Core/AOEPlayerController.h"
#include "Core/AshesOfEternity.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Progression/AOEProgressionComponent.h"
#include "SaveSystem/AOESaveSubsystem.h"
#include "UI/AOEHUD.h"
#include "Weapons/AOEStaffComponent.h"

bool UAOEKeysTest::ShouldCreateSubsystem(UObject* Outer) const
{
	return FParse::Param(FCommandLine::Get(), TEXT("AOEKeysTest")) && Super::ShouldCreateSubsystem(Outer);
}

TStatId UAOEKeysTest::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAOEKeysTest, STATGROUP_Tickables);
}

void UAOEKeysTest::Write() const
{
	FFileHelper::SaveStringToFile(Report, *(FPaths::ProjectSavedDir() / TEXT("Film/keys.csv")));
}

void UAOEKeysTest::Deinitialize()
{
	if (Step > 0)
	{
		Write();
		// The test has learned what a new player is told. He shall be told it again. Done last: what he has just done would be learned at once.
		if (UAOEGameSettings* Settings = UAOEGameSettings::Get())
		{
			Settings->SetGuidanceShown(true);
		}
	}
	Super::Deinitialize();
}

void UAOEKeysTest::Press(const FKey& Key)
{
	const uint32* KeyCode = nullptr;
	const uint32* CharCode = nullptr;
	FInputKeyManager::Get().GetCodesFromKey(Key, KeyCode, CharCode);
	const FKeyEvent Event(Key, FModifierKeysState(), 0, false, CharCode ? *CharCode : 0, KeyCode ? *KeyCode : 0);
	FSlateApplication::Get().ProcessKeyDownEvent(Event);
	Held = Key;
	HeldUntil = FPlatformTime::Seconds() + 0.09;
}

void UAOEKeysTest::Release()
{
	const uint32* KeyCode = nullptr;
	const uint32* CharCode = nullptr;
	FInputKeyManager::Get().GetCodesFromKey(Held, KeyCode, CharCode);
	const FKeyEvent Event(Held, FModifierKeysState(), 0, false, CharCode ? *CharCode : 0, KeyCode ? *KeyCode : 0);
	FSlateApplication::Get().ProcessKeyUpEvent(Event);
	Held = FKey();
}

void UAOEKeysTest::Next(const TCHAR* What, bool bRight)
{
	const double Now = FPlatformTime::Seconds();
	Report += FString::Printf(TEXT("%.1f,%s,%s\n"), Now - Began, What, bRight ? TEXT("right") : TEXT("WRONG"));
	UE_LOG(LogAOE, Display, TEXT("Keys: %s: %s"), What, bRight ? TEXT("right") : TEXT("WRONG"));
	Write();
	++Step;
	Since = Now;
	LastTap = 0.0;
	bPressed = false;
}

void UAOEKeysTest::Expect(const TCHAR* What, bool bNow, double Within)
{
	if (bNow || FPlatformTime::Seconds() - Since > Within)
	{
		Next(What, bNow);
	}
}

void UAOEKeysTest::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	AAOEPlayerController* Player = Cast<AAOEPlayerController>(GetWorld()->GetFirstPlayerController());
	AAOEHUD* HUD = Player ? Player->GetHUD<AAOEHUD>() : nullptr;
	AAOECharacter* Hero = Player ? Cast<AAOECharacter>(Player->GetPawn()) : nullptr;
	UAOEGameSettings* Settings = UAOEGameSettings::Get();
	UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this);
	if (!HUD || !Hero || !Settings || !Audio)
	{
		return;
	}
	const double Now = FPlatformTime::Seconds();
	if (Began <= 0.0)
	{
		Began = Since = Now;
	}
	if (Held.IsValid())
	{
		if (Now > HeldUntil)
		{
			Release();
		}
		return;
	}
	const double Passed = Now - Since;
	// One press, a moment after the step begins.
	const auto Once = [this, Passed](const FKey& Key, double After)
	{
		if (!bPressed && Passed > After)
		{
			bPressed = true;
			Press(Key);
		}
	};
	// Pressed again and again until it has done its work.
	const auto Tap = [this, Now](const FKey& Key, double Every)
	{
		if (Now - LastTap > Every)
		{
			LastTap = Now;
			Press(Key);
		}
	};
	switch (Step)
	{
	case 0: Expect(TEXT("The title is shown"), HUD->IsTitleShown(), 40.0); break;
	case 1: Once(EKeys::SpaceBar, 3.0); Expect(TEXT("Any key: the title goes"), !HUD->IsTitleShown(), 8.0); break;
	case 2: Expect(TEXT("The film begins"), HUD->IsFilmShown(), 10.0); break;
	case 3: Once(EKeys::SpaceBar, 5.0); if (Passed > 6.0) { Next(TEXT("Space once: the film goes on and says how to skip"), HUD->IsFilmShown()); } break;
	case 4: Once(EKeys::SpaceBar, 0.1); Expect(TEXT("Space again: the film ends"), !HUD->IsFilmShown(), 6.0); break;
	case 5: Expect(TEXT("He wakes and is asked who he was, with the music of the place"), HUD->GetMenu().IsOpen() && Audio->GetMusicName() != TEXT("prologue") && Audio->GetMusicName() != TEXT("menu"), 40.0); break;
	case 6: Once(EKeys::Down, 1.0); if (Passed > 1.5) { Next(TEXT("Down: the second class"), HUD->GetMenu().GetSelectedRow() == 1); } break;
	case 7: Once(EKeys::Enter, 0.3); Expect(TEXT("Enter: chosen, and the menu closes"), !HUD->GetMenu().IsOpen() && !Hero->GetProgression()->GetRecord().ClassId.IsNone(), 6.0); break;
	case 8: Tap(EKeys::E, 0.8); Expect(TEXT("E: he takes up his weapon"), Hero->GetStaff()->GetWeapon() != EAOEWeaponKind::None, 20.0); break;
	case 9:
		if (!bPressed && Passed > 1.5)
		{
			bPressed = true;
			From = Hero->GetActorLocation();
			Press(EKeys::W);
			HeldUntil = Now + 1.2;
		}
		else if (bPressed)
		{
			Next(TEXT("W for a second: he walks"), FVector::Dist2D(From, Hero->GetActorLocation()) > 120.0);
		}
		break;
	case 10:
		if (!bPressed && Passed > 0.6)
		{
			bPressed = true;
			Press(EKeys::LeftMouseButton);
		}
		Expect(TEXT("Left mouse button: he attacks"), Hero->GetStaff()->IsCasting() || Hero->GetStaff()->IsCharging(), 3.0);
		break;
	case 11: Once(EKeys::Escape, 1.5); Expect(TEXT("Escape: the options open"), HUD->GetMenu().IsOpen(), 5.0); break;
	case 12:
	case 13:
	case 14:
	case 15:
	case 16: Once(EKeys::Down, 0.12); if (Passed > 0.35) { ++Step; Since = Now; bPressed = false; bKept = Settings->AreCaptionsShown(); } break;
	case 17: Once(EKeys::Enter, 0.3); Expect(TEXT("Enter on captions: changed"), Settings->AreCaptionsShown() != bKept, 3.0); break;
	case 18: Once(EKeys::Enter, 0.3); Expect(TEXT("Enter again: as it was"), Settings->AreCaptionsShown() == bKept, 3.0); break;
	case 19:
	case 20: Once(EKeys::Down, 0.12); if (Passed > 0.35) { ++Step; Since = Now; bPressed = false; Loudness = Audio->GetMusicVolume(); } break;
	case 21:
		Once(EKeys::Enter, 0.3);
		if (Passed > 0.8)
		{
			const bool bChanged = !FMath::IsNearlyEqual(Audio->GetMusicVolume(), Loudness);
			Audio->SetMusicVolume(Loudness);
			Next(TEXT("Enter on music: quieter"), bChanged);
		}
		break;
	case 22: Once(EKeys::Escape, 0.3); Expect(TEXT("Escape: the menu closes"), !HUD->GetMenu().IsOpen(), 4.0); break;
	case 23: Once(EKeys::K, 0.5); Expect(TEXT("K: the character page opens"), HUD->GetMenu().IsOpen(), 4.0); break;
	case 24: Once(EKeys::K, 0.5); Expect(TEXT("K: and closes"), !HUD->GetMenu().IsOpen(), 4.0); break;
	case 25:
		if (!bPressed && Passed > 0.5)
		{
			bPressed = true;
			UGameplayStatics::DeleteGameInSlot(UAOESaveSubsystem::QuickSaveSlot, 0);
			From = Hero->GetActorLocation();
			Press(EKeys::F6);
		}
		Expect(TEXT("F6: saved"), bPressed && UGameplayStatics::DoesSaveGameExist(UAOESaveSubsystem::QuickSaveSlot, 0), 5.0);
		break;
	case 26:
		if (!bPressed && Passed > 0.5)
		{
			bPressed = true;
			Press(EKeys::S);
			HeldUntil = Now + 1.2;
		}
		else if (bPressed && Passed > 2.2)
		{
			Next(TEXT("S for a second: he walks back"), FVector::Dist2D(From, Hero->GetActorLocation()) > 100.0);
		}
		break;
	case 27: Once(EKeys::F7, 0.2); if (Passed > 1.5) { Next(TEXT("F7: he stands where he saved"), FVector::Dist2D(From, Hero->GetActorLocation()) < 60.0); } break;
	case 28: Once(EKeys::Escape, 0.5); if (HUD->GetMenu().IsOpen()) { ++Step; Since = Now; bPressed = false; } break;
	case 29: Once(EKeys::Up, 0.3); if (Passed > 0.7) { ++Step; Since = Now; bPressed = false; } break;
	case 30: Once(EKeys::Enter, 0.3); if (Passed > 1.2) { Next(TEXT("Enter on leaving: it asks once more"), HUD->GetMenu().IsOpen()); } break;
	case 31:
		if (!bPressed)
		{
			// Nobody shall load a test by pressing F7. If this is the last line, it left.
			UGameplayStatics::DeleteGameInSlot(UAOESaveSubsystem::QuickSaveSlot, 0);
			Report += FString::Printf(TEXT("%.1f,Enter again: the game closes,right if nothing follows\n"), Now - Began);
			Write();
		}
		Once(EKeys::Enter, 0.0);
		if (Passed > 6.0)
		{
			Next(TEXT("It is still running"), false);
			FPlatformMisc::RequestExit(false);
		}
		break;
	default: break;
	}
}
