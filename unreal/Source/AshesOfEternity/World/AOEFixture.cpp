#include "World/AOEFixture.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/AOEFxSubsystem.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "UI/AOEHUD.h"
#include "World/AOEStory.h"

namespace
{
	constexpr float WellSeconds = 5.2f;
	constexpr float BreathSeconds = 1.5f;
	constexpr int32 Breaths = 3;

	bool Passed(float Before, float Now, float Mark)
	{
		return Before < Mark && Now >= Mark;
	}

	void Play(const AActor* At, FName Name, const FVector& Where, float Volume)
	{
		if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(At))
		{
			Audio->PlayAt(At, Name, Where, Volume);
		}
	}
}

AAOEFixture::AAOEFixture()
{
	PrimaryActorTick.bCanEverTick = true;
	Reach = CreateDefaultSubobject<USphereComponent>(TEXT("Reach"));
	Reach->SetSphereRadius(55.f);
	// Found by the player's hand and by nothing else: it stops no feet, no spells and no camera.
	Reach->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Reach->SetCollisionObjectType(ECC_Destructible); // Not WorldDynamic: creatures sweep for those before they lunge.
	Reach->SetCollisionResponseToAllChannels(ECR_Ignore);
	Reach->SetGenerateOverlapEvents(false);
	SetRootComponent(Reach);

	Piece = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Piece"));
	Piece->SetupAttachment(Reach);
	Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rope = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Rope"));
	Rope->SetupAttachment(Reach);
	Rope->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rope->SetVisibility(false);
}

void AAOEFixture::BeginPlay()
{
	Super::BeginPlay();
	if (Kind == EAOEFixtureKind::Well && Moving)
	{
		Piece->SetStaticMesh(Moving);
		if (UStaticMesh* Rod = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
		{
			Rope->SetStaticMesh(Rod);
			if (UMaterialInterface* Look = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/World/Lane/M_L_Bark.M_L_Bark"), nullptr, LOAD_NoWarn | LOAD_Quiet))
			{
				Rope->SetMaterial(0, Look);
			}
			Rope->SetVisibility(true);
		}
		Well(-1.f);
	}
	if (Kind == EAOEFixtureKind::Bellows)
	{
		for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(TEXT("Forge")))
			{
				Fire = *It;
				FireBase = It->GetLightComponent()->Intensity;
				break;
			}
		}
	}
	SetActorTickEnabled(Kind != EAOEFixtureKind::Board);
}

FText AAOEFixture::GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const
{
	if (IsBusy() || (Kind == EAOEFixtureKind::Bellows && !AOEStory::Has(this, AOEStory::Freed)))
	{
		// The forge is cold while the village is taken.
		return FText::GetEmpty();
	}
	switch (Kind)
	{
	case EAOEFixtureKind::Well: return NSLOCTEXT("AOE", "UseWell", "Draw water");
	case EAOEFixtureKind::Bellows: return NSLOCTEXT("AOE", "UseBellows", "Work the bellows");
	default: return NSLOCTEXT("AOE", "UseBoard", "Look at the board");
	}
}

void AAOEFixture::Interact_Implementation(APawn* InstigatorPawn)
{
	if (IsBusy() || GetInteractionPrompt_Implementation(InstigatorPawn).IsEmpty())
	{
		return;
	}
	if (Kind == EAOEFixtureKind::Board)
	{
		const APlayerController* Controller = InstigatorPawn ? Cast<APlayerController>(InstigatorPawn->GetController()) : nullptr;
		if (AAOEHUD* HUD = Controller ? Cast<AAOEHUD>(Controller->GetHUD()) : nullptr)
		{
			HUD->ShowMessage(TEXT("Nothing has been posted."));
		}
		Play(this, TEXT("wood"), GetActorLocation(), 0.25f);
		return;
	}
	Since = 0.f;
}

void AAOEFixture::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Before = Since;
	if (Since >= 0.f)
	{
		Since += DeltaTime;
	}
	if (Kind == EAOEFixtureKind::Well)
	{
		if (Since >= 0.f)
		{
			Well(Before);
		}
		if (Since > WellSeconds)
		{
			Since = -1.f;
		}
	}
	else if (Kind == EAOEFixtureKind::Bellows)
	{
		Bellows(Before, DeltaTime);
		if (Since > BreathSeconds * Breaths)
		{
			Since = -1.f;
		}
	}
}

