#include "Characters/AOEVoidCoreComponent.h"

#include "Animation/AOEAnimInstance.h"
#include "AnimationRuntime.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"

UAOEVoidCoreComponent::UAOEVoidCoreComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

void UAOEVoidCoreComponent::Initialise(USkeletalMeshComponent* InMesh)
{
	Mesh = InMesh;
	if (!Mesh || !Mesh->GetSkeletalMeshAsset())
	{
		return;
	}
	// Only the test armour has the core in its chest. In his rags nothing glows and nothing floats.
	const bool bHasCore = Mesh->GetSkeletalMeshAsset()->GetMaterials().ContainsByPredicate([](const FSkeletalMaterial& Slot) { return Slot.ImportedMaterialSlotName.ToString().Contains(TEXT("VoidCore")) || Slot.MaterialSlotName.ToString().Contains(TEXT("VoidCore")); });
	if (!bHasCore)
	{
		Mesh = nullptr;
		SetComponentTickEnabled(false);
		return;
	}
	Mesh->AddTickPrerequisiteComponent(this);
	for (int32 Slot = 0; Slot < Mesh->GetNumMaterials(); ++Slot)
	{
		Materials.Add(Mesh->CreateDynamicMaterialInstance(Slot));
	}

	const FReferenceSkeleton& Skeleton = Mesh->GetSkeletalMeshAsset()->GetRefSkeleton();
	const int32 Chest = Skeleton.FindBoneIndex(TEXT("spine_03"));
	const FVector Heart = Chest == INDEX_NONE ? FVector(0.0, 2.0, 138.0) : FAnimationRuntime::GetComponentSpaceTransformRefPose(Skeleton, Chest).GetLocation() + FVector(0.0, 2.0, 0.0);
	for (int32 Index = 0; Index < 32; ++Index)
	{
		const FName Bone(*FString::Printf(TEXT("shard_%d"), Index));
		const int32 BoneIndex = Skeleton.FindBoneIndex(Bone);
		if (BoneIndex == INDEX_NONE)
		{
			break;
		}
		FVector Out = FAnimationRuntime::GetComponentSpaceTransformRefPose(Skeleton, BoneIndex).GetLocation() - Heart;
		Out.Y = FMath::Abs(Out.Y) + 10.0; // Always forwards, never back into his chest.
		FPlate& Plate = Plates.AddDefaulted_GetRef();
		Plate.Bone = Bone;
		Plate.Out = Out.GetSafeNormal();
		Plate.Axis = FVector(FMath::Sin(Index * 2.1), FMath::Sin(Index * 3.7), FMath::Cos(Index * 1.3)).GetSafeNormal();
		Plate.Rate = 0.7f + 0.17f * static_cast<float>(Index * 7 % 5);
	}

	AActor* Owner = GetOwner();
	Light = NewObject<UPointLightComponent>(Owner);
	Light->SetupAttachment(Mesh);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetLightColor(LightColour);
	Light->SetAttenuationRadius(190.f);
	Light->SetSourceRadius(9.f);
	Light->SetCastShadows(false);
	Light->RegisterComponent();

	if (UStaticMesh* Stone = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone")))
	{
		Stones = NewObject<UInstancedStaticMeshComponent>(Owner);
		Stones->SetStaticMesh(Stone);
		Stones->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Stones->SetCastShadow(false);
		if (UMaterialInterface* Obsidian = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Characters/VoidKnight/M_Obsidian.M_Obsidian"), nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			Stones->SetMaterial(0, Obsidian);
		}
		Stones->SetupAttachment(Owner->GetRootComponent());
		Stones->SetUsingAbsoluteLocation(true);
		Stones->SetUsingAbsoluteRotation(true);
		Stones->RegisterComponent();
		Stones->SetWorldTransform(FTransform::Identity);
		StoneTransforms.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), StoneCount);
		Stones->AddInstances(StoneTransforms, false, true);
	}
}

void UAOEVoidCoreComponent::OnUnregister()
{
	if (Light)
	{
		Light->DestroyComponent();
		Light = nullptr;
	}
	if (Stones)
	{
		Stones->DestroyComponent();
		Stones = nullptr;
	}
	Super::OnUnregister();
}

void UAOEVoidCoreComponent::Surge(float Strength)
{
	ApartVelocity += Strength;
}

void UAOEVoidCoreComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!Mesh || !Mesh->GetSkeletalMeshAsset())
	{
		return;
	}
	const float Step = FMath::Min(DeltaTime, 0.05f);
	Life += Step;

	// Springs, so nothing snaps: a surge flies out, hangs, and is drawn back.
	ApartVelocity += ((Charge * 0.85f - Apart) * 60.f - ApartVelocity * 8.5f) * Step;
	Apart = FMath::Clamp(Apart + ApartVelocity * Step, -0.12f, 1.8f);
	const float Open = FMath::Max(Apart, 0.f);
	Pulse = FMath::Lerp(Pulse, FMath::Clamp(Open * 1.1f, 0.f, 1.5f), FMath::Min(1.f, Step * 14.f));
	const float Beat = Pulse + 0.10f * FMath::Sin(Life * 1.7f);

	for (UMaterialInstanceDynamic* Material : Materials)
	{
		if (Material)
		{
			Material->SetScalarParameterValue(TEXT("Pulse"), FMath::Max(Beat, 0.f));
		}
	}
	if (Light)
	{
		Light->SetIntensity(0.6f + 3.6f * FMath::Max(Beat, 0.f));
		Light->SetRelativeLocation(Mesh->GetComponentTransform().InverseTransformPosition(Mesh->GetBoneLocation(TEXT("spine_03"))) + FVector(0.0, 20.0, 0.0));
	}

	// Loose plates are slower than he is.
	const FVector Velocity = Mesh->GetComponentTransform().InverseTransformVectorNoScale(GetOwner()->GetVelocity());
	DragVelocity += ((Velocity * -0.016 - Drag) * 55.0 - DragVelocity * 6.5) * Step;
	Drag = (Drag + DragVelocity * Step).GetClampedToMaxSize(12.0);

	Offsets.Reset();
	for (const FPlate& Plate : Plates)
	{
		const float T = Life * Plate.Rate;
		const FVector Drift = FVector(FMath::Sin(T * 0.9f + Plate.Rate * 9.f), 0.0, FMath::Sin(T * 1.1f + Plate.Rate * 31.f) * 1.4) * 0.6;
		const FVector Move = Plate.Out * (0.6f + 0.8f * FMath::Sin(T * 1.3f + Plate.Rate * 20.f) + Open * Reach) + Drift + Drag * (0.5f + 0.7f * Plate.Rate);
		const FQuat Turn(Plate.Axis, FMath::Sin(T * 0.8f + Plate.Rate * 13.f) * 0.10f + Open * 0.55f);
		Offsets.Emplace(Plate.Bone, FTransform(Turn, Move));
	}
	if (UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(Mesh->GetAnimInstance()))
	{
		Animation->SetFloating(Offsets);
	}

	if (Stones)
	{
		const FVector Heart = Mesh->GetBoneLocation(TEXT("spine_03"));
		const FTransform& Body = Mesh->GetComponentTransform();
		for (int32 Index = 0; Index < StoneTransforms.Num(); ++Index)
		{
			// Golden-angle spacing: never two alike, and no random numbers to store.
			const float Seed = FMath::Frac(Index * 0.618034f);
			const float Around = Life * (0.25f + 0.35f * Seed) * (Index % 2 ? 1.f : -1.f) + Index * 2.4f;
			const float Far = 18.f + 26.f * FMath::Frac(Seed * 7.3f) + Open * 22.f;
			const FVector Local(FMath::Sin(Around) * Far, FMath::Abs(FMath::Cos(Around)) * Far * 0.75f + 13.f, FMath::Sin(Life * (0.5f + Seed) + Index) * 7.f + (Seed - 0.5f) * 46.f);
			const float Size = (0.011f + 0.022f * Seed * Seed) * (1.f + 0.4f * Open);
			const FVector Goal = Heart + Body.TransformVectorNoScale(Local);
			const FVector Now = StoneTransforms[Index].GetScale3D().IsNearlyZero() ? Goal : StoneTransforms[Index].GetLocation();
			StoneTransforms[Index] = FTransform(FQuat(FVector(Seed, 1.0 - Seed, 0.4).GetSafeNormal(), Life * (0.6f + Seed) + Index), FMath::VInterpTo(Now, Goal, Step, 9.f), FVector(Size, Size * 0.7, Size * 1.9));
		}
		Stones->BatchUpdateInstancesTransforms(0, StoneTransforms, true, true, true);
	}
}
