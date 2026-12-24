#include "Enemies/AOEEnemyDefinition.h"

#include "Engine/SkeletalMesh.h"

UAOEEnemyDefinition* UAOEEnemyDefinition::CreateHusk(UObject* Outer)
{
	UAOEEnemyDefinition* Husk = NewObject<UAOEEnemyDefinition>(Outer);
	Husk->DisplayName = NSLOCTEXT("AOE", "Husk", "Husk");
	Husk->Mesh = TSoftObjectPtr<USkeletalMesh>(FSoftObjectPath(TEXT("/Game/Characters/Husk/SK_Husk.SK_Husk")));
	Husk->MotionFolder = TEXT("/Game/Characters/Husk/Anims");
	Husk->MotionPrefix = TEXT("A_Husk_");
	Husk->Voices = { TEXT("moan0"), TEXT("moan1"), TEXT("moan2") };

	FAOEEnemyAttack Claw;
	Claw.Motion = TEXT("AttackClaw");
	Claw.MotionHit = 18.f / 30.f;
	Husk->Attacks.Add(Claw);

	FAOEEnemyAttack Lunge;
	Lunge.Motion = TEXT("AttackLunge");
	Lunge.MotionHit = 20.f / 30.f;
	Lunge.WindUp = 0.7f;
	Lunge.Range = 230.f;
	Lunge.Lunge = 640.f;
	Lunge.Damage = 12.f;
	Lunge.Recovery = 0.85f;
	Husk->Attacks.Add(Lunge);

	FAOEEnemyAttack Hack;
	Hack.Motion = TEXT("AttackHack");
	Hack.MotionHit = 24.f / 30.f;
	Hack.WindUp = 0.85f;
	Hack.Damage = 16.f;
	Hack.Recovery = 0.95f;
	Hack.bHeavy = true;
	Husk->Attacks.Add(Hack);
	return Husk;
}
