#include "Testing/AOECompareSubsystem.h"

#include "Characters/AOECharacter.h"
#include "Characters/AOEPerspectiveComponent.h"
#include "Core/AOEInputConfig.h"
#include "Core/AOEPlayerController.h"
#include "Core/AshesOfEternity.h"
#include "Enemies/AOEEnemy.h"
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
#include "Misc/Paths.h"
#include "Testing/AOEBenchmarkSubsystem.h"
#include "UnrealClient.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

namespace
{
	constexpr float FilmSeconds = 17.f;
	constexpr float TourSeconds = 20.f;
	constexpr float MeasureSeconds = 15.f;
	const EAOEPerspective Views[] = { EAOEPerspective::ThirdPerson, EAOEPerspective::Isometric };
	const TCHAR* const ViewNames[] = { TEXT("third-person"), TEXT("isometric") };
}

bool UAOECompareSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	return Super::ShouldCreateSubsystem(Outer) && FParse::Param(FCommandLine::Get(), TEXT("AOECompare")) || FParse::Param(FCommandLine::Get(), TEXT("AOETour"));
}

TStatId UAOECompareSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAOECompareSubsystem, STATGROUP_Tickables);
}

FString UAOECompareSubsystem::Folder() const
{
	return FPaths::ProjectSavedDir() / TEXT("Compare");
}

void UAOECompareSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (InWorld.IsGameWorld())
	{
		Began = FPlatformTime::Seconds();
		PictureHandle = UGameViewportClient::OnScreenshotCaptured().AddUObject(this, &UAOECompareSubsystem::OnPicture);
	}
}

void UAOECompareSubsystem::Deinitialize()
{
	UGameViewportClient::OnScreenshotCaptured().Remove(PictureHandle);
	Film.Reset();
	FApp::SetUseFixedTimeStep(false);
	Super::Deinitialize();
}

void UAOECompareSubsystem::OnPicture(int32 Width, int32 Height, const TArray<FColor>& Pixels)
{
	TArray64<uint8> Packed;
	if (Film && FImageUtils::CompressImage(Packed, TEXT("jpg"), FImageView(Pixels.GetData(), Width, Height), 88))
	{
		Film->Serialize(Packed.GetData(), Packed.Num());
		++Pictures;
	}
}

void UAOECompareSubsystem::BeginView()
{
	for (const TWeakObjectPtr<AAOEEnemy>& Enemy : Crowd)
	{
		if (Enemy.IsValid())
		{
			Enemy->Destroy();
		}
	}
	Crowd.Reset();
	Knight->SetActorTransform(Start, false, nullptr, ETeleportType::TeleportPhysics);
	Player->SetControlRotation(FRotator(-8.0, Start.Rotator().Yaw, 0.0));
	Player->ScriptedCursor.Reset();
	Knight->FindComponentByClass<UAOEPerspectiveComponent>()->SetPerspective(Views[View], true);

	// The same dozen every time, waiting further down the lane.
	const FVector Along = Start.GetRotation().GetForwardVector();
	const FVector Across = FVector::CrossProduct(FVector::UpVector, Along);
	for (int32 Index = 0; Index < (bTour ? 0 : 12); ++Index)
	{
		const FVector At = Start.GetLocation() + Along * (2050.0 + 150.0 * (Index / 4)) + Across * (150.0 * (Index % 4 - 1.5) + 60.0 * (Index / 4 % 2));
		FHitResult Floor;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AOECompareFloor), true);
		if (GetWorld()->LineTraceSingleByChannel(Floor, At + FVector(0.0, 0.0, 260.0), At - FVector(0.0, 0.0, 800.0), ECC_Visibility, Params))
		{
			FActorSpawnParameters How;
			How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
			if (AAOEEnemy* Enemy = GetWorld()->SpawnActor<AAOEEnemy>(Floor.ImpactPoint + FVector(0.0, 0.0, 96.0), (-Along).Rotation(), How))
			{
				Crowd.Add(Enemy);
			}
		}
	}
	UE_LOG(LogAOE, Display, TEXT("Compare: %s, %d stand-ins"), ViewNames[View], Crowd.Num());
}

