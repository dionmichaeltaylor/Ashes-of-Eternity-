#include "FX/AOESpellVFX.h"

#include "FX/AOEFxSubsystem.h"

namespace
{
	const FLinearColor FireCore(1.0f, 0.78f, 0.38f, 1.0f);
	const FLinearColor FireEmber(1.0f, 0.24f, 0.035f, 1.0f);
	const FLinearColor BloodCore(0.48f, 0.012f, 0.035f, 1.0f);
	const FLinearColor BloodBright(0.95f, 0.035f, 0.075f, 1.0f);
	const FLinearColor BloodShadow(0.075f, 0.006f, 0.018f, 0.65f);

	float SafeStrength(float Value)
	{
		return FMath::Clamp(Value, 0.15f, 2.5f);
	}

	void Emit(UAOEFxSubsystem* Fx, const FVector& At, EAOEFxKind Kind, int32 Count,
		const FVector& Direction, float Cone, float Speed, float Drag, float Rise,
		float SizeStart, float SizeEnd, float Life, float Radius, float Swirl, FLinearColor Colour)
	{
		if (!Fx || Count <= 0) return;
		FAOEFxBurst Burst;
		Burst.Kind = Kind;
		Burst.Count = Count;
		Burst.Direction = Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		Burst.ConeDegrees = Cone;
		Burst.Speed = Speed;
		Burst.Drag = Drag;
		Burst.Rise = Rise;
		Burst.SizeStart = SizeStart;
		Burst.SizeEnd = SizeEnd;
		Burst.Life = Life;
		Burst.Radius = Radius;
		Burst.Swirl = Swirl;
		Burst.Colour = Colour;
		Fx->Burst(At, Burst);
	}
}

void FAOESpellVFX::FireCast(const UObject* WorldContext, const FVector& Origin, const FVector& Direction, float Charge)
{
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(WorldContext);
	if (!Fx) return;
	const float C = FMath::Clamp(Charge, 0.f, 1.f);
	Emit(Fx, Origin, EAOEFxKind::Flame, 8 + FMath::RoundToInt(12.f * C), Direction, 18.f, 390.f, 4.2f, 75.f, 22.f, 54.f + 24.f * C, 0.32f, 4.f, 160.f, FireCore);
	Emit(Fx, Origin, EAOEFxKind::Ember, 20 + FMath::RoundToInt(26.f * C), Direction, 48.f, 650.f, 1.8f, -220.f, 3.f, 0.7f, 0.62f, 9.f, 420.f, FireEmber);
	Fx->Flash(Origin, FireCore, 18.f + 42.f * C, 520.f, 0.16f + 0.12f * C);
}

void FAOESpellVFX::FireImpact(const UObject* WorldContext, const FVector& Origin, const FVector& Normal, float Charge)
{
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(WorldContext);
	if (!Fx) return;
	const float C = FMath::Clamp(Charge, 0.f, 1.f);
	const FVector N = Normal.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	Emit(Fx, Origin, EAOEFxKind::Flame, 14 + FMath::RoundToInt(18.f * C), N, 105.f, 330.f + 160.f * C, 4.8f, 110.f, 34.f, 100.f, 0.55f + 0.2f * C, 18.f, 0.f, FireCore);
	Emit(Fx, Origin, EAOEFxKind::Ember, 38 + FMath::RoundToInt(70.f * C), N + FVector::UpVector * 0.45f, 105.f, 760.f, 1.35f, -720.f, 3.8f, 0.7f, 0.9f, 16.f, 360.f, FireEmber);
	Emit(Fx, Origin, EAOEFxKind::Smoke, 7 + FMath::RoundToInt(9.f * C), N, 75.f, 135.f, 2.0f, 85.f, 42.f, 155.f, 1.65f, 18.f, 0.f, FLinearColor(0.055f, 0.045f, 0.04f, 0.58f));
	Fx->Flash(Origin + N * 18.f + FVector::UpVector * 65.f, FireCore, 45.f + 110.f * C, 780.f + 220.f * C, 0.28f + 0.22f * C);
}

