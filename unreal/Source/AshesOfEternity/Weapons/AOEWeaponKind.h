#pragma once

#include "CoreMinimal.h"
#include "AOEWeaponKind.generated.h"

/** What is in his hands. */
UENUM(BlueprintType)
enum class EAOEWeaponKind : uint8
{
	/** He wakes with nothing. */
	None,
	Staff,
	Sword,
	Bow
};
