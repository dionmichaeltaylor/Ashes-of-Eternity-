#include "Testing/AOEFilmSubsystem.h"

#include "Characters/AOECharacter.h"
#include "Characters/AOEIsometricCamera.h"
#include "Core/AOEInputConfig.h"
#include "Core/AOEPlayerController.h"
#include "Core/AshesOfEternity.h"
#include "Enemies/AOEEnemy.h"
#include "Enemies/AOEEnemyDefinition.h"
#include "Engine/GameViewportClient.h"
#include "Engine/HitResult.h"
#include "Engine/LocalPlayer.h"
#include "Engine/TargetPoint.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputSubsystems.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "ImageUtils.h"
#include "InputAction.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Testing/AOEBenchmarkSubsystem.h"
#include "UnrealClient.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

namespace
{
	constexpr float LongestWalk = 30.f;
	constexpr float FightSeconds = 30.f;
	constexpr float MeasureSeconds = 15.f;
}

bool UAOEFilmSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	return Super::ShouldCreateSubsystem(Outer) && FParse::Param(FCommandLine::Get(), TEXT("AOEFilm"));
}

TStatId UAOEFilmSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAOEFilmSubsystem, STATGROUP_Tickables);
}

FString UAOEFilmSubsystem::Folder() const
{
	return FPaths::ProjectSavedDir() / TEXT("Film");
}

void UAOEFilmSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (InWorld.IsGameWorld())
	{
		Began = FPlatformTime::Seconds();
		PictureHandle = UGameViewportClient::OnScreenshotCaptured().AddUObject(this, &UAOEFilmSubsystem::OnPicture);
	}
}

void UAOEFilmSubsystem::Deinitialize()
{
	UGameViewportClient::OnScreenshotCaptured().Remove(PictureHandle);
	Film.Reset();
	FApp::SetUseFixedTimeStep(false);
	Super::Deinitialize();
}

void UAOEFilmSubsystem::OnPicture(int32 Width, int32 Height, const TArray<FColor>& Pixels)
{
	TArray64<uint8> Packed;
	if (Film && FImageUtils::CompressImage(Packed, TEXT("jpg"), FImageView(Pixels.GetData(), Width, Height), 78))
	{
		Film->Serialize(Packed.GetData(), Packed.Num());
		++Pictures;
	}
}

void UAOEFilmSubsystem::OpenFilm(const TCHAR* Name)
{
	Film = TUniquePtr<FArchive>(IFileManager::Get().CreateFileWriter(*(Folder() / FString::Printf(TEXT("%s.mjpeg"), Name))));
	Pictures = 0;
}

void UAOEFilmSubsystem::Go(EStep NewStep)
{
	Step = NewStep;
	StepTime = 0.f;
}

void UAOEFilmSubsystem::Summon(int32 Count, bool bLarge)
{
	for (int32 Index = 0; Index < Count; ++Index)
	{
		// Out of the dark from further along the lane, in loose rows.
		const FVector At = Arena + FVector(680.0 + 130.0 * (Index / 4), 150.0 * (Index % 4 - 1.5) + 50.0 * (Index / 4 % 2), 0.0);
		FHitResult Floor;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEFilmFloor), true);
		if (!GetWorld()->LineTraceSingleByChannel(Floor, At + FVector(0.0, 0.0, 350.0), At - FVector(0.0, 0.0, 800.0), ECC_Visibility, Params))
		{
			continue;
		}
		const float Size = bLarge ? 1.7f : FMath::FRandRange(0.92f, 1.04f);
		const FTransform Where(FRotator(0.0, 180.0, 0.0), Floor.ImpactPoint + FVector(0.0, 0.0, 94.0 * Size), FVector(Size));
		if (AAOEEnemy* Enemy = GetWorld()->SpawnActorDeferred<AAOEEnemy>(AAOEEnemy::StaticClass(), Where, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn))
		{
			Enemy->Definition = UAOEEnemyDefinition::CreateShade(Enemy, bLarge);
			Enemy->FinishSpawning(Where);
			Enemy->Alert(Knight.Get());
			Crowd.Add(Enemy);
		}
	}
	UE_LOG(LogAOE, Display, TEXT("Film: %d %s stand-ins"), Count, bLarge ? TEXT("large") : TEXT("ordinary"));
}

