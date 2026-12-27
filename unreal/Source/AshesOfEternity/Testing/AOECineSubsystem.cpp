#include "Testing/AOECineSubsystem.h"

#include "Animation/AOEAnimInstance.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshesOfEternity.h"
#include "Enemies/AOEEnemy.h"
#include "Enemies/AOEEnemyDefinition.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/GameViewportClient.h"
#include "Engine/HitResult.h"
#include "Engine/PointLight.h"
#include "Engine/SkyLight.h"
#include "Engine/SpotLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/AOEFxSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Async/ParallelFor.h"
#include "ImageUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "World/AOEAmbience.h"
#include "World/AOEStory.h"
#include "World/AOEWeatherSubsystem.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#include "ShaderCompiler.h"
#endif

namespace
{
	constexpr float PicturesPerSecond = 24.f;
	/** The shutter is open for half of each picture, as on a real camera. */
	constexpr float Shutter = 0.5f;

	/** Light, from what a screen is told. Sixteen bits. */
	const TArray<uint32>& ToLight()
	{
		static const TArray<uint32> Table = []
		{
			TArray<uint32> Out;
			Out.SetNum(256);
			for (int32 Index = 0; Index < 256; ++Index)
			{
				Out[Index] = static_cast<uint32>(FMath::RoundToInt(65535.f * FMath::Pow(static_cast<float>(Index) / 255.f, 2.2f)));
			}
			return Out;
		}();
		return Table;
	}

	float Number(const TArray<FString>& Words, int32 Index, float Else = 0.f)
	{
		return Words.IsValidIndex(Index) ? FCString::Atof(*Words[Index]) : Else;
	}

	FVector Place(const TArray<FString>& Words, int32 Index)
	{
		return FVector(Number(Words, Index), Number(Words, Index + 1), Number(Words, Index + 2));
	}

	void Want(const TCHAR* Name, float Value)
	{
		if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Variable->Set(Value, ECVF_SetByConsole);
		}
		else
		{
			UE_LOG(LogAOE, Warning, TEXT("Cine: there is no %s"), Name);
		}
	}
}

bool UAOECineSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	return Super::ShouldCreateSubsystem(Outer) && FParse::Param(FCommandLine::Get(), TEXT("AOECineFilm"));
}

TStatId UAOECineSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAOECineSubsystem, STATGROUP_Tickables);
}

void UAOECineSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (InWorld.IsGameWorld())
	{
		PictureHandle = UGameViewportClient::OnScreenshotCaptured().AddUObject(this, &UAOECineSubsystem::OnPicture);
		FParse::Value(FCommandLine::Get(), TEXT("AOECineSamples="), Samples);
		Samples = FMath::Clamp(Samples, 2, 256);
		Exposed = FMath::Max(1, FMath::RoundToInt(Samples * Shutter));
	}
}

void UAOECineSubsystem::Deinitialize()
{
	UGameViewportClient::OnScreenshotCaptured().Remove(PictureHandle);
	Film.Reset();
	FApp::SetUseFixedTimeStep(false);
	Super::Deinitialize();
}

bool UAOECineSubsystem::Read()
{
	TArray<FString> Lines;
	if (!FFileHelper::LoadFileToStringArray(Lines, *(FPaths::ProjectSavedDir() / TEXT("Cine/film.txt"))))
	{
		UE_LOG(LogAOE, Error, TEXT("Cine: there is no Saved/Cine/film.txt"));
		return false;
	}
	FString Only;
	FParse::Value(FCommandLine::Get(), TEXT("AOECineShot="), Only);
	for (const FString& Line : Lines)
	{
		TArray<FString> Words;
		Line.ParseIntoArrayWS(Words);
		if (Words.IsEmpty() || Words[0].StartsWith(TEXT("#")))
		{
			continue;
		}
		if (Words[0] == TEXT("shot"))
		{
			FShot& Shot = Shots.AddDefaulted_GetRef();
			Shot.Name = Words.IsValidIndex(1) ? Words[1] : FString(TEXT("shot"));
			Shot.Seconds = Number(Words, 2, 3.f);
		}
		else if (!Shots.IsEmpty())
		{
			Shots.Last().Lines.Add(Words);
		}
	}
	if (!Only.IsEmpty())
	{
		Shots.RemoveAll([&Only](const FShot& Each) { return Each.Name != Only; });
	}
	return !Shots.IsEmpty();
}

