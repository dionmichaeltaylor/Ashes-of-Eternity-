#include "Testing/AOEFilmSubsystem.h"

#include "Animation/AOEAnimInstance.h"
#include "AnimationRuntime.h"
#include "Engine/SkeletalMesh.h"
#include "Algo/Accumulate.h"
#include "Characters/AOECharacter.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Characters/AOEIsometricCamera.h"
#include "Combat/Gore/AOEGoreSubsystem.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AOEInputConfig.h"
#include "Core/AOEPlayerController.h"
#include "Core/AshesOfEternity.h"
#include "Enemies/AOEEnemy.h"
#include "Enemies/AOEEnemyDefinition.h"
#include "Engine/GameViewportClient.h"
#include "Engine/HitResult.h"
#include "Engine/LocalPlayer.h"
#include "Components/LightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/TargetPoint.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputSubsystems.h"
#include "Equipment/AOEWardrobeComponent.h"
#include "FX/AOESpellVFX.h"
#include "Components/PointLightComponent.h"
#include "Engine/GameInstance.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/PointLight.h"
#include "SaveSystem/AOESaveSubsystem.h"
#include "Magic/AOESpellDefinition.h"
#include "FX/AOEMarksSubsystem.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "ImageUtils.h"
#include "InputAction.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Characters/AOEAttributeSet.h"
#include "Progression/AOEProgressionCatalogue.h"
#include "Progression/AOEProgressionComponent.h"
#include "Interaction/AOEInteractionComponent.h"
#include "Residents/AOEResident.h"
#include "Testing/AOEBenchmarkSubsystem.h"
#include "UI/AOEHUD.h"
#include "Weapons/AOEPickup.h"
#include "Weapons/AOEStaffComponent.h"
#include "World/AOESiege.h"
#include "World/AOEScatter.h"
#include "World/AOEStory.h"
#include "AbilitySystemComponent.h"
#include "UnrealClient.h"
#include "World/AOESurface.h"
#include "World/AOEWeatherSubsystem.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

namespace
{
	constexpr int64 MostBytes = 330 * 1024 * 1024;
	constexpr float LongestWalk = 30.f;
	constexpr float FightSeconds = 30.f;
	constexpr float MeasureSeconds = 15.f;
	constexpr float SurfaceSeconds = 3.4f;
	constexpr float SettingSeconds = 8.f;

	constexpr int32 MiddleWidth = 1280;
	constexpr int32 MiddleHeight = 860;

	/** One stretch of a shot: which way, and what is held down. X is along the lane, Y across it. */
	struct FCourseMove
	{
		float Seconds;
		FVector2D Way = FVector2D::ZeroVector;
		enum EHeld { Nothing, Slow, Sprint, Attack, Charge, Dodge } Held = Nothing;
	};
	struct FCourseShot
	{
		const TCHAR* Name;
		FVector2D From;
		float Yaw;
		TArray<FCourseMove> Moves;
	};
	/** The same course every time, so that two films can be laid side by side. Do not change it; add to the end. */
	const TArray<FCourseShot>& Course()
	{
		static const FVector2D On(1.0, 0.0), Back(-1.0, 0.0), Left(0.0, -1.0), Right(0.0, 1.0);
		static const TArray<FCourseShot> Shots = {
			{ TEXT("Standing"), { -100, 0 }, 90.f, { FCourseMove{ 5.f } } },
			{ TEXT("Start and stop"), { -380, 0 }, 0.f, { { 0.6f }, { 1.3f, On }, { 1.2f } } },
			{ TEXT("Standing about-turn"), { 250, 0 }, 0.f, { { 0.6f }, { 1.1f, Back }, { 1.1f } } },
			{ TEXT("Running about-turns"), { -300, 0 }, 0.f, { { 0.4f }, { 1.0f, On }, { 0.9f, Back }, { 0.9f, On }, { 0.9f } } },
			{ TEXT("Corners"), { -250, -70 }, 0.f, { { 0.4f }, { 0.8f, On }, { 0.36f, Right }, { 0.8f, Back }, { 0.36f, Left }, { 0.8f, On }, { 0.8f } } },
			{ TEXT("Walking"), { -250, 0 }, 0.f, { { 0.4f }, { 2.4f, On, FCourseMove::Slow }, { 1.0f } } },
			{ TEXT("Sprinting"), { 420, 0 }, 180.f, { { 0.4f }, { 1.2f, Back, FCourseMove::Sprint }, { 1.2f } } },
			{ TEXT("Casting while moving"), { 0, 0 }, 0.f, { { 0.3f }, { 1.3f, Back, FCourseMove::Attack }, { 0.6f, Right, FCourseMove::Attack }, { 1.2f, Left, FCourseMove::Attack }, { 0.7f, On, FCourseMove::Attack }, { 0.8f } } },
			{ TEXT("Casting standing"), { -100, 0 }, 0.f, { { 0.3f }, { 3.0f, {}, FCourseMove::Attack }, { 0.8f }, { 1.4f, {}, FCourseMove::Charge }, { 1.3f } } },
			{ TEXT("Dodging"), { -250, 0 }, 0.f, { { 0.4f }, { 0.10f, On, FCourseMove::Dodge }, { 1.1f }, { 0.5f, On }, { 0.10f, Right, FCourseMove::Dodge }, { 1.0f } } },
			{ TEXT("Quick taps"), { -100, 0 }, 0.f, { { 0.3f }, { 0.08f, On }, { 0.7f }, { 0.15f, Back }, { 0.7f }, { 0.25f, Right }, { 0.6f }, { 0.12f, On }, { 0.10f, Left }, { 0.12f, Back }, { 1.4f } } },
		};
		return Shots;
	}

	void ForceGore(int32 Level)
	{
		if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(TEXT("AOE.Gore")))
		{
			Variable->Set(Level, ECVF_SetByConsole);
		}
	}
}

bool UAOEFilmSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	return Super::ShouldCreateSubsystem(Outer) && (FParse::Param(FCommandLine::Get(), TEXT("AOEFilm")) || FParse::Param(FCommandLine::Get(), TEXT("AOEMoveFilm")) || FParse::Param(FCommandLine::Get(), TEXT("AOECreatureFilm")) || FParse::Param(FCommandLine::Get(), TEXT("AOEPlaceFilm")) || FParse::Param(FCommandLine::Get(), TEXT("AOEStoryFilm")) || FParse::Param(FCommandLine::Get(), TEXT("AOESpeedTest")) || FParse::Param(FCommandLine::Get(), TEXT("AOETownFilm")) || FParse::Param(FCommandLine::Get(), TEXT("AOEPeopleFilm")) || FParse::Param(FCommandLine::Get(), TEXT("AOESchoolFilm")) || FParse::Param(FCommandLine::Get(), TEXT("AOEDeathTest")));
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
	if ((bMoves || bCreature) && !bWhole && Film && Width > MiddleWidth && Height > MiddleHeight)
	{
		// He is always near the middle. The rest of the picture says nothing about how he moves.
		TArray<FColor> Middle;
		Middle.Reserve(MiddleWidth * MiddleHeight);
		for (int32 Row = 0; Row < MiddleHeight; ++Row)
		{
			Middle.Append(Pixels.GetData() + (Row + (Height - MiddleHeight) / 2) * Width + (Width - MiddleWidth) / 2, MiddleWidth);
		}
		if (FImageUtils::CompressImage(Packed, TEXT("jpg"), FImageView(Middle.GetData(), MiddleWidth, MiddleHeight), 82))
		{
			Keep(Packed);
		}
		return;
	}
	if (Film && FImageUtils::CompressImage(Packed, TEXT("jpg"), FImageView(Pixels.GetData(), Width, Height), 78))
	{
		Keep(Packed);
	}
}

void UAOEFilmSubsystem::Keep(const TArray64<uint8>& Packed)
{
	// A long film goes on in a second file, so that each can be sent.
	if (Film->Tell() > MostBytes)
	{
		Film = TUniquePtr<FArchive>(IFileManager::Get().CreateFileWriter(*(Folder() / FString::Printf(TEXT("%s_%d.mjpeg"), *FilmName, ++Reel))));
	}
	Film->Serialize(const_cast<uint8*>(Packed.GetData()), Packed.Num());
	++Pictures;
}

void UAOEFilmSubsystem::OpenFilm(const TCHAR* Name)
{
	FilmName = Name;
	Reel = 1;
	// The later parts of an older film with this name would be taken for parts of this one, and each is a third of a gigabyte.
	for (int32 Old = 1; Old < 40; ++Old)
	{
		IFileManager::Get().Delete(*(Folder() / (Old == 1 ? FString::Printf(TEXT("%s.mjpeg"), Name) : FString::Printf(TEXT("%s_%d.mjpeg"), Name, Old))), false, true, true);
	}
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
			Enemy->Definition = bHollows ? UAOEEnemyDefinition::CreateAshenHollow(Enemy) : UAOEEnemyDefinition::CreateShade(Enemy, bLarge);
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
	// Fire for the first ten seconds, then blood.
	Press(Keys->NextSpell, Time > 10.f && Time < 10.12f);
	Press(Keys->Attack, Enemy && !bCharge && Time > 1.8f);
	Press(Keys->Dodge, Beat > 2.9f && Beat < 3.0f);
}

void UAOEFilmSubsystem::ClearCrowd()
{
	for (const TWeakObjectPtr<AAOEEnemy>& Enemy : Crowd)
	{
		if (Enemy.IsValid())
		{
			Enemy->Destroy();
		}
	}
	Crowd.Reset();
}

void UAOEFilmSubsystem::PlaySurfaces()
{
	static const EAOESurface Order[] = { EAOESurface::Stone, EAOESurface::Earth, EAOESurface::Litter, EAOESurface::Water, EAOESurface::Wood };
	UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>();
	const int32 Now = FMath::FloorToInt32(StepTime / SurfaceSeconds);
	if (Now != Shown && Now < UE_ARRAY_COUNT(Order))
	{
		Shown = Now;
		Blows = 0;
		TActorIterator<AAOESurfaceMap> Map(GetWorld());
		FVector Spot = Arena;
		if (Order[Now] == EAOESurface::Wood)
		{
			// The front of the cottage: a wall to run down.
			Spot = Stops.IsValidIndex(1) ? Stops[1] + FVector(80.0, 30.0, 0.0) : Arena;
		}
		else if (Map)
		{
			Map->FindPatch(Order[Now], Arena, Spot);
		}
		FHitResult Floor;
		if (GetWorld()->LineTraceSingleByObjectType(Floor, Spot + FVector(0.0, 0.0, 250.0), Spot - FVector(0.0, 0.0, 400.0), FCollisionObjectQueryParams(ECC_WorldStatic)))
		{
			Spot = Floor.ImpactPoint;
		}
		Patch = Spot;
		// He stands to the left of it and looks at it.
		const FVector Aside = FRotator(0.0, Knight->GetCamera()->GetGroundYaw(), 0.0).RotateVector(FVector(0.0, -150.0, 0.0));
		Knight->TeleportTo(Spot + Aside + FVector(0.0, 0.0, 110.0), (-Aside).Rotation(), false, true);
		Knight->GetCamera()->SetZoom(1300.f);
		Knight->GetCamera()->Snap();
		Player->ScriptedCursor.Reset();
		UE_LOG(LogAOE, Display, TEXT("Film: surface %d at %s"), static_cast<int32>(Order[Now]), *Spot.ToCompactString());
	}
	const float Into = StepTime - Shown * SurfaceSeconds;
	if (Gore && Blows < 4 && Into > 0.5f + 0.32f * Blows)
	{
		const FVector Aside = FRotator(0.0, Knight->GetCamera()->GetGroundYaw(), 0.0).RotateVector(FVector(0.25, 1.0, 0.0));
		if (Order[Shown] == EAOESurface::Wood)
		{
			Gore->Wound(nullptr, Patch + FVector(35.0 * Blows, 40.0, 120.0), FVector(0.1, 1.0, 0.15), 0.8f);
		}
		else
		{
			Gore->Wound(nullptr, Patch - Aside * 40.0 + FVector(0.0, 0.0, 105.0), Aside + FVector(0.0, 0.0, -0.1), 0.35f + 0.18f * Blows);
			if (Blows == 3)
			{
				Gore->Pool(Patch + Aside * 90.0, 60.f);
			}
		}
		++Blows;
	}
}