void AAOEFixture::Well(float Before)
{
	// Down by its own weight, under, a moment to fill, and up hand over hand.
	const float Time = FMath::Max(Since, 0.f);
	float Down = FMath::Square(FMath::Clamp(Time / 0.8f, 0.f, 1.f));
	if (Time > 1.9f)
	{
		const float Pull = FMath::Clamp((Time - 1.9f) / 2.6f, 0.f, 1.f);
		Down = 1.f - (Pull - 0.045f * FMath::Sin(Pull * UE_TWO_PI * 4.f));
	}
	const float Hang = FMath::Lerp(Rest, Deep, FMath::Clamp(Down, 0.f, 1.f));
	const float Sway = Since < 0.f ? 0.f : 5.f * FMath::Sin(Time * 5.3f) * (1.f - Time / WellSeconds);
	const float Tip = Time > 0.8f && Time < 1.9f ? 34.f * FMath::Sin((Time - 0.8f) / 1.1f * UE_PI) : 0.f;
	Piece->SetRelativeLocationAndRotation(FVector(0.0, 0.0, -Hang), FRotator(Sway + Tip, 0.0, Sway * 0.6));
	Rope->SetRelativeLocation(FVector(0.0, 0.0, -Hang * 0.5));
	Rope->SetRelativeScale3D(FVector(0.024, 0.024, FMath::Max(Hang, 1.f) / 100.f));

	const FVector Water = GetActorLocation() - FVector(0.0, 0.0, Deep + 28.f);
	if (Passed(Before, Since, 0.05f))
	{
		Play(this, TEXT("wood"), GetActorLocation(), 0.5f);
	}
	if (Passed(Before, Since, 0.78f))
	{
		Play(this, TEXT("bucket"), Water, 0.9f);
	}
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this);
	const bool bSplash = Passed(Before, Since, 0.78f);
	const bool bDrips = Since > 2.1f && Since < 4.9f && FMath::FloorToInt32(Before * 9.f) != FMath::FloorToInt32(Since * 9.f);
	if (Fx && (bSplash || bDrips))
	{
		FAOEFxBurst Drops;
		Drops.Kind = EAOEFxKind::Drop;
		Drops.Count = bSplash ? 16 : 1;
		Drops.Direction = bSplash ? FVector::UpVector : -FVector::UpVector;
		Drops.ConeDegrees = bSplash ? 38.f : 8.f;
		Drops.Speed = bSplash ? 170.f : 20.f;
		Drops.Drag = 0.f;
		Drops.Rise = -980.f;
		Drops.Radius = bSplash ? 9.f : 6.f;
		Drops.SizeStart = Drops.SizeEnd = 2.2f;
		Drops.Life = bSplash ? 0.45f : 0.30f;
		Drops.Colour = FLinearColor(0.20f, 0.24f, 0.28f, 1.f);
		Fx->Burst(bSplash ? Water : Piece->GetComponentLocation() - FVector(0.0, 0.0, 44.0), Drops);
	}
}

void AAOEFixture::Bellows(float Before, float DeltaTime)
{
	const FVector Bed = GetActorTransform().TransformPosition(Coals);
	float Goal = 0.f;
	if (Since >= 0.f)
	{
		const float Into = FMath::Fmod(Since, BreathSeconds) / BreathSeconds;
		Goal = FMath::Square(FMath::Sin(FMath::Min(Into * 1.25f, 1.f) * UE_PI));
		for (int32 Breath = 0; Breath < Breaths; ++Breath)
		{
			if (Passed(Before, Since, Breath * BreathSeconds + 0.02f))
			{
				Play(this, TEXT("bellows"), GetActorLocation(), 0.8f);
			}
		}
	}
	// Coals take the breath quickly and give it back slowly.
	Blown = FMath::FInterpTo(Blown, Goal, DeltaTime, Goal > Blown ? 7.f : 0.9f);
	if (APointLight* Lamp = Fire.Get())
	{
		Lamp->GetLightComponent()->SetIntensity(FireBase * (0.88f + 0.12f * FMath::PerlinNoise1D(static_cast<float>(FMath::Fmod(GetWorld()->GetTimeSeconds(), 1000.0)) * 3.1f) + 1.7f * Blown));
	}
	if (UMaterialParameterCollection* Shared = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/World/MPC_View.MPC_View"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		if (UMaterialParameterCollectionInstance* Values = GetWorld()->GetParameterCollectionInstance(Shared))
		{
			Values->SetScalarParameterValue(TEXT("Forge"), Blown);
		}
	}
	SparkDebt += DeltaTime * 46.f * Goal;
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this);
	if (Fx && SparkDebt >= 1.f)
	{
		FAOEFxBurst Sparks;
		Sparks.Kind = EAOEFxKind::Ember;
		Sparks.Count = FMath::FloorToInt32(SparkDebt);
		Sparks.Direction = FVector(0.1, -0.35, 1.0);
		Sparks.ConeDegrees = 32.f;
		Sparks.Speed = 190.f;
		Sparks.Drag = 1.6f;
		Sparks.Rise = 30.f;
		Sparks.Swirl = 120.f;
		Sparks.Radius = 22.f;
		Sparks.SizeStart = 2.0f;
		Sparks.SizeEnd = 0.4f;
		Sparks.Life = 1.1f;
		Fx->Burst(Bed, Sparks);
		SparkDebt = FMath::Frac(SparkDebt);
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		// The fire itself, heard as you come near.
		const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
		const float Near = Player ? 1.f - FMath::Clamp(static_cast<float>(FVector::Dist2D(Player->GetActorLocation(), Bed)) / 1300.f, 0.f, 1.f) : 0.f;
		Audio->SetLayer(this, TEXT("forge"), Near * Near * (0.55f + 0.35f * Blown));
	}
}
