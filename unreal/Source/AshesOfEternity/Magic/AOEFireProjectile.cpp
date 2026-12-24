#include "Magic/AOEFireProjectile.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Combat/AOEDamageable.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/HitResult.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "FX/AOEFxSubsystem.h"
#include "FX/AOEMarksSubsystem.h"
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
		Bolt->Light->SetIntensity(13.f + 28.f * InCharge);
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
	const float Spread = FMath::Min(1.f, Age * 6.f) * (9.f + 5.f * Charge);
	TrailDebt += DeltaTime * (62.f + 40.f * Charge);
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
			// Carried along with the bolt, each at its own pace, so together they are one body of fire with a ragged tail.
			Flame.Direction = Ahead;
			Flame.bTrailing = true;
			Flame.ConeDegrees = 2.f;
			Flame.Speed = Velocity.Size() * 0.4f; // Any faster and it flies on through whatever the bolt hits.
			Flame.Drag = 6.f;
			Flame.Rise = 60.f;
			Flame.Radius = 3.f + 9.f * Charge;
			Flame.SizeStart = 84.f + 80.f * Charge;
			Flame.SizeEnd = 52.f + 60.f * Charge;
			Flame.Life = 0.17f + 0.09f * Charge;
			Fx->Burst(FMath::Lerp(LastFlame[Strand], At, (Puff + 0.5) / Puffs), Flame);
		}
		LastFlame[Strand] = At;
	}
	FAOEFxBurst Ember;
	Ember.Count = 1 + FMath::RoundToInt(2.f * Charge);
	Ember.Direction = -Ahead;
	Ember.ConeDegrees = 55.f;
	Ember.Speed = 420.f;
	Ember.Drag = 1.6f;
	Ember.Rise = -120.f;
	Ember.SizeStart = 1.9f;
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
		Blow.Point = bDirect ? At : FVector::ZeroVector;
		Blow.Push = Spell->Push * (1.f + 2.2f * Charge);
		Blow.bStagger = Charge > 0.5f;
		Blow.BurnSeconds = Spell->BurnSeconds * (1.f + Charge);
		Blow.Bone = bDirect ? Hit.BoneName : NAME_None;
		Blow.BurstBonus = BurstBonus + Charge;
		Blow.School = Spell->School;
		Blow.Source = GetOwner();
		Target->ReceiveHit(Blow);
	}

	if (UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this))
	{
		const FVector Away = Hit.ImpactNormal.IsNearlyZero() ? -Ahead : FVector(Hit.ImpactNormal);
		const float Big = 1.f + 1.7f * Charge;
		// One ball of fire that opens, with a few tongues torn off it. Fewer, larger and better than many small.
		FAOEFxBurst Fire;
		Fire.Kind = EAOEFxKind::Blast;
		Fire.Count = Charge > 0.4f ? 3 : 1;
		Fire.Speed = 60.f * Big;
		Fire.Drag = 4.f;
		Fire.Rise = 60.f;
		Fire.SizeStart = 58.f * Big;
		Fire.SizeEnd = 185.f * Big;
		Fire.Life = 0.62f + 0.35f * Charge;
		Fire.Radius = Charge > 0.4f ? 34.f : 6.f;
		Fx->Burst(At + Away * 14.0, Fire);
		FAOEFxBurst Tongues;
		Tongues.Kind = EAOEFxKind::Flame;
		Tongues.Count = 5 + FMath::RoundToInt(9.f * Charge);
		Tongues.Direction = Away + FVector(0.0, 0.0, 0.5);
		Tongues.ConeDegrees = 80.f;
		Tongues.Speed = 330.f * Big;
		Tongues.Drag = 4.5f;
		Tongues.Rise = 90.f;
		Tongues.SizeStart = 62.f * Big;
		Tongues.SizeEnd = 105.f * Big;
		Tongues.Life = 0.5f + 0.25f * Charge;
		Tongues.Radius = 12.f * Big;
		Fx->Burst(At + Away * 8.0, Tongues);
		FAOEFxBurst Sparks;
		Sparks.Count = 22 + FMath::RoundToInt(60.f * Charge);
		Sparks.Direction = Away + FVector(0.0, 0.0, 0.6);
		Sparks.ConeDegrees = 72.f;
		Sparks.Speed = 900.f * FMath::Sqrt(Big);
		Sparks.Drag = 1.3f;
		Sparks.Rise = -980.f;
		Sparks.SizeStart = 2.2f;
		Sparks.SizeEnd = 0.8f;
		Sparks.Life = 0.9f;
		Fx->Burst(At, Sparks);
		FAOEFxBurst Drift = Sparks; // A few that do not fall, and take their time going out.
		Drift.Count = 12 + FMath::RoundToInt(20.f * Charge);
		Drift.Speed = 160.f;
		Drift.Rise = 70.f;
		Drift.Swirl = 380.f;
		Drift.Life = 2.4f;
		Drift.SizeStart = 1.7f;
		Fx->Burst(At, Drift);
		FAOEFxBurst Smoke;
		Smoke.Kind = EAOEFxKind::Smoke;
		Smoke.Count = 5 + FMath::RoundToInt(8.f * Charge);
		Smoke.Direction = Away;
		Smoke.ConeDegrees = 80.f;
		Smoke.Speed = 160.f * Big;
		Smoke.Drag = 2.2f;
		Smoke.Rise = 80.f;
		Smoke.SizeStart = 46.f * Big;
		Smoke.SizeEnd = 150.f * Big;
		Smoke.Life = 1.5f;
		Smoke.Radius = 20.f;
		Smoke.Colour = FLinearColor(0.035f, 0.030f, 0.028f, 0.42f);
		Fx->Burst(At + Away * 12.0, Smoke);
		// Held above the ground: seen from high up, a light lying on it only burns a white hole.
		Fx->Flash(At + Away * 25.0 + FVector(0.0, 0.0, 120.0), Spell->Colour, 15.f + 48.f * Charge, 900.f * Big, 0.32f + 0.4f * Charge);
	}
	// The ground under it is burnt, whether it met a body or the earth.
	FHitResult Ground;
	if (UAOEMarksSubsystem* Marks = UAOEMarksSubsystem::Get(this); Marks && GetWorld()->LineTraceSingleByObjectType(Ground, At + FVector(0.0, 0.0, 20.0), At - FVector(0.0, 0.0, 170.0), FCollisionObjectQueryParams(ECC_WorldStatic)))
	{
		Marks->Add(EAOEMark::Scorch, Ground.ImpactPoint, Ground.ImpactNormal, Ahead, 58.f * (1.f + 1.7f * Charge), AAOESurfaceMap::At(Ground), 0.12f, 26.f);
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, Charge > 0.4f ? TEXT("blast") : TEXT("hit"), At, 0.7f + 0.3f * Charge, 1.f);
	}
	Destroy();
}
