#include "World/AOEScatter.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/StaticMesh.h"

AAOEScatter::AAOEScatter()
{
	Copies = CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("Copies"));
	Copies->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Copies->SetMobility(EComponentMobility::Static);
	SetRootComponent(Copies);
}

void AAOEScatter::MarkAsCover(UPrimitiveComponent* Scenery)
{
	if (Scenery)
	{
		Scenery->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Scenery->SetCollisionResponseToAllChannels(ECR_Ignore);
		Scenery->SetCollisionResponseToChannel(AOECameraViewChannel, ECR_Block);
	}
}

void AAOEScatter::Fill(UStaticMesh* Mesh, const TArray<FVector4>& Places, const TArray<float>& Sizes, bool bShadows, float FadeDistance, bool bCanHidePlayer)
{
	Copies->ClearInstances();
	Copies->SetStaticMesh(Mesh);
	Copies->SetCastShadow(bShadows);
	if (bCanHidePlayer)
	{
		MarkAsCover(Copies);
	}
	Copies->SetCullDistances(FMath::RoundToInt32(FadeDistance * 0.8f), FMath::RoundToInt32(FadeDistance));
	TArray<FTransform> All;
	All.Reserve(Places.Num());
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		const FVector4& Place = Places[Index];
		All.Emplace(FRotator(0.0, Place.W, 0.0), FVector(Place.X, Place.Y, Place.Z), FVector(Sizes.IsValidIndex(Index) ? Sizes[Index] : 1.f));
	}
	Copies->AddInstances(All, false, true);
	Copies->BuildTreeIfOutdated(false, true);
	Copies->MarkPackageDirty();
}
