#include "World/AOESiege.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Components/PointLightComponent.h"
#include "Characters/AOECharacter.h"
#include "Combat/Gore/AOEGoreSubsystem.h"
#include "Core/AOEPlayerController.h"
#include "Core/AshesOfEternity.h"
#include "Enemies/AOEEnemy.h"
#include "Enemies/AOEEnemyDefinition.h"
#include "Engine/GameInstance.h"
#include "Engine/HitResult.h"
#include "Engine/PointLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/AOEFxSubsystem.h"
#include "UI/AOEHUD.h"
#include "World/AOEAmbience.h"
#include "World/AOEHomecoming.h"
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
	/** Between the last place freed and the first blow at the tavern's door. */
	constexpr float GatherSeconds = 7.f;
	/** How many come from each gate, wave by wave: west, east, side lane. */
	constexpr int32 Waves[3][3] = { { 4, 0, 0 }, { 0, 3, 3 }, { 3, 3, 3 } };
	/** More than this never stand at once: as they fall, the next come up. It is also what the owner's PC was measured with. */
	constexpr int32 MostAtOnce = 6;
	/** What one blow takes off the door. Four who are left alone need about a quarter of a minute. */
	constexpr float BlowShare = 0.040f;
	const FName Held = TEXT("Held");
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
	Freed.Reset();
	LastFreed = INDEX_NONE;
	Wave = Sent = 0;
	Coming.Reset();
	SinceWave = 0.f;
	DoorLeft = 1.f;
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
	for (int32 Index = 0; Index < Posts.Num(); ++Index)
	{
		const FAOESiegePost& Post = Posts[Index];
		if (!AOEStory::Has(this, GroupName(Post.Group)) && !AOEStory::Has(this, PostName(Index)))
		{
			if (AAOEEnemy* One = Place(Post.Place, Post.Yaw, false))
			{
				Attackers.Add({ One, Post.Group, Index });
				const FAOESiegeFront* Front = Fronts.FindByPredicate([&Post](const FAOESiegeFront& Each) { return Each.Group == Post.Group; });
				if (Post.Manner == EAOESiegeManner::Breaking && Front)
				{
					One->SetTask(Post.Place, Front->Door, nullptr);
				}
				else if (Post.Manner == EAOESiegeManner::Fallen)
				{
					One->PlayDead(FMath::FRandRange(230.f, 330.f));
				}
			}
		}
	}
	for (const FAOESiegeFront& Front : Fronts)
	{
		if (AOEStory::Has(this, GroupName(Front.Group)))
		{
			Free(Front, false);
		}
	}
	Left = CountLeft();
	Step = Left > 0 ? EStep::Attackers : AOEStory::Has(this, Held) || Gates.IsEmpty() ? EStep::Lull : EStep::Gathering;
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

int32 AAOESiege::CountLeft(int32 Group) const
{
	int32 Count = 0;
	for (const FAttacker& One : Attackers)
	{
		Count += One.Group == Group && One.Who.IsValid() && One.Who->IsAlive() ? 1 : 0;
	}
	return Count;
}

bool AAOESiege::IsFree(const FAOESiegeFront& Front) const
{
	return Freed.Contains(Front.Group);
}

void AAOESiege::Say(const FText& What, float Seconds) const
{
	const AAOEPlayerController* Player = GetPlayer();
	if (AAOEHUD* HUD = Player ? Player->GetHUD<AAOEHUD>() : nullptr)
	{
		HUD->ShowMessage(What.ToString(), Seconds);
	}
}

void AAOESiege::Free(const FAOESiegeFront& Front, bool bJustNow)
{
	if (Freed.Contains(Front.Group))
	{
		return;
	}
	Freed.Add(Front.Group);
	UE_LOG(LogAOE, Display, TEXT("Siege: %s is free%s, %.0f s"), *Front.Name.ToString(), bJustNow ? TEXT("") : TEXT(" already"), Life);
	PutOut(&Front.Heart, Front.Reach);
	for (TActorIterator<AAOEHomecoming> It(GetWorld()); It; ++It)
	{
		It->Keep(Front.Heart, Front.Reach, bJustNow);
	}
	LastFreed = Front.Group;
	KeepWait = 0.f;
	if (!bJustNow)
	{
		return;
	}
	if (Front.bSomebody)
	{
		for (TActorIterator<AAOEResident> It(GetWorld()); It; ++It)
		{
			if (It->Work == Front.Who)
			{
				It->RunFor(Front.Run);
				break;
			}
		}
		if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
		{
			Audio->PlayAt(this, TEXT("wood"), Front.Door, 0.8f, 0.8f);
		}
	}
	const FString Name = Front.Name.ToString();
	Say(Name == TEXT("Road") ? LOCTEXT("RoadFree", "The road is open") : Name == TEXT("Square") ? LOCTEXT("SquareFree", "The square is clear")
		: Name == TEXT("Smithy") ? LOCTEXT("SmithyFree", "The smith is out, and running for the tavern") : LOCTEXT("StallFree", "The merchant is out, and running for the tavern"), 4.f);
}

