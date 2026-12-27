#include "Combat/Gore/AOEDismembermentComponent.h"

#include "Combat/Gore/AOEGoreSubsystem.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

namespace
{
	/** Long enough to see the limb bulge, short enough to feel like part of the hit. */
	constexpr float SwellTime = 0.12f;
}

UAOEDismembermentComponent::UAOEDismembermentComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void UAOEDismembermentComponent::BeginPlay()
{
	Super::BeginPlay();
	if (!Profile)
	{
		Profile = NewObject<UAOEGoreProfile>(this);
		Profile->SetupHumanoid();
	}
}

USkeletalMeshComponent* UAOEDismembermentComponent::FindSkeleton() const
{
	USkeletalMeshComponent* Skeleton = GetOwner()->FindComponentByClass<USkeletalMeshComponent>();
	return Skeleton && Skeleton->GetSkeletalMeshAsset() ? Skeleton : nullptr;
}

UStaticMeshComponent* UAOEDismembermentComponent::FindPart(FName Bone) const
{
	TInlineComponentArray<UStaticMeshComponent*> Parts(GetOwner());
	for (UStaticMeshComponent* Part : Parts)
	{
		if (Part->ComponentHasTag(Bone))
		{
			return Part;
		}
	}
	return nullptr;
}

FTransform UAOEDismembermentComponent::GetLimbTransform(const FAOELimbDefinition& Definition) const
{
	if (const USkeletalMeshComponent* Skeleton = FindSkeleton())
	{
		return Skeleton->GetSocketTransform(Definition.Bone);
	}
	const UStaticMeshComponent* Part = FindPart(Definition.Bone);
	return Part ? Part->GetComponentTransform() : GetOwner()->GetActorTransform();
}

FVector UAOEDismembermentComponent::GetLimbLocation(FName Limb) const
{
	const FAOELimbDefinition* Definition = Profile ? Profile->FindLimb(Limb) : nullptr;
	return Definition ? GetLimbTransform(*Definition).GetLocation() : GetOwner()->GetActorLocation();
}

bool UAOEDismembermentComponent::IsLimbAttached(FName Limb) const
{
	return !Fates.Contains(Limb);
}

FName UAOEDismembermentComponent::FindLimbForBone(FName Bone) const
{
	if (!Profile)
	{
		return NAME_None;
	}

	const USkeletalMeshComponent* Skeleton = FindSkeleton();
	FName Current = Bone;
	while (!Current.IsNone())
	{
		for (const FAOELimbDefinition& Definition : Profile->Limbs)
		{
			if (Definition.Bone == Current)
			{
				return Definition.Limb;
			}
		}
		// Hands count as forearm, feet as shin, and so on up the skeleton.
		Current = Skeleton ? Skeleton->GetParentBone(Current) : NAME_None;
	}
	return NAME_None;
}

void UAOEDismembermentComponent::DamageLimb(FName HitBone, float Damage, FVector Direction, float BurstBonus, bool bSeared)
{
	const FName Limb = FindLimbForBone(HitBone);
	const FAOELimbDefinition* Definition = Profile ? Profile->FindLimb(Limb) : nullptr;
	if (!Definition || Damage <= 0.f || !IsLimbAttached(Limb))
	{
		return;
	}

	const float BurstDamage = Definition->MaxDamage * Profile->BurstThreshold / (1.f + FMath::Max(0.f, BurstBonus));
	if (Damage >= BurstDamage)
	{
		DestroyLimb(Limb, EAOELimbFate::Burst, Direction);
		return;
	}

	float& Taken = DamageTaken.FindOrAdd(Limb);
	Taken += Damage;
	if (Taken >= Definition->MaxDamage)
	{
		DestroyLimb(Limb, EAOELimbFate::Severed, Direction);
		return;
	}

	if (UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>())
	{
		// Wounds bleed more as the limb nears its limit.
		const float Share = Taken / Definition->MaxDamage;
		Gore->Wound(Profile, GetLimbTransform(*Definition).GetLocation(), Direction, 0.10f + 0.30f * Share, bSeared);
	}
}

