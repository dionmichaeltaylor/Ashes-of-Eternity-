#include "Magic/AOESpellDefinition.h"

UAOESpellDefinition* UAOESpellDefinition::CreateEmberBolt(UObject* Outer)
{
	UAOESpellDefinition* Spell = NewObject<UAOESpellDefinition>(Outer);
	Spell->DisplayName = NSLOCTEXT("AOE", "EmberBolt", "Ember Bolt");
	Spell->School = EAOESkill::Pyromancy;
	Spell->ManaReturn = 7.f;
	Spell->Moves = { TEXT("Thrust"), TEXT("Wheel"), TEXT("Rake") };
	Spell->Pace = 1.1f;
	return Spell;
}

UAOESpellDefinition* UAOESpellDefinition::CreateSwordCuts(UObject* Outer)
{
	UAOESpellDefinition* Cuts = NewObject<UAOESpellDefinition>(Outer);
	Cuts->DisplayName = NSLOCTEXT("AOE", "SwordCuts", "Sword");
	Cuts->School = EAOESkill::Swords;
	Cuts->Delivery = EAOESpellDelivery::Blade;
	Cuts->Damage = 27.f;
	Cuts->ChargeCost = 28.f;
	Cuts->ChargeDamage = 2.8f;
	Cuts->BurnSeconds = 0.f;
	Cuts->Push = 210.f;
	Cuts->Moves = { TEXT("CutDown"), TEXT("CutBack"), TEXT("CutThrust") };
	Cuts->ChargedMove = TEXT("CutGreat");
	return Cuts;
}

UAOESpellDefinition* UAOESpellDefinition::CreateBowShot(UObject* Outer)
{
	UAOESpellDefinition* Shot = NewObject<UAOESpellDefinition>(Outer);
	Shot->DisplayName = NSLOCTEXT("AOE", "BowShot", "Bow");
	Shot->School = EAOESkill::Bows;
	Shot->Delivery = EAOESpellDelivery::Arrow;
	Shot->Damage = 22.f;
	Shot->ChargeCost = 24.f;
	Shot->ChargeDamage = 3.f;
	Shot->BurnSeconds = 0.f;
	Shot->Push = 120.f;
	Shot->Speed = 3100.f;
	Shot->Moves = { TEXT("Shoot") };
	Shot->ChargedMove = TEXT("ShootFull");
	return Shot;
}
