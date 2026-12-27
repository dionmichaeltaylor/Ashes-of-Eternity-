#include "World/AOEWeatherSubsystem.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	const TCHAR* const WeatherNames[] = { TEXT("Overcast"), TEXT("LightRain"), TEXT("HeavyRain"), TEXT("Gusts"), TEXT("GroundFog"), TEXT("Clearing") };
	static_assert(UE_ARRAY_COUNT(WeatherNames) == static_cast<int32>(EAOEWeather::Count));

	bool ReadWeather(const FString& Name, EAOEWeather& Out)
	{
		for (int32 Index = 0; Index < static_cast<int32>(EAOEWeather::Count); ++Index)
		{
			if (Name.Equals(WeatherNames[Index], ESearchCase::IgnoreCase))
			{
				Out = static_cast<EAOEWeather>(Index);
				return true;
			}
		}
		return false;
	}

	/** The way the wind blows, across the picture and a little towards the eye, so rain slants the same way all evening. */
	const FVector WindWay = FVector(0.80, -0.60, 0.0);
	constexpr float Breeze = 34.f;

	/** Sheets of falling water between the eye and the ground: share of the way to him, size of the streaks, how many. */
	struct FSheet { float Share; float Scale; float Much; float Speed; };
	constexpr FSheet RainSheets[] = { { 0.42f, 1.f, 0.55f, 1.f }, { 0.66f, 0.72f, 0.80f, 0.86f }, { 0.88f, 0.50f, 1.f, 0.72f } };

	FAutoConsoleCommandWithWorldAndArgs WeatherCommand(TEXT("AOE.Weather"), TEXT("AOE.Weather <Overcast|LightRain|HeavyRain|Gusts|GroundFog|Clearing|Auto> [seconds]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			UAOEWeatherSubsystem* Weather = World ? World->GetSubsystem<UAOEWeatherSubsystem>() : nullptr;
			EAOEWeather Kind;
			if (!Weather || Args.IsEmpty())
			{
				return;
			}
			if (Args[0].Equals(TEXT("Auto"), ESearchCase::IgnoreCase))
			{
				Weather->Release();
			}
			else if (ReadWeather(Args[0], Kind))
			{
				Weather->SetWeather(Kind, Args.Num() > 1 ? FCString::Atof(*Args[1]) : 12.f);
			}
			else
			{
				UE_LOG(LogAOE, Warning, TEXT("No weather called %s."), *Args[0]);
			}
		}));
}

const FAOEWeatherState& UAOEWeatherSubsystem::Aim(EAOEWeather Which)
{
	static const TArray<FAOEWeatherState> Table = []()
	{
		auto Make = [](float InRain, float InCloud, float InFog, float InWind, float InGusting)
		{
			FAOEWeatherState State;
			State.Rain = InRain;
			State.Cloud = InCloud;
			State.Fog = InFog;
			State.Wind = InWind;
			State.Gusting = InGusting;
			return State;
		};
		return TArray<FAOEWeatherState>{ Make(0.f, 0.f, 1.f, 1.f, 0.35f), Make(0.38f, 0.22f, 1.25f, 1.2f, 0.4f), Make(1.f, 0.45f, 1.6f, 2.0f, 0.55f), Make(0.f, 0.12f, 0.9f, 2.7f, 1.f), Make(0.f, 0.16f, 2.7f, 0.45f, 0.15f), Make(0.f, 0.06f, 1.35f, 0.85f, 0.3f) };
	}();
	return Table[FMath::Clamp(static_cast<int32>(Which), 0, Table.Num() - 1)];
}

UAOEWeatherSubsystem* UAOEWeatherSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAOEWeatherSubsystem>() : nullptr;
}

FVector UAOEWeatherSubsystem::GetWind(const UObject* WorldContext)
{
	const UAOEWeatherSubsystem* Weather = Get(WorldContext);
	return Weather ? Weather->Wind : WindWay * Breeze;
}

bool UAOEWeatherSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAOEWeatherSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAOEWeatherSubsystem, STATGROUP_Tickables);
}

void UAOEWeatherSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	Shared = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/World/MPC_View.MPC_View"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	for (TActorIterator<ADirectionalLight> It(&InWorld); It; ++It)
	{
		Sun = *It;
		SunBase = It->GetLightComponent()->Intensity;
		break;
	}
	for (TActorIterator<ASkyLight> It(&InWorld); It; ++It)
	{
		Sky = *It;
		SkyBase = It->GetLightComponent()->Intensity;
		break;
	}
	for (TActorIterator<AExponentialHeightFog> It(&InWorld); It; ++It)
	{
		Fog = *It;
		FogBase = It->GetComponent()->FogDensity;
		break;
	}
	Stay = Random.FRandRange(70.f, 110.f);

	const TCHAR* Line = FCommandLine::Get();
	// Films and measurements are compared with earlier ones, so the weather keeps still for them.
	bHeld = FParse::Param(Line, TEXT("AOEFilm")) || FParse::Param(Line, TEXT("AOEMoveFilm")) || FParse::Param(Line, TEXT("AOECreatureFilm")) || FParse::Param(Line, TEXT("AOEPlaceFilm")) || FParse::Param(Line, TEXT("AOETownFilm")) || FParse::Param(Line, TEXT("AOEPeopleFilm")) || FParse::Param(Line, TEXT("AOESchoolFilm")) || FParse::Param(Line, TEXT("AOEDeathTest")) || FParse::Param(Line, TEXT("AOESpeedTest"));
	FString Asked;
	EAOEWeather First;
	if (FParse::Value(Line, TEXT("AOEWeather="), Asked) && ReadWeather(Asked, First))
	{
		SetWeather(First, 0.f);
		Settle();
	}
}

void UAOEWeatherSubsystem::Deinitialize()
{
	if (IsValid(Stage))
	{
		Stage->Destroy();
	}
	Super::Deinitialize();
}

void UAOEWeatherSubsystem::SetWeather(EAOEWeather InKind, float Seconds, bool bHold)
{
	From = Now;
	Kind = InKind;
	Change = 0.f;
	ChangeSeconds = FMath::Max(Seconds, 0.01f);
	bHeld = bHold;
	Stay = Random.FRandRange(70.f, 140.f) + Seconds;
	UE_LOG(LogAOE, Display, TEXT("Weather: %s, over %.0f seconds"), WeatherNames[static_cast<int32>(Kind)], Seconds);
	OnWeather.Broadcast(Kind);
}

void UAOEWeatherSubsystem::Settle()
{
	Change = 1.f;
	Now = Aim(Kind);
	Wet = Now.Rain > 0.f ? FMath::Min(1.f, 0.55f + Now.Rain * 0.5f) : (Kind == EAOEWeather::Clearing ? 0.85f : 0.f);
	Pool = Now.Rain > 0.f ? FMath::Min(1.f, 0.35f + Now.Rain * 0.7f) : (Kind == EAOEWeather::Clearing ? 0.8f : 0.f);
}

void UAOEWeatherSubsystem::Wander()
{
	// Rain is led up to and tails off. It never starts out of a still sky at full strength.
	const float Luck = Random.FRand();
	EAOEWeather Next = EAOEWeather::Overcast;
	switch (Kind)
	{
	case EAOEWeather::Overcast: Next = Luck < 0.45f ? EAOEWeather::LightRain : (Luck < 0.75f ? EAOEWeather::Gusts : EAOEWeather::GroundFog); break;
	case EAOEWeather::Gusts: Next = Luck < 0.60f ? EAOEWeather::LightRain : EAOEWeather::Overcast; break;
	case EAOEWeather::LightRain: Next = Luck < 0.55f ? EAOEWeather::HeavyRain : EAOEWeather::Clearing; break;
	case EAOEWeather::HeavyRain: Next = Luck < 0.60f ? EAOEWeather::LightRain : EAOEWeather::Clearing; break;
	case EAOEWeather::Clearing: Next = Luck < 0.45f ? EAOEWeather::GroundFog : EAOEWeather::Overcast; break;
	default: break;
	}
	SetWeather(Next, Random.FRandRange(14.f, 24.f), false);
}

void UAOEWeatherSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Step = FMath::Min(DeltaTime, 0.1f);
	Clock += Step;
	if (!bHeld && (Stay -= Step) <= 0.f)
	{
		Wander();
	}

	Change = FMath::Min(1.f, Change + Step / ChangeSeconds);
	const float Blend = FMath::SmoothStep(0.f, 1.f, Change);
	const FAOEWeatherState& Goal = Aim(Kind);
	Now.Rain = FMath::Lerp(From.Rain, Goal.Rain, Blend);
	Now.Cloud = FMath::Lerp(From.Cloud, Goal.Cloud, Blend);
	Now.Fog = FMath::Lerp(From.Fog, Goal.Fog, Blend);
	Now.Wind = FMath::Lerp(From.Wind, Goal.Wind, Blend);
	Now.Gusting = FMath::Lerp(From.Gusting, Goal.Gusting, Blend);

	// Cloth and wood soak in half a minute and take minutes to dry. Puddles lag behind both ways.
	Wet = Now.Rain > 0.02f ? FMath::Min(1.f, Wet + Step * (0.012f + 0.045f * Now.Rain)) : FMath::Max(0.f, Wet - Step / 150.f);
	Pool = Now.Rain > 0.02f ? FMath::Min(1.f, Pool + Step * 0.022f * Now.Rain) : FMath::Max(0.f, Pool - Step / 260.f);

	// Slow swells with quicker ones riding on them. Never quite still, never a beat you could count.
	const float Slow = FMath::PerlinNoise1D(Clock * 0.17f) * 1.6f;
	const float Quick = FMath::PerlinNoise1D(Clock * 0.61f + 40.f);
	Gust = FMath::Max(0.12f, 1.f + Now.Gusting * (Slow + 0.5f * Quick));
	const float Force = Now.Wind * Gust;
	const float Veer = FMath::PerlinNoise1D(Clock * 0.09f + 90.f) * 0.5f;
	Wind = WindWay.RotateAngleAxis(FMath::RadiansToDegrees(Veer), FVector::UpVector) * (Breeze * Force);
	Blown += Step * FMath::Min(Force, 4.f);

	if (Shared)
	{
		if (UMaterialParameterCollectionInstance* Values = GetWorld()->GetParameterCollectionInstance(Shared))
		{
			Values->SetScalarParameterValue(TEXT("Rain"), Now.Rain);
			Values->SetScalarParameterValue(TEXT("Wet"), Wet);
			Values->SetScalarParameterValue(TEXT("Pool"), Pool);
			Values->SetVectorParameterValue(TEXT("Wind"), FLinearColor(static_cast<float>(Wind.X), static_cast<float>(Wind.Y), Force, Blown));
		}
	}
	Light();
	Sound();
	if (Now.Rain > 0.01f && Sheets.IsEmpty())
	{
		BuildSheets();
	}
	MoveSheets();
}

void UAOEWeatherSubsystem::Light()
{
	// Only when it has changed enough to see: each change makes the renderer redo work.
	if (FMath::Abs(Now.Cloud - LastLit) > 0.004f)
	{
		LastLit = Now.Cloud;
		if (ADirectionalLight* Lamp = Sun.Get())
		{
			Lamp->GetLightComponent()->SetIntensity(SunBase * (1.f - 0.62f * Now.Cloud));
		}
		if (ASkyLight* Dome = Sky.Get())
		{
			Dome->GetLightComponent()->SetIntensity(SkyBase * (1.f - 0.22f * Now.Cloud));
		}
	}
	if (FMath::Abs(Now.Fog - LastFog) > 0.01f)
	{
		LastFog = Now.Fog;
		if (AExponentialHeightFog* Air = Fog.Get())
		{
			Air->GetComponent()->SetFogDensity(FogBase * Now.Fog);
		}
	}
}

void UAOEWeatherSubsystem::Sound()
{
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		// Two recordings of rain cross over, so heavy rain is a different sound and not only a louder one.
		Audio->SetLayer(this, TEXT("rain_light"), 0.55f * FMath::Clamp(Now.Rain * 2.6f, 0.f, 1.f) * (1.f - 0.55f * FMath::SmoothStep(0.45f, 1.f, Now.Rain)));
		Audio->SetLayer(this, TEXT("rain_heavy"), 0.62f * FMath::SmoothStep(0.30f, 1.f, Now.Rain));
		Audio->SetLayer(this, TEXT("drips"), 0.40f * FMath::Clamp(Pool * 1.4f, 0.f, 1.f) * (1.f - FMath::SmoothStep(0.10f, 0.55f, Now.Rain)));
		Audio->SetLayer(this, TEXT("gusts"), 0.50f * FMath::Clamp((Now.Wind * Gust - 1.5f) / 2.4f, 0.f, 1.f));
	}
}