AAOEEnemy* UAOEFilmSubsystem::Nearest() const
{
	AAOEEnemy* Best = nullptr;
	double Closest = 1500.0;
	for (const TWeakObjectPtr<AAOEEnemy>& Enemy : Crowd)
	{
		const double Away = Enemy.IsValid() && Enemy->IsAlive() ? FVector::Dist(Enemy->GetActorLocation(), Knight->GetActorLocation()) : TNumericLimits<double>::Max();
		if (Away < Closest)
		{
			Closest = Away;
			Best = Enemy.Get();
		}
	}
	return Best;
}

void UAOEFilmSubsystem::Press(const UInputAction* Action, bool bDown)
{
	if (bDown)
	{
		Player->GetLocalPlayer()->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>()->InjectInputForAction(Action, FInputActionValue(true), {}, {});
	}
}

void UAOEFilmSubsystem::Wheel(float Notches)
{
	Player->GetLocalPlayer()->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>()->InjectInputForAction(Player->GetInputConfig()->Zoom, FInputActionValue(Notches), {}, {});
}

void UAOEFilmSubsystem::Walk(const FVector& Direction)
{
	const FVector Local = FRotator(0.0, Knight->GetCamera()->GetGroundYaw(), 0.0).UnrotateVector(Direction);
	Player->GetLocalPlayer()->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>()->InjectInputForAction(Player->GetInputConfig()->Move, FInputActionValue(FVector2D(Local.Y, Local.X)), {}, {});
}

void UAOEFilmSubsystem::PointAt(const FVector& Place, float DeltaTime)
{
	FVector2D Pixels;
	if (Player->ProjectWorldLocationToScreen(Place, Pixels))
	{
		Player->ScriptedCursor = Player->ScriptedCursor.IsSet() ? FMath::Vector2DInterpTo(Player->ScriptedCursor.GetValue(), Pixels, DeltaTime, 11.f) : Pixels;
	}
}

void UAOEFilmSubsystem::Record()
{
	const UAOEIsometricCamera* Camera = Knight->GetCamera();
	const FRotator Look = Camera->GetComponentRotation();
	FVector2D At = FVector2D::ZeroVector;
	int32 Width = 1;
	int32 Height = 1;
	Player->GetViewportSize(Width, Height);
	Player->ProjectWorldLocationToScreen(Knight->GetActorLocation(), At);
	Notes += FString::Printf(TEXT("%d,%.2f,%.2f,%.2f,%.0f,%.0f,%.2f,%.3f,%.3f\n"), static_cast<int32>(Step), StepTime, Look.Yaw, Look.Pitch, Camera->GetZoom(), Camera->GetEncounterRoom(), Camera->GetOpening(), At.X / FMath::Max(Width, 1), At.Y / FMath::Max(Height, 1));
}

void UAOEFilmSubsystem::PlayWalk(float DeltaTime)
{
	const FVector Here = Knight->GetActorLocation();
	const FVector Ahead = Knight->GetActorForwardVector();
	PointAt(Here + Ahead * 420.0, DeltaTime);

	// Leans in to look, then right out, then back to where it was.
	Wheel(StepTime > 1.2f && StepTime < 1.36f ? 1.f : (StepTime > 4.2f && StepTime < 4.42f ? -1.f : (StepTime > 7.0f && StepTime < 7.09f ? 1.f : 0.f)));
	if (StepTime > 1.5f && Stops.IsValidIndex(NextStop))
	{
		if (FVector::Dist2D(Here, Stops[NextStop]) < 75.0)
		{
			++NextStop;
		}
		else
		{
			Walk((Stops[NextStop] - Here).GetSafeNormal2D() * 0.85);
		}
	}
}