void UAOEFilmSubsystem::PlaySettings(float DeltaTime)
{
	const int32 Now = FMath::FloorToInt32(StepTime / SettingSeconds);
	if (Now != Shown && Now < 3)
	{
		Shown = Now;
		ForceGore(2 - Now);
		GetWorld()->GetSubsystem<UAOEMarksSubsystem>()->ClearBlood();
		ClearCrowd();
		Knight->TeleportTo(Arena + FVector(-160.0, 0.0, 40.0), FRotator::ZeroRotator, false, true);
		Knight->GetCamera()->SetZoom(1450.f);
		Knight->GetCamera()->Snap();
		Summon(3, false);
	}
	const AAOEEnemy* Enemy = Nearest();
	PointAt(Enemy ? Enemy->GetAimPoint() : Arena + FVector(400.0, 0.0, 0.0), DeltaTime);
	const float Into = StepTime - Shown * SettingSeconds;
	const bool bCharge = Into > 3.4f && Into < 4.6f;
	Press(Player->GetInputConfig()->ChargedAttack, bCharge);
	Press(Player->GetInputConfig()->Attack, Enemy && !bCharge && Into > 0.6f);
}

AAOEEnemy* UAOEFilmSubsystem::Raise(const FVector& From, float Yaw, bool bAwake)
{
	FHitResult Floor;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEFilmFloor), true);
	const FVector At = Arena + From;
	if (!GetWorld()->LineTraceSingleByChannel(Floor, At + FVector(0.0, 0.0, 350.0), At - FVector(0.0, 0.0, 800.0), ECC_Visibility, Params))
	{
		return nullptr;
	}
	const FTransform Where(FRotator(0.0, Yaw, 0.0), Floor.ImpactPoint + FVector(0.0, 0.0, 94.0));
	AAOEEnemy* Enemy = GetWorld()->SpawnActorDeferred<AAOEEnemy>(AAOEEnemy::StaticClass(), Where, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (Enemy)
	{
		Enemy->Definition = UAOEEnemyDefinition::CreateAshenHollow(Enemy);
		Enemy->FinishSpawning(Where);
		Enemy->SetActorTickEnabled(bAwake);
		Crowd.Add(Enemy);
	}
	return Enemy;
}

bool UAOEFilmSubsystem::PlayCreature(float DeltaTime)
{
	enum class EDo : uint8 { Stand, WalkAway, TakeIt, StepAside, Light, Interrupt, Kill, Fight };
	struct FShot { const TCHAR* Name; float Seconds; FVector From; float Yaw; bool bAwake; EDo Do; float Zoom; };
	// The camera looks along 42 degrees. Yaw is the creature's, with 222 looking straight into it.
	static const FShot Shots[] = {
		{ TEXT("Front"), 4.f, { 0, 0, 0 }, 222.f, false, EDo::Stand, 700.f },
		{ TEXT("Side"), 3.5f, { 0, 0, 0 }, 132.f, false, EDo::Stand, 700.f },
		{ TEXT("Rear"), 3.5f, { 0, 0, 0 }, 42.f, false, EDo::Stand, 700.f },
		{ TEXT("Idle"), 6.f, { 60, -60, 0 }, 182.f, false, EDo::Stand, 1100.f },
		{ TEXT("Notices, walks, speeds up"), 9.f, { 330, 20, 0 }, 180.f, true, EDo::WalkAway, 1500.f },
		{ TEXT("Basic attack"), 7.f, { 165, 0, 0 }, 180.f, true, EDo::TakeIt, 1100.f },
		{ TEXT("Heavy attack, it lands"), 3.6f, { 300, 0, 0 }, 180.f, true, EDo::TakeIt, 1100.f },
		{ TEXT("Heavy attack, stepped aside"), 5.f, { 300, 0, 0 }, 180.f, true, EDo::StepAside, 1100.f },
		{ TEXT("Light hits, a flinch"), 5.f, { 420, 0, 0 }, 180.f, true, EDo::Light, 1100.f },
		{ TEXT("Stagger, its blow is broken off"), 5.f, { 330, 0, 0 }, 180.f, true, EDo::Interrupt, 1100.f },
		{ TEXT("Death"), 10.f, { 330, 0, 0 }, 180.f, true, EDo::Kill, 1100.f },
		{ TEXT("Encounter"), 22.f, { 620, 40, 0 }, 250.f, true, EDo::Fight, 1500.f } };
	const UAOEInputConfig* Keys = Player->GetInputConfig();
	if (Shown == INDEX_NONE)
	{
		// Open cobbles in front of the tavern, where there is room to fight and nothing to press.
		const FVector Square = Marked(TEXT("square"), Arena);
		Arena = Square.Equals(Arena) ? Arena : FVector(780.0, 0.0, Square.Z);
		for (TActorIterator<AAOEResident> It(GetWorld()); It; ++It)
		{
			It->SetActorHiddenInGame(true); // Nobody walks through the portraits.
			It->SetActorEnableCollision(false);
		}
	}
	if (Shown == INDEX_NONE || StepTime >= Shots[Shown].Seconds)
	{
		++Shown;
		if (Shown >= static_cast<int32>(UE_ARRAY_COUNT(Shots)))
		{
			return false;
		}
		StepTime = 0.f;
		Blows = 0;
		ClearCrowd();
		GetWorld()->GetSubsystem<UAOEMarksSubsystem>()->ClearBlood();
		const bool bPortrait = Shots[Shown].Do == EDo::Stand;
		if (Shots[Shown].Do == EDo::Fight)
		{
			// The whole picture this time, with everything the player sees.
			OpenFilm(TEXT("creature_fight"));
			bWhole = true;
		}
		const bool bAlone = bPortrait && Shots[Shown].Zoom < 1000.f;
		StandAside(bAlone);
		// Beside it for the last of the portraits, so its size can be judged against his.
		Knight->TeleportTo(Arena + (bPortrait && !bAlone ? FVector(-70.0, 60.0, 94.0) : FVector(0.0, 0.0, 94.0)), FRotator(0.0, bPortrait ? 222.0 : 0.0, 0.0), false, true);
		Knight->GetCharacterMovement()->StopMovementImmediately();
		Knight->GetAbilitySystemComponent()->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Knight->GetAttributes()->GetMaxHealth());
		Knight->GetCamera()->AllowNear(FMath::Min(Shots[Shown].Zoom, 1300.f)); // To look at how it is made.
		Knight->GetCamera()->SetZoom(Shots[Shown].Zoom);
		Raise(Shots[Shown].From, Shots[Shown].Yaw, Shots[Shown].bAwake);
		UE_LOG(LogAOE, Display, TEXT("Film: creature, %s"), Shots[Shown].Name);
	}
	if (Shots[Shown].Do == EDo::Stand && Shots[Shown].Zoom < 1000.f)
	{
		// Without a body he would fall through the world, and the camera with him.
		Knight->GetCharacterMovement()->StopMovementImmediately();
		Knight->SetActorLocation(Arena + FVector(0.0, 0.0, 94.0), false, nullptr, ETeleportType::TeleportPhysics);
	}
	AAOEEnemy* Enemy = Crowd.Num() > 0 ? Crowd.Last().Get() : nullptr;
	const EDo Do = Shots[Shown].Do;
	const FVector Here = Knight->GetActorLocation();
	const EAOEEnemyState Doing = Enemy ? Enemy->GetState() : EAOEEnemyState::Dead;
	const UAOEAnimInstance* Animation = Enemy ? Cast<UAOEAnimInstance>(Enemy->GetMesh()->GetAnimInstance()) : nullptr;
	const bool bHeavy = Animation && Animation->GetActionName() == TEXT("AttackLunge");
	PointAt(Do == EDo::Stand ? Here + FVector(-300.0, -270.0, 0.0) : (Enemy ? Enemy->GetAimPoint() : Here + FVector(300.0, 0.0, 0.0)), DeltaTime);
	if (Doing != EAOEEnemyState::WindUp && Blows > 0 && Do != EDo::Light)
	{
		Blows = Doing == EAOEEnemyState::Chase ? 0 : Blows;
	}
	if (Enemy && Enemy->IsAlive())
	{
		const auto StepOff = [&]()
		{
			// He goes when it has already chosen its way.
			SinceWarned = Doing == EAOEEnemyState::WindUp ? SinceWarned + DeltaTime : 0.f;
			if (Doing == EAOEEnemyState::WindUp && SinceWarned > 0.34f)
			{
				Walk(FVector(0.0, Here.Y > Arena.Y + 60.0 ? -1.0 : 1.0, 0.0));
				if (Blows == 0)
				{
					Press(Keys->Dodge, true);
					Blows = 1;
				}
			}
		};
		switch (Do)
		{
		case EDo::WalkAway:
			// Down the lane ahead of it, faster than it walks, so that it has to hurry; then he waits.
			if (StepTime > 1.6f && StepTime < 5.2f)
			{
				Walk(FVector(-0.45, 0.0, 0.0));
			}
			break;
		case EDo::StepAside:
			if (bHeavy) { StepOff(); }
			break;
		case EDo::Light:
			Press(Keys->Attack, (StepTime > 1.3f && StepTime < 1.4f) || (StepTime > 3.0f && StepTime < 3.1f));
			break;
		case EDo::Interrupt:
			// Drawn beforehand, and let go when it has begun its blow.
			Press(Keys->ChargedAttack, StepTime > 0.1f && StepTime < 3.f && !(Doing == EAOEEnemyState::WindUp || Doing == EAOEEnemyState::Stagger));
			break;
		case EDo::Kill:
		{
			const float Beat = FMath::Fmod(StepTime, 2.4f);
			Press(Keys->ChargedAttack, Beat > 0.5f && Beat < 1.7f);
			break;
		}
		case EDo::Fight:
			StepOff();
			Press(Keys->Attack, Doing != EAOEEnemyState::WindUp && Doing != EAOEEnemyState::Strike && StepTime > 3.4f && FMath::Fmod(StepTime, 1.8f) < 0.25f);
			break;
		default:
			break;
		}
	}
	else if (Do == EDo::Kill && Blows < 13)
	{
		// Out of the way, so that what is left of it can be seen.
		Press(Keys->ChargedAttack, false);
		Walk(FVector(-0.4, 1.0, 0.0));
		++Blows;
	}
	const FString Name = FString(Shots[Shown].Name).Replace(TEXT(","), TEXT(";"));
	const FVector It = Enemy ? Enemy->GetActorLocation() : FVector::ZeroVector;
	const auto Joint = [Enemy](const TCHAR* Bone) { return Enemy ? Enemy->GetMesh()->GetBoneLocation(Bone) : FVector::ZeroVector; };
	Notes += FString::Printf(TEXT("%s,%.3f,%d,%.1f,%.1f,%.1f,%.1f,%.1f,%.3f,%s,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f\n"), *Name, StepTime, static_cast<int32>(Doing), It.X, It.Y, Enemy ? Enemy->GetActorRotation().Yaw : 0.0,
		Enemy ? Enemy->GetVelocity().Size2D() : 0.0, FVector::Dist2D(It, Here), Enemy ? Enemy->GetHealthShare() : 0.f, Animation ? *Animation->GetActionName().ToString() : TEXT(""),
		Joint(TEXT("foot_l")).X, Joint(TEXT("foot_l")).Y, Joint(TEXT("foot_r")).X, Joint(TEXT("foot_r")).Y, Joint(TEXT("head")).Z - It.Z, Joint(TEXT("foot_l")).Z - It.Z, Joint(TEXT("foot_r")).Z - It.Z, Knight->GetAttributes()->GetHealth(),
		Joint(TEXT("ball_l")).X, Joint(TEXT("ball_l")).Y, Joint(TEXT("ball_l")).Z - It.Z, Joint(TEXT("ball_r")).X, Joint(TEXT("ball_r")).Y, Joint(TEXT("ball_r")).Z - It.Z);
	return true;
}