AAOEEnemy* UAOECompareSubsystem::Nearest() const
{
	AAOEEnemy* Best = nullptr;
	double Closest = 3000.0;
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

void UAOECompareSubsystem::Press(const UInputAction* Action, bool bDown)
{
	if (bDown)
	{
		Player->GetLocalPlayer()->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>()->InjectInputForAction(Action, FInputActionValue(true), {}, {});
	}
}

void UAOECompareSubsystem::Walk(const FVector& Direction)
{
	// Whatever the camera is doing, find the stick direction that goes the wanted way.
	const float Yaw = Knight->FindComponentByClass<UAOEPerspectiveComponent>()->GetMoveYaw();
	const FVector Local = FRotator(0.0, Yaw, 0.0).UnrotateVector(Direction);
	Player->GetLocalPlayer()->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>()->InjectInputForAction(Player->GetInputConfig()->Move, FInputActionValue(FVector2D(Local.Y, Local.X)), {}, {});
}

void UAOECompareSubsystem::PointAt(const FVector& Place, float DeltaTime)
{
	if (Views[View] == EAOEPerspective::Isometric)
	{
		FVector2D Pixels;
		if (Player->ProjectWorldLocationToScreen(Place, Pixels))
		{
			Player->ScriptedCursor = Player->ScriptedCursor.IsSet() ? FMath::Vector2DInterpTo(Player->ScriptedCursor.GetValue(), Pixels, DeltaTime, 11.f) : Pixels;
		}
		return;
	}
	FVector Eye;
	FRotator Look;
	Player->GetPlayerViewPoint(Eye, Look);
	Player->SetControlRotation(FMath::RInterpTo(Player->GetControlRotation(), (Place - Eye).Rotation(), DeltaTime, 7.f));
}

void UAOECompareSubsystem::Stroll(float Time, float DeltaTime)
{
	const UAOEInputConfig* Keys = Player->GetInputConfig();
	const FVector Here = Knight->GetActorLocation();
	const FVector Along = Start.GetRotation().GetForwardVector();
	PointAt(Here + Along * 700.0, DeltaTime);
	if (Time < 1.5f || Stops.IsEmpty())
	{
		return;
	}
	if (FVector::Dist2D(Here, Stops[0]) > 70.0)
	{
		Walk((Stops[0] - Here).GetSafeNormal2D() * 0.62);
	}
	else if (Stops.Num() > 1)
	{
		Stops.RemoveAt(0);
	}
	Press(Keys->Attack, Time > 15.f && Time < 16.6f);
	Press(Keys->ChargedAttack, Time > 17.2f && Time < 18.4f);
}

void UAOECompareSubsystem::Play(float Time, float DeltaTime)
{
	const UAOEInputConfig* Keys = Player->GetInputConfig();
	const FVector Along = Start.GetRotation().GetForwardVector();
	const FVector Across = FVector::CrossProduct(FVector::UpVector, Along);
	const AAOEEnemy* Enemy = Nearest();
	PointAt(Time > 3.6f && Enemy ? Enemy->GetAimPoint() : Knight->GetActorLocation() + Along * 900.0, DeltaTime);

	if (Time > 1.f && Time < 3.9f)
	{
		Walk((Along + Across * 0.25 * FMath::Sin(Time * 2.2f)).GetSafeNormal());
	}
	else if (Time > 6.6f && Time < 7.6f)
	{
		Walk((Across - Along * 0.5).GetSafeNormal());
	}
	else if (Time > 11.f && Time < 12.2f)
	{
		Walk((-Across - Along).GetSafeNormal());
	}
	Press(Keys->Dodge, (Time > 3.3f && Time < 3.4f) || (Time > 6.9f && Time < 7.0f) || (Time > 11.3f && Time < 11.4f));
	Press(Keys->Attack, (Time > 4.2f && Time < 6.6f) || (Time > 7.7f && Time < 9.1f) || (Time > 12.4f && Time < 16.f));
	Press(Keys->ChargedAttack, Time > 9.4f && Time < 10.6f);
}

void UAOECompareSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	StepTime += DeltaTime;
	if (Step == EStep::WarmUp)
	{
		bTour = FParse::Param(FCommandLine::Get(), TEXT("AOETour"));
		View = bTour ? 1 : 0;
		bool bBusy = FPlatformTime::Seconds() - Began < 12.0;
#if WITH_EDITOR
		bBusy |= GShaderCompilingManager && GShaderCompilingManager->IsCompiling() && FPlatformTime::Seconds() - Began < 900.0;
#endif
		Player = Cast<AAOEPlayerController>(GetWorld()->GetFirstPlayerController());
		Knight = Player.IsValid() ? Cast<AAOECharacter>(Player->GetPawn()) : nullptr;
		if (bBusy || !Knight.IsValid())
		{
			return;
		}
		Start = Knight->GetActorTransform();
		for (int32 Index = 0; Index < 16; ++Index)
		{
			for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
			{
				if (It->ActorHasTag(FName(*FString::Printf(TEXT("Tour%d"), Index))))
				{
					Stops.Add(It->GetActorLocation());
				}
			}
		}
		FApp::SetFixedDeltaTime(1.0 / 30.0);
		FApp::SetUseFixedTimeStep(true);
		BeginView();
		Step = EStep::Settle;
		StepTime = 0.f;
		return;
	}
	if (!Knight.IsValid() || !Player.IsValid())
	{
		return;
	}

	switch (Step)
	{
	case EStep::Settle:
		PointAt(Knight->GetActorLocation() + Start.GetRotation().GetForwardVector() * 900.0, DeltaTime);
		if (StepTime > 3.f)
		{
			Film = TUniquePtr<FArchive>(IFileManager::Get().CreateFileWriter(*(Folder() / FString::Printf(TEXT("%s.mjpeg"), bTour ? TEXT("tour") : ViewNames[View]))));
			Pictures = 0;
			Step = EStep::Film;
			StepTime = 0.f;
		}
		break;
	case EStep::Film:
		bTour ? Stroll(StepTime, DeltaTime) : Play(StepTime, DeltaTime);
		FScreenshotRequest::RequestScreenshot(FString(TEXT("compare")), false, false);
		if (StepTime > (bTour ? TourSeconds : FilmSeconds))
		{
			Film.Reset();
			UE_LOG(LogAOE, Display, TEXT("Compare: %s filmed, %d pictures"), ViewNames[View], Pictures);
			FApp::SetUseFixedTimeStep(false);
			BeginView();
			GetWorld()->GetSubsystem<UAOEBenchmarkSubsystem>()->Start(MeasureSeconds, FString::Printf(TEXT("greyhaven %s"), ViewNames[View]));
			Step = EStep::Measure;
			StepTime = 0.f;
			Began = FPlatformTime::Seconds();
		}
		break;
	case EStep::Measure:
		// Standing and firing at the crowd as it arrives: the heaviest ordinary moment.
		if (const AAOEEnemy* Enemy = Nearest())
		{
			PointAt(Enemy->GetAimPoint(), DeltaTime);
		}
		Press(Player->GetInputConfig()->Attack, true);
		if (FPlatformTime::Seconds() - Began > MeasureSeconds + 4.0)
		{
			if (++View < static_cast<int32>(UE_ARRAY_COUNT(Views)))
			{
				FApp::SetUseFixedTimeStep(true);
				BeginView();
				Step = EStep::Settle;
				StepTime = 0.f;
			}
			else
			{
				Step = EStep::Done;
				UE_LOG(LogAOE, Display, TEXT("Compare: finished"));
				UKismetSystemLibrary::QuitGame(this, Player.Get(), EQuitPreference::Quit, false);
			}
		}
		break;
	default:
		break;
	}
}