void UAOEDismembermentComponent::DestroyLimb(FName Limb, EAOELimbFate Fate, FVector Direction)
{
	const FAOELimbDefinition* Definition = Profile ? Profile->FindLimb(Limb) : nullptr;
	if (!Definition || Fate == EAOELimbFate::Attached || !IsLimbAttached(Limb))
	{
		return;
	}

	const EAOEGoreLevel Level = UAOEGoreSubsystem::GetGoreLevel();
	if (Level != EAOEGoreLevel::Full && Fate == EAOELimbFate::Burst)
	{
		Fate = EAOELimbFate::Severed;
	}
	Fates.Add(Limb, Fate);
	if (Fate == EAOELimbFate::Burst)
	{
		FSwelling& Swelling = Swellings.AddDefaulted_GetRef();
		Swelling.Limb = Limb;
		Swelling.Direction = Direction;
		if (const UStaticMeshComponent* Part = FindPart(Definition->Bone))
		{
			Swelling.BaseScale = Part->GetRelativeScale3D();
		}
		SetComponentTickEnabled(true);
		return;
	}
	Finish(*Definition, Fate, Direction);
}

void UAOEDismembermentComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	TArray<FSwelling> Ready;
	for (int32 Index = Swellings.Num() - 1; Index >= 0; --Index)
	{
		FSwelling& Swelling = Swellings[Index];
		Swelling.Age += DeltaTime;
		const FAOELimbDefinition* Definition = Profile->FindLimb(Swelling.Limb);
		if (!Definition)
		{
			Swellings.RemoveAt(Index);
			continue;
		}

		const float Alpha = FMath::Clamp(Swelling.Age / SwellTime, 0.f, 1.f);
		USkeletalMeshComponent* Skeleton = FindSkeleton();
		if (Skeleton && !Definition->SwellMorph.IsNone())
		{
			Skeleton->SetMorphTarget(Definition->SwellMorph, Alpha);
		}
		else if (UStaticMeshComponent* Part = Skeleton ? nullptr : FindPart(Definition->Bone))
		{
			Part->SetRelativeScale3D(Swelling.BaseScale * (1.0 + 0.45 * FMath::Square(Alpha)));
		}

		if (Alpha >= 1.f)
		{
			Ready.Add(Swelling);
			Swellings.RemoveAt(Index);
		}
	}

	// Finished after the loop, because listeners may destroy more limbs in response.
	for (const FSwelling& Swelling : Ready)
	{
		if (const FAOELimbDefinition* Definition = Profile->FindLimb(Swelling.Limb))
		{
			if (UStaticMeshComponent* Part = FindPart(Definition->Bone))
			{
				Part->SetRelativeScale3D(Swelling.BaseScale);
			}
			const FAOELimbDefinition Copy = *Definition;
			Finish(Copy, EAOELimbFate::Burst, Swelling.Direction);
		}
	}

	if (Swellings.IsEmpty())
	{
		SetComponentTickEnabled(false);
	}
}

void UAOEDismembermentComponent::Finish(const FAOELimbDefinition& Definition, EAOELimbFate Fate, const FVector& Direction)
{
	if (UAOEGoreSubsystem::GetGoreLevel() == EAOEGoreLevel::Off)
	{
		// The rules stay the same, so a lost leg still matters. Only the picture changes.
		OnLimbLost.Broadcast(Definition.Limb, Fate, Definition.bFatal);
		return;
	}
	const FTransform Wound = GetLimbTransform(Definition);
	UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>();
	const FVector Blow = Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);

	// Everything hanging from this limb goes with it.
	TArray<const FAOELimbDefinition*> Lost;
	Lost.Add(&Definition);
	for (const FAOELimbDefinition& Other : Profile->Limbs)
	{
		if (!Other.ParentLimb.IsNone() && Lost.ContainsByPredicate([&Other](const FAOELimbDefinition* Entry) { return Entry->Limb == Other.ParentLimb; }))
		{
			Lost.Add(&Other);
		}
	}

	for (const FAOELimbDefinition* Entry : Lost)
	{
		const bool bAlreadyGone = Entry != &Definition && Fates.Contains(Entry->Limb);
		if (bAlreadyGone)
		{
			continue;
		}
		Fates.Add(Entry->Limb, Fate);
		Swellings.RemoveAll([Entry](const FSwelling& Swelling) { return Swelling.Limb == Entry->Limb; });

		const FTransform PartTransform = GetLimbTransform(*Entry);
		UStaticMeshComponent* Part = FindSkeleton() ? nullptr : FindPart(Entry->Bone);
		HideLimb(*Entry, true);
		if (!Gore)
		{
			continue;
		}

		const FVector Location = PartTransform.GetLocation();
		if (Fate == EAOELimbFate::Burst)
		{
			Gore->Wound(Profile, Location, Blow, 1.f);
			Gore->Wound(Profile, Location, FVector::UpVector - Blow * 0.4, 0.7f);
			Gore->ThrowChunks(Profile, Location, Blow, Entry->ChunkCount, Entry->Radius, 620.f);
		}
		else if (UStaticMesh* Severed = Entry->SeveredMesh ? Entry->SeveredMesh.Get() : (Part ? Part->GetStaticMesh().Get() : nullptr))
		{
			Gore->ThrowLimb(Severed, Part ? Part->GetMaterial(0) : nullptr, PartTransform, Blow * 260.0 + FVector(0.0, 0.0, 180.0));
			Gore->Wound(Profile, Location, Blow, 0.75f);
		}
		else if (Entry == &Definition)
		{
			Gore->ThrowChunks(Profile, Location, Blow, 3, Entry->Radius, 320.f);
			Gore->Wound(Profile, Location, Blow, 0.75f);
		}
	}

	AddStump(Definition, Wound);
	OnLimbLost.Broadcast(Definition.Limb, Fate, Definition.bFatal);
}