void UAOEFilmSubsystem::KeepCasting(float DeltaTime)
{
	// So many spells meeting something at the same moment, of every school in turn, all round him. Only what is drawn: nobody is hurt.
	if (Casting <= 0 || (CastWait -= DeltaTime) > 0.f)
	{
		return;
	}
	CastWait = 0.7f;
	static const EAOESkill Schools[] = { EAOESkill::Pyromancy, EAOESkill::Earth, EAOESkill::Storm, EAOESkill::Celestial, EAOESkill::Blood };
	for (int32 Index = 0; Index < Casting; ++Index)
	{
		UAOESpellDefinition* Look = UAOESpellDefinition::CreateEmberBolt(this);
		Look->School = Schools[(Index + Wave) % UE_ARRAY_COUNT(Schools)];
		FAOESpellMoment Met;
		Met.At = Knight->GetActorLocation() + FRotator(0.0, Index * 137.5, 0.0).Vector() * (150.0 + 28.0 * Index);
		Met.Direction = FRotator(0.0, Index * 137.5, 0.0).Vector();
		Met.Charge = Index % 3 == 0 ? 1.f : 0.f;
		FAOESpellVFX::Play(this, *Look, EAOESpellStage::Release, Met);
		FAOESpellVFX::Play(this, *Look, EAOESpellStage::Impact, Met);
	}
	++Wave;
}

bool UAOEFilmSubsystem::PlaySchools(float DeltaTime)
{
	// Each school at rest on the staff, cast twice quickly, and once fully charged, at a creature that stands still for it.
	struct FSchool { const TCHAR* Name; EAOESkill School; FLinearColor Colour; float Speed; };
	static const FSchool Schools[] = {
		{ TEXT("Fire"), EAOESkill::Pyromancy, FLinearColor(1.f, 0.40f, 0.11f), 1700.f },
		{ TEXT("Blood"), EAOESkill::Blood, FLinearColor(0.60f, 0.10f, 0.08f), 2100.f },
		{ TEXT("Earth"), EAOESkill::Earth, FLinearColor(0.55f, 0.42f, 0.28f), 1250.f },
		{ TEXT("Storm"), EAOESkill::Storm, FLinearColor(0.52f, 0.66f, 1.f), 3400.f },
		{ TEXT("Celestial"), EAOESkill::Celestial, FLinearColor(1.f, 0.84f, 0.58f), 1500.f } };
	constexpr float Quick = 4.2f, Full = 5.0f;
	static const FVector Mark(-255.0, 283.0, 0.0); // Straight across the picture, to the right.
	UAOEStaffComponent* Staff = Knight->FindComponentByClass<UAOEStaffComponent>();
	const bool bFull = Shown != INDEX_NONE && Shown % 2 == 1;
	if (!Staff || Shown == INDEX_NONE || StepTime >= (bFull ? Full : Quick))
	{
		if (Shown == INDEX_NONE)
		{
			for (TActorIterator<AAOEResident> It(GetWorld()); It; ++It)
			{
				It->SetActorHiddenInGame(true);
				It->SetActorEnableCollision(false);
			}
			const FVector Square = Marked(TEXT("square"), Arena);
			Arena = Square.Equals(Arena) ? Arena : FVector(960.0, -140.0, Square.Z);
		}
		if (++Shown >= 2 * static_cast<int32>(UE_ARRAY_COUNT(Schools)) || !Staff)
		{
			return false;
		}
		StepTime = 0.f;
		ClearCrowd();
		GetWorld()->GetSubsystem<UAOEMarksSubsystem>()->ClearBlood();
		const FSchool& Next = Schools[Shown / 2];
		UE_LOG(LogAOE, Display, TEXT("Film: %s, %s, from picture %d"), Next.Name, Shown % 2 ? TEXT("charged") : TEXT("quick"), Pictures);
		Knight->TeleportTo(Arena + FVector(0.0, 0.0, 94.0), FRotator::ZeroRotator, false, true);
		Knight->GetCharacterMovement()->StopMovementImmediately();
		Knight->GetCamera()->SetZoom(1400.f);
		if (Shown % 2 == 0)
		{
			UAOESpellDefinition* Look = Next.School == EAOESkill::Blood ? UAOESpellDefinition::CreateBloodLance(this) : UAOESpellDefinition::CreateEmberBolt(this);
			if (Next.School != EAOESkill::Blood)
			{
				Look->School = Next.School;
				Look->DisplayName = FText::FromString(Next.Name);
				Look->Colour = Next.Colour;
				Look->Speed = Next.Speed;
				Look->BurnSeconds = Next.School == EAOESkill::Pyromancy ? Look->BurnSeconds : 0.f;
			}
			Staff->Study(Look);
		}
		Raise(Mark, -48.f, false);
	}
	const UAOEInputConfig* Keys = Player->GetInputConfig();
	PointAt(Knight->GetActorLocation() + Mark, DeltaTime);
	if (Shown % 2 == 0)
	{
		Press(Keys->Attack, StepTime > 1.3f && StepTime < 2.3f);
	}
	else
	{
		Press(Keys->ChargedAttack, StepTime > 0.3f && StepTime < 2.2f);
	}
	return true;
}

bool UAOEFilmSubsystem::PlayDeaths(float DeltaTime)
{
	enum class EWay : uint8 { Blow, Charged, Fire, Bleeding, Head, Three };
	static const TCHAR* Ways[] = { TEXT("A blow"), TEXT("A charged blow"), TEXT("Fire"), TEXT("Bleeding"), TEXT("Its head"), TEXT("Three at once") };
	static const TCHAR* Bloods[] = { TEXT("Full"), TEXT("Reduced"), TEXT("Off") };
	constexpr int32 Each = UE_ARRAY_COUNT(Ways);
	constexpr float Long = 5.f, Second = 3.6f;
	UAOEMarksSubsystem* Marks = GetWorld()->GetSubsystem<UAOEMarksSubsystem>();
	const auto Paid = [this]
	{
		const FAOEProgressionRecord& Record = Knight->GetProgression()->GetRecord();
		float All = Record.XP;
		for (int32 Level = 1; Level < Record.Level; ++Level)
		{
			All += FAOEProgressionCatalogue::XPToNextLevel(Level);
		}
		return All;
	};
	const auto Strike = [this](AAOEEnemy& One, float Damage, float Push, bool bStagger, float Burn, float Bleed, FName Bone)
	{
		FAOEHit Hit;
		Hit.Damage = Damage;
		Hit.Push = Push;
		Hit.bStagger = bStagger;
		Hit.BurnSeconds = Burn;
		Hit.BleedSeconds = Bleed;
		Hit.Bone = Bone;
		Hit.Direction = (One.GetActorLocation() - Knight->GetActorLocation()).GetSafeNormal2D();
		Hit.Point = Bone.IsNone() ? One.GetAimPoint() - Hit.Direction * 14.0 : One.GetMesh()->GetBoneLocation(Bone);
		Hit.Source = Knight.Get();
		One.ReceiveHit(Hit);
	};
	if (Shown != INDEX_NONE && StepTime >= Long)
	{
		// What came of it, before the next.
		const EWay Way = static_cast<EWay>(Shown % Each);
		const UAOEEnemyDefinition* Kind = Crowd.Num() > 0 && Crowd[0].IsValid() ? Crowd[0]->Definition.Get() : nullptr;
		const int32 There = Way == EWay::Three ? 3 : 1;
		const float Got = Paid() - PaidBefore;
		const float Due = Kind ? Kind->Experience * There * (1.f + Knight->GetProgression()->GetStat(EAOEStat::XPGain)) : 0.f;
		const int32 Coins = Knight->GetCoins() - CoinsBefore;
		const int32 Least = Kind ? Kind->Coins.X * There : 0, Most = Kind ? Kind->Coins.Y * There : 0;
		const bool bBloody = Shown / Each < 2;
		const bool bRight = Fallen == There && FMath::IsNearlyEqual(Got, Due, 0.05f) && Coins >= Least && Coins <= Most && (Marks->GetCount() > 0) == bBloody;
		Failed += bRight ? 0 : 1;
		Notes += FString::Printf(TEXT("%s,%s,%d,%d,%.2f,%.2f,%d,%d,%d,%d,%s,%s\n"), Bloods[Shown / Each], Ways[Shown % Each], There, Fallen, Got, Due, Coins, Least, Most, Marks->GetCount(), TEXT("nothing more"), bRight ? TEXT("right") : TEXT("WRONG"));
		UE_LOG(LogAOE, Display, TEXT("Film: death, %s blood, %s: %s"), Bloods[Shown / Each], Ways[Shown % Each], bRight ? TEXT("right") : TEXT("WRONG"));
	}
	if (Shown == INDEX_NONE || StepTime >= Long)
	{
		if (Shown == INDEX_NONE)
		{
			for (TActorIterator<AAOEResident> It(GetWorld()); It; ++It)
			{
				It->SetActorHiddenInGame(true);
				It->SetActorEnableCollision(false);
			}
			const FVector Square = Marked(TEXT("square"), Arena);
			Arena = Square.Equals(Arena) ? Arena : FVector(780.0, 0.0, Square.Z);
		}
		if (++Shown >= Each * static_cast<int32>(UE_ARRAY_COUNT(Bloods)))
		{
			return false;
		}
		StepTime = 0.f;
		Blows = 0;
		Fallen = 0;
		ForceGore(2 - Shown / Each);
		ClearCrowd();
		Marks->ClearBlood();
		Knight->TeleportTo(Arena + FVector(0.0, 0.0, 94.0), FRotator::ZeroRotator, false, true);
		Knight->GetCharacterMovement()->StopMovementImmediately();
		Knight->GetAbilitySystemComponent()->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Knight->GetAttributes()->GetMaxHealth());
		Knight->GetCamera()->AllowNear(1050.f);
		Knight->GetCamera()->SetZoom(1050.f);
		const bool bThree = Shown % Each == static_cast<int32>(EWay::Three);
		Raise(FVector(330.0, 0.0, 0.0), 180.f, true);
		if (bThree)
		{
			Raise(FVector(300.0, 150.0, 0.0), 200.f, true);
			Raise(FVector(300.0, -150.0, 0.0), 160.f, true);
		}
		PaidBefore = Paid();
		CoinsBefore = Knight->GetCoins();
		UE_LOG(LogAOE, Display, TEXT("Film: death, %s blood, %s, from picture %d"), Bloods[Shown / Each], Ways[Shown % Each], Pictures);
	}
	const EWay Way = static_cast<EWay>(Shown % Each);
	Fallen = 0;
	for (const TWeakObjectPtr<AAOEEnemy>& Weak : Crowd)
	{
		AAOEEnemy* One = Weak.Get();
		if (!One)
		{
			++Fallen;
			continue;
		}
		Fallen += One->IsAlive() ? 0 : 1;
		const auto Leave = [One](float Health) { One->GetAbilitySystemComponent()->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Health); };
		if (Blows == 0 && StepTime > 0.7f && One->IsAlive())
		{
			switch (Way)
			{
			case EWay::Blow:
			case EWay::Three:
				Leave(12.f);
				Strike(*One, 27.f, 220.f, false, 0.f, 0.f, NAME_None);
				break;
			case EWay::Charged:
				Leave(60.f);
				Strike(*One, 90.f, 620.f, true, 0.f, 0.f, NAME_None);
				break;
			case EWay::Fire:
				Leave(9.f);
				Strike(*One, 3.f, 40.f, false, 3.f, 0.f, NAME_None);
				break;
			case EWay::Bleeding:
				Leave(9.f);
				Strike(*One, 3.f, 40.f, false, 0.f, 4.f, NAME_None);
				break;
			case EWay::Head:
				Strike(*One, 24.f, 120.f, false, 0.f, 0.f, TEXT("head"));
				break;
			}
		}
		if (Way == EWay::Head && One->IsAlive() && Blows > 0 && StepTime > 0.7f + 0.35f * Blows)
		{
			Leave(100.f); // Its health is not what is being tested.
			Strike(*One, 24.f, 120.f, false, 0.f, 0.f, TEXT("head"));
			++Blows;
		}
		// Nobody is killed twice, and nobody is paid for it.
		if (!One->IsAlive() && StepTime >= Second && StepTime < Second + 0.05f)
		{
			Strike(*One, 200.f, 0.f, true, 0.f, 0.f, NAME_None);
		}
	}
	if (Blows == 0 && StepTime > 0.7f)
	{
		Blows = 1;
	}
	return true;
}