void FAOESpellVFX::BloodCast(const UObject* WorldContext, const FVector& Origin, const FVector& Direction, float Strength)
{
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(WorldContext);
	if (!Fx) return;
	const float S = SafeStrength(Strength);
	// Dark centre and brighter outer motes create a layered crimson release without a flat red puff.
	Emit(Fx, Origin, EAOEFxKind::Ember, FMath::RoundToInt(24.f * S), -Direction, 72.f, 180.f, 1.8f, 30.f, 4.2f, 1.1f, 0.75f, 12.f, 240.f, BloodBright);
	Emit(Fx, Origin, EAOEFxKind::Smoke, FMath::RoundToInt(5.f * S), Direction, 65.f, 85.f, 2.7f, 12.f, 28.f, 82.f, 1.15f, 10.f, 150.f, BloodShadow);
	Fx->Flash(Origin, BloodCore, 12.f * S, 340.f, 0.18f);
}

void FAOESpellVFX::BloodImpact(const UObject* WorldContext, const FVector& Origin, const FVector& Normal, float Strength)
{
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(WorldContext);
	if (!Fx) return;
	const float S = SafeStrength(Strength);
	const FVector N = Normal.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	// A compact directional burst: heavier droplets travel out, fine motes hang in the air.
	Emit(Fx, Origin, EAOEFxKind::Ember, FMath::RoundToInt(34.f * S), N + FVector::UpVector * 0.22f, 105.f, 420.f, 0.85f, -480.f, 4.0f, 1.0f, 0.85f, 12.f, 90.f, BloodBright);
	Emit(Fx, Origin, EAOEFxKind::Ember, FMath::RoundToInt(18.f * S), FVector::UpVector, 165.f, 115.f, 1.6f, 55.f, 2.4f, 1.0f, 1.4f, 22.f, 210.f, BloodCore);
	Emit(Fx, Origin, EAOEFxKind::Smoke, FMath::RoundToInt(6.f * S), N, 95.f, 75.f, 2.2f, 48.f, 34.f, 112.f, 1.35f, 13.f, 90.f, BloodShadow);
	Fx->Flash(Origin + N * 12.f, BloodBright, 16.f * S, 300.f, 0.12f);
}

void FAOESpellVFX::BloodTether(const UObject* WorldContext, const FVector& Start, const FVector& End, float Strength)
{
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(WorldContext);
	if (!Fx) return;
	const float S = SafeStrength(Strength);
	const FVector Delta = End - Start;
	const float Length = Delta.Size();
	const int32 Segments = FMath::Clamp(FMath::CeilToInt(Length / 42.f), 2, 18);
	const FVector Along = Delta.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	const FVector Side = FVector::CrossProduct(Along, FVector::UpVector).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	for (int32 Index = 0; Index <= Segments; ++Index)
	{
		const float T = static_cast<float>(Index) / static_cast<float>(Segments);
		const float Pulse = 0.72f + 0.28f * FMath::Sin(T * UE_TWO_PI + Length * 0.012f);
		const FVector At = FMath::Lerp(Start, End, T) + Side * FMath::Sin(T * UE_PI * 4.f) * 5.f;
		Emit(Fx, At, EAOEFxKind::Ember, FMath::Max(1, FMath::RoundToInt(2.f * S)), -Along, 28.f, 38.f + 30.f * Pulse, 1.2f, 0.f, 2.5f, 1.4f, 0.24f, 2.f, 95.f, BloodBright);
	}
}

void FAOESpellVFX::BloodDrain(const UObject* WorldContext, const FVector& VictimPoint, const FVector& SourcePoint, float Strength)
{
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(WorldContext);
	if (!Fx) return;
	const float S = SafeStrength(Strength);
	const FVector TowardSource = (SourcePoint - VictimPoint).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	Emit(Fx, VictimPoint, EAOEFxKind::Ember, FMath::RoundToInt(9.f * S), TowardSource, 38.f, 180.f, 0.65f, 15.f, 3.f, 0.8f, 0.55f, 5.f, 130.f, BloodBright);
	Emit(Fx, SourcePoint, EAOEFxKind::Ember, FMath::RoundToInt(4.f * S), -TowardSource, 55.f, 75.f, 1.1f, 20.f, 2.f, 0.7f, 0.45f, 3.f, 65.f, BloodCore);
}