void UAOEDismembermentComponent::HideLimb(const FAOELimbDefinition& Definition, bool bHide) const
{
	if (USkeletalMeshComponent* Skeleton = FindSkeleton())
	{
		if (bHide)
		{
			// Physics bodies are kept, so the same enemy can be restored and reused.
			Skeleton->HideBoneByName(Definition.Bone, PBO_None);
		}
		else
		{
			Skeleton->UnHideBoneByName(Definition.Bone);
		}
	}
	else if (UStaticMeshComponent* Part = FindPart(Definition.Bone))
	{
		Part->SetVisibility(!bHide);
		Part->SetCollisionEnabled(bHide ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryOnly);
	}
}

void UAOEDismembermentComponent::AddStump(const FAOELimbDefinition& Definition, const FTransform& Wound)
{
	USkeletalMeshComponent* Skeleton = FindSkeleton();
	USceneComponent* Body = Skeleton ? static_cast<USceneComponent*>(Skeleton) : GetOwner()->GetRootComponent();
	if (!Body)
	{
		return;
	}

	// Attached to the parent bone, because the limb's own bone has just been collapsed.
	const FName Anchor = Skeleton ? Skeleton->GetParentBone(Definition.Bone) : NAME_None;
	UStaticMeshComponent* Stump = NewObject<UStaticMeshComponent>(GetOwner());
	UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>();
	const bool bShared = !Definition.StumpMesh;
	Stump->SetStaticMesh(bShared && Gore ? Gore->GetStump() : Definition.StumpMesh.Get());
	Stump->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Stump->SetupAttachment(Body, Anchor);
	Stump->RegisterComponent();
	FTransform Placement = Definition.StumpOffset * Wound;
	Placement.SetScale3D(Definition.StumpOffset.GetScale3D());
	const FVector Outward = (Wound.GetLocation() - (GetOwner()->GetActorLocation() + FVector(0.0, 0.0, 20.0))).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	if (bShared)
	{
		// The shared one is 8 cm across its half and faces up its own Z axis.
		Placement = FTransform(FRotationMatrix::MakeFromZ(Outward).Rotator(), Wound.GetLocation(), FVector(Definition.Radius / 8.f));
	}
	Stump->SetWorldTransform(Placement);
	Stumps.Add(Stump);

	if (Gore)
	{
		Gore->StartBleeding(Profile, Stump, NAME_None, Stump->GetComponentTransform().InverseTransformVectorNoScale(Outward), 5.f);
	}
}

void UAOEDismembermentComponent::Restore()
{
	if (!Profile)
	{
		return;
	}
	for (const FAOELimbDefinition& Definition : Profile->Limbs)
	{
		if (Fates.Contains(Definition.Limb))
		{
			HideLimb(Definition, false);
		}
	}
	for (UStaticMeshComponent* Stump : Stumps)
	{
		if (Stump)
		{
			Stump->DestroyComponent();
		}
	}
	Stumps.Reset();
	Swellings.Reset();
	Fates.Reset();
	DamageTaken.Reset();
}