void UAOEFilmSubsystem::StandAside(bool bAside)
{
	// The camera follows him, so whoever is to be looked at stands where he would, and he is not there.
	Knight->SetActorEnableCollision(!bAside);
	Knight->GetCharacterMovement()->SetMovementMode(bAside ? MOVE_None : MOVE_Walking);
	Knight->GetCharacterMovement()->StopMovementImmediately();
	TArray<AActor*> With;
	Knight->GetAttachedActors(With, false, true);
	With.Add(Knight.Get());
	for (AActor* One : With)
	{
		One->SetActorHiddenInGame(bAside);
	}
}

bool UAOEFilmSubsystem::PlayPeople(float DeltaTime)
{
	// The Vessel turned round in the light of the square, then everyone who lives here, at work, from close by. The game never comes this near.
	struct FShot { const TCHAR* Name; float Seconds; float Yaw; float Zoom; int32 Who; };
	static const FShot Shots[] = {
		{ TEXT("Vessel, front"), 3.f, 222.f, 560.f, -1 }, { TEXT("Vessel, side"), 3.f, 132.f, 560.f, -1 }, { TEXT("Vessel, back"), 3.f, 42.f, 560.f, -1 },
		{ TEXT("Smith"), 5.f, 0.f, 600.f, 0 }, { TEXT("Merchant"), 6.f, 0.f, 560.f, 1 }, { TEXT("Villager"), 6.f, 0.f, 640.f, 2 },
		{ TEXT("Keeper"), 6.f, 0.f, 620.f, 3 }, { TEXT("Labourer"), 11.f, 0.f, 600.f, 4 }, { TEXT("Labourer and keeper, as the game shows them"), 5.f, 0.f, 1850.f, 4 } };
	if (Shown == INDEX_NONE || StepTime >= Shots[Shown].Seconds)
	{
		if (++Shown >= static_cast<int32>(UE_ARRAY_COUNT(Shots)))
		{
			return false;
		}
		StepTime = 0.f;
		UE_LOG(LogAOE, Display, TEXT("Film: people, %s, from picture %d"), Shots[Shown].Name, Pictures);
		if (Shots[Shown].Who < 0)
		{
			Knight->TeleportTo(Marked(TEXT("square"), Arena) + FVector(-60.0, 60.0, 94.0), FRotator(0.0, Shots[Shown].Yaw, 0.0), false, true);
		}
		Knight->GetCamera()->AllowNear(FMath::Min(Shots[Shown].Zoom, 1300.f));
		Knight->GetCamera()->SetZoom(Shots[Shown].Zoom);
	}
	const FShot& Shot = Shots[Shown];
	bWhole = Shot.Zoom > 1300.f;
	if (Shot.Who < 0)
	{
		PointAt(Knight->GetActorLocation() + FRotator(0.0, Shot.Yaw, 0.0).Vector() * 300.0, DeltaTime);
		return true;
	}
	for (TActorIterator<AAOEResident> It(GetWorld()); It; ++It)
	{
		if (static_cast<int32>(It->Work) == Shot.Who)
		{
			StandAside(true);
			Knight->SetActorLocation(It->GetActorLocation(), false, nullptr, ETeleportType::TeleportPhysics);
			if (StepTime <= 0.f)
			{
				Knight->GetCamera()->Snap();
			}
		}
	}
	return true;
}

FVector UAOEFilmSubsystem::Marked(const TCHAR* Name, const FVector& Otherwise) const
{
	const FName Tag(*FString::Printf(TEXT("Spot_%s"), Name));
	for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(Tag))
		{
			return It->GetActorLocation();
		}
	}
	return Otherwise;
}

bool UAOEFilmSubsystem::PlayTown(float DeltaTime)
{
	// One walk from the field to the square, on his own feet the whole way. Nothing here moves him but the stick.
	enum class EUse : uint8 { No, Use, Trade, Front };
	struct FLeg { const TCHAR* Name; FVector2D To; float Wait; const TCHAR* Look; EUse Use; float Zoom; };
	static const FLeg Legs[] = {
		{ TEXT("From the outskirts"), { -300, 10 }, 0.f, TEXT("board"), EUse::No, 1850.f },
		{ TEXT("Notice board"), { 115, 95 }, 3.0f, TEXT("board"), EUse::Use, 1850.f },
		{ TEXT("Along the square"), { 640, 10 }, 0.f, TEXT("door"), EUse::No, 1850.f },
		{ TEXT("Along the square"), { 1260, 20 }, 0.f, TEXT("door"), EUse::No, 1850.f },
		{ TEXT("Merchant"), { 1930, 175 }, 4.5f, TEXT("merchant"), EUse::Trade, 1850.f },
		{ TEXT("Well"), { 1600, 185 }, 5.0f, TEXT("rope"), EUse::Use, 1850.f },
		{ TEXT("Residential lane"), { 1420, 190 }, 0.f, TEXT("sidemouth"), EUse::No, 1850.f },
		{ TEXT("Residential lane"), { 1440, 440 }, 0.f, TEXT("sidelane"), EUse::No, 1850.f },
		{ TEXT("Residential lane"), { 1660, 540 }, 0.f, TEXT("sidelane"), EUse::No, 1850.f },
		{ TEXT("Residential lane"), { 2040, 570 }, 0.f, TEXT("sidelane"), EUse::No, 1850.f },
		{ TEXT("Residential lane"), { 2340, 530 }, 0.f, TEXT("sidelane"), EUse::No, 1850.f },
		{ TEXT("Residential lane"), { 2350, 310 }, 0.f, TEXT("rest"), EUse::No, 1850.f },
		{ TEXT("Past the north homes"), { 2200, 40 }, 0.f, TEXT("counter"), EUse::No, 1850.f },
		{ TEXT("Past the north homes"), { 1600, -90 }, 0.f, TEXT("counter"), EUse::No, 1850.f },
		{ TEXT("Tavern frontage"), { 930, -40 }, 4.0f, TEXT("door"), EUse::No, 1850.f },
		{ TEXT("Tavern entrance"), { 905, 240 }, 4.0f, TEXT("porch"), EUse::No, 1850.f },
		{ TEXT("Gathering area"), { 900, -20 }, 4.0f, TEXT("sidemouth"), EUse::No, 1850.f },
		{ TEXT("Gathering area, highest camera"), { 910, -10 }, 5.0f, TEXT("sidemouth"), EUse::No, 2300.f },
		{ TEXT("Tavern from the front, review camera only"), { 905, -60 }, 4.0f, TEXT("door"), EUse::Front, 1850.f },
		{ TEXT("A villager on her round"), { 1290, -40 }, 14.0f, TEXT("stroll4"), EUse::No, 1500.f } };
	if (Shown == INDEX_NONE)
	{
		Knight->TeleportTo(FVector(-800.0, 0.0, Knight->GetActorLocation().Z + 60.0), FRotator::ZeroRotator, false, true);
		Knight->GetCamera()->Snap();
	}
	const FVector Here = Knight->GetActorLocation();
	const bool bThere = Shown != INDEX_NONE && FVector2D::Distance(FVector2D(Here), Legs[Shown].To) < (Legs[Shown].Wait > 0.f ? 26.0 : 70.0);
	Rested = bThere || Rested > 0.f ? Rested + DeltaTime : 0.f;
	if (Shown == INDEX_NONE || (Rested > 0.f && Rested >= Legs[Shown].Wait) || StepTime > 26.f + Legs[Shown].Wait)
	{
		if (Shown != INDEX_NONE)
		{
			UE_LOG(LogAOE, Display, TEXT("Film: town, %s: %s after %.1f s, %.0f cm from it"), Legs[Shown].Name, Rested > 0.f ? TEXT("reached") : TEXT("NOT REACHED"), StepTime, FVector2D::Distance(FVector2D(Here), Legs[Shown].To));
		}
		if (++Shown >= static_cast<int32>(UE_ARRAY_COUNT(Legs)))
		{
			return false;
		}
		StepTime = 0.f;
		Rested = 0.f;
		Blows = 0;
		if (Player->GetViewTarget() != Knight.Get())
		{
			Player->SetViewTarget(Knight.Get());
		}
		Knight->GetCamera()->SetZoom(Legs[Shown].Zoom);
	}
	const FLeg& Leg = Legs[Shown];
	const FVector To(Leg.To, Here.Z);
	AAOEHUD* HUD = Cast<AAOEHUD>(Player->GetHUD());
	if (Rested <= 0.f)
	{
		PointAt(To + (To - Here).GetSafeNormal2D() * 200.0, DeltaTime);
		Walk((To - Here).GetSafeNormal2D() * 0.72);
	}
	else
	{
		PointAt(Marked(Leg.Look, To + FVector(-200.0, -200.0, 0.0)), DeltaTime);
		if (Leg.Use == EUse::Front && Blows == 0)
		{
			// For the owner's review: straight at the tavern. The game itself never looks this way.
			const FVector Eye(905.0, -900.0, Here.Z + 430.0);
			if (ACameraActor* Review = GetWorld()->SpawnActor<ACameraActor>(Eye, (FVector(905.0, 260.0, Here.Z + 150.0) - Eye).Rotation()))
			{
				Review->GetCameraComponent()->SetFieldOfView(66.f);
				Review->GetCameraComponent()->bConstrainAspectRatio = false;
				Player->SetViewTarget(Review);
			}
			Blows = 1;
		}
		if (Leg.Use != EUse::No && Leg.Use != EUse::Front && Blows == 0 && Rested > 0.9f)
		{
			Press(Player->GetInputConfig()->Interact, true);
			Blows = 1;
		}
		if (Leg.Use == EUse::Trade && Blows == 1 && Rested > 3.4f && HUD && HUD->GetShop().IsOpen())
		{
			Player->ToggleMenu();
			Blows = 2;
		}
	}
	FVector Hers = FVector::ZeroVector;
	double Pace = 0.0;
	for (TActorIterator<AAOEResident> It(GetWorld()); It; ++It)
	{
		if (It->Work == EAOEResidentRole::Villager)
		{
			Hers = It->GetActorLocation();
			Pace = It->GetVelocity().Size2D();
		}
	}
	Notes += FString::Printf(TEXT("%.2f,%s,%.0f,%.0f,%.0f,%.0f,%s,%.0f,%.0f,%.0f\n"), StepTime, *FString(Leg.Name).Replace(TEXT(","), TEXT(";")), Here.X, Here.Y, Knight->GetVelocity().Size2D(), FVector2D::Distance(FVector2D(Here), Leg.To), *Knight->GetInteraction()->GetFocusedPrompt().ToString(), Hers.X, Hers.Y, Pace);
	return true;
}

