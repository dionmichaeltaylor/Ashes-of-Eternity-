#include "World/AOEPrologue.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Characters/AOECharacter.h"
#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AOEGameSettings.h"
#include "Core/AOEPlayerController.h"
#include "Core/AshesOfEternity.h"
#include "Enemies/AOEEnemy.h"
#include "Engine/SpotLight.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TargetPoint.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "InputCoreTypes.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Residents/AOEResident.h"
#include "Sound/SoundBase.h"
#include "UI/AOEHUD.h"
#include "World/AOEStory.h"

namespace
{
	const TCHAR* const Folder = TEXT("/Game/Cinematic/");
	/** The dark stage, far above the weather. */
	const FVector StoneStage(0.0, 0.0, 60000.0);
	/** As wide as a cinema's screen on a screen of 16 by 9. */
	constexpr float BarShare = 0.115f;

	template <class T>
	T* Load(const FString& Name)
	{
		return LoadObject<T>(nullptr, *FString::Printf(TEXT("%s%s.%s"), Folder, *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}

	float Ease(float Share)
	{
		return FMath::SmoothStep(0.f, 1.f, FMath::Clamp(Share, 0.f, 1.f)) * 0.55f + FMath::Clamp(Share, 0.f, 1.f) * 0.45f;
	}
}

void AAOEPrologue::ReadShots()
{
	// from | to | stage | place | eye | eye at the end | look | look at the end | degrees | fade in | fade out | candelas of the lamp on the dark stage (may be left out). A # begins a remark.
	static const TMap<FString, EStage> Stages = { { TEXT("plate"), EStage::Plate }, { TEXT("stone"), EStage::Stone }, { TEXT("home"), EStage::Home }, { TEXT("empty"), EStage::Empty }, { TEXT("now"), EStage::Now }, { TEXT("field"), EStage::Field } };
	TArray<FString> Rows;
	FFileHelper::LoadFileToStringArray(Rows, *(FPaths::ProjectContentDir() / TEXT("Cinematic/Shots.txt")));
	for (const FString& Row : Rows)
	{
		TArray<FString> Parts;
		Row.ParseIntoArray(Parts, TEXT("|"), false);
		if (Row.StartsWith(TEXT("#")) || Parts.Num() < 11)
		{
			continue;
		}
		for (FString& Part : Parts)
		{
			Part.TrimStartAndEndInline();
		}
		FShot& Shot = Shots.AddDefaulted_GetRef();
		Shot.From = FCString::Atof(*Parts[0]);
		Shot.To = FCString::Atof(*Parts[1]);
		Shot.Stage = Stages.FindRef(Parts[2].ToLower());
		Shot.At = FName(*Parts[3]);
		for (int32 Mark = 0; Mark < 4; ++Mark)
		{
			TArray<FString> Numbers;
			Parts[4 + Mark].ParseIntoArrayWS(Numbers, TEXT(","));
			Shot.Marks[Mark] = Numbers.Num() == 3 ? FVector(FCString::Atod(*Numbers[0]), FCString::Atod(*Numbers[1]), FCString::Atod(*Numbers[2])) : FVector::ZeroVector;
		}
		Shot.View = FMath::Clamp(FCString::Atof(*Parts[8]), 8.f, 90.f);
		Shot.FadeIn = FCString::Atof(*Parts[9]);
		Shot.FadeOut = FCString::Atof(*Parts[10]);
		Shot.Lamp = Parts.Num() > 11 ? FCString::Atof(*Parts[11]) : Shot.Lamp;
	}
}

AAOEPrologue::AAOEPrologue()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

bool AAOEPrologue::IsWanted()
{
	// The words are what makes it a film. Without them there is nothing to tell, and the game begins in the field.
	static const bool bWanted = !FParse::Param(FCommandLine::Get(), TEXT("AOENoPrologue")) && FPaths::FileExists(FPaths::ProjectContentDir() / TEXT("Cinematic/Narration.txt")) && FPaths::FileExists(FPaths::ProjectContentDir() / TEXT("Cinematic/Shots.txt"));
	return bWanted;
}

void AAOEPrologue::ReadLines()
{
	// One line for each passage: its name, when it begins, how long it stays, and the words, with a bar between them. The recording has the same name.
	TArray<FString> Rows;
	FFileHelper::LoadFileToStringArray(Rows, *(FPaths::ProjectContentDir() / TEXT("Cinematic/Narration.txt")));
	for (const FString& Row : Rows)
	{
		TArray<FString> Parts;
		Row.ParseIntoArray(Parts, TEXT("|"));
		if (Parts.Num() < 4)
		{
			continue;
		}
		FLine& Line = Lines.AddDefaulted_GetRef();
		Line.Name = FName(*Parts[0].TrimStartAndEnd());
		Line.At = FCString::Atof(*Parts[1]);
		Line.Until = Line.At + FCString::Atof(*Parts[2]);
		Line.Words = Parts[3].TrimStartAndEnd();
		if (!Parts[0].Contains(TEXT("."))) // A.2 is the second half of what A says
		{
			if (USoundBase* Sound = Load<USoundBase>(Parts[0].TrimStartAndEnd()))
			{
				Voices.Add(Sound);
				Line.Voice = Sound;
			}
		}
	}
	UE_LOG(LogAOE, Display, TEXT("Prologue: %d lines, %d of them spoken"), Lines.Num(), Voices.Num());
}

void AAOEPrologue::BeginPlay()
{
	Super::BeginPlay();
	AAOEPlayerController* Player = Cast<AAOEPlayerController>(GetWorld()->GetFirstPlayerController());
	if (!Player || !IsWanted())
	{
		bOver = true;
		return;
	}
	ReadShots();
	ReadLines();
	for (int32 Index = 0; Index < 4; ++Index)
	{
		if (UTexture2D* Plate = Load<UTexture2D>(FString::Printf(TEXT("T_Cine_Plate%d"), Index)))
		{
			Plate->SetForceMipLevelsToBeResident(30.f);
			Plates.Add(Plate);
		}
	}
	FActorSpawnParameters How;
	How.ObjectFlags |= RF_Transient;
	for (const FShot& Shot : Shots)
	{
		UStaticMesh* Mesh = Shot.Stage == EStage::Stone && !Set.Contains(Shot.At) ? Load<UStaticMesh>(FString::Printf(TEXT("SM_Cine%s"), *Shot.At.ToString())) : nullptr;
		if (AStaticMeshActor* One = Mesh ? GetWorld()->SpawnActor<AStaticMeshActor>(StoneStage + FVector(0.0, 5000.0 * Set.Num(), 0.0), FRotator::ZeroRotator, How) : nullptr)
		{
			One->SetMobility(EComponentMobility::Movable);
			One->GetStaticMeshComponent()->SetStaticMesh(Mesh);
			One->SetActorEnableCollision(false);
			One->SetActorHiddenInGame(true);
			Set.Add(Shot.At, One);
		}
	}
	if (Set.Num() > 0)
	{
		Rake = GetWorld()->SpawnActor<ASpotLight>(StoneStage, FRotator::ZeroRotator, How);
		Rake->SetMobility(EComponentMobility::Movable);
		USpotLightComponent* Light = CastChecked<USpotLightComponent>(Rake->GetLightComponent());
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(900.f);
		Light->SetLightColor(FLinearColor(1.f, 0.80f, 0.58f));
		Light->SetAttenuationRadius(2600.f);
		Light->SetInnerConeAngle(8.f);
		Light->SetOuterConeAngle(38.f);
		Light->SetSourceRadius(14.f);
		Light->SetCastShadows(true);
		Light->SetVisibility(false);
	}
	Camera = GetWorld()->SpawnActor<ACameraActor>(FVector::ZeroVector, FRotator::ZeroRotator, How);
	UCameraComponent* Eye = Camera->GetCameraComponent();
	Eye->bConstrainAspectRatio = false;
	Eye->PostProcessSettings.bOverride_VignetteIntensity = true;
	Eye->PostProcessSettings.VignetteIntensity = 0.55f;
	Eye->PostProcessSettings.bOverride_MotionBlurAmount = true;
	Eye->PostProcessSettings.MotionBlurAmount = 0.25f;
	Player->SetViewTarget(Camera);
	Player->SetIgnoreMoveInput(true);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayMusic(this, TEXT("prologue"), 0.3f);
	}
	Cut(0);
	UE_LOG(LogAOE, Display, TEXT("Prologue: begins, %d plates, %d stones"), Plates.Num(), Set.Num());
}

void AAOEPrologue::EndPlay(const EEndPlayReason::Type Reason)
{
	Finish();
	Super::EndPlay(Reason);
}

bool AAOEPrologue::FindPlace(FName At, FTransform& Out) const
{
	static const TMap<FName, EAOEResidentRole> People = { { TEXT("Smith"), EAOEResidentRole::Smith }, { TEXT("Merchant"), EAOEResidentRole::Merchant }, { TEXT("Keeper"), EAOEResidentRole::Keeper }, { TEXT("Labourer"), EAOEResidentRole::Labourer } };
	if (const EAOEResidentRole* Trade = People.Find(At))
	{
		for (TActorIterator<AAOEResident> It(GetWorld()); It; ++It)
		{
			if (It->Work == *Trade)
			{
				// From the ground under him.
				Out = FTransform(FRotator(0.0, It->GetActorRotation().Yaw, 0.0), It->GetActorLocation() - FVector(0.0, 0.0, It->GetSimpleCollisionHalfHeight()));
				return true;
			}
		}
		return false;
	}
	if (const TObjectPtr<AActor>* Piece = Set.Find(At))
	{
		Out = FTransform((*Piece)->GetActorLocation());
		return true;
	}
	if (At == TEXT("Hero"))
	{
		// Along the axes of the world, from the ground he lies on.
		const APlayerController* Player = GetWorld()->GetFirstPlayerController();
		const ACharacter* Hero = Player ? Cast<ACharacter>(Player->GetPawn()) : nullptr;
		if (Hero)
		{
			Out = FTransform(Hero->GetActorLocation() - FVector(0.0, 0.0, Hero->GetSimpleCollisionHalfHeight()));
		}
		return Hero != nullptr;
	}
	if (At == TEXT("Hand") || At == TEXT("Head"))
	{
		const APlayerController* Player = GetWorld()->GetFirstPlayerController();
		const AAOECharacter* Hero = Player ? Cast<AAOECharacter>(Player->GetPawn()) : nullptr;
		if (!Hero)
		{
			return false;
		}
		const FVector Bone = Hero->GetMesh()->GetBoneLocation(At == TEXT("Hand") ? TEXT("hand_r") : TEXT("head"));
		const FVector Chest = Hero->GetMesh()->GetBoneLocation(TEXT("spine_03"));
		// Forwards is away from the body, so the shot has him behind what it looks at.
		Out = FTransform(FRotator(0.0, (Chest - Bone).Rotation().Yaw, 0.0), FVector(Bone.X, Bone.Y, FMath::Min(Bone.Z, Chest.Z) - 4.0));
		return true;
	}
	const FName Tag(*FString::Printf(TEXT("Spot_%s"), *At.ToString()));
	for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(Tag))
		{
			Out = FTransform(FRotator::ZeroRotator, It->GetActorLocation());
			return true;
		}
	}
	return false;
}