void UAOECineSubsystem::Close()
{
	for (const TWeakObjectPtr<AActor>& One : Set)
	{
		if (One.IsValid())
		{
			One->Destroy();
		}
	}
	Set.Reset();
	Walkers.Reset();
	Glows.Reset();
	Keys.Reset();
	Sharps.Reset();
	Eyes.Reset();
	Heads.Reset();
	Embers = 0.f;
}

void UAOECineSubsystem::Open(const FShot& Shot)
{
	Close();
	UWorld* World = GetWorld();
	FActorSpawnParameters How;
	How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Fade[0] = Fade[1] = 0.f;
	Focus[0] = Focus[1] = 0.f;
	FocusOn = INDEX_NONE;
	if (!Camera)
	{
		Camera = World->SpawnActor<ACameraActor>(FVector::ZeroVector, FRotator::ZeroRotator, How);
		Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
	}
	FPostProcessSettings& Lens = Camera->GetCameraComponent()->PostProcessSettings;
	Lens = FPostProcessSettings();
	// Each of the many pictures is drawn out only as far as the next one, so that what moves is one streak and not a row of copies.
	Lens.bOverride_MotionBlurAmount = Lens.bOverride_MotionBlurMax = Lens.bOverride_MotionBlurTargetFPS = true;
	Lens.MotionBlurAmount = 1.f;
	Lens.MotionBlurMax = 3.f;
	Lens.MotionBlurTargetFPS = 0;
	Lens.bOverride_AutoExposureMethod = true;
	Lens.AutoExposureMethod = AEM_Manual;
	Lens.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	Lens.AutoExposureApplyPhysicalCameraExposure = false;
	Lens.bOverride_AutoExposureBias = true;
	Lens.AutoExposureBias = 0.f;
	Lens.bOverride_VignetteIntensity = true;
	Lens.VignetteIntensity = 0.45f;
	Lens.bOverride_BloomIntensity = true;
	Lens.BloomIntensity = 0.75f;
	Lens.bOverride_FilmGrainIntensity = true;
	Lens.FilmGrainIntensity = 0.f; // Added afterwards, once for each finished picture.
	Lens.bOverride_LumenSceneLightingQuality = true;
	Lens.LumenSceneLightingQuality = 2.f;
	Lens.bOverride_LumenFinalGatherQuality = true;
	Lens.LumenFinalGatherQuality = 3.f;
	Lens.bOverride_LumenReflectionQuality = true;
	Lens.LumenReflectionQuality = 3.f;
	bool bHideAll = false;
	for (const TArray<FString>& Words : Shot.Lines)
	{
		const FString& Verb = Words[0];
		if (Verb == TEXT("cam"))
		{
			Eye[0] = Place(Words, 1);
			Look[0] = Place(Words, 4);
			Eye[1] = Words.Num() > 7 ? Place(Words, 7) : Eye[0];
			Look[1] = Words.Num() > 10 ? Place(Words, 10) : Look[0];
		}
		else if (Verb == TEXT("lens"))
		{
			Degrees = Number(Words, 1, 35.f);
			Stop = Number(Words, 2, 2.8f);
			Focus[0] = Number(Words, 3);
			Focus[1] = Number(Words, 4, Focus[0]);
		}
		else if (Verb == TEXT("key"))
		{
			Keys.Add({ Number(Words, 1), Place(Words, 2), Place(Words, 5), Number(Words, 8, Degrees) });
			if (Keys.Num() == 1)
			{
				Eye[0] = Keys[0].Eye;
				Look[0] = Keys[0].Look;
			}
		}
		else if (Verb == TEXT("sharp") || Verb == TEXT("eyes") || Verb == TEXT("head"))
		{
			// sharp 0 110 2.5 160: a time and a number, in turn. For eyes and head, whose they are comes first.
			const bool bSharp = Verb == TEXT("sharp");
			TArray<FMark>& Marks = bSharp ? Sharps : Verb == TEXT("eyes") ? Eyes : Heads;
			for (int32 Index = bSharp ? 1 : 2; Index + 1 < Words.Num(); Index += 2)
			{
				Marks.Add({ Number(Words, Index), Number(Words, Index + 1), bSharp ? 0 : static_cast<int32>(Number(Words, 1)) });
			}
		}
		else if (Verb == TEXT("grade"))
		{
			Lens.AutoExposureBias = Number(Words, 1);
			Lens.bOverride_ColorSaturation = Lens.bOverride_ColorContrast = Lens.bOverride_WhiteTemp = true;
			Lens.ColorSaturation = FVector4(1.0, 1.0, 1.0, Number(Words, 2, 1.f));
			Lens.ColorContrast = FVector4(1.0, 1.0, 1.0, Number(Words, 3, 1.f));
			Lens.WhiteTemp = Number(Words, 4, 6500.f);
		}
		else if (Verb == TEXT("fog"))
		{
			for (int32 Index = 0; Index < 6; ++Index)
			{
				Air[Index] = Number(Words, Index + 1, Air[Index]);
			}
		}
		else if (Verb == TEXT("focuson"))
		{
			FocusOn = static_cast<int32>(Number(Words, 1));
		}
		else if (Verb == TEXT("sky"))
		{
			Sky = Number(Words, 1, 1.f);
		}
		else if (Verb == TEXT("fade"))
		{
			Fade[0] = Number(Words, 1);
			Fade[1] = Number(Words, 2);
		}
		else if (Verb == TEXT("hide"))
		{
			bHideAll = Words.IsValidIndex(1) && Words[1] == TEXT("everything");
		}
		else if (Verb == TEXT("village"))
		{
			AOEStory::Stage() = Words.IsValidIndex(1) && Words[1] == TEXT("free");
		}
		else if (Verb == TEXT("rain"))
		{
			if (UAOEWeatherSubsystem* Weather = UAOEWeatherSubsystem::Get(this))
			{
				const float Share = Number(Words, 1);
				Weather->SetWeather(Share > 0.6f ? EAOEWeather::HeavyRain : Share > 0.05f ? EAOEWeather::LightRain : EAOEWeather::GroundFog, 0.01f, true);
			}
		}
		else if (Verb == TEXT("lamp") || Verb == TEXT("spot") || Verb == TEXT("beam"))
		{
			const bool bSpot = Verb != TEXT("lamp");
			const int32 From = bSpot ? 7 : 4;
			const FVector Where = Place(Words, 1);
			ALight* Light = bSpot ? static_cast<ALight*>(World->SpawnActor<ASpotLight>(Where, (Place(Words, 4) - Where).Rotation(), How)) : static_cast<ALight*>(World->SpawnActor<APointLight>(Where, FRotator::ZeroRotator, How));
			if (Light && Verb == TEXT("beam"))
			{
				// The engine's spotlight is born looking down, and adds that to whatever it is told. So a "spot" looks along its own down: the first shots were lit
				// with that and look right with it. A "beam" looks at the point it is given.
				Light->SetActorRotation((Place(Words, 4) - Where).Rotation());
			}
			ULocalLightComponent* Glow = Light ? Cast<ULocalLightComponent>(Light->GetLightComponent()) : nullptr;
			if (!Glow)
			{
				continue;
			}
			Glow->SetMobility(EComponentMobility::Movable);
			Glow->SetIntensityUnits(ELightUnits::Candelas);
			Glow->SetLightColor(FLinearColor(Number(Words, From), Number(Words, From + 1), Number(Words, From + 2)));
			Glow->SetIntensity(Number(Words, From + 3));
			Glow->SetAttenuationRadius(Number(Words, From + 4, 1000.f));
			Glow->SetCastShadows(true);
			Glow->SetVolumetricScatteringIntensity(1.f);
			if (USpotLightComponent* Cone = Cast<USpotLightComponent>(Glow))
			{
				Cone->SetOuterConeAngle(Number(Words, From + 5, 30.f));
				Cone->SetInnerConeAngle(Number(Words, From + 5, 30.f) * (1.f - Number(Words, From + 6, 0.6f)));
				Cone->SetSourceRadius(6.f);
			}
			else if (UPointLightComponent* Ball = Cast<UPointLightComponent>(Glow))
			{
				Ball->SetSourceRadius(4.f);
			}
			Glows.Add({ Light, Number(Words, From + 3), bSpot ? 0.f : Number(Words, From + 5) });
			Set.Add(Light);
		}
		else if (Verb == TEXT("hollow"))
		{
			FVector Where = Place(Words, 1);
			FHitResult Floor;
			if (World->LineTraceSingleByObjectType(Floor, Where + FVector(0.0, 0.0, 160.0), Where - FVector(0.0, 0.0, 400.0), FCollisionObjectQueryParams(ECC_WorldStatic)))
			{
				Where = Floor.ImpactPoint;
			}
			const FTransform At1(FRotator(0.0, Number(Words, 4), 0.0), Where + FVector(0.0, 0.0, 94.0));
			AAOEEnemy* One = World->SpawnActorDeferred<AAOEEnemy>(AAOEEnemy::StaticClass(), At1, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			if (!One)
			{
				continue;
			}
			One->Definition = UAOEEnemyDefinition::CreateAshenHollow(One);
			One->FinishSpawning(At1);
			One->SetActorTickEnabled(false); // It plays a part here and has no mind of its own.
			One->GetMesh()->SetForcedLOD(1);
			One->GetMesh()->SetScalarParameterValueOnMaterials(TEXT("EyeGlow"), 9.f);
			One->GetMesh()->SetScalarParameterValueOnMaterials(TEXT("Rim"), 0.f); // That edge is a help to the player from far above. Here every edge has a lamp of its own.
			if (Words.IsValidIndex(5) && Words[5] != TEXT("Idle") && Words[5] != TEXT("Walk"))
			{
				if (UAOEAnimInstance* Motion = Cast<UAOEAnimInstance>(One->GetMesh()->GetAnimInstance()))
				{
					Motion->PlayAction(FName(*Words[5]), Number(Words, 7, 1.f), 0.f, 0.3f, EAOEBodyMask::Full, 1.f, Number(Words, 6), true);
				}
			}
			FWalker& Part = Walkers.AddDefaulted_GetRef();
			Part.Who = One;
			if (Words.Num() > 9)
			{
				Part.To = FVector(Number(Words, 8), Number(Words, 9), 0.0);
				Part.Speed = Number(Words, 10, 110.f);
			}
			Set.Add(One);
		}
		else if (Verb == TEXT("mesh") && Words.IsValidIndex(1))
		{
			UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Words[1]);
			AStaticMeshActor* One = Mesh ? World->SpawnActor<AStaticMeshActor>(Place(Words, 2), FRotator(Number(Words, 6), Number(Words, 5), Number(Words, 7)), How) : nullptr;
			if (!One)
			{
				UE_LOG(LogAOE, Warning, TEXT("Cine: no mesh %s"), *Words[1]);
				continue;
			}
			One->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
			One->GetStaticMeshComponent()->SetStaticMesh(Mesh);
			One->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			One->SetActorScale3D(FVector(Number(Words, 8, 1.f)));
			Set.Add(One);
		}
		else if (Verb == TEXT("fire"))
		{
			if (AAOEAmbience* Fire = World->SpawnActor<AAOEAmbience>(Place(Words, 1), FRotator::ZeroRotator, How))
			{
				Fire->Kind = EAOEMovingAir::Fire;
				Set.Add(Fire);
			}
		}
		else if (Verb == TEXT("embers"))
		{
			EmbersAt = Place(Words, 1);
			Embers = Number(Words, 4, 20.f);
		}
		else
		{
			UE_LOG(LogAOE, Warning, TEXT("Cine: %s means nothing here"), *Verb);
		}
	}
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		It->SetActorHiddenInGame(bHideAll && !Set.Contains(*It));
	}
	for (TActorIterator<ADirectionalLight> It(World); It; ++It)
	{
		It->GetLightComponent()->SetIntensity(Sky * 1.2f);
	}
	for (TActorIterator<ASkyLight> It(World); It; ++It)
	{
		It->GetLightComponent()->SetIntensity(Sky);
	}
	if (APlayerController* Player = World->GetFirstPlayerController())
	{
		Player->SetViewTarget(Camera);
		if (AHUD* Screen = Player->GetHUD())
		{
			Screen->bShowHUD = false;
		}
		if (APawn* Hero = Player->GetPawn())
		{
			// He is not in this film. The ground is loaded round him, so he stays where the shot is.
			Hero->SetActorHiddenInGame(true);
			Hero->SetActorEnableCollision(false);
			Hero->SetActorLocation(Eye[0] + FVector(0.0, 0.0, 600.0));
			if (ACharacter* Body = Cast<ACharacter>(Hero))
			{
				Body->GetCharacterMovement()->DisableMovement();
			}
		}
	}
	Done = Added = Passed = 0;
	Life = 0.f;
	Settle = 40; // Light gathers over many pictures. None of these is kept.
	Sum.Reset();
	Film = TUniquePtr<FArchive>(IFileManager::Get().CreateFileWriter(*(FPaths::ProjectSavedDir() / TEXT("Cine") / Shot.Name + TEXT(".mjpeg"))));
	UE_LOG(LogAOE, Display, TEXT("Cine: %s, %.1f s"), *Shot.Name, Shot.Seconds);
}