bool UAOEFilmSubsystem::PlayPlace(float DeltaTime)
{
	// Where he stands, where he walks to, what he looks at, and the sky. Use is the second at which he uses what is in front of him.
	struct FView { const TCHAR* Name; float Seconds; const TCHAR* At; FVector Off; FVector Way; const TCHAR* Look; EAOEWeather Sky; float Zoom; float Use; };
	static const FView Views[] = {
		{ TEXT("Arriving"), 9.f, TEXT("board"), { -700, -70, 0 }, { 1, 0.03, 0 }, TEXT("board"), EAOEWeather::Overcast, 1850.f, -1.f },
		{ TEXT("Board"), 3.f, TEXT("board"), { 0, 0, 0 }, FVector::ZeroVector, TEXT("board"), EAOEWeather::Overcast, 1300.f, 0.8f },
		// Packet 017: the approach to the tavern, its square and the lane beside it.
		{ TEXT("To the tavern"), 6.f, TEXT("board"), { -60, -90, 0 }, { 0.975, 0.22, 0 }, TEXT("door"), EAOEWeather::Overcast, 1850.f, -1.f },
		{ TEXT("Square"), 5.f, TEXT("square"), { 0, 0, 0 }, FVector::ZeroVector, TEXT("door"), EAOEWeather::Overcast, 1850.f, -1.f },
		{ TEXT("Tavern door"), 5.f, TEXT("door"), { 0, 0, 0 }, FVector::ZeroVector, TEXT("porch"), EAOEWeather::Overcast, 1850.f, -1.f },
		{ TEXT("Side lane"), 6.f, TEXT("sidemouth"), { 0, 0, 0 }, { 0.94, 0.34, 0 }, TEXT("sidelane"), EAOEWeather::Overcast, 1850.f, -1.f },
		{ TEXT("Yard"), 4.f, TEXT("yard"), { 0, 0, 0 }, FVector::ZeroVector, TEXT("porch"), EAOEWeather::Overcast, 1850.f, -1.f },
		{ TEXT("Rags"), 7.f, TEXT("counter"), { -330, -60, 0 }, FVector::ZeroVector, TEXT(""), EAOEWeather::Overcast, 1300.f, -1.f },
		{ TEXT("Well"), 8.f, TEXT("well"), { 10, -10, 0 }, FVector::ZeroVector, TEXT("rope"), EAOEWeather::Overcast, 1300.f, 1.0f },
		{ TEXT("Stall"), 5.f, TEXT("counter"), { 0, 0, 0 }, FVector::ZeroVector, TEXT("merchant"), EAOEWeather::Overcast, 1450.f, -1.f },
		{ TEXT("Smithy"), 9.f, TEXT("smith"), { 0, 0, 0 }, FVector::ZeroVector, TEXT("bellows"), EAOEWeather::Overcast, 1450.f, 1.2f },
		{ TEXT("Way on"), 5.f, TEXT("anvil"), { 60, -170, 0 }, { 1, -0.05, 0 }, TEXT("anvil"), EAOEWeather::Overcast, 1850.f, -1.f },
		{ TEXT("Light rain"), 6.f, TEXT("counter"), { -120, -90, 0 }, FVector::ZeroVector, TEXT("merchant"), EAOEWeather::LightRain, 1650.f, -1.f },
		{ TEXT("Heavy rain"), 8.f, TEXT("counter"), { -260, -80, 0 }, { 1, 0, 0 }, TEXT("anvil"), EAOEWeather::HeavyRain, 1650.f, -1.f },
		{ TEXT("Heavy rain, smithy"), 6.f, TEXT("anvil"), { -40, -60, 0 }, FVector::ZeroVector, TEXT("strike"), EAOEWeather::HeavyRain, 1450.f, -1.f },
		{ TEXT("Clearing"), 6.f, TEXT("counter"), { -120, -90, 0 }, FVector::ZeroVector, TEXT("merchant"), EAOEWeather::Clearing, 1650.f, -1.f },
		{ TEXT("Gusts"), 7.f, TEXT("counter"), { -120, -90, 0 }, FVector::ZeroVector, TEXT("merchant"), EAOEWeather::Gusts, 1650.f, -1.f },
		{ TEXT("Ground fog"), 6.f, TEXT("counter"), { -120, -90, 0 }, FVector::ZeroVector, TEXT("merchant"), EAOEWeather::GroundFog, 1850.f, -1.f } };
	if (Shown == INDEX_NONE || StepTime >= Views[Shown].Seconds)
	{
		++Shown;
		if (Shown >= static_cast<int32>(UE_ARRAY_COUNT(Views)))
		{
			return false;
		}
		StepTime = 0.f;
		Blows = 0;
		const FView& View = Views[Shown];
		FVector At = Marked(View.At, Arena) + View.Off;
		FHitResult Floor;
		if (GetWorld()->LineTraceSingleByObjectType(Floor, At + FVector(0.0, 0.0, 150.0), At - FVector(0.0, 0.0, 400.0), FCollisionObjectQueryParams(ECC_WorldStatic)))
		{
			At = Floor.ImpactPoint;
		}
		const FVector Look = Marked(View.Look, At + FVector(-300.0, -270.0, 0.0));
		Knight->TeleportTo(At + FVector(0.0, 0.0, 94.0), FRotator(0.0, (View.Way.IsNearlyZero() ? Look - At : View.Way).Rotation().Yaw, 0.0), false, true);
		Knight->GetCharacterMovement()->StopMovementImmediately();
		Knight->GetCamera()->SetZoom(View.Zoom);
		Knight->GetCamera()->Snap();
		if (UAOEWeatherSubsystem* Weather = GetWorld()->GetSubsystem<UAOEWeatherSubsystem>(); Weather && Weather->GetKind() != View.Sky)
		{
			Weather->SetWeather(View.Sky, 0.f);
			Weather->Settle();
		}
		UE_LOG(LogAOE, Display, TEXT("Film: place, %s"), View.Name);
	}
	const FView& View = Views[Shown];
	const FVector Here = Knight->GetActorLocation();
	PointAt(Marked(View.Look, Here + FVector(-300.0, -270.0, 0.0)), DeltaTime);
	if (!View.Way.IsNearlyZero() && StepTime > 0.8f)
	{
		Walk(View.Way * 0.8);
	}
	if (View.Use > 0.f && Blows == 0 && StepTime > View.Use)
	{
		Blows = 1;
		Press(Player->GetInputConfig()->Interact, true);
	}
	if (FCString::Strcmp(View.Name, TEXT("Rags")) == 0)
	{
		// The hood on, then off again: his hair goes and comes back, and nothing else he wears should change.
		UAOEWardrobeComponent* Clothes = Knight->FindComponentByClass<UAOEWardrobeComponent>();
		if (Clothes && Blows == 0 && StepTime > 2.4f)
		{
			Clothes->Wear(TEXT("RagHood"));
			Blows = 1;
		}
		else if (Clothes && Blows == 1 && StepTime > 4.6f)
		{
			Clothes->TakeOff(EAOEWearSlot::Head);
			Blows = 2;
		}
	}
	return true;
}

void UAOEFilmSubsystem::CheckReload(TFunctionRef<void(const TCHAR*)> Say)
{
	// Saved in the middle of the attack, played on for a while, and loaded again; the same once more when the village is free.
	static const TCHAR* const Slot = TEXT("AOEReloadTest");
	UAOESaveSubsystem* Saves = GetWorld()->GetGameInstance()->GetSubsystem<UAOESaveSubsystem>();
	const auto Count = [this, &Say](const TCHAR* When)
	{
		TArray<FVector> Standing;
		int32 Doubled = 0, Out = 0, Lit = 0;
		for (TActorIterator<AAOEEnemy> It(GetWorld()); It; ++It)
		{
			if (It->IsAlive())
			{
				Doubled += Standing.ContainsByPredicate([&It](const FVector& Other) { return FVector::Dist2D(Other, It->GetActorLocation()) < 25.0; }) ? 1 : 0;
				Standing.Add(It->GetActorLocation());
			}
		}
		for (TActorIterator<AAOEResident> It(GetWorld()); It; ++It)
		{
			Out += It->IsHidden() ? 0 : 1;
		}
		for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
		{
			Lit += It->ActorHasTag(TEXT("Homely")) && It->GetLightComponent()->IsVisible() ? 1 : 0;
		}
		Say(*FString::Printf(TEXT("%s: %d creatures standing; %d of them doubled; %d residents out; %d lamps of theirs lit; %d coins"), When, Standing.Num(), Doubled, Out, Lit, Knight->GetCoins()));
	};
	const double Since = StepTime - ReloadAt;
	const auto Go_ = [this] { ++Reload; ReloadAt = StepTime; };
	switch (Reload)
	{
	case 0:
		if (Deeds == 3 && Crowd.Num() > 0 && Crowd.Num() <= 7)
		{
			Count(TEXT("Saving in the attack"));
			Say(Saves->SaveToSlot(Slot) ? TEXT("Saved") : TEXT("COULD NOT SAVE"));
			Go_();
		}
		break;
	case 1:
	case 4:
		if (Since > (Reload == 1 ? 7.0 : 2.0))
		{
			Count(TEXT("Before loading"));
			Say(Saves->LoadFromSlot(Slot) ? TEXT("Loaded") : TEXT("COULD NOT LOAD"));
			Go_();
		}
		break;
	case 2:
	case 5:
		if (Since > 1.0)
		{
			Count(TEXT("After loading"));
			Go_();
		}
		break;
	case 3:
		if (Deeds == 4 && StepTime - Began > 8.0)
		{
			Count(TEXT("Saving in the freed village"));
			Say(Saves->SaveToSlot(Slot) ? TEXT("Saved") : TEXT("COULD NOT SAVE"));
			Go_();
		}
		break;
	case 6:
		UGameplayStatics::DeleteGameInSlot(Slot, 0);
		Go_();
		break;
	default:
		break;
	}
}

