#include "Characters/Corruption/AOECorruptionComponent.h"

#include "Characters/Corruption/AOECorruptionProfile.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "World/AOEWorldStateSubsystem.h"

UAOECorruptionComponent::UAOECorruptionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false; // Only ticks while something is changing.
}

void UAOECorruptionComponent::Configure(UAOECorruptionProfile* InProfile, EAOECorruptionSource InSource, FName InRegionId, float InCorruption, int32 InSeed)
{
	Profile = InProfile;
	Source = InSource;
	RegionId = InRegionId;
	Corruption = FMath::Clamp(InCorruption, 0.f, 1.f);
	Seed = InSeed;
}

void UAOECorruptionComponent::BeginPlay()
{
	Super::BeginPlay();

	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	BodyMesh = Character ? Character->GetMesh() : GetOwner()->FindComponentByClass<UMeshComponent>();
	if (!BodyMesh)
	{
		UE_LOG(LogAOE, Warning, TEXT("%s has a corruption component but no mesh."), *GetNameSafe(GetOwner()));
		return;
	}

	if (Seed == 0)
	{
		// Hash the text: FName's own hash is not stable between sessions.
		Seed = static_cast<int32>(FCrc::StrCrc32(*GetOwner()->GetName()) | 1u);
	}

	UAOEWorldStateSubsystem* WorldState = UGameInstance::GetSubsystem<UAOEWorldStateSubsystem>(GetWorld()->GetGameInstance());
	if (Source == EAOECorruptionSource::Region && WorldState)
	{
		RegionHandle = WorldState->OnRegionCorruptionChanged.AddUObject(this, &UAOECorruptionComponent::OnRegionChanged);
		ReplacedHandle = WorldState->OnReplaced.AddUObject(this, &UAOECorruptionComponent::SnapToRegion);
		SnapToRegion();
	}
	else
	{
		Apply(true);
	}
}

void UAOECorruptionComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UAOEWorldStateSubsystem* WorldState = UGameInstance::GetSubsystem<UAOEWorldStateSubsystem>(GetWorld()->GetGameInstance()))
	{
		WorldState->OnRegionCorruptionChanged.Remove(RegionHandle);
		WorldState->OnReplaced.Remove(ReplacedHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void UAOECorruptionComponent::SnapToRegion()
{
	if (const UAOEWorldStateSubsystem* WorldState = UGameInstance::GetSubsystem<UAOEWorldStateSubsystem>(GetWorld()->GetGameInstance()))
	{
		Corruption = WorldState->GetRegionCorruption(RegionId);
	}
	Apply(true); // Spawning or loading: the mutation is already there, so nothing should animate.
}

void UAOECorruptionComponent::OnRegionChanged(FName ChangedRegion, float NewCorruption)
{
	if (ChangedRegion == RegionId)
	{
		Corruption = NewCorruption;
		Apply(false);
	}
}

void UAOECorruptionComponent::SetCorruption(float NewCorruption)
{
	if (Source == EAOECorruptionSource::Malachar)
	{
		Corruption = FMath::Clamp(NewCorruption, 0.f, 1.f);
		Apply(false);
	}
}

void UAOECorruptionComponent::Apply(bool bInstant)
{
	if (!BodyMesh)
	{
		return;
	}
	StageAlphas.SetNumZeroed(Profile ? Profile->Stages.Num() : 0);

	const bool bSnap = bInstant || TransitionTime <= 0.f;
	if (bSnap)
	{
		AdvanceBlends(1.f);
		UpdateLook();
	}
	SetComponentTickEnabled(!bSnap);
}

void UAOECorruptionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	const bool bSettled = AdvanceBlends(DeltaTime / FMath::Max(TransitionTime, UE_KINDA_SMALL_NUMBER));
	UpdateLook();
	if (bSettled)
	{
		SetComponentTickEnabled(false);
	}
}

bool UAOECorruptionComponent::AdvanceBlends(float MaxStep)
{
	const auto Advance = [MaxStep](float& Value, float Target)
	{
		Value += FMath::Clamp(Target - Value, -MaxStep, MaxStep);
		return FMath::IsNearlyEqual(Value, Target);
	};

	bool bSettled = Advance(DisplayedCorruption, Corruption);
	for (int32 Index = 0; Index < StageAlphas.Num(); ++Index)
	{
		const float Target = Corruption >= Profile->Stages[Index].MinCorruption ? 1.f : 0.f;
		bSettled &= Advance(StageAlphas[Index], Target);
	}
	return bSettled;
}

void UAOECorruptionComponent::UpdateLook()
{
	// Custom primitive data, not dynamic materials: enemies keep sharing one material instance.
	BodyMesh->SetCustomPrimitiveDataFloat(CorruptionDataIndex, DisplayedCorruption);
	BodyMesh->SetCustomPrimitiveDataFloat(SeedDataIndex, FRandomStream(Seed).FRand());

	if (Profile)
	{
		UpdateMorphs();
		UpdateGrowths();
	}
}

void UAOECorruptionComponent::UpdateMorphs()
{
	USkeletalMeshComponent* Skeletal = Cast<USkeletalMeshComponent>(BodyMesh);
	if (!Skeletal)
	{
		return;
	}

	TMap<FName, float> Weights;
	for (int32 StageIndex = 0; StageIndex < StageAlphas.Num(); ++StageIndex)
	{
		const float Eased = FMath::SmoothStep(0.f, 1.f, StageAlphas[StageIndex]);
		for (const TPair<FName, float>& Morph : Profile->Stages[StageIndex].MorphTargets)
		{
			float& Weight = Weights.FindOrAdd(Morph.Key, 0.f);
			Weight = FMath::Lerp(Weight, Morph.Value, Eased);
		}
	}
	for (const TPair<FName, float>& Weight : Weights)
	{
		Skeletal->SetMorphTarget(Weight.Key, Weight.Value);
	}
}

void UAOECorruptionComponent::UpdateGrowths()
{
	int32 Visible = 0;
	for (int32 StageIndex = 0; StageIndex < StageAlphas.Num(); ++StageIndex)
	{
		const float Eased = FMath::SmoothStep(0.f, 1.f, StageAlphas[StageIndex]);
		const TArray<FAOECorruptionGrowth>& Growths = Profile->Stages[StageIndex].Growths;

		for (int32 GrowthIndex = 0; GrowthIndex < Growths.Num(); ++GrowthIndex)
		{
			const FAOECorruptionGrowth& Growth = Growths[GrowthIndex];
			const int32 Key = StageIndex * 1000 + GrowthIndex;

			// Seeded per growth, so the same creature always mutates the same way.
			const FRandomStream Random(static_cast<int32>(HashCombineFast(static_cast<uint32>(Seed), static_cast<uint32>(Key))));
			const bool bChosen = Growth.Mesh && Random.FRand() <= Growth.Chance;
			if (!bChosen || Eased <= UE_KINDA_SMALL_NUMBER || Visible >= Profile->MaxGrowths)
			{
				TObjectPtr<UStaticMeshComponent> Old;
				if (ActiveGrowths.RemoveAndCopyValue(Key, Old) && Old)
				{
					Old->DestroyComponent();
				}
				continue;
			}
			++Visible;

			TObjectPtr<UStaticMeshComponent>& Component = ActiveGrowths.FindOrAdd(Key);
			if (!Component)
			{
				Component = NewObject<UStaticMeshComponent>(GetOwner());
				Component->SetStaticMesh(Growth.Mesh);
				Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Component->SetCastShadow(false);
				Component->SetCullDistance(Profile->GrowthDrawDistance);
				Component->SetCustomPrimitiveDataFloat(CorruptionDataIndex, 1.f);
				Component->SetupAttachment(BodyMesh, Growth.Socket);
				Component->RegisterComponent();
			}

			FTransform Offset = Growth.Offset;
			const float Size = Eased * static_cast<float>(Random.FRandRange(1.f - Growth.ScaleJitter, 1.f + Growth.ScaleJitter));
			Offset.SetScale3D(Offset.GetScale3D() * Size);
			Component->SetRelativeTransform(Offset);
		}
	}
}