float UAOECineSubsystem::At1(const TArray<FMark>& Marks, float Now, float Else, int32 Who)
{
	const FMark* Before = nullptr;
	for (const FMark& Each : Marks)
	{
		if (Each.Who != Who)
		{
			continue;
		}
		if (Each.Time > Now)
		{
			if (!Before)
			{
				return Each.Value;
			}
			const float Share = (Now - Before->Time) / FMath::Max(Each.Time - Before->Time, 0.01f);
			return FMath::Lerp(Before->Value, Each.Value, Share * Share * (3.f - 2.f * Share));
		}
		Before = &Each;
	}
	return Before ? Before->Value : Else;
}

void UAOECineSubsystem::Move(float DeltaTime)
{
	const FShot& Shot = Shots[At];
	const float Now = static_cast<float>(Passed) / (PicturesPerSecond * static_cast<float>(Samples)); // The camera runs by the same clock as the world: it never jumps between two pictures.
	const float Share = FMath::Clamp(Now / FMath::Max(Shot.Seconds, 0.1f), 0.f, 1.f);
	// It starts and ends gently, as a hand on a crane does.
	const float Soft = FMath::Lerp(Share, Share * Share * (3.f - 2.f * Share), 0.55f);
	FVector From = FMath::Lerp(Eye[0], Eye[1], Soft), To = FMath::Lerp(Look[0], Look[1], Soft);
	float Wide = Degrees;
	if (Keys.Num() > 1)
	{
		// Through every place without a corner: what goes in at one side of a moment comes out at the other.
		int32 Next = 1;
		while (Next < Keys.Num() - 1 && Keys[Next].Time < Now)
		{
			++Next;
		}
		const FKey& A = Keys[Next - 1];
		const FKey& B = Keys[Next];
		const float Span = FMath::Max(B.Time - A.Time, 0.01f), T = FMath::Clamp((Now - A.Time) / Span, 0.f, 1.f);
		const auto Way = [this](int32 Index, FVector FKey::*What)
		{
			return Index <= 0 || Index >= Keys.Num() - 1 ? FVector::ZeroVector : (Keys[Index + 1].*What - Keys[Index - 1].*What) / FMath::Max(Keys[Index + 1].Time - Keys[Index - 1].Time, 0.01f);
		};
		From = FMath::CubicInterp(A.Eye, Way(Next - 1, &FKey::Eye) * Span, B.Eye, Way(Next, &FKey::Eye) * Span, T);
		To = FMath::CubicInterp(A.Look, Way(Next - 1, &FKey::Look) * Span, B.Look, Way(Next, &FKey::Look) * Span, T);
		Wide = FMath::Lerp(A.Wide, B.Wide, T * T * (3.f - 2.f * T));
	}
	for (int32 Index = 0; Index < Walkers.Num(); ++Index)
	{
		if (AAOEEnemy* One = Walkers[Index].Who.Get())
		{
			if (!Eyes.IsEmpty())
			{
				One->GetMesh()->SetScalarParameterValueOnMaterials(TEXT("EyeGlow"), At1(Eyes, Now, 9.f, Index));
			}
			if (UAOEAnimInstance* Motion = Heads.IsEmpty() ? nullptr : Cast<UAOEAnimInstance>(One->GetMesh()->GetAnimInstance()))
			{
				Motion->SetLook(0.f, -At1(Heads, Now, 0.f, Index));
			}
		}
	}
	// A breath of unrest: nobody holds a camera quite still.
	const FVector Hand(0.35 * FMath::PerlinNoise1D(Now * 0.9f), 0.35 * FMath::PerlinNoise1D(Now * 0.8f + 17.f), 0.25 * FMath::PerlinNoise1D(Now * 1.1f + 41.f));
	Camera->SetActorLocationAndRotation(From + Hand, (To - From).Rotation());
	UCameraComponent* Lens = Camera->GetCameraComponent();
	Lens->SetFieldOfView(Wide);
	FPostProcessSettings& Look1 = Lens->PostProcessSettings;
	Look1.bOverride_DepthOfFieldFstop = Look1.bOverride_DepthOfFieldFocalDistance = Look1.bOverride_DepthOfFieldSensorWidth = Look1.bOverride_DepthOfFieldBladeCount = true;
	Look1.DepthOfFieldFstop = Stop;
	Look1.DepthOfFieldSensorWidth = 36.f;
	Look1.DepthOfFieldBladeCount = 7;
	const float Sharp = Sharps.IsEmpty() ? FMath::Lerp(Focus[0], Focus[1], Soft) : At1(Sharps, Now, 0.f);
	Look1.DepthOfFieldFocalDistance = Sharp > 0.f ? Sharp : static_cast<float>(FVector::Dist(From, To));
	if (const AAOEEnemy* Star = Walkers.IsValidIndex(FocusOn) ? Walkers[FocusOn].Who.Get() : nullptr; Star && Star->GetMesh()->GetBoneIndex(TEXT("head")) != INDEX_NONE)
	{
		// His eyes lie a hand's breadth before the joint of his head.
		const FVector Eyes1 = Star->GetMesh()->GetBoneLocation(TEXT("head")) + Star->GetActorForwardVector() * 20.0 + FVector(0.0, 0.0, 6.0);
		Look1.DepthOfFieldFocalDistance = FMath::Max(20.f, static_cast<float>(FVector::DotProduct(Eyes1 - From, (To - From).GetSafeNormal())));
	}
	const float In = Fade[0] > 0.f ? FMath::Clamp(Now / Fade[0], 0.f, 1.f) : 1.f, Out = Fade[1] > 0.f ? FMath::Clamp((Shot.Seconds - Now) / Fade[1], 0.f, 1.f) : 1.f;
	Look1.bOverride_ColorGain = true;
	Look1.ColorGain = FVector4(1.0, 1.0, 1.0, FMath::Square(FMath::Min(In, Out)));

	Life += DeltaTime;
	for (int32 Index = 0; Index < Glows.Num(); ++Index)
	{
		if (ALight* Light = Glows[Index].Light.Get(); Light && Glows[Index].Flicker > 0.f)
		{
			const float Seed = Index * 7.7f;
			Light->GetLightComponent()->SetIntensity(Glows[Index].Full * (1.f + Glows[Index].Flicker * (0.7f * FMath::PerlinNoise1D(Life * 4.7f + Seed) + 0.45f * FMath::PerlinNoise1D(Life * 11.f + Seed))));
		}
	}
	for (const FWalker& Part : Walkers)
	{
		AAOEEnemy* One = Part.Who.Get();
		if (!One || Part.Speed <= 0.f)
		{
			continue;
		}
		const FVector Way = (Part.To - One->GetActorLocation()).GetSafeNormal2D();
		if (FVector::Dist2D(Part.To, One->GetActorLocation()) > 25.0)
		{
			One->GetCharacterMovement()->MaxWalkSpeed = Part.Speed;
			One->SetActorRotation(FMath::RInterpConstantTo(One->GetActorRotation(), FRotator(0.0, Way.Rotation().Yaw, 0.0), DeltaTime, 90.f));
			One->AddMovementInput(Way, 1.f, true);
		}
	}
	if (Embers > 0.f)
	{
		if (UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this))
		{
			EmberDebt += Embers * DeltaTime;
			while (EmberDebt >= 1.f)
			{
				EmberDebt -= 1.f;
				FAOEFxBurst Spark;
				Spark.Count = 1;
				Spark.Direction = FVector(0.2, 0.1, 1.0);
				Spark.ConeDegrees = 50.f;
				Spark.Speed = 60.f;
				Spark.Drag = 0.8f;
				Spark.Rise = 30.f;
				Spark.Swirl = 260.f;
				Spark.SizeStart = 0.9f;
				Spark.SizeEnd = 0.4f;
				Spark.Life = 3.f;
				Spark.Radius = 160.f;
				Fx->Burst(EmbersAt, Spark);
			}
		}
	}
	// The weather would have the air its own way. Not in here.
	for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It)
	{
		UExponentialHeightFogComponent* Mist = It->GetComponent();
		Mist->SetFogDensity(Air[0]);
		Mist->SetFogHeightFalloff(Air[1]);
		Mist->SetFogInscatteringColor(FLinearColor(Air[2], Air[3], Air[4]) * 0.1f);
		Mist->SetVolumetricFog(true);
		Mist->SetVolumetricFogScatteringDistribution(0.55f);
		Mist->SetVolumetricFogExtinctionScale(FMath::Max(Air[5], 0.01f));
		Mist->SetVolumetricFogDistance(6000.f);
	}
}

void UAOECineSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UWorld* World = GetWorld();
	if (!World || !World->IsGameWorld() || !World->HasBegunPlay())
	{
		return;
	}
	if (At == INDEX_NONE)
	{
		if (World->GetTimeSeconds() < 1.5 || !World->GetFirstPlayerController())
		{
			return;
		}
		if (!Read())
		{
			FPlatformMisc::RequestExit(false);
			return;
		}
		// There is no hurry here, so everything is asked to do its best.
		for (const TPair<const TCHAR*, float>& Each : TArray<TPair<const TCHAR*, float>>{ { TEXT("r.VolumetricFog.GridPixelSize"), 4.f }, { TEXT("r.VolumetricFog.GridSizeZ"), 160.f }, { TEXT("r.VolumetricFog.HistoryWeight"), 0.94f },
			{ TEXT("r.ScreenPercentage"), 100.f }, { TEXT("r.MaxAnisotropy"), 16.f }, { TEXT("r.Streaming.PoolSize"), 3000.f }, { TEXT("r.Shadow.MaxResolution"), 4096.f }, { TEXT("r.Shadow.RadiusThreshold"), 0.005f },
			{ TEXT("r.ForceLOD"), 0.f }, { TEXT("r.SkeletalMeshLODBias"), -2.f }, { TEXT("r.DOF.Kernel.MaxBackgroundRadius"), 0.05f }, { TEXT("r.DOF.Kernel.MaxForegroundRadius"), 0.05f }, { TEXT("r.BloomQuality"), 5.f }, { TEXT("foliage.LODDistanceScale"), 3.f } })
		{
			Want(Each.Key, Each.Value);
		}
		FApp::SetFixedDeltaTime(1.0 / (PicturesPerSecond * Samples));
		FApp::SetUseFixedTimeStep(true);
		Asked = FPlatformTime::Seconds();
		At = 0;
		Open(Shots[At]);
	}
	if (bWaiting)
	{
		return;
	}
	Move(DeltaTime);
	if (Settle > 0)
	{
#if WITH_EDITOR
		// Whatever comes into sight for the first time may still wear the engine's grey squares. The film waits until everything is dressed.
		if (Settle % 10 == 0)
		{
			FAssetCompilingManager::Get().FinishAllCompilation();
			if (GShaderCompilingManager && GShaderCompilingManager->IsCompiling())
			{
				UE_LOG(LogAOE, Display, TEXT("Cine: waiting for materials"));
				GShaderCompilingManager->FinishAllCompilation();
			}
		}
#endif
		--Settle;
		return;
	}
	if (Passed % Samples >= Exposed)
	{
		++Passed; // The shutter is shut. The world goes on.
		return;
	}
	bWaiting = true;
	FScreenshotRequest::RequestScreenshot(FString(TEXT("cine")), false, false);
}

