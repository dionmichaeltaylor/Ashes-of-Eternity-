#include "Magic/AOESpellDefinition.h"

UAOESpellDefinition* UAOESpellDefinition::CreateEmberBolt(UObject* Outer)
{
	UAOESpellDefinition* Spell = NewObject<UAOESpellDefinition>(Outer);
	Spell->Id = TEXT("EmberBolt");
	Spell->DisplayName = NSLOCTEXT("AOE", "EmberBolt", "Ember Bolt");
	Spell->School = EAOESkill::Pyromancy;
	Spell->AetherReturn = 7.f;
	Spell->Moves = { TEXT("Thrust"), TEXT("Wheel"), TEXT("Rake") };
	Spell->Pace = 1.1f;
	return Spell;
}

UAOESpellDefinition* UAOESpellDefinition::CreateBloodLance(UObject* Outer)
{
	UAOESpellDefinition* Spell = NewObject<UAOESpellDefinition>(Outer);
	Spell->Id = TEXT("BloodLance");
	Spell->DisplayName = NSLOCTEXT("AOE", "BloodLance", "Blood Lance");
	Spell->School = EAOESkill::Blood;
	Spell->Delivery = EAOESpellDelivery::Lance;
	// The cost and what it does are from GameSpec.md. Its strength is a first proposal.
	Spell->AetherCost = 12.f;
	Spell->ChargeCost = 30.f;
	Spell->Damage = 34.f;
	Spell->ChargeDamage = 2.6f;
	Spell->BlastRadius = 0.f;
	Spell->Speed = 2100.f;
	Spell->Lifetime = 0.85f;
	Spell->BurnSeconds = 0.f;
	Spell->BleedSeconds = 4.f;
	Spell->Push = 170.f;
	Spell->Moves = { TEXT("Thrust") };
	Spell->ChargedMove = TEXT("Thrust");
	Spell->Pace = 0.95f;
	Spell->Colour = FLinearColor(0.60f, 0.10f, 0.08f);
	return Spell;
}

UAOESpellDefinition* UAOESpellDefinition::CreateSwordCuts(UObject* Outer)
{
	UAOESpellDefinition* Cuts = NewObject<UAOESpellDefinition>(Outer);
	Cuts->Id = TEXT("Sword");
	Cuts->AetherReturn = 6.f;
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
	Shot->Id = TEXT("Bow");
	Shot->AetherReturn = 6.f;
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
