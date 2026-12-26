#include "World/AOESiege.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Components/PointLightComponent.h"
#include "Core/AOEPlayerController.h"
#include "Core/AshesOfEternity.h"
#include "Enemies/AOEEnemy.h"
#include "Enemies/AOEEnemyDefinition.h"
#include "Engine/GameInstance.h"
#include "Engine/HitResult.h"
#include "Engine/PointLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "UI/AOEHUD.h"
#include "World/AOEAmbience.h"
#include "World/AOEStory.h"
#include "World/AOEWorldStateSubsystem.h"

#define LOCTEXT_NAMESPACE "AOESiege"

namespace
{
	constexpr float LullSeconds = 5.f;
	constexpr float WonSeconds = 5.f;
	/** Black, while the village becomes the one after the fight. */
	constexpr float DarkSeconds = 1.6f;
	constexpr float LeaderSize = 1.22f;
	constexpr double FireLight = 26.0;
}

AAOESiege::AAOESiege()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AAOESiege::BeginPlay()
{
	Super::BeginPlay();
	if (UAOEWorldStateSubsystem* State = GetGameInstance() ? GetGameInstance()->GetSubsystem<UAOEWorldStateSubsystem>() : nullptr)
	{
		Replaced = State->OnReplaced.AddWeakLambda(this, [this] { Refresh(); });
	}
	Refresh();
}

void AAOESiege::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UAOEWorldStateSubsystem* State = GetGameInstance() ? GetGameInstance()->GetSubsystem<UAOEWorldStateSubsystem>() : nullptr)
	{
		State->OnReplaced.Remove(Replaced);
	}
	Super::EndPlay(Reason);
}

AAOEPlayerController* AAOESiege::GetPlayer() const
{
	return Cast<AAOEPlayerController>(GetWorld()->GetFirstPlayerController());
}

void AAOESiege::Clear()
{
	const auto Remove = [](const TWeakObjectPtr<AAOEEnemy>& Who)
	{
		if (Who.IsValid())
		{
			Who->Destroy();
		}
	};
	for (const FAttacker& One : Attackers)
	{
		Remove(One.Who);
	}
	for (const TWeakObjectPtr<AAOEEnemy>& One : Called)
	{
		Remove(One);
	}
	Remove(Leader);
	Attackers.Reset();
	Called.Reset();
	Leader.Reset();
	bCalled = bTurned = false;
}

void AAOESiege::Refresh()
{
	Clear();
	PutOut();
	StepTime = 0.f;
	if (AOEStory::Has(this, AOEStory::Freed))
	{
		Step = EStep::Quiet;
		return;
	}
	Light();
	for (const FAOESiegePost& Post : Posts)
	{
		if (!AOEStory::Has(this, GroupName(Post.Group)))
		{
			if (AAOEEnemy* One = Place(Post.Place, Post.Yaw, false))
			{
				Attackers.Add({ One, Post.Group });
			}
		}
	}
	Left = CountLeft();
	Step = Left > 0 ? EStep::Attackers : EStep::Lull;
}

AAOEEnemy* AAOESiege::Place(const FVector& At, float Yaw, bool bLeader)
{
	FHitResult Floor;
	if (!GetWorld()->LineTraceSingleByObjectType(Floor, At + FVector(0.0, 0.0, 160.0), At - FVector(0.0, 0.0, 500.0), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(AOESiegeFloor), true)))
	{
		UE_LOG(LogAOE, Warning, TEXT("Siege: no ground at %s"), *At.ToCompactString());
		return nullptr;
	}
	const float Size = bLeader ? LeaderSize : FMath::FRandRange(0.95f, 1.03f);
	const FTransform Where(FRotator(0.0, Yaw, 0.0), Floor.ImpactPoint + FVector(0.0, 0.0, 94.0 * Size), FVector(Size));
	AAOEEnemy* One = GetWorld()->SpawnActorDeferred<AAOEEnemy>(AAOEEnemy::StaticClass(), Where, this, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (One)
	{
		One->Definition = bLeader ? UAOEEnemyDefinition::CreateLeader(One) : UAOEEnemyDefinition::CreateAshenHollow(One);
		One->FinishSpawning(Where);
	}
	return One;
}

int32 AAOESiege::CountLeft() const
{
	int32 Count = 0;
	for (const FAttacker& One : Attackers)
	{
		Count += One.Who.IsValid() && One.Who->IsAlive() ? 1 : 0;
	}
	return Count;
}

FText AAOESiege::GetObjective() const
{
	switch (Step)
	{
	case EStep::Attackers: return FText::Format(LOCTEXT("Clear", "Greyhaven is under attack   \u00B7   {0} left"), Left);
	case EStep::Lull: return LOCTEXT("Lull", "Something is coming down the road");
	case EStep::Leader: return LOCTEXT("Leader", "Kill their leader");
	default: return FText::GetEmpty();
	}
}

