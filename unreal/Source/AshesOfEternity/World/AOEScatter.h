#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AOEScatter.generated.h"

class UHierarchicalInstancedStaticMeshComponent;
class UPrimitiveComponent;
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
	void Fill(UStaticMesh* Mesh, const TArray<FVector4>& Places, const TArray<float>& Sizes, bool bShadows, float FadeDistance, bool bCanHidePlayer);

	/**
	 * Makes scenery answer to the camera, by its true shape, and to nothing else: when it hides the player it opens.
	 * Every roof, wall and trunk needs this. The import script calls it, because scripts cannot see the project's own channels.
	 */
	UFUNCTION(BlueprintCallable, Category = "Scatter")
	static void MarkAsCover(UPrimitiveComponent* Scenery);

protected:
	UPROPERTY(VisibleAnywhere, Category = "Scatter")
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Copies;
};