void AAOEPrologue::Dress(EStage Stage)
{
	// Only how the village looks. The story itself is not touched.
	AOEStory::Stage() = Stage == EStage::Home || Stage == EStage::Empty ? TOptional<bool>(true) : TOptional<bool>();
	for (const TWeakObjectPtr<AActor>& One : Hidden)
	{
		if (One.IsValid())
		{
			One->SetActorHiddenInGame(false);
		}
	}
	Hidden.Reset();
	if (Stage == EStage::Home || Stage == EStage::Empty)
	{
		for (TActorIterator<AAOEEnemy> It(GetWorld()); It; ++It)
		{
			if (!It->IsHidden())
			{
				It->SetActorHiddenInGame(true);
				Hidden.Add(*It);
			}
		}
	}
	if (Stage == EStage::Empty)
	{
		// The lamps are lit and the work lies ready, and there is nobody.
		for (TActorIterator<AAOEResident> It(GetWorld()); It; ++It)
		{
			It->SetActorHiddenInGame(true);
			Hidden.Add(*It);
		}
	}
	for (const TPair<FName, TObjectPtr<AActor>>& Piece : Set)
	{
		Piece.Value->SetActorHiddenInGame(Stage != EStage::Stone);
	}
	if (Rake)
	{
		Rake->GetLightComponent()->SetVisibility(Stage == EStage::Stone);
	}
}