bool UAOEFilmSubsystem::IsClear(const FVector& From, const FVector& To) const
{
	// A little lower and slimmer than he is: what he can squeeze past or step over is no wall.
	const FVector Lift(0.0, 0.0, -10.0);
	const FVector Level(To.X, To.Y, From.Z);
	FHitResult Met;
	return !GetWorld()->SweepSingleByObjectType(Met, From + Lift, Level + Lift, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeCapsule(33.f, 52.f));
}

void UAOEFilmSubsystem::FindRoute(const FVector& From, const FVector& To)
{
	// The shortest way over a coarse grid of steps, each of them felt out with his own body. Only the test player uses it, and only when something is in his way.
	constexpr double Pace = 85.0;
	constexpr int32 Reach = 34;
	constexpr int32 Wide = Reach * 2 + 1;
	Route.Reset();
	RouteTo = To;
	RouteAge = 0.f;
	const FVector Middle((From.X + To.X) * 0.5, (From.Y + To.Y) * 0.5, From.Z);
	const auto Place = [&](int32 Cell) { return Middle + FVector((Cell % Wide - Reach) * Pace, (Cell / Wide - Reach) * Pace, 0.0); };
	const auto CellAt = [&](const FVector& At) { return FMath::Clamp(FMath::RoundToInt32((At.Y - Middle.Y) / Pace) + Reach, 0, Wide - 1) * Wide + FMath::Clamp(FMath::RoundToInt32((At.X - Middle.X) / Pace) + Reach, 0, Wide - 1); };
	TArray<float> Cost;
	TArray<int32> Came;
	Cost.Init(TNumericLimits<float>::Max(), Wide * Wide);
	Came.Init(INDEX_NONE, Wide * Wide);
	struct FStep
	{
		float Guess;
		int32 Cell;
		bool operator<(const FStep& Other) const { return Guess < Other.Guess; }
	};
	TArray<FStep> Open;
	const int32 First = CellAt(From);
	const int32 Last = CellAt(To);
	Cost[First] = 0.f;
	Open.HeapPush({ 0.f, First });
	int32 Nearest = First;
	double Best = FVector::Dist2D(Place(First), To);
	for (int32 Tries = 0; Tries < 2600 && !Open.IsEmpty(); ++Tries)
	{
		FStep Now;
		Open.HeapPop(Now, EAllowShrinking::No);
		const FVector Here = Now.Cell == First ? From : Place(Now.Cell);
		const double Left = FVector::Dist2D(Here, To);
		if (Left < Best)
		{
			Best = Left;
			Nearest = Now.Cell;
		}
		if (Now.Cell == Last || Left < Pace * 1.5)
		{
			Nearest = Now.Cell;
			break;
		}
		for (int32 Side = 0; Side < 9; ++Side)
		{
			const int32 X = Now.Cell % Wide + Side % 3 - 1;
			const int32 Y = Now.Cell / Wide + Side / 3 - 1;
			if (Side == 4 || X < 0 || Y < 0 || X >= Wide || Y >= Wide)
			{
				continue;
			}
			const int32 Next = Y * Wide + X;
			const float Price = Cost[Now.Cell] + static_cast<float>(FVector::Dist2D(Here, Place(Next)));
			if (Price < Cost[Next] - 1.f && IsClear(Here, Place(Next)))
			{
				Cost[Next] = Price;
				Came[Next] = Now.Cell;
				Open.HeapPush({ Price + static_cast<float>(FVector::Dist2D(Place(Next), To)), Next });
			}
		}
	}
	for (int32 Cell = Nearest; Cell != INDEX_NONE && Cell != First; Cell = Came[Cell])
	{
		Route.Insert(Place(Cell), 0);
	}
}

bool UAOEFilmSubsystem::PlayStory(float DeltaTime)
{
	const UAOEInputConfig* Keys = Player->GetInputConfig();
	AAOEHUD* HUD = Player->GetHUD<AAOEHUD>();
	const auto Say = [this](const TCHAR* What)
	{
		const FVector At = Knight->GetActorLocation();
		Notes += FString::Printf(TEXT("%.2f,%d,%.0f,%.0f,%.0f,%d,%d,%s\n"), StepTime, Deeds, At.X, At.Y, Knight->GetAttributes()->GetHealth(), Crowd.Num(), Knight->GetCoins(), What);
		UE_LOG(LogAOE, Display, TEXT("Film: %s"), What);
	};
	const auto Next = [this, &Say](const TCHAR* What)
	{
		Say(What);
		++Deeds;
		Began = StepTime;
		Stuck = 0.f;
	};
	const double Since = StepTime - Began;
	AAOESiege* Siege = nullptr;
	for (TActorIterator<AAOESiege> It(GetWorld()); It; ++It)
	{
		Siege = *It;
	}
	if (!HUD || !Siege || StepTime > 420.f)
	{
		Say(TEXT("Gave up"));
		return false;
	}
	// Walks towards a place as somebody who can see the ground would: straight if the way is clear, and round the corners if it is not.
	const auto Head = [this, DeltaTime](const FVector& Goal)
	{
		const FVector Here = Knight->GetActorLocation();
		FVector To = Goal;
		RouteAge += DeltaTime;
		if (IsClear(Here, Goal))
		{
			Route.Reset();
		}
		else
		{
			if (RouteAge > 4.f || (Route.IsEmpty() && RouteAge > 1.f) || FVector::Dist2D(RouteTo, Goal) > 250.0)
			{
				FindRoute(Here, Goal);
			}
			while (Route.Num() > 1 && (FVector::Dist2D(Here, Route[0]) < 45.0 || IsClear(Here, Route[1])))
			{
				Route.RemoveAt(0);
			}
			To = Route.IsEmpty() ? Goal : Route[0];
		}
		Stuck = FVector::Dist2D(Here, LastSeen) < 60.0 * DeltaTime ? Stuck + DeltaTime : FMath::Max(0.f, Stuck - DeltaTime * 0.5f);
		LastSeen = Here;
		if (Stuck > 0.9f)
		{
			Around = -Around;
			Stuck = -1.1f;
		}
		const FVector Way = (To - Here).GetSafeNormal2D();
		Walk(Stuck < 0.f ? Way.RotateAngleAxis(80.0 * Around, FVector::UpVector) : Way);
		return FVector::Dist2D(Here, Goal);
	};
	if (FParse::Param(FCommandLine::Get(), TEXT("AOEReloadTest")))
	{
		CheckReload(Say);
	}
	switch (Deeds)
	{
	case 0:
		// He is lying in the dark. The film begins with that.
		Began = StepTime;
		Next(TEXT("Asleep"));
		break;
	case 1:
		if (HUD->GetMenu().IsOpen() && Since > 2.5)
		{
			if (FParse::Param(FCommandLine::Get(), TEXT("AOEPrologueOnly")))
			{
				Say(TEXT("The film is over"));
				return false;
			}
			FString Class = TEXT("Warrior");
			FParse::Value(FCommandLine::Get(), TEXT("AOEClass="), Class);
			Knight->GetProgression()->ChooseClass(FName(*Class));
			Player->ToggleMenu();
			Next(TEXT("Chose a class"));
		}
		break;
	case 2:
	{
		const AAOEPickup* Mine = nullptr;
		for (TActorIterator<AAOEPickup> It(GetWorld()); It; ++It)
		{
			Mine = !It->GetInteractionPrompt_Implementation(Knight.Get()).IsEmpty() ? *It : Mine;
		}
		if (Mine && Since > 1.5 && Head(Mine->GetActorLocation()) < 120.0)
		{
			Press(Keys->Interact, Blows++ % 10 == 0);
		}
		if (Knight->GetStaff()->GetWeapon() != EAOEWeaponKind::None)
		{
			Next(TEXT("Armed"));
		}
		break;
	}
	case 3:
	{
		// He always finds the closest, wherever it is, as a player would who follows the road.
		AAOEEnemy* Closest = nullptr;
		double Best = TNumericLimits<double>::Max();
		Crowd.Reset();
		for (TActorIterator<AAOEEnemy> It(GetWorld()); It; ++It)
		{
			if (It->IsAlive())
			{
				Crowd.Add(*It);
				const double Away = FVector::Dist2D(It->GetActorLocation(), Knight->GetActorLocation());
				if (Away < Best)
				{
					Best = Away;
					Closest = *It;
				}
			}
		}
		if (Siege->IsOver())
		{
			Next(TEXT("Freed"));
			break;
		}
		// Nothing is given to him here. If he falls he falls, and gets up where the game puts him, as anybody would.
		if (const bool bDown = Knight->GetAttributes()->GetHealth() <= 0.f; bDown != bFell)
		{
			bFell = bDown;
			Say(bDown ? TEXT("Died") : TEXT("Back on his feet"));
		}
		const bool bNear = Knight->GetStaff()->GetWeapon() == EAOEWeaponKind::Sword;
		if (!Closest)
		{
			Head(Marked(TEXT("well"), Arena));
			break;
		}
		PointAt(Closest->GetAimPoint(), DeltaTime);
		const double Wanted = bNear ? 150.0 : 620.0;
		// Shooting at a wall helps nobody: with something solid in between he walks on until he can see it.
		FHitResult Wall;
		const bool bHidden = GetWorld()->LineTraceSingleByObjectType(Wall, Knight->GetActorLocation() + FVector(0.0, 0.0, 30.0), Closest->GetActorLocation() + FVector(0.0, 0.0, 30.0), FCollisionObjectQueryParams(ECC_WorldStatic));
		if (Best > Wanted || (bHidden && Best > 150.0))
		{
			Head(Closest->GetActorLocation());
		}
		else if (!bNear && Best < 330.0)
		{
			Walk((Knight->GetActorLocation() - Closest->GetActorLocation()).GetSafeNormal2D());
		}
		Press(Keys->Attack, !bHidden && Best < (bNear ? 200.0 : 900.0));
		// Out of the way of a blow that is on its way, more often than not.
		if (Closest->GetState() == EAOEEnemyState::WindUp && Best < 260.0 && FMath::Frac(StepTime * 0.61) < 0.12)
		{
			Walk(FVector::CrossProduct(Closest->GetActorLocation() - Knight->GetActorLocation(), FVector::UpVector).GetSafeNormal());
			Press(Keys->Dodge, true);
		}
		break;
	}
	case 4:
		// First he stands in the square and watches the windows light.
		if (Since < 19.0)
		{
			if (Since > 2.0 && FVector::Dist2D(Knight->GetActorLocation(), Marked(TEXT("square"), Arena)) > 60.0)
			{
				Head(Marked(TEXT("square"), Arena));
			}
		}
		else if (Head(Marked(TEXT("counter"), Arena)) < 70.0)
		{
			Next(TEXT("At the counter"));
		}
		break;
	case 5:
		if (Since > 1.0 && !HUD->GetShop().IsOpen())
		{
			Press(Keys->Interact, Blows++ % 10 == 0);
		}
		if (HUD->GetShop().IsOpen())
		{
			Next(TEXT("Trading"));
		}
		break;
	case 6:
		if (Since > 2.0 && Blows >= 0)
		{
			Blows = -1;
			HUD->GetShop().MoveRow(1);
			Say(HUD->GetShop().Confirm(*Knight) ? TEXT("Bought a tunic") : TEXT("Could not buy the tunic"));
		}
		if (Since > 4.5)
		{
			Player->ToggleMenu();
			Next(TEXT("Done"));
		}
		break;
	default:
		return Since < 6.0;
	}
	return true;
}

