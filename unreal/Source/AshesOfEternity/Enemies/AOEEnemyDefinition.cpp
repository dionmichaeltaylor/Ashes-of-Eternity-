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

UAOEEnemyDefinition* UAOEEnemyDefinition::CreateShade(UObject* Outer, bool bLarge)
{
	UAOEEnemyDefinition* Shade = NewObject<UAOEEnemyDefinition>(Outer);
	Shade->DisplayName = bLarge ? NSLOCTEXT("AOE", "GreatShade", "Stand-in, large") : NSLOCTEXT("AOE", "Shade", "Stand-in");
	Shade->Mesh = TSoftObjectPtr<USkeletalMesh>(FSoftObjectPath(TEXT("/Game/Testing/SK_Shade.SK_Shade")));
	Shade->MotionFolder = TEXT("/Game/Characters/VoidKnight/Anims");
	Shade->MotionPrefix = TEXT("A_VK_");
	Shade->WalkStrideMetres = 1.38f;
	Shade->RunStrideMetres = 2.37f;

	FAOEEnemyAttack Thrust;
	Thrust.Motion = TEXT("CastThrust");
	Thrust.MotionHit = 0.667f;
	Thrust.WindUp = 0.65f;
	Thrust.Damage = 5.f;
	Shade->Attacks.Add(Thrust);

	FAOEEnemyAttack Sweep;
	Sweep.Motion = TEXT("CastSweep");
	Sweep.MotionHit = 0.6f;
	Sweep.WindUp = 0.8f;
	Sweep.Damage = 7.f;
	Sweep.Arc = 80.f;
	Shade->Attacks.Add(Sweep);

	if (bLarge)
	{
		Shade->bBoss = true;
		Shade->FramingMargin = 240.f;
		Shade->Health = 700.f;
		Shade->Poise = 200.f;
		Shade->PushTaken = 0.1f;
		Shade->ChaseSpeed = 210.f;
		for (FAOEEnemyAttack& Attack : Shade->Attacks)
		{
			Attack.Range = 330.f;
			Attack.WindUp = 1.15f;
			Attack.Recovery = 1.1f;
			Attack.Damage = 14.f;
		}
	}
	return Shade;
}