void AAOEPrologue::Cut(int32 To)
{
	Shown = To;
	bPlaced = false;
	if (Shots.IsValidIndex(To))
	{
		// Otherwise the first picture is smeared all the way from the last place to this one.
		if (const APlayerController* Player = GetWorld()->GetFirstPlayerController(); Player && Player->PlayerCameraManager)
		{
			Player->PlayerCameraManager->SetGameCameraCutThisFrame();
		}
		Dress(Shots[To].Stage);
		bPlaced = Shots[To].Stage == EStage::Plate || FindPlace(Shots[To].At, Place);
		if (!bPlaced)
		{
			UE_LOG(LogAOE, Warning, TEXT("Prologue: nothing stands at %s, so that shot stays dark."), *Shots[To].At.ToString());
		}
	}
}

void AAOEPrologue::Listen(AAOEPlayerController& Player, float DeltaTime)
{
	static const FKey Keys[] = { EKeys::SpaceBar, EKeys::Enter, EKeys::Escape, EKeys::LeftMouseButton, EKeys::Gamepad_FaceButton_Bottom, EKeys::Gamepad_Special_Right };
	HintTime = FMath::Max(0.f, HintTime - DeltaTime);
	for (const FKey& Key : Keys)
	{
		if (Time > 0.6f && Player.WasInputKeyJustPressed(Key))
		{
			// Once to be told, once more to go. Nobody loses it by leaning on a key.
			if (HintTime > 0.f && HintTime < 3.8f)
			{
				Finish();
				return;
			}
			HintTime = 4.f;
		}
	}
	Screen.Hint = FMath::Clamp(HintTime * 1.5f, 0.f, 1.f);
}