void AAOESiege::SendWave()
{
	Coming.Reset();
	// Turn and turn about, so that they come from every side at once.
	for (int32 Index = 0; Index < 8; ++Index)
	{
		for (int32 Gate = 0; Gate < Gates.Num() && Gate < 3; ++Gate)
		{
			if (Index < Waves[Wave][Gate])
			{
				Coming.Add(Gate);
			}
		}
	}
	// Somebody is sending them. He has not been seen yet.
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("moan1"), LeaderFrom, 1.f, 0.55f);
	}
	UE_LOG(LogAOE, Display, TEXT("Siege: wave %d, %d of them, door at %.2f, %.0f s"), Wave + 1, Coming.Num(), DoorLeft, Life);
	SinceWave = 0.f;
	NextComes = 1.2f;
}

void AAOESiege::SendOne()
{
	const AAOEPlayerController* Player = GetPlayer();
	APawn* Hero = Player ? Player->GetPawn() : nullptr;
	const int32 Gate = Coming[0];
	Coming.RemoveAt(0);
	const FVector From = Gates[Gate] + FVector(FMath::FRandRange(-60.f, 60.f), FMath::FRandRange(-70.f, 70.f), 0.0);
	AAOEEnemy* One = Place(From, static_cast<float>((Threshold - From).Rotation().Yaw), false);
	if (!One)
	{
		return;
	}
	Called.Add(One);
	// Two in three go for the door and turn only on somebody who comes between. The rest have seen him.
	const int32 Slot = Sent++;
	if (Slot % 3 != 2 || !Hero)
	{
		One->SetTask(Threshold + FVector((Slot % 3 - 0.5) * 95.0, (Slot / 3 % 2) * -70.0, 0.0), Tavern, [this] { DoorLeft = FMath::Max(0.f, DoorLeft - BlowShare); });
	}
	else
	{
		One->Alert(Hero);
	}
}

void AAOESiege::BreakDoor()
{
	UE_LOG(LogAOE, Display, TEXT("Siege: the door is down, %.0f s"), Life);
	// Nobody dies of it. It goes dark, and the wave comes again.
	if (AAOEHUD* HUD = GetPlayer() ? GetPlayer()->GetHUD<AAOEHUD>() : nullptr)
	{
		HUD->Darken(1.f, 0.9f);
	}
	Say(LOCTEXT("DoorDown", "The door is down"), 3.f);
	Step = EStep::Broken;
	StepTime = 0.f;
}