void UAOEFilmSubsystem::PlayFight(float DeltaTime)
{
	const UAOEInputConfig* Keys = Player->GetInputConfig();
	const float Time = StepTime;
	if ((Wave == 0 && Time > 0.8f) || (Wave == 1 && Time > 8.f))
	{
		Summon(Wave == 0 ? 5 : 8, false);
		++Wave;
	}
	if (Wave == 2 && Time > 18.f)
	{
		Summon(1, true);
		++Wave;
	}
	const AAOEEnemy* Enemy = Nearest();
	const FVector Here = Knight->GetActorLocation();
	PointAt(Enemy ? Enemy->GetAimPoint() : Here + FVector(500.0, 0.0, 0.0), DeltaTime);

	// Always moving, in a slow uneven ring round the middle of the lane.
	const float Turn = Time * 0.55f;
	const FVector Goal = Arena + FVector(FMath::Cos(Turn) * -230.0, FMath::Sin(Turn * 1.3f) * 170.0, 0.0);
	if (FVector::Dist2D(Here, Goal) > 60.0)
	{
		Walk((Goal - Here).GetSafeNormal2D());
	}
	const float Beat = FMath::Fmod(Time, 6.f);
	const bool bCharge = Beat > 3.9f && Beat < 5.1f;
	Press(Keys->ChargedAttack, bCharge);
	Press(Keys->Attack, Enemy && !bCharge && Time > 1.8f);
	Press(Keys->Dodge, Beat > 2.9f && Beat < 3.0f);
}

void UAOEFilmSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	StepTime += DeltaTime;
	if (Step == EStep::WarmUp)
	{
		bool bBusy = FPlatformTime::Seconds() - Began < 14.0;
#if WITH_EDITOR
		bBusy |= GShaderCompilingManager && GShaderCompilingManager->IsCompiling() && FPlatformTime::Seconds() - Began < 900.0;
#endif
		Player = Cast<AAOEPlayerController>(GetWorld()->GetFirstPlayerController());
		Knight = Player.IsValid() ? Cast<AAOECharacter>(Player->GetPawn()) : nullptr;
		if (bBusy || !Knight.IsValid())
		{
			return;
		}
		Arena = Knight->GetActorLocation();
		for (int32 Index = 0; Index < 32; ++Index)
		{
			for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
			{
				if (It->ActorHasTag(FName(*FString::Printf(TEXT("Film%d"), Index))))
				{
					Stops.Add(It->GetActorLocation());
				}
				else if (Index == 0 && It->ActorHasTag(TEXT("Arena")))
				{
					Arena = It->GetActorLocation();
				}
			}
		}
		Notes = TEXT("step,time,yaw,pitch,zoom,room,opening,player_x,player_y\n");
		FApp::SetFixedDeltaTime(1.0 / 30.0);
		FApp::SetUseFixedTimeStep(true);
		OpenFilm(TEXT("walk"));
		Go(EStep::Walk);
		return;
	}
	if (!Knight.IsValid() || !Player.IsValid())
	{
		return;
	}

	switch (Step)
	{
	case EStep::Walk:
	case EStep::Fight:
		Step == EStep::Walk ? PlayWalk(DeltaTime) : PlayFight(DeltaTime);
		Record();
		FScreenshotRequest::RequestScreenshot(FString(TEXT("film")), false, false);
		if (Step == EStep::Walk && (StepTime > LongestWalk || NextStop >= Stops.Num()))
		{
			UE_LOG(LogAOE, Display, TEXT("Film: walk, %d pictures, reached stop %d of %d"), Pictures, NextStop, Stops.Num());
			OpenFilm(TEXT("fight"));
			Go(EStep::Fight);
		}
		else if (Step == EStep::Fight && StepTime > FightSeconds)
		{
			UE_LOG(LogAOE, Display, TEXT("Film: fight, %d pictures"), Pictures);
			Film.Reset();
			FFileHelper::SaveStringToFile(Notes, *(Folder() / TEXT("camera.csv")));
			FApp::SetUseFixedTimeStep(false);
			for (const TWeakObjectPtr<AAOEEnemy>& Enemy : Crowd)
			{
				if (Enemy.IsValid())
				{
					Enemy->Destroy();
				}
			}
			Summon(12, false);
			GetWorld()->GetSubsystem<UAOEBenchmarkSubsystem>()->Start(MeasureSeconds, TEXT("lane fight, 12 stand-ins"));
			Began = FPlatformTime::Seconds();
			Go(EStep::Measure);
		}
		break;
	case EStep::Measure:
		if (const AAOEEnemy* Enemy = Nearest())
		{
			PointAt(Enemy->GetAimPoint(), DeltaTime);
		}
		Press(Player->GetInputConfig()->Attack, true);
		if (FPlatformTime::Seconds() - Began > MeasureSeconds + 4.0)
		{
			Go(EStep::Done);
			UE_LOG(LogAOE, Display, TEXT("Film: finished"));
			UKismetSystemLibrary::QuitGame(this, Player.Get(), EQuitPreference::Quit, false);
		}
		break;
	default:
		break;
	}
}
