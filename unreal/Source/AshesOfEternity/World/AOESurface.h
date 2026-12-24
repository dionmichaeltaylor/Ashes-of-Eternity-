#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AOESurface.generated.h"

struct FHitResult;

/** What something is made of, as far as blood, fire and feet are concerned. */
UENUM(BlueprintType)
enum class EAOESurface : uint8
{
	/** Drinks: marks sink in, dark and dull. */
	Earth,
	/** Leaves, moss and grass: marks break up over them. */
	Litter,
	/** Sheds: marks run into the joints and stay wet. */
	Stone,
	/** Marks follow the grain. */
	Wood,
	/** Thins everything out. */
	Water
};

/**
 * Knows what the ground is made of, square by square. The ground is one mesh with several surfaces
 * blended on it, so asking the mesh is not enough. Written by the import script from the same numbers
 * that paint the ground. Everything else says what it is with a component tag, such as Surface.Stone.
 */
UCLASS()
class ASHESOFETERNITY_API AAOESurfaceMap : public AActor
{
	GENERATED_BODY()

public:
	AAOESurfaceMap();

	/** Squares holds one digit for each square, row by row: the number of its EAOESurface. */
	UFUNCTION(BlueprintCallable, Category = "Surface")
	void Fill(FVector2D InCorner, float InSquare, int32 InColumns, const FString& InSquares);

	UFUNCTION(BlueprintCallable, Category = "Surface")
	static void MarkSurface(UPrimitiveComponent* Component, EAOESurface Surface);

	static EAOESurface At(const FHitResult& Hit);

	EAOESurface AtPoint(const FVector& Point) const;

	/** The middle of the nearest patch of a surface at least three squares across. False if there is none. */
	bool FindPatch(EAOESurface Surface, const FVector& Near, FVector& OutPoint) const;

private:
	UPROPERTY(VisibleAnywhere, Category = "Surface")
	FVector2D Corner = FVector2D::ZeroVector;

	UPROPERTY(VisibleAnywhere, Category = "Surface")
	float Square = 20.f;

	UPROPERTY(VisibleAnywhere, Category = "Surface")
	int32 Columns = 0;

	UPROPERTY()
	TArray<uint8> Squares;
};
