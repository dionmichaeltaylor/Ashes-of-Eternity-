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