bool UAOEFilmSubsystem::PlayMoves(float DeltaTime)
{
	const TArray<FCourseShot>& Shots = Course();
	if (Shown == INDEX_NONE || (Shots.IsValidIndex(Shown) && StepTime >= Algo::TransformAccumulate(Shots[Shown].Moves, &FCourseMove::Seconds, 0.f)))
	{
		++Shown;
		if (!Shots.IsValidIndex(Shown))
		{
			return false;
		}
		if (Shown == Shots.Num() / 2)
		{
			OpenFilm(TEXT("moves_b"));
		}
		StepTime = 0.f;
		const FCourseShot& Shot = Shots[Shown];
		FVector Spot = Arena + FVector(Shot.From, 0.0);
		FHitResult Floor;
		if (GetWorld()->LineTraceSingleByObjectType(Floor, Spot + FVector(0.0, 0.0, 250.0), Spot - FVector(0.0, 0.0, 400.0), FCollisionObjectQueryParams(ECC_WorldStatic)))
		{
			Spot = Floor.ImpactPoint;
		}
		Knight->TeleportTo(Spot + FVector(0.0, 0.0, 94.0), FRotator(0.0, Shot.Yaw, 0.0), false, true);
		Knight->GetCamera()->SetZoom(1300.f);
		Knight->GetCamera()->Snap();
		UE_LOG(LogAOE, Display, TEXT("Film: %s"), Shot.Name);
	}
	const UAOEInputConfig* Keys = Player->GetInputConfig();
	PointAt(Arena + FVector(1100.0, 0.0, 0.0), 1.f);
	float Left = StepTime;
	for (const FCourseMove& Move : Shots[Shown].Moves)
	{
		if (Left < Move.Seconds)
		{
			if (!Move.Way.IsNearlyZero())
			{
				Walk(FVector(Move.Way, 0.0));
			}
			Press(Keys->Walk, Move.Held == FCourseMove::Slow);
			Press(Keys->Sprint, Move.Held == FCourseMove::Sprint);
			Press(Keys->Attack, Move.Held == FCourseMove::Attack);
			Press(Keys->ChargedAttack, Move.Held == FCourseMove::Charge);
			Press(Keys->Dodge, Move.Held == FCourseMove::Dodge);
			break;
		}
		Left -= Move.Seconds;
	}

	const USkeletalMeshComponent* Body = Knight->GetMesh();
	const FVector Here = Knight->GetActorLocation();
	const double Ground = Here.Z - Knight->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	Notes += FString::Printf(TEXT("%s,%.4f,%.1f,%.1f,%.1f,%.1f"), Shots[Shown].Name, StepTime, Here.X, Here.Y, Knight->GetVelocity().Size2D(), Knight->GetActorRotation().Yaw);
	for (const TCHAR* Bone : { TEXT("foot_l"), TEXT("foot_r"), TEXT("ball_l"), TEXT("ball_r"), TEXT("pelvis"), TEXT("spine_03"), TEXT("head"), TEXT("cape_3") })
	{
		FVector At = Body->GetBoneIndex(Bone) == INDEX_NONE ? FVector::ZeroVector : Body->GetBoneLocation(Bone) - FVector(0.0, 0.0, Ground);
		if (At.IsZero() && FCString::Strncmp(Bone, TEXT("ball"), 4) == 0)
		{
			// The part of the foot that ought to stay put: 13 cm ahead of the ankle, at the sole.
			const FName Foot = Bone[5] == TEXT('l') ? TEXT("foot_l") : TEXT("foot_r");
			const FReferenceSkeleton& Bones = Body->GetSkeletalMeshAsset()->GetRefSkeleton();
			const FTransform Rest = FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones, Bones.FindBoneIndex(Foot));
			const FVector Ahead = Rest.GetRotation().UnrotateVector(FVector(0.0, 13.0, 1.0 - Rest.GetLocation().Z));
			At = Body->GetBoneLocation(Foot) + Body->GetBoneQuaternion(Foot).RotateVector(Ahead) - FVector(0.0, 0.0, Ground);
		}
		Notes += FString::Printf(TEXT(",%.2f,%.2f,%.2f"), At.X, At.Y, At.Z);
	}
	const UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(Body->GetAnimInstance());
	Notes += FString::Printf(TEXT(",%.1f,%s\n"), Body->GetBoneQuaternion(TEXT("spine_03")).Rotator().Yaw, Animation ? *Animation->DescribeMove() : TEXT(",0,0,1"));
	return true;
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
		if (!AOEStory::IsTold())
		{
			// The game begins in the field now. These films were all shot from the road, and still are.
			for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
			{
				if (It->ActorHasTag(TEXT("LaneStart")))
				{
					Knight->TeleportTo(It->GetActorLocation(), FRotator::ZeroRotator, false, true);
					Knight->GetCamera()->Snap();
				}
			}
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
		if (FParse::Param(FCommandLine::Get(), TEXT("AOEMoveFilm")))
		{
			bMoves = true;
			Shown = INDEX_NONE;
			Notes = TEXT("shot,time,x,y,speed,yaw,foot_l_x,foot_l_y,foot_l_z,foot_r_x,foot_r_y,foot_r_z,ball_l_x,ball_l_y,ball_l_z,ball_r_x,ball_r_y,ball_r_z,pelvis_x,pelvis_y,pelvis_z,chest_x,chest_y,chest_z,head_x,head_y,head_z,cape_x,cape_y,cape_z,chest_yaw,move,move_time,switches,stride\n");
			FApp::SetFixedDeltaTime(1.0 / 60.0);
			FApp::SetUseFixedTimeStep(true);
			OpenFilm(TEXT("moves_a"));
			Go(EStep::Moves);
			return;
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("AOECreatureFilm")))
		{
			bCreature = true;
			bHollows = true;
			Shown = INDEX_NONE;
			Notes = TEXT("shot,time,state,x,y,yaw,speed,away,health,action,foot_l_x,foot_l_y,foot_r_x,foot_r_y,head,foot_l_z,foot_r_z,his_health,ball_l_x,ball_l_y,ball_l_z,ball_r_x,ball_r_y,ball_r_z\n");
			FApp::SetFixedDeltaTime(1.0 / 30.0);
			FApp::SetUseFixedTimeStep(true);
			OpenFilm(TEXT("creature"));
			Go(EStep::Creature);
			return;
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("AOEStoryFilm")))
		{
			Notes = TEXT("time,step,x,y,health,left,coins,what\n");
			FApp::SetFixedDeltaTime(1.0 / 30.0);
			FApp::SetUseFixedTimeStep(true);
			// One film for each class, so that two can be made in a row.
			FString Class;
			FParse::Value(FCommandLine::Get(), TEXT("AOEClass="), Class);
			StoryName = Class.IsEmpty() ? FString(TEXT("story")) : TEXT("story_") + Class.ToLower();
			OpenFilm(*StoryName);
			Deeds = 0;
			AOEStory::IsHeld() = false;
			Go(EStep::Story);
			return;
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("AOEPlaceFilm")))
		{
			Shown = INDEX_NONE;
			FApp::SetFixedDeltaTime(1.0 / 30.0);
			FApp::SetUseFixedTimeStep(true);
			OpenFilm(TEXT("place"));
			Go(EStep::Place);
			return;
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("AOETownFilm")))
		{
			Shown = INDEX_NONE;
			Notes = TEXT("time,part,x,y,speed,left,offered,villager_x,villager_y,villager_speed\n");
			FApp::SetFixedDeltaTime(1.0 / 30.0);
			FApp::SetUseFixedTimeStep(true);
			OpenFilm(TEXT("town"));
			Go(EStep::Town);
			return;
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("AOESchoolFilm")))
		{
			Shown = INDEX_NONE;
			bHollows = true;
			FApp::SetFixedDeltaTime(1.0 / 30.0);
			FApp::SetUseFixedTimeStep(true);
			OpenFilm(TEXT("schools"));
			Go(EStep::Schools);
			return;
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("AOEDeathTest")))
		{
			Shown = INDEX_NONE;
			bHollows = true;
			bWhole = true;
			Notes = TEXT("blood,way,creatures,died,xp,xp_expected,coins,coins_least,coins_most,marks,after_a_blow_at_the_dead,verdict\n");
			FApp::SetFixedDeltaTime(1.0 / 30.0);
			FApp::SetUseFixedTimeStep(true);
			OpenFilm(TEXT("deaths"));
			Go(EStep::Deaths);
			return;
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("AOEPeopleFilm")))
		{
			bCreature = true; // The middle of the picture is enough.
			Shown = INDEX_NONE;
			FApp::SetFixedDeltaTime(1.0 / 30.0);
			FApp::SetUseFixedTimeStep(true);
			OpenFilm(TEXT("people"));
			Go(EStep::People);
			return;
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("AOESpeedTest")))
		{
			Shown = INDEX_NONE;
			Began = 0.0;
			Go(EStep::Speed);
			return;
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
	case EStep::Surfaces:
	case EStep::Settings:
		switch (Step)
		{
		case EStep::Walk: PlayWalk(DeltaTime); break;
		case EStep::Fight: PlayFight(DeltaTime); break;
		case EStep::Surfaces: PlaySurfaces(); break;
		default: PlaySettings(DeltaTime); break;
		}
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
			ClearCrowd();
			GetWorld()->GetSubsystem<UAOEMarksSubsystem>()->ClearBlood();
			OpenFilm(TEXT("surfaces"));
			Shown = INDEX_NONE;
			Go(EStep::Surfaces);
		}
		else if (Step == EStep::Surfaces && StepTime >= SurfaceSeconds * 5.f - 0.05f)
		{
			OpenFilm(TEXT("settings"));
			Shown = INDEX_NONE;
			Go(EStep::Settings);
		}
		else if (Step == EStep::Settings && StepTime >= SettingSeconds * 3.f - 0.05f)
		{
			Film.Reset();
			FFileHelper::SaveStringToFile(Notes, *(Folder() / TEXT("camera.csv")));
			FApp::SetUseFixedTimeStep(false);
			ForceGore(2);
			ClearCrowd();
			Knight->GetCamera()->SetZoom(1850.f);
			Summon(12, false);
			GetWorld()->GetSubsystem<UAOEBenchmarkSubsystem>()->Start(MeasureSeconds, TEXT("lane fight, 12 stand-ins, full gore"));
			Began = FPlatformTime::Seconds();
			Go(EStep::Measure);
		}
		break;
	case EStep::Moves:
		if (PlayMoves(DeltaTime))
		{
			FScreenshotRequest::RequestScreenshot(FString(TEXT("film")), false, false);
			break;
		}
		Film.Reset();
		FFileHelper::SaveStringToFile(Notes, *(Folder() / TEXT("moves.csv")));
		FApp::SetUseFixedTimeStep(false);
		Go(EStep::Done);
		UE_LOG(LogAOE, Display, TEXT("Film: finished"));
		UKismetSystemLibrary::QuitGame(this, Player.Get(), EQuitPreference::Quit, false);
		break;
	case EStep::Creature:
		if (PlayCreature(DeltaTime))
		{
			FScreenshotRequest::RequestScreenshot(FString(TEXT("film")), false, false);
			break;
		}
		Film.Reset();
		FFileHelper::SaveStringToFile(Notes, *(Folder() / TEXT("creature.csv")));
		FApp::SetUseFixedTimeStep(false);
		ClearCrowd();
		Knight->TeleportTo(Arena + FVector(0.0, 0.0, 94.0), FRotator::ZeroRotator, false, true);
		Knight->GetCamera()->SetZoom(1850.f);
		Summon(1, false);
		GetWorld()->GetSubsystem<UAOEBenchmarkSubsystem>()->Start(MeasureSeconds, TEXT("lane, 1 Ashen Hollow"));
		Began = FPlatformTime::Seconds();
		Go(EStep::CreatureCount);
		break;
	case EStep::Place:
		if (PlayPlace(DeltaTime))
		{
			FScreenshotRequest::RequestScreenshot(FString(TEXT("film")), false, false);
			break;
		}
		Film.Reset();
		FApp::SetUseFixedTimeStep(false);
		[[fallthrough]];
	case EStep::PlaceDry:
		if (Step == EStep::Place || FPlatformTime::Seconds() - Began > MeasureSeconds + 4.0)
		{
			// The same view twice: what the village costs, and what the rain adds.
			const bool bRain = Step == EStep::PlaceDry;
			if (UAOEWeatherSubsystem* Weather = GetWorld()->GetSubsystem<UAOEWeatherSubsystem>())
			{
				Weather->SetWeather(bRain ? EAOEWeather::HeavyRain : EAOEWeather::Overcast, 0.f);
				Weather->Settle();
			}
			Knight->TeleportTo(Marked(TEXT("counter"), Arena) + FVector(-120.0, -90.0, 110.0), FRotator::ZeroRotator, false, true);
			Knight->GetCamera()->SetZoom(1850.f);
			GetWorld()->GetSubsystem<UAOEBenchmarkSubsystem>()->Start(MeasureSeconds, bRain ? TEXT("village, nobody, heavy rain") : TEXT("village, nobody, dry"));
			Began = FPlatformTime::Seconds();
			Go(bRain ? EStep::PlaceRain : EStep::PlaceDry);
		}
		break;
	case EStep::Story:
		if (PlayStory(DeltaTime))
		{
			FScreenshotRequest::RequestScreenshot(FString(TEXT("film")), false, false);
			break;
		}
		Film.Reset();
		FFileHelper::SaveStringToFile(Notes, *(Folder() / (StoryName + TEXT(".csv"))));
		FApp::SetUseFixedTimeStep(false);
		Go(EStep::Done);
		UE_LOG(LogAOE, Display, TEXT("Film: finished"));
		UKismetSystemLibrary::QuitGame(this, Player.Get(), EQuitPreference::Quit, false);
		break;
	case EStep::Town:
		if (PlayTown(DeltaTime))
		{
			FScreenshotRequest::RequestScreenshot(FString(TEXT("film")), false, false);
			break;
		}
		Film.Reset();
		FFileHelper::SaveStringToFile(Notes, *(Folder() / TEXT("town.csv")));
		FApp::SetUseFixedTimeStep(false);
		Go(EStep::Done);
		UE_LOG(LogAOE, Display, TEXT("Film: finished"));
		UKismetSystemLibrary::QuitGame(this, Player.Get(), EQuitPreference::Quit, false);
		break;
	case EStep::Deaths:
		if (PlayDeaths(DeltaTime))
		{
			FScreenshotRequest::RequestScreenshot(FString(TEXT("film")), false, false);
			break;
		}
		Film.Reset();
		FFileHelper::SaveStringToFile(Notes, *(Folder() / TEXT("deaths.csv")));
		ForceGore(2);
		FApp::SetUseFixedTimeStep(false);
		Go(EStep::Done);
		UE_LOG(LogAOE, Display, TEXT("Film: finished, %d deaths were not as they should be"), Failed);
		UKismetSystemLibrary::QuitGame(this, Player.Get(), EQuitPreference::Quit, false);
		break;
	case EStep::People:
	case EStep::Schools:
		if (Step == EStep::People ? PlayPeople(DeltaTime) : PlaySchools(DeltaTime))
		{
			FScreenshotRequest::RequestScreenshot(FString(TEXT("film")), false, false);
			break;
		}
		Film.Reset();
		FApp::SetUseFixedTimeStep(false);
		Go(EStep::Done);
		UE_LOG(LogAOE, Display, TEXT("Film: finished"));
		UKismetSystemLibrary::QuitGame(this, Player.Get(), EQuitPreference::Quit, false);
		break;
	case EStep::Speed:
		KeepCasting(DeltaTime);
		if (FPlatformTime::Seconds() - Began > 14.0)
		{
			// One view, one thing taken away at a time, so that what it cost can be read off.
			struct FTry { const TCHAR* Name; bool bVillagers; bool bPlants; bool bMoonShadow; const TCHAR* Setting; float Value; bool bSquare; int32 Spells; };
			static const FTry Tries[] = {
				{ TEXT("speed, settling in"), true, true, true, nullptr, 0.f, false, 0 },
				{ TEXT("speed, by the stall"), true, true, true, nullptr, 0.f, false, 0 },
				{ TEXT("speed, by the stall, every lamp casts shadows"), true, true, true, TEXT("AOE.LampShadows"), -1.f, false, 0 },
				{ TEXT("speed, by the stall, no villagers"), false, true, true, nullptr, 0.f, false, 0 },
				{ TEXT("speed, the square"), true, true, true, nullptr, 0.f, true, 0 },
				{ TEXT("speed, the square, no villagers"), false, true, true, nullptr, 0.f, true, 0 },
				{ TEXT("speed, the square, 3 spells at once"), true, true, true, nullptr, 0.f, true, 3 },
				{ TEXT("speed, the square, 8 spells at once"), true, true, true, nullptr, 0.f, true, 8 },
				{ TEXT("speed, the square, 15 spells at once"), true, true, true, nullptr, 0.f, true, 15 },
				{ TEXT("speed, by the stall, again"), true, true, true, nullptr, 0.f, false, 0 },
			};
			if (IConsoleVariable* Setting = Changed.IsEmpty() ? nullptr : IConsoleManager::Get().FindConsoleVariable(*Changed))
			{
				Setting->Set(WasSetTo, ECVF_SetByConsole);
			}
			Changed.Reset();
			if (++Shown >= static_cast<int32>(UE_ARRAY_COUNT(Tries)))
			{
				Go(EStep::Done);
				UE_LOG(LogAOE, Display, TEXT("Film: finished"));
				UKismetSystemLibrary::QuitGame(this, Player.Get(), EQuitPreference::Quit, false);
				break;
			}
			const FTry& Try = Tries[Shown];
			Knight->TeleportTo(Try.bSquare ? Marked(TEXT("square"), Arena) + FVector(0.0, 0.0, 110.0) : Marked(TEXT("counter"), Arena) + FVector(-120.0, -90.0, 110.0), FRotator::ZeroRotator, false, true);
			Knight->GetCamera()->SetZoom(1850.f);
			Casting = Try.Spells;
			for (TActorIterator<AActor> It(GetWorld()); It; ++It)
			{
				if (It->IsA<AAOEResident>())
				{
					It->SetActorHiddenInGame(!Try.bVillagers);
				}
				else if (It->IsA<AAOEScatter>())
				{
					It->SetActorHiddenInGame(!Try.bPlants);
				}
				else if (const ADirectionalLight* Moon = Cast<ADirectionalLight>(*It))
				{
					Moon->GetLightComponent()->SetCastShadows(Try.bMoonShadow);
				}
			}
			UE_LOG(LogAOE, Display, TEXT("Film: %s"), Try.Name);
			if (IConsoleVariable* Setting = Try.Setting ? IConsoleManager::Get().FindConsoleVariable(Try.Setting) : nullptr)
			{
				Changed = Try.Setting;
				WasSetTo = Setting->GetFloat();
				Setting->Set(Try.Value, ECVF_SetByConsole);
			}
			GetWorld()->GetSubsystem<UAOEBenchmarkSubsystem>()->Start(10.f, Try.Name);
			Began = FPlatformTime::Seconds();
		}
		break;
	case EStep::PlaceRain:
		if (FPlatformTime::Seconds() - Began > MeasureSeconds + 4.0)
		{
			Go(EStep::Done);
			UE_LOG(LogAOE, Display, TEXT("Film: finished"));
			UKismetSystemLibrary::QuitGame(this, Player.Get(), EQuitPreference::Quit, false);
		}
		break;
	case EStep::CreatureCount:
		// Nobody strikes here: one dead creature would leave nothing to measure.
		if (FPlatformTime::Seconds() - Began > MeasureSeconds + 4.0)
		{
			ClearCrowd();
			Summon(12, false);
			GetWorld()->GetSubsystem<UAOEBenchmarkSubsystem>()->Start(MeasureSeconds, TEXT("lane fight, 12 Ashen Hollows, full gore"));
			Began = FPlatformTime::Seconds();
			Go(EStep::Measure);
		}
		break;
	case EStep::Measure:
	case EStep::MeasureMore:
		if (const AAOEEnemy* Enemy = Nearest())
		{
			PointAt(Enemy->GetAimPoint(), DeltaTime);
		}
		Press(Player->GetInputConfig()->Attack, true);
		if (FPlatformTime::Seconds() - Began > MeasureSeconds + 4.0)
		{
			if (Step == EStep::Measure)
			{
				ClearCrowd();
				Summon(24, false);
				GetWorld()->GetSubsystem<UAOEBenchmarkSubsystem>()->Start(MeasureSeconds, bHollows ? TEXT("lane fight, 24 Ashen Hollows, full gore") : TEXT("lane fight, 24 stand-ins, full gore"));
				Began = FPlatformTime::Seconds();
				Go(EStep::MeasureMore);
				break;
			}
			Go(EStep::Done);
			UE_LOG(LogAOE, Display, TEXT("Film: finished"));
			UKismetSystemLibrary::QuitGame(this, Player.Get(), EQuitPreference::Quit, false);
		}
		break;
	default:
		break;
	}
}
