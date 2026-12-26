#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemComponent.h"
#include "AttributeSet.h"
#include "AOEAttributeSet.generated.h"

/** Vital resources shared by the player and every enemy. The six character attributes arrive in Phase 6. */
UCLASS()
class ASHESOFETERNITY_API UAOEAttributeSet : public UAttributeSet
{
	GENERATED_BODY()

public:
	UAOEAttributeSet();

	virtual void PreAttributeBaseChange(const FGameplayAttribute& Attribute, float& NewValue) const override;
	virtual void PreAttributeChange(const FGameplayAttribute& Attribute, float& NewValue) override;

	UPROPERTY(BlueprintReadOnly, Category = "Vitals")
	FGameplayAttributeData Health;
	ATTRIBUTE_ACCESSORS_BASIC(UAOEAttributeSet, Health)

	UPROPERTY(BlueprintReadOnly, Category = "Vitals")
	FGameplayAttributeData MaxHealth;
	ATTRIBUTE_ACCESSORS_BASIC(UAOEAttributeSet, MaxHealth)

	UPROPERTY(BlueprintReadOnly, Category = "Vitals")
	FGameplayAttributeData Aether;
	ATTRIBUTE_ACCESSORS_BASIC(UAOEAttributeSet, Aether)

	UPROPERTY(BlueprintReadOnly, Category = "Vitals")
	FGameplayAttributeData MaxAether;
	ATTRIBUTE_ACCESSORS_BASIC(UAOEAttributeSet, MaxAether)

	UPROPERTY(BlueprintReadOnly, Category = "Vitals")
	FGameplayAttributeData Stamina;
	ATTRIBUTE_ACCESSORS_BASIC(UAOEAttributeSet, Stamina)

	UPROPERTY(BlueprintReadOnly, Category = "Vitals")
	FGameplayAttributeData MaxStamina;
	ATTRIBUTE_ACCESSORS_BASIC(UAOEAttributeSet, MaxStamina)

private:
	void ClampValue(const FGameplayAttribute& Attribute, float& Value) const;
};