void UAOEWeatherSubsystem::BuildSheets()
{
	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UMaterialInterface* Look = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/World/M_Rain.M_Rain"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Plane || !Look)
	{
		UE_CLOG(!Look, LogAOE, Warning, TEXT("Rain cannot be seen: /Game/World/M_Rain is missing. Run the weather stage of Tools/setup_project.py."));
		Sheets.Add(nullptr); // Said once is enough.
		return;
	}
	Stage = GetWorld()->SpawnActor<AActor>();
	USceneComponent* Root = NewObject<USceneComponent>(Stage);
	Stage->SetRootComponent(Root);
	Root->RegisterComponent();
	for (const FSheet& Each : RainSheets)
	{
		UStaticMeshComponent* Sheet = NewObject<UStaticMeshComponent>(Stage);
		Sheet->SetStaticMesh(Plane);
		Sheet->SetupAttachment(Root);
		Sheet->SetUsingAbsoluteLocation(true);
		Sheet->SetUsingAbsoluteRotation(true);
		Sheet->SetUsingAbsoluteScale(true);
		Sheet->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Sheet->SetCastShadow(false);
		Sheet->bReceivesDecals = false;
		Sheet->SetTranslucentSortPriority(5);
		UMaterialInstanceDynamic* Own = UMaterialInstanceDynamic::Create(Look, this);
		Own->SetScalarParameterValue(TEXT("Scale"), Each.Scale);
		Own->SetScalarParameterValue(TEXT("Much"), Each.Much);
		Own->SetScalarParameterValue(TEXT("Speed"), Each.Speed);
		Own->SetScalarParameterValue(TEXT("Seed"), Each.Share * 57.f);
		Sheet->SetMaterial(0, Own);
		Sheet->RegisterComponent();
		Sheets.Add(Sheet);
		SheetLooks.Add(Own);
	}
}

void UAOEWeatherSubsystem::MoveSheets()
{
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	const bool bShown = Now.Rain > 0.01f && Eye && Player;
	for (int32 Index = 0; Index < SheetLooks.Num(); ++Index)
	{
		UStaticMeshComponent* Sheet = Sheets[Index];
		Sheet->SetVisibility(bShown);
		if (!bShown)
		{
			continue;
		}
		const FVector From_ = Eye->GetCameraLocation();
		const FRotator Turn = Eye->GetCameraRotation();
		// In the game the eye is always far above him. A film goes close, and there the same streaks would be as thick as posts.
		const double Focus = Eye->GetViewTarget() == Player ? FVector::Dist(From_, Player->GetActorLocation()) : 520.0;
		const double Far = Focus * RainSheets[Index].Share;
		SheetLooks[Index]->SetScalarParameterValue(TEXT("Scale"), RainSheets[Index].Scale * static_cast<float>(FMath::Clamp(Focus / 1500.0, 0.2, 1.0)));
		// Wide enough for the corners at any width of screen. The streaks are drawn from the world's own position, so the sheet may move with the eye without dragging the rain along.
		const double Half = Far * FMath::Tan(FMath::DegreesToRadians(Eye->GetFOVAngle() * 0.5)) * 1.25;
		const FRotationMatrix Axes(Turn);
		Sheet->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZX(-Axes.GetUnitAxis(EAxis::X), Axes.GetUnitAxis(EAxis::Y)).ToQuat(), From_ + Axes.GetUnitAxis(EAxis::X) * Far, FVector(Half * 2.0 / 100.0, Half * 2.0 / 100.0, 1.0)));
		SheetLooks[Index]->SetScalarParameterValue(TEXT("Rain"), Now.Rain);
		SheetLooks[Index]->SetVectorParameterValue(TEXT("Fall"), FLinearColor(static_cast<float>(Wind.X), static_cast<float>(Wind.Y), -820.f, 0.f));
	}
}