FVector AAOESiege::GetNextPlace(const FVector& From) const
{
	const FAOESiegeFront* Best = nullptr;
	for (const FAOESiegeFront& Front : Fronts)
	{
		if (IsFree(Front))
		{
			continue;
		}
		if (Front.Name == TEXT("Road"))
		{
			return Front.Heart;
		}
		if (!Best || FVector::Dist2D(From, Front.Heart) < FVector::Dist2D(From, Best->Heart))
		{
			Best = &Front;
		}
	}
	return Best ? Best->Heart : Threshold.IsZero() ? LeaderFrom : Threshold;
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

void AAOESiege::Remember()
{
	TSet<int32> Standing;
	TSet<int32> Known;
	for (FAttacker& One : Attackers)
	{
		Known.Add(One.Group);
		if (One.Who.IsValid() && One.Who->IsAlive())
		{
			Standing.Add(One.Group);
		}
		else if (!One.bCounted)
		{
			// Each of the dead is remembered, so that nobody has to be killed twice after loading.
			One.bCounted = true;
			AOEStory::Set(this, PostName(One.Post));
		}
	}
	for (const int32 Group : Known)
	{
		if (!Standing.Contains(Group))
		{
			AOEStory::Set(this, GroupName(Group));
		}
	}
}

FText AAOESiege::GetObjective() const
{
	switch (Step)
	{
	case EStep::Attackers:
	{
		if (Fronts.IsEmpty())
		{
			return FText::Format(LOCTEXT("Clear", "Greyhaven is under attack   \u00B7   {0} left"), Left);
		}
		// What is still in their hands, by its plain name. The road first, for nothing else can be reached without it.
		TArray<FText> Still;
		for (const FAOESiegeFront& Front : Fronts)
		{
			if (IsFree(Front))
			{
				continue;
			}
			if (Front.Name == TEXT("Road"))
			{
				return LOCTEXT("Road", "Greyhaven is under attack   \u00B7   Get to the village");
			}
			Still.Add(Front.Name == TEXT("Square") ? LOCTEXT("Square", "the square") : Front.Name == TEXT("Smithy") ? LOCTEXT("Smithy", "the smith's door") : LOCTEXT("Stall", "the merchant's corner"));
		}
		return FText::Format(LOCTEXT("Fronts", "Drive them from {0}"), Still.Num() > 2 ? FText::Format(LOCTEXT("Three", "{0}, {1} and {2}"), Still[0], Still[1], Still[2])
			: Still.Num() == 2 ? FText::Format(LOCTEXT("Two", "{0} and {1}"), Still[0], Still[1]) : Still.Num() == 1 ? Still[0] : FText::GetEmpty());
	}
	case EStep::Gathering: return LOCTEXT("Gather", "They are gathering   \u00B7   Get to the tavern");
	case EStep::Hold:
	case EStep::Broken: return LOCTEXT("Hold", "Hold the tavern's door");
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
	KeepWait -= DeltaTime;
	if (KeepWait <= 0.f)
	{
		// After loading, whoever holds the lamps and the hero himself may only come after this. It costs nothing when it is done already.
		KeepWait = 1.f;
		for (const FAOESiegeFront& Front : Fronts)
		{
			if (IsFree(Front))
			{
				for (TActorIterator<AAOEHomecoming> It(GetWorld()); It; ++It)
				{
					It->Keep(Front.Heart, Front.Reach, false);
				}
			}
		}
		if (const FAOESiegeFront* Last = Fronts.FindByPredicate([this](const FAOESiegeFront& Each) { return Each.Group == LastFreed; }))
		{
			if (AAOECharacter* Him = Cast<AAOECharacter>(Player->GetPawn()))
			{
				Him->SetStart(FTransform(FRotator(0.0, (Last->Heart - Last->Wake).Rotation().Yaw, 0.0), Last->Wake + FVector(0.0, 0.0, 96.0)));
			}
		}
	}
	if (Step == EStep::Attackers)
	{
		if (const int32 Now = CountLeft(); Now != Left)
		{
			Left = Now;
			Remember();
			for (const FAOESiegeFront& Front : Fronts)
			{
				if (!IsFree(Front) && CountLeft(Front.Group) == 0)
				{
					Free(Front, true);
				}
			}
		}
		if (Left == 0)
		{
			Step = Gates.IsEmpty() ? EStep::Lull : EStep::Gathering;
			StepTime = 0.f;
		}
		return;
	}
	const auto Alive = [this]
	{
		int32 Count = 0;
		for (const TWeakObjectPtr<AAOEEnemy>& One : Called)
		{
			Count += One.IsValid() && One->IsAlive() ? 1 : 0;
		}
		return Count;
	};
	if (Step == EStep::Gathering)
	{
		if (StepTime > GatherSeconds)
		{
			Step = EStep::Hold;
			StepTime = 0.f;
			Wave = 0;
			DoorLeft = 1.f;
			SendWave();
		}
		return;
	}
	if (Step == EStep::Hold)
	{
		SinceWave += DeltaTime;
		if (DoorLeft <= 0.f)
		{
			BreakDoor();
			return;
		}
		const int32 Now = Alive() + Coming.Num();
		NextComes -= DeltaTime;
		if (!Coming.IsEmpty() && NextComes <= 0.f && Alive() < MostAtOnce)
		{
			SendOne();
			NextComes = FMath::FRandRange(0.35f, 0.9f);
		}
		if (Wave + 1 < UE_ARRAY_COUNT(Waves) ? Now == 0 || (Now == 1 && SinceWave > 20.f) : Now == 0)
		{
			if (Wave + 1 < UE_ARRAY_COUNT(Waves))
			{
				++Wave;
				SendWave();
				return;
			}
			AOEStory::Set(this, Held);
			UE_LOG(LogAOE, Display, TEXT("Siege: the door has held at %.2f, %.0f s"), DoorLeft, Life);
			Called.Reset();
			Step = EStep::Lull;
			StepTime = 0.f;
			Say(LOCTEXT("Held", "The door has held"), 4.f);
		}
		return;
	}
	if (Step == EStep::Broken)
	{
		if (StepTime > 1.6f)
		{
			for (const TWeakObjectPtr<AAOEEnemy>& One : Called)
			{
				if (One.IsValid())
				{
					One->Destroy();
				}
			}
			Called.Reset();
			Coming.Reset();
			if (AAOEHUD* HUD = Player->GetHUD<AAOEHUD>())
			{
				HUD->Darken(0.f, 1.6f);
			}
			DoorLeft = 1.f;
			Step = EStep::Hold;
			StepTime = 0.f;
			SendWave();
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
	// The lamps people keep alight are out while they hide: see AAOEHomecoming.
}

void AAOESiege::PutOut(const FVector* Round, float Reach)
{
	const auto In = [Round, Reach](const AActor* One) { return !Round || (One && FVector::Dist2D(One->GetActorLocation(), *Round) < Reach); };
	for (int32 Index = Burning.Num() - 1; Index >= 0; --Index)
	{
		if (!Burning[Index].IsValid() || In(Burning[Index].Get()))
		{
			if (Burning[Index].IsValid())
			{
				Burning[Index]->Destroy();
			}
			Burning.RemoveAt(Index);
		}
	}
	for (int32 Index = Glows.Num() - 1; Index >= 0; --Index)
	{
		if (!Glows[Index].IsValid() || In(Glows[Index].Get()))
		{
			if (Glows[Index].IsValid())
			{
				Glows[Index]->Destroy();
			}
			Glows.RemoveAt(Index);
		}
	}
}

#undef LOCTEXT_NAMESPACE
