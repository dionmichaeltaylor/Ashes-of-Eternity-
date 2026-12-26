#include "Characters/AOEAttributeSet.h"

UAOEAttributeSet::UAOEAttributeSet()
{
	InitMaxHealth(100.f);
	InitHealth(100.f);
	InitMaxAether(100.f);
	InitAether(100.f);
	InitMaxStamina(100.f);
	InitStamina(100.f);
}

void UAOEAttributeSet::PreAttributeBaseChange(const FGameplayAttribute& Attribute, float& NewValue) const
{
	Super::PreAttributeBaseChange(Attribute, NewValue);
	ClampValue(Attribute, NewValue);
}

void UAOEAttributeSet::PreAttributeChange(const FGameplayAttribute& Attribute, float& NewValue)
{
	Super::PreAttributeChange(Attribute, NewValue);
	ClampValue(Attribute, NewValue);
}

void UAOEAttributeSet::ClampValue(const FGameplayAttribute& Attribute, float& Value) const
{
	if (Attribute == GetHealthAttribute())
	{
		Value = FMath::Clamp(Value, 0.f, GetMaxHealth());
	}
	else if (Attribute == GetAetherAttribute())
	{
		Value = FMath::Clamp(Value, 0.f, GetMaxAether());
	}
	else if (Attribute == GetStaminaAttribute())
	{
		Value = FMath::Clamp(Value, 0.f, GetMaxStamina());
	}
	else if (Attribute == GetMaxHealthAttribute() || Attribute == GetMaxAetherAttribute() || Attribute == GetMaxStaminaAttribute())
	{
		Value = FMath::Max(Value, 1.f);
	}
}