void AAOEPrologue::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	AAOEPlayerController* Player = Cast<AAOEPlayerController>(GetWorld()->GetFirstPlayerController());
	if (bOver || !Player)
	{
		return;
	}
	Time += FMath::Min(DeltaTime, 0.1f);
	Listen(*Player, DeltaTime);
	if (bOver)
	{
		return;
	}
	int32 Now = INDEX_NONE;
	for (int32 Index = 0; Index < Shots.Num(); ++Index)
	{
		if (Time >= Shots[Index].From && Time < Shots[Index].To)
		{
			Now = Index;
		}
	}
	if (Now != Shown && Now != INDEX_NONE)
	{
		Cut(Now);
	}
	Screen.Bars = BarShare;
	Screen.Black = 1.f;
	Screen.Plates.Reset();
	if (Now != INDEX_NONE)
	{
		const FShot& Shot = Shots[Now];
		const float Share = (Time - Shot.From) / (Shot.To - Shot.From);
		const float In = Shot.FadeIn > 0.f ? FMath::Clamp((Time - Shot.From) / Shot.FadeIn, 0.f, 1.f) : 1.f;
		const float Out = Shot.FadeOut > 0.f ? FMath::Clamp((Shot.To - Time) / Shot.FadeOut, 0.f, 1.f) : 1.f;
		Screen.Black = 1.f - FMath::SmoothStep(0.f, 1.f, In) * FMath::SmoothStep(0.f, 1.f, Out);
		Screen.Push = Share;
		if (Shot.Stage == EStage::Plate)
		{
			if (Plates.IsEmpty())
			{
				Screen.Black = 1.f;
			}
			for (UTexture2D* Plate : Plates)
			{
				Screen.Plates.Add(Plate);
			}
		}
		else if (!bPlaced)
		{
			Screen.Black = 1.f;
		}
		else
		{
			// Whoever has only just been called to his work still has to find the ground under his feet.
			if (Time - Shot.From < 0.75f && Shot.FadeIn > 0.7f)
			{
				FindPlace(Shot.At, Place);
			}
			const float Way = Ease(Share);
			const FVector Eye = Place.TransformPositionNoScale(FMath::Lerp(Shot.Marks[0], Shot.Marks[1], static_cast<double>(Way)));
			const FVector Look = Place.TransformPositionNoScale(FMath::Lerp(Shot.Marks[2], Shot.Marks[3], static_cast<double>(Way)));
			Camera->SetActorLocationAndRotation(Eye, (Look - Eye).Rotation());
			UCameraComponent* Lens = Camera->GetCameraComponent();
			Lens->SetFieldOfView(Shot.View);
			Lens->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
			Lens->PostProcessSettings.DepthOfFieldFocalDistance = static_cast<float>(FVector::Dist(Eye, Look));
			Lens->PostProcessSettings.bOverride_DepthOfFieldFstop = true;
			Lens->PostProcessSettings.DepthOfFieldFstop = Shot.Stage == EStage::Field ? 5.6f : 4.f;
			Lens->PostProcessSettings.bOverride_DepthOfFieldSensorWidth = true;
			Lens->PostProcessSettings.DepthOfFieldSensorWidth = 36.f;
			if (Rake && Shot.Stage == EStage::Stone)
			{
				// Light from low at the side: what is cut into stone is only seen by its shadows. It moves on a little ahead of the eye.
				const FVector From = Look + FVector(-240.0, 520.0, 330.0);
				Rake->GetLightComponent()->SetIntensity(Shot.Lamp);
				Rake->SetActorLocationAndRotation(From, (Look + FVector(0.0, 60.0, 0.0) - From).Rotation());
			}
		}
	}

	// What is said, and what is written under it.
	const UAOEGameSettings* Settings = UAOEGameSettings::Get();
	Screen.LineShown = 0.f;
	for (FLine& Line : Lines)
	{
		if (!Line.bSpoken && Time >= Line.At)
		{
			Line.bSpoken = true;
			if (UAOEAudioSubsystem* Audio = Line.Voice.IsValid() ? UAOEAudioSubsystem::Get(this) : nullptr)
			{
				Voice = Audio->Speak(this, Line.Voice.Get());
			}
		}
		if (Time >= Line.At && Time < Line.Until && (!Settings || Settings->AreCaptionsShown()))
		{
			Screen.Line = Line.Words;
			Screen.LineShown = FMath::Min(1.f, FMath::Min(Time - Line.At, Line.Until - Time) * 3.f);
		}
	}
	if (Shots.IsEmpty() || Time >= Shots.Last().To + 0.4f)
	{
		Finish();
	}
}

void AAOEPrologue::Finish()
{
	if (bOver)
	{
		return;
	}
	bOver = true;
	Screen = FAOEPrologueScreen();
	Dress(EStage::Field);
	if (IsValid(Voice))
	{
		Voice->FadeOut(0.5f, 0.f);
	}
	for (const TPair<FName, TObjectPtr<AActor>>& Piece : Set)
	{
		Piece.Value->Destroy();
	}
	Set.Reset();
	if (Rake)
	{
		Rake->Destroy();
		Rake = nullptr;
	}
	if (AAOEPlayerController* Player = GetWorld() ? Cast<AAOEPlayerController>(GetWorld()->GetFirstPlayerController()) : nullptr)
	{
		if (Player->GetPawn())
		{
			Player->SetViewTarget(Player->GetPawn());
		}
		Player->SetIgnoreMoveInput(false);
		Player->PlayLevelMusic();
	}
	if (Camera)
	{
		Camera->Destroy();
		Camera = nullptr;
	}
	Plates.Reset();
	UE_LOG(LogAOE, Display, TEXT("Prologue: over after %.1f seconds"), Time);
}