void AAOESiege::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Life += DeltaTime;
	StepTime += DeltaTime;
	for (int32 Index = 0; Index < Glows.Num(); ++Index)
	{
		if (APointLight* Glow = Glows[Index].Get())
		{
			const float Seed = static_cast<float>(Index) * 11.3f;
			Glow->GetLightComponent()->SetIntensity(FireLight * (0.82 + 0.22 * FMath::PerlinNoise1D(Life * 5.3f + Seed) + 0.10 * FMath::PerlinNoise1D(Life * 13.f + Seed)));
		}
	}
	const AAOEPlayerController* Player = GetPlayer();
	const APawn* Hero = Player ? Player->GetPawn() : nullptr;
	if (Step == EStep::Quiet || !Hero)
	{
		return;
	}
	if (Step == EStep::Attackers)
	{
		CountTick -= DeltaTime;
		if (CountTick > 0.f)
		{
			return;
		}
		CountTick = 0.25f;
		Left = CountLeft();
		TSet<int32> Standing;
		TSet<int32> Known;
		for (const FAttacker& One : Attackers)
		{
			Known.Add(One.Group);
			if (One.Who.IsValid() && One.Who->IsAlive())
			{
				Standing.Add(One.Group);
			}
		}
		for (const int32 Group : Known)
		{
			if (!Standing.Contains(Group))
			{
				AOEStory::Set(this, GroupName(Group));
			}
		}
		if (Left == 0)
		{
			Step = EStep::Lull;
			StepTime = 0.f;
		}
		return;
	}
	if (Step == EStep::Lull && StepTime > LullSeconds)
	{
		Leader = Place(LeaderFrom, static_cast<float>((Hero->GetActorLocation() - LeaderFrom).Rotation().Yaw), true);
		if (!Leader.IsValid())
		{
			return;
		}
		Leader->Alert(const_cast<APawn*>(Hero));
		if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
		{
			Audio->PlayAt(this, TEXT("moan1"), LeaderFrom, 1.f, 0.55f);
		}
		Step = EStep::Leader;
		StepTime = 0.f;
		return;
	}
	if (Step == EStep::Leader)
	{
		if (!Leader.IsValid() || !Leader->IsAlive())
		{
			for (const TWeakObjectPtr<AAOEEnemy>& One : Called)
			{
				if (One.IsValid() && One->IsAlive())
				{
					// Nobody is left to hold them up.
					FAOEHit End;
					End.Damage = 100000.f;
					End.Direction = One->GetActorForwardVector();
					One->ReceiveHit(End);
				}
			}
			Step = EStep::Won;
			StepTime = 0.f;
			return;
		}
		// He does not give up and wander home while the village is still being fought for.
		if (!Leader->IsFighting())
		{
			Leader->Alert(const_cast<APawn*>(Hero));
		}
		if (!bCalled && Leader->GetHealthShare() < 0.5f)
		{
			bCalled = true;
			if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
			{
				Audio->PlayAt(this, TEXT("moan2"), Leader->GetActorLocation(), 1.f, 0.6f);
			}
			for (const double Aside : { -160.0, 160.0 })
			{
				if (AAOEEnemy* One = Place(LeaderFrom + FVector(-60.0, Aside, 0.0), 180.f, false))
				{
					One->Alert(const_cast<APawn*>(Hero));
					Called.Add(One);
				}
			}
		}
		return;
	}
	if (Step == EStep::Won)
	{
		AAOEHUD* HUD = Player->GetHUD<AAOEHUD>();
		if (StepTime > WonSeconds && HUD)
		{
			HUD->Darken(1.f, 1.1f);
		}
		if (StepTime > WonSeconds + DarkSeconds && !bTurned)
		{
			bTurned = true;
			PutOut();
			AOEStory::Set(this, AOEStory::Freed);
		}
		if (StepTime > WonSeconds + DarkSeconds + 0.6f)
		{
			if (HUD)
			{
				HUD->Darken(0.f, 2.6f);
				HUD->ShowMessage(TEXT("Greyhaven is free"), 5.f);
			}
			Step = EStep::Quiet;
		}
	}
}

void AAOESiege::Light()
{
	for (const FVector& At : Fires)
	{
		if (AAOEAmbience* Fire = GetWorld()->SpawnActor<AAOEAmbience>(At, FRotator::ZeroRotator))
		{
			Fire->Kind = EAOEMovingAir::Fire;
			Burning.Add(Fire);
		}
		if (APointLight* Glow = GetWorld()->SpawnActor<APointLight>(At + FVector(-30.0, -40.0, 90.0), FRotator::ZeroRotator))
		{
			UPointLightComponent* Lamp = Cast<UPointLightComponent>(Glow->GetLightComponent());
			Lamp->SetMobility(EComponentMobility::Movable);
			Lamp->SetIntensityUnits(ELightUnits::Candelas);
			Lamp->SetIntensity(static_cast<float>(FireLight));
			Lamp->SetLightColor(FLinearColor(1.f, 0.36f, 0.09f));
			Lamp->SetAttenuationRadius(780.f);
			// Enough lamps on the lane throw shadows already.
			Lamp->SetCastShadows(false);
			Glows.Add(Glow);
		}
	}
	// The lamps people keep alight are out while they hide.
	for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(TEXT("Kept")))
		{
			It->GetLightComponent()->SetVisibility(false);
		}
	}
}

void AAOESiege::PutOut()
{
	for (const TWeakObjectPtr<AAOEAmbience>& Fire : Burning)
	{
		if (Fire.IsValid())
		{
			Fire->Destroy();
		}
	}
	for (const TWeakObjectPtr<APointLight>& Glow : Glows)
	{
		if (Glow.IsValid())
		{
			Glow->Destroy();
		}
	}
	Burning.Reset();
	Glows.Reset();
	for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(TEXT("Kept")))
		{
			It->GetLightComponent()->SetVisibility(true);
		}
	}
}

#undef LOCTEXT_NAMESPACE
