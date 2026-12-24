#include "Magic/AOEFireProjectile.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Combat/AOEDamageable.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/HitResult.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "FX/AOEFxSubsystem.h"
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
		Bolt->LastFlame[0] = Bolt->LastFlame[1] = From;
		Bolt->Shape->SetSphereRadius(16.f + 22.f * InCharge);
		Bolt->Light->SetLightColor(InSpell.Colour);
		Bolt->Light->SetIntensity(20.f + 45.f * InCharge);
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

	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this);
	if (!Fx)
	{
		return;
	}
	const FVector Ahead = Velocity.GetSafeNormal();
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Ahead).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	const FVector Up = FVector::CrossProduct(Ahead, Right);
	const float Spread = FMath::Min(1.f, Age * 6.f) * (24.f - 10.f * Charge);
	TrailDebt += DeltaTime * (95.f + 60.f * Charge);
	const int32 Puffs = FMath::FloorToInt(TrailDebt);
	TrailDebt -= static_cast<float>(Puffs);
	for (int32 Strand = 0; Strand < 2; ++Strand)
	{
		const float Angle = Age * 17.f + Strand * UE_PI;
		const FVector At = To + (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * Spread;
		for (int32 Puff = 0; Puff < Puffs; ++Puff)
		{
			FAOEFxBurst Flame;
			Flame.Kind = EAOEFxKind::Flame;
			Flame.Count = 1;
			Flame.Direction = -Ahead;
			Flame.ConeDegrees = 30.f;
			Flame.Speed = 90.f;
			Flame.Rise = 60.f;
			Flame.Radius = 3.f + 9.f * Charge;
			Flame.SizeStart = 34.f + 46.f * Charge;
			Flame.SizeEnd = 8.f + 14.f * Charge;
			Flame.Life = 0.26f + 0.12f * Charge;
			Fx->Burst(FMath::Lerp(LastFlame[Strand], At, (Puff + 0.5) / Puffs), Flame);
		}
		LastFlame[Strand] = At;
	}
	FAOEFxBurst Ember;
	Ember.Count = 1 + FMath::RoundToInt(2.f * Charge);
	Ember.Direction = -Ahead;
	Ember.ConeDegrees = 55.f;
	Ember.Speed = 260.f;
	Ember.Drag = 1.6f;
	Ember.Rise = -120.f;
	Ember.SizeStart = 2.6f;
	Ember.SizeEnd = 0.6f;
	Ember.Life = 0.7f;
	Ember.Radius = 12.f;
	Ember.Swirl = 420.f;
	Fx->Burst(To, Ember);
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
		Blow.Push = Spell->Push * (1.f + 2.2f * Charge);
		Blow.bStagger = Charge > 0.5f;
		Blow.BurnSeconds = Spell->BurnSeconds * (1.f + Charge);
		Blow.Bone = bDirect ? Hit.BoneName : NAME_None;
		Blow.BurstBonus = BurstBonus + Charge;
		Blow.School = Spell->School;
		Blow.Source = GetOwner();
		Target->ReceiveHit(Blow);
	}

	FAOESpellVFX::FireImpact(this, At, Hit.ImpactNormal.IsNearlyZero() ? -Ahead : FVector(Hit.ImpactNormal), Charge);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, Charge > 0.4f ? TEXT("blast") : TEXT("hit"), At, 0.7f + 0.3f * Charge, 1.f);
	}
	Destroy();
}
