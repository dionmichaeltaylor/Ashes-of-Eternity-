#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AOEScatter.generated.h"

class UHierarchicalInstancedStaticMeshComponent;
class UStaticMesh;

/** One small thing, many times over: grass, leaves, stones, trees. Drawn together, so thousands cost little. */
UCLASS()
class ASHESOFETERNITY_API AAOEScatter : public AActor
{
	GENERATED_BODY()

public:
	AAOEScatter();

	/** Replaces everything. Each place is x, y, z, then turn in degrees; sizes go with them. The import script calls it. */
	UFUNCTION(BlueprintCallable, Category = "Scatter")
	void Fill(UStaticMesh* Mesh, const TArray<FVector4>& Places, const TArray<float>& Sizes, bool bShadows, float FadeDistance);

protected:
	UPROPERTY(VisibleAnywhere, Category = "Scatter")
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Copies;
};
