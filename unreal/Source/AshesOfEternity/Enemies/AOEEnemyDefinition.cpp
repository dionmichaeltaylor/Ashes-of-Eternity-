#include "Enemies/AOEEnemyDefinition.h"

#include "Engine/SkeletalMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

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

UAOEEnemyDefinition* UAOEEnemyDefinition::CreateAshenHollow(UObject* Outer)
{
	UAOEEnemyDefinition* Hollow = NewObject<UAOEEnemyDefinition>(Outer);
	Hollow->DisplayName = NSLOCTEXT("AOE", "AshenHollow", "Ashen Hollow");
	Hollow->Mesh = TSoftObjectPtr<USkeletalMesh>(FSoftObjectPath(TEXT("/Game/Characters/AshenHollow/SK_AshenHollow.SK_AshenHollow")));
	// The third sculpt has the same bones, so it moves and fights as the second did. The owner has not said yes to it yet: -AOEHollow=2 shows the second for comparison, and so does a project the third was never imported into.
	FString Sculpt = TEXT("3");
	FParse::Value(FCommandLine::Get(), TEXT("AOEHollow="), Sculpt);
	if (Sculpt != TEXT("2"))
	{
		const FString Path = FString::Printf(TEXT("/Game/Characters/AshenHollow%s/SK_AshenHollow.SK_AshenHollow"), *Sculpt);
		if (LoadObject<USkeletalMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			Hollow->Mesh = TSoftObjectPtr<USkeletalMesh>(FSoftObjectPath(Path));
		}
	}
	Hollow->MotionFolder = TEXT("/Game/Characters/AshenHollow/Anims");
	Hollow->MotionPrefix = TEXT("A_Hollow_");
	Hollow->Voices = { TEXT("moan0"), TEXT("moan1"), TEXT("moan2") };
	Hollow->WalkStrideMetres = 1.49f;
	Hollow->RunStrideMetres = 2.75f;
	if (Sculpt == TEXT("4") && Hollow->Mesh.ToString().Contains(TEXT("AshenHollow4")))
	{
		// Made out of the owner's approved sheet, a candidate he has not said yes to. His legs are a quarter longer, so he has a skeleton of his own and takes longer steps at the same speed. Everything he does in a fight is the same.
		Hollow->MotionFolder = TEXT("/Game/Characters/AshenHollow4/Anims");
		Hollow->WalkStrideMetres = 1.87f;
		Hollow->RunStrideMetres = 3.44f;
	}
	// Modelled 2.30 m to the top of the crown. The design says 2.10.
	Hollow->BodyScale = 0.913f;
	Hollow->bWhole = Hollow->MotionFolder.Contains(TEXT("AshenHollow4"));
	Hollow->HeadLift = Hollow->MotionFolder.Contains(TEXT("AshenHollow4")) ? 0.20f : 0.34f;

	Hollow->Health = 100.f;
	// A plain bolt does 20, a cut 27: those make it flinch. A lance, or anything charged, throws it off its feet.
	Hollow->Poise = 30.f;
	Hollow->PushTaken = 0.7f;
	Hollow->StaggerSeconds = 0.70f;
	Hollow->CorpseSeconds = 8.f;
	Hollow->FallRate = 0.95f;

	Hollow->ApproachSpeed = 150.f;
	Hollow->ChaseSpeed = 260.f;
	Hollow->TurnSpeed = 150.f;
	Hollow->bCircles = false;

	Hollow->SightRange = 900.f;
	Hollow->SightAngle = 55.f;
	Hollow->HearingRange = 650.f;
	Hollow->bNeedsNoise = true;
	Hollow->NoticeSeconds = 0.35f;
	Hollow->SearchSeconds = 3.f;
	Hollow->InvestigatePause = 1.2f;
	Hollow->AttackersAtOnce = 1;
	Hollow->Rest = FVector2f(0.35f, 0.9f);

	FAOEEnemyAttack Rake;
	Rake.Motion = TEXT("AttackClaw");
	Rake.MotionHit = 18.f / 30.f;
	Rake.WindUp = 0.50f;
	Rake.Active = 0.18f;
	Rake.Recovery = 0.65f;
	Rake.Range = 180.f;
	Rake.Arc = 60.f;
	Rake.Damage = 10.f;
	Rake.Lunge = 160.f;
	Rake.bCommits = true;
	Rake.WarningPitch = 1.25f;
	Hollow->Attacks.Add(Rake);

	FAOEEnemyAttack Throw;
	Throw.Motion = TEXT("AttackLunge");
	Throw.MotionHit = 20.f / 30.f;
	Throw.WindUp = 0.75f;
	Throw.Active = 0.25f;
	Throw.Recovery = 0.95f;
	Throw.MinRange = 180.f;
	Throw.Range = 260.f;
	Throw.Reach = 130.f;
	Throw.Arc = 50.f;
	Throw.Damage = 18.f;
	Throw.Lunge = 560.f;
	Throw.bHeavy = true;
	Throw.bCommits = true;
	Throw.bScrapes = true;
	Throw.WarningPitch = 0.72f;
	Hollow->Attacks.Add(Throw);
	return Hollow;
}

UAOEEnemyDefinition* UAOEEnemyDefinition::CreateLeader(UObject* Outer)
{
	UAOEEnemyDefinition* Leader = CreateAshenHollow(Outer);
	Leader->DisplayName = NSLOCTEXT("AOE", "Leader", "Leader of the Hollows");
	Leader->bBoss = true;
	Leader->BodyScale = 1.f;
	Leader->FramingMargin = 260.f;
	Leader->Health = 620.f;
	Leader->Poise = 130.f;
	Leader->PushTaken = 0.15f;
	Leader->StaggerSeconds = 1.1f;
	Leader->CorpseSeconds = 14.f;
	Leader->FallRate = 0.8f;
	Leader->ApproachSpeed = 165.f;
	Leader->ChaseSpeed = 285.f;
	Leader->TurnSpeed = 115.f;
	Leader->SightRange = 3000.f;
	Leader->HearingRange = 3000.f;
	Leader->LoseRange = 8000.f;
	Leader->SearchSeconds = 0.f;
	Leader->Rest = FVector2f(0.5f, 1.2f);
	Leader->Experience = 160.f;
	Leader->Coins = FIntPoint(45, 60);
	// The same body, so the same movements, but slower to raise and much worse to stand under.
	for (FAOEEnemyAttack& Attack : Leader->Attacks)
	{
		Attack.WindUp *= 1.35f;
		Attack.Recovery *= 1.25f;
		Attack.Damage *= 1.7f;
		Attack.Range *= 1.2f;
		Attack.Reach *= 1.2f;
		Attack.WarningPitch *= 0.72f;
	}
	FAOEEnemyAttack Hack;
	Hack.Motion = TEXT("AttackHack");
	Hack.MotionHit = 24.f / 30.f;
	Hack.WindUp = 1.15f;
	Hack.Active = 0.12f;
	Hack.Recovery = 1.35f;
	Hack.Range = 230.f;
	Hack.Arc = 95.f;
	Hack.Damage = 30.f;
	Hack.Lunge = 220.f;
	Hack.bHeavy = true;
	Hack.bCommits = true;
	Hack.bScrapes = true;
	Hack.WarningPitch = 0.5f;
	Leader->Attacks.Add(Hack);
	return Leader;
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
