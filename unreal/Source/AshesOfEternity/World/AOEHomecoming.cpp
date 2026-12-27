#include "World/AOEHomecoming.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Combat/Gore/AOEGoreSubsystem.h"
#include "Components/PointLightComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/GameInstance.h"
#include "Engine/PointLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "World/AOEAmbience.h"
#include "World/AOEStory.h"
#include "World/AOEWorldStateSubsystem.h"

namespace
{
	/** How much of the whole time the farthest lamp waits, and how long any one takes to come up. The materials use the same two numbers. */
	constexpr float LastShare = 0.88f;
	constexpr float Rising = 0.10f;
}

AAOEHomecoming::AAOEHomecoming()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AAOEHomecoming::BeginPlay()
{
	Super::BeginPlay();
	const auto ShareOf = [this](const AActor& One)
	{
		return FMath::Clamp(static_cast<float>(FVector::Dist2D(One.GetActorLocation(), GetActorLocation())) / Reach, 0.f, 1.f) * LastShare;
	};
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(TEXT("Taken"))) { Taken.Add(*It); }
		else if (It->ActorHasTag(TEXT("Back"))) { Back.Add(*It); }
		else if (It->ActorHasTag(TEXT("TakenSolid"))) { TakenSolids.Add(*It); }
		else if (It->ActorHasTag(TEXT("BackSolid"))) { BackSolids.Add(*It); }
		else if (It->ActorHasTag(TEXT("Homely")))
		{
			if (APointLight* Lamp = Cast<APointLight>(*It))
			{
				Lamps.Add({ Lamp, Lamp->GetLightComponent()->Intensity, ShareOf(*Lamp), Lamp->ActorHasTag(TEXT("Forge")) });
			}
			else if (AAOEAmbience* Air = Cast<AAOEAmbience>(*It))
			{
				Breaths.Add({ Air, Air->Amount, ShareOf(*Air) });
			}
		}
	}
	UE_LOG(LogAOE, Display, TEXT("Homecoming: %d lamps, %d breaths, %d and %d pieces, %d and %d solids"), Lamps.Num(), Breaths.Num(), Taken.Num(), Back.Num(), TakenSolids.Num(), BackSolids.Num());
	if (UAOEWorldStateSubsystem* State = GetGameInstance() ? GetGameInstance()->GetSubsystem<UAOEWorldStateSubsystem>() : nullptr)
	{
		Replaced = State->OnReplaced.AddWeakLambda(this, [this]
		{
			for (FLamp& One : Lamps) { One.bKept = false; One.Come = 0.f; }
			for (FBreath& One : Breaths) { One.bKept = false; }
			Turn(AOEStory::LooksFree(this), true);
		});
	}
	Turn(AOEStory::LooksFree(this), true);
}

void AAOEHomecoming::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UAOEWorldStateSubsystem* State = GetGameInstance() ? GetGameInstance()->GetSubsystem<UAOEWorldStateSubsystem>() : nullptr)
	{
		State->OnReplaced.Remove(Replaced);
	}
	Super::EndPlay(Reason);
}

void AAOEHomecoming::Turn(bool bNowFree, bool bAtOnce)
{
	bFree = bNowFree;
	const auto Show = [](const TArray<TWeakObjectPtr<AActor>>& Pieces, bool bShown)
	{
		for (const TWeakObjectPtr<AActor>& Piece : Pieces)
		{
			if (Piece.IsValid())
			{
				Piece->SetActorHiddenInGame(!bShown);
			}
		}
	};
	Show(Taken, !bFree);
	Show(Back, bFree);
	for (const TWeakObjectPtr<AActor>& Solid : bFree ? TakenSolids : BackSolids)
	{
		if (Solid.IsValid())
		{
			Solid->SetActorEnableCollision(false);
		}
	}
	Waiting = bFree ? BackSolids : TakenSolids;
	Settle();
	if (!bFree || bAtOnce)
	{
		Homely = bFree ? 1.f : 0.f;
	}
	else if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		// The boards come off the door.
		Audio->PlayAt(this, TEXT("wood"), GetActorLocation(), 0.9f, 0.7f);
	}
	if (bFree && !bAtOnce)
	{
		// Nobody comes home to a street full of the dead: they are gone when the dark lifts.
		if (UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>())
		{
			Gore->ClearAway();
		}
	}
	Shine();
}

void AAOEHomecoming::Settle()
{
	const APawn* Hero = UGameplayStatics::GetPlayerPawn(this, 0);
	for (int32 Index = Waiting.Num() - 1; Index >= 0; --Index)
	{
		AActor* Solid = Waiting[Index].Get();
		if (Solid && Hero && Solid->GetComponentsBoundingBox(true).ExpandBy(45.0).IsInside(Hero->GetActorLocation()))
		{
			continue;
		}
		if (Solid)
		{
			Solid->SetActorEnableCollision(true);
		}
		Waiting.RemoveAtSwap(Index);
	}
}

float AAOEHomecoming::LitAt(float Share) const
{
	return FMath::SmoothStep(Share, Share + Rising, Homely);
}

void AAOEHomecoming::Keep(const FVector& Round, float Far, bool bSoftly)
{
	for (FLamp& One : Lamps)
	{
		if (!One.bKept && One.Lamp.IsValid() && FVector::Dist2D(One.Lamp->GetActorLocation(), Round) < Far)
		{
			One.bKept = true;
			One.Come = bSoftly ? 0.f : 1.f;
		}
	}
	for (FBreath& One : Breaths)
	{
		One.bKept |= One.Air.IsValid() && FVector::Dist2D(One.Air->GetActorLocation(), Round) < Far;
	}
	Shine();
}

void AAOEHomecoming::Shine()
{
	for (const FLamp& One : Lamps)
	{
		if (APointLight* Lamp = One.Lamp.Get())
		{
			const float Lit = FMath::Max(LitAt(One.Share), One.bKept ? One.Come : 0.f);
			ULightComponent* Light = Lamp->GetLightComponent();
			// A lamp that is out costs nothing.
			Light->SetVisibility(Lit > 0.01f);
			if (!One.bForge)
			{
				Light->SetIntensity(One.Full * Lit);
			}
		}
	}
	for (const FBreath& One : Breaths)
	{
		if (One.Air.IsValid())
		{
			One.Air->Amount = One.Full * (One.bKept ? 1.f : LitAt(One.Share));
		}
	}
	if (UMaterialParameterCollection* Shared = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/World/MPC_View.MPC_View"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		if (UMaterialParameterCollectionInstance* Values = GetWorld()->GetParameterCollectionInstance(Shared))
		{
			Values->SetScalarParameterValue(TEXT("Homely"), Homely);
		}
	}
}

void AAOEHomecoming::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Waiting.IsEmpty())
	{
		Settle();
	}
	if (const bool bNow = AOEStory::LooksFree(this); bNow != bFree)
	{
		Turn(bNow, false);
	}
	bool bComing = false;
	for (FLamp& One : Lamps)
	{
		if (One.bKept && One.Come < 1.f)
		{
			// A wick takes a moment, and flickers before it stands.
			One.Come = FMath::Min(1.f, One.Come + DeltaTime * 0.55f);
			bComing = true;
		}
	}
	if (bComing && !(bFree && Homely < 1.f))
	{
		Shine();
	}
	if (bFree && Homely < 1.f)
	{
		Homely = FMath::Min(Homely + DeltaTime / Seconds, 1.f);
		Shine();
	}
}