void UAOECineSubsystem::OnPicture(int32 Width, int32 Height, const TArray<FColor>& Pixels)
{
	bWaiting = false;
	if (!Shots.IsValidIndex(At) || !Film)
	{
		return;
	}
	const TArray<uint32>& Light = ToLight();
	if (Sum.Num() != Width * Height * 3)
	{
		Sum.Init(0, Width * Height * 3);
		Added = 0;
	}
	ParallelFor(Height, [&](int32 Row)
	{
		uint32* Out = Sum.GetData() + static_cast<int64>(Row) * Width * 3;
		const FColor* In = Pixels.GetData() + static_cast<int64>(Row) * Width;
		for (int32 Column = 0; Column < Width; ++Column, Out += 3)
		{
			Out[0] += Light[In[Column].R];
			Out[1] += Light[In[Column].G];
			Out[2] += Light[In[Column].B];
		}
	});
	++Passed;
	if (++Added < Exposed)
	{
		return;
	}
	TArray<FColor> Whole;
	Whole.SetNumUninitialized(Width * Height);
	const float Part = 1.f / (65535.f * static_cast<float>(Exposed));
	const int32 Picture = Done;
	ParallelFor(Height, [&](int32 Row)
	{
		// A grain of its own for each picture, which also hides the steps between dark and darker.
		FRandomStream Dice(Row * 7919 + Picture * 104729 + 13);
		const uint32* In = Sum.GetData() + static_cast<int64>(Row) * Width * 3;
		FColor* Out = Whole.GetData() + static_cast<int64>(Row) * Width;
		for (int32 Column = 0; Column < Width; ++Column, In += 3)
		{
			const float Grain = (Dice.FRand() + Dice.FRand() - 1.f) * 2.6f;
			const auto Shown = [Part, Grain](uint32 Value) { return static_cast<uint8>(FMath::Clamp(FMath::RoundToInt(255.f * FMath::Pow(static_cast<float>(Value) * Part, 1.f / 2.2f) + Grain), 0, 255)); };
			Out[Column] = FColor(Shown(In[0]), Shown(In[1]), Shown(In[2]), 255);
		}
	});
	TArray64<uint8> Packed;
	if (FImageUtils::CompressImage(Packed, TEXT("jpg"), FImageView(Whole.GetData(), Width, Height), 93))
	{
		Film->Serialize(Packed.GetData(), Packed.Num());
	}
	Sum.Init(0, Width * Height * 3);
	Added = 0;
	++Done;
	if (static_cast<float>(Done) >= Shots[At].Seconds * PicturesPerSecond)
	{
		UE_LOG(LogAOE, Display, TEXT("Cine: %s is done, %d pictures of %d x %d, %.0f s so far"), *Shots[At].Name, Done, Width, Height, FPlatformTime::Seconds() - Asked);
		Film.Reset();
		if (++At >= Shots.Num())
		{
			FPlatformMisc::RequestExit(false);
			return;
		}
		Open(Shots[At]);
	}
}
