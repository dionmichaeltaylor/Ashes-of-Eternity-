#include "Magic/AOEFireProjectile.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Combat/AOEDamageable.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/HitResult.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "FX/AOESpellVFX.h"
#include "Magic/AOESpellDefinition.h"

AAOEFireProjectile::AAOEFireProjectile()
{
	PrimaryActorTick.bCanEverTick = true;

	Shape = CreateDefaultSubobject<USphereComponent>(TEXT("Shape"));
	Shape->InitSphereRadius(16.f);
	Shape->SetCollisionEnabled(ECollisionEnabled::NoCollision); // Swept by hand, so speed can never skip past a wall.
	SetRootComponent(Shape);

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Shape);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetAttenuationRadius(750.f);
	Light->SetCastShadows(false);
}

AAOEFireProjectile* AAOEFireProjectile::Launch(UWorld* World, AActor* Caster, const UAOESpellDefinition& InSpell, const FVector& From, const FVector& Direction, float InCharge, float InPower, float InBurstBonus)
{
	if (!World)
	{
		return nullptr;
	}
	FActorSpawnParameters Params;
	Params.Owner = Caster;
	Params.Instigator = Cast<APawn>(Caster);
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AAOEFireProjectile* Bolt = World->SpawnActor<AAOEFireProjectile>(From, Direction.Rotation(), Params);
	if (Bolt)
	{
		Bolt->Spell = &InSpell;
		Bolt->Velocity = Direction * InSpell.Speed;
		Bolt->Charge = InCharge;
		Bolt->Power = InPower;
		Bolt->BurstBonus = InBurstBonus;
		Bolt->Trace.Strand[0] = Bolt->Trace.Strand[1] = From;
		Bolt->Shape->SetSphereRadius(16.f + 22.f * InCharge);
		Bolt->Light->SetLightColor(InSpell.Colour);
		// Stone lights nothing. Starlight is its own lamp, and a soft one.
		const float Lamp = InSpell.School == EAOESkill::Earth ? 0.f : InSpell.School == EAOESkill::Celestial ? 0.35f : 1.f;
		Bolt->Light->SetIntensity((13.f + 28.f * InCharge) * Lamp);
	}
	return Bolt;
}

bool AAOEFireProjectile::HitAlongTheStaff()
{
	const AActor* Caster = GetOwner();
	if (!Caster)
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEStaffReach), false, this);
	Params.AddIgnoredActor(Caster);
	FHitResult Hit;
	const FVector Start(Caster->GetActorLocation().X, Caster->GetActorLocation().Y, GetActorLocation().Z);
	if (GetWorld()->SweepSingleByChannel(Hit, Start, GetActorLocation(), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(20.f), Params) && Cast<IAOEDamageable>(Hit.GetActor()))
	{
		Explode(Hit);
		return true;
	}
	return false;
}

void AAOEFireProjectile::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bSpent || !Spell)
	{
		return;
	}
	if (bFirstTick)
	{
		bFirstTick = false;
		if (HitAlongTheStaff())
		{
			return;
		}
	}
	Age += DeltaTime;
	const FVector From = GetActorLocation();
	const FVector To = From + Velocity * DeltaTime;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEFireBolt), true, this);
	Params.AddIgnoredActor(GetOwner());
	const FCollisionShape Ball = FCollisionShape::MakeSphere(Shape->GetScaledSphereRadius());

	// Bodies are met with the full width of the flame, walls with a thin line, so it does not catch on corners.
	FHitResult Body;
	FHitResult Wall;
	const bool bBody = GetWorld()->SweepSingleByChannel(Body, From, To, FQuat::Identity, ECC_Pawn, Ball, Params) && Cast<IAOEDamageable>(Body.GetActor());
	const bool bWall = GetWorld()->LineTraceSingleByChannel(Wall, From, To, ECC_Visibility, Params);
	if (bBody || bWall)
	{
		Explode(bBody && (!bWall || Body.Distance <= Wall.Distance) ? Body : Wall);
		return;
	}
	if (Age > Spell->Lifetime)
	{
		FHitResult Nothing;
		Nothing.ImpactPoint = Nothing.Location = To;
		Nothing.ImpactNormal = -Velocity.GetSafeNormal();
		Explode(Nothing);
		return;
	}
	SetActorLocation(To);

	FAOESpellMoment Now;
	Now.At = To;
	Now.Direction = Velocity.GetSafeNormal();
	Now.Speed = static_cast<float>(Velocity.Size());
	Now.Charge = Charge;
	Now.Age = Age;
	Now.Step = DeltaTime;
	FAOESpellVFX::Play(this, *Spell, EAOESpellStage::Travel, Now, Trace);
}

void AAOEFireProjectile::Explode(const FHitResult& Hit)
{
	bSpent = true;
	const FVector At = Hit.ImpactPoint.IsNearlyZero() ? GetActorLocation() : FVector(Hit.ImpactPoint);
	const FVector Ahead = Velocity.GetSafeNormal();
	const float Radius = Spell->BlastRadius * (1.f + 1.4f * Charge);
	const float Damage = Spell->Damage * FMath::Lerp(1.f, Spell->ChargeDamage, Charge) * Power;

	TArray<FOverlapResult> Overlaps;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEFireBlast), false, this);
	Params.AddIgnoredActor(GetOwner());
	GetWorld()->OverlapMultiByObjectType(Overlaps, At, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(Radius), Params);
	TArray<AActor*, TInlineAllocator<12>> Struck;
	if (Hit.GetActor())
	{
		Struck.Add(Hit.GetActor());
	}
	for (const FOverlapResult& Overlap : Overlaps)
	{
		if (AActor* Other = Overlap.GetActor())
		{
			Struck.AddUnique(Other);
		}
	}
	bool bEarned = Charge > 0.f; // A charged one was paid for. It gives nothing back.
	for (AActor* Other : Struck)
	{
		IAOEDamageable* Target = Cast<IAOEDamageable>(Other);
		if (!Target || !Target->IsAlive())
		{
			continue;
		}
		const bool bDirect = Other == Hit.GetActor();
		FVector Out = Target->GetAimPoint() - At;
		Out.Z = 0.0;
		FAOEHit Blow;
		Blow.Damage = Damage * (bDirect ? 1.f : 0.55f);
		Blow.Direction = (bDirect ? Ahead : Out.GetSafeNormal(UE_SMALL_NUMBER, Ahead));
		Blow.Point = bDirect ? At : FVector::ZeroVector;
		Blow.Push = Spell->Push * (1.f + 2.2f * Charge);
		Blow.bStagger = Charge > 0.5f;
		Blow.BurnSeconds = Spell->BurnSeconds * (1.f + Charge);
		Blow.Bone = bDirect ? Hit.BoneName : NAME_None;
		Blow.BurstBonus = BurstBonus + Charge;
		Blow.School = Spell->School;
		Blow.Attack = Spell->Id;
		// One bolt earns once, however many it burns.
		Blow.Aether = bEarned ? 0.f : Spell->AetherReturn;
		bEarned = true;
		Blow.Source = GetOwner();
		Target->ReceiveHit(Blow);
	}

	FAOESpellMoment Now;
	Now.At = At;
	Now.Direction = Ahead;
	Now.Normal = Hit.ImpactNormal;
	Now.Charge = Charge;
	Now.bFlesh = Cast<IAOEDamageable>(Hit.GetActor()) != nullptr;
	FAOESpellVFX::Play(this, *Spell, EAOESpellStage::Impact, Now);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, Charge > 0.4f ? TEXT("blast") : TEXT("hit"), At, 0.7f + 0.3f * Charge, 1.f);
	}
	Destroy();
}
