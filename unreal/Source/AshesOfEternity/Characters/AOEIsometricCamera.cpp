#include "Characters/AOEIsometricCamera.h"

#include "CollisionQueryParams.h"
#include "Core/AshesOfEternity.h"
#include "Enemies/AOEEnemy.h"
#include "Enemies/AOEEnemyDefinition.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"

namespace
{
	/** The picture is this much wider than tall. Ultrawide screens simply see more to the sides. */
	constexpr double PictureShape = 16.0 / 9.0;
}

UAOEIsometricCamera::UAOEIsometricCamera()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics; // After he has moved, before the picture is taken.
	SetUsingAbsoluteLocation(true);
	SetUsingAbsoluteRotation(true);
	bUsePawnControlRotation = false;
	SetFieldOfView(Lens);
}

void UAOEIsometricCamera::BeginPlay()
{
	Super::BeginPlay();
	WantedDistance = Distance = StartDistance;
	SetFieldOfView(Lens);
	ViewParameters = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/World/MPC_View.MPC_View"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UE_CLOG(!ViewParameters, LogAOE, Warning, TEXT("Walls will not open for the camera: /Game/World/MPC_View is missing. Run Tools/setup_project.py in the editor."));
	Snap();
}

void UAOEIsometricCamera::Zoom(float Notches)
{
	SetZoom(WantedDistance - Notches * 150.f);
}

void UAOEIsometricCamera::CycleZoom()
{
	const float Near = static_cast<float>(ZoomRange.X);
	const float Far = static_cast<float>(ZoomRange.Y);
	const float Middle = (Near + Far) * 0.5f;
	SetZoom(WantedDistance < Middle - 60.f ? Middle : (WantedDistance < Far - 60.f ? Far : Near));
}

void UAOEIsometricCamera::SetZoom(float InDistance)
{
	WantedDistance = FMath::Clamp(InDistance, static_cast<float>(ZoomRange.X), static_cast<float>(ZoomRange.Y));
}

void UAOEIsometricCamera::Snap()
{
	Focus = GetOwner()->GetActorLocation();
	FocusRate = Lead = Lean = WantedLean = FVector::ZeroVector;
	Room = WantedRoom = 0.f;
	Distance = WantedDistance;
	const FRotator Look(Pitch, Yaw, 0.0);
	SetWorldLocationAndRotation(Focus - Look.Vector() * Distance, Look);
}

void UAOEIsometricCamera::ReadEncounter()
{
	const FVector Here = GetOwner()->GetActorLocation();
	const FVector Up = FRotator(0.0, Yaw, 0.0).Vector();
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Up);
	const double Squash = FMath::Sin(FMath::DegreesToRadians(-Pitch)); // Ground is this much shorter up the screen.

	// The box on screen that holds him and everyone who is fighting him.
	FBox2D Crowd(FVector2D(-220.0, -240.0), FVector2D(220.0, 300.0));
	int32 Count = 0;
	bool bBoss = false;
	for (TActorIterator<AAOEEnemy> It(GetWorld()); It; ++It)
	{
		const UAOEEnemyDefinition* Kind = It->GetDefinition();
		const FVector To = It->GetActorLocation() - Here;
		const bool bThisBoss = Kind && Kind->bBoss;
		if (!Kind || !It->IsFighting() || To.SizeSquared2D() > FMath::Square(EncounterRadius * (bThisBoss ? 1.5 : 1.0)))
		{
			continue;
		}
		const double Tall = It->GetSimpleCollisionHalfHeight();
		const double Margin = Kind->FramingMargin * It->GetActorScale3D().Z;
		const FVector2D At(FVector::DotProduct(To, Right), FVector::DotProduct(To, Up) * Squash);
		Crowd += At + FVector2D(Margin, Margin + Tall);
		Crowd += At - FVector2D(Margin, Margin);
		bBoss |= bThisBoss;
		++Count;
	}

	// One or two ordinary enemies are not an event. Leave the picture alone.
	if (Count < 3 && !bBoss)
	{
		if (Calm <= 0.f)
		{
			WantedRoom = 0.f;
			WantedLean = FVector::ZeroVector;
		}
		return;
	}
	Calm = CalmSeconds;

	const double HalfWidthPerCm = FMath::Tan(FMath::DegreesToRadians(Lens * 0.5));
	const FVector2D Middle = Crowd.GetCenter() * 0.55; // Part of the way: he matters more than they do.
	const double HalfWide = FMath::Max(FMath::Abs(Crowd.Min.X - Middle.X), FMath::Abs(Crowd.Max.X - Middle.X));
	const double HalfTall = FMath::Max(FMath::Abs(Crowd.Min.Y - Middle.Y), FMath::Abs(Crowd.Max.Y - Middle.Y));
	const double Needed = FMath::Max(HalfWide, HalfTall * PictureShape) / HalfWidthPerCm;
	WantedRoom = FMath::Clamp(static_cast<float>(Needed) - WantedDistance, bBoss ? 250.f : 0.f, MostRoom);
	WantedLean = Right * Middle.X + Up * (Middle.Y / Squash);
}

void UAOEIsometricCamera::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const float Step = FMath::Min(DeltaTime, 0.05f);
	const FVector Here = GetOwner()->GetActorLocation();
	const FVector Going = GetOwner()->GetVelocity();
	if (FVector::DistSquared2D(Here, Focus) > FMath::Square(2500.0))
	{
		Snap();
	}

	Calm -= Step;
	ReadWait -= Step;
	if (ReadWait <= 0.f)
	{
		ReadWait = 0.12f;
		ReadEncounter();
	}

	// Pulls back quickly enough to help, comes in slowly enough not to be noticed.
	Distance = FMath::FInterpTo(Distance, WantedDistance, Step, 8.f);
	Room = FMath::FInterpTo(Room, WantedRoom, Step, WantedRoom > Room ? 1.7f : 0.7f);
	Lean = FMath::VInterpTo(Lean, WantedLean, Step, 1.6f);
	Lead = FMath::VInterpTo(Lead, (Going * FVector(1.0, 1.0, 0.0) / 500.0).GetClampedToMaxSize(1.0) * LeadDistance, Step, 1.8f);

	const FVector Goal = Here + Lead + Lean;
	FVector Flat(Focus.X, Focus.Y, 0.0);
	FVector FlatRate(FocusRate.X, FocusRate.Y, 0.0);
	FMath::CriticallyDampedSmoothing(Flat, FlatRate, FVector(Goal.X, Goal.Y, 0.0), FVector::ZeroVector, Step, FollowSeconds);
	double High = Focus.Z;
	double HighRate = FocusRate.Z;
	FMath::CriticallyDampedSmoothing(High, HighRate, Goal.Z, 0.0, Step, RiseSeconds);
	Focus = FVector(Flat.X, Flat.Y, High);
	FocusRate = FVector(FlatRate.X, FlatRate.Y, HighRate);

	// Whatever else wants the picture, he stays well inside it.
	const float Total = Distance + Room;
	const FVector Up = FRotator(0.0, Yaw, 0.0).Vector();
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Up);
	const double HalfWide = Total * FMath::Tan(FMath::DegreesToRadians(Lens * 0.5)) * MostDrift;
	const double HalfTall = HalfWide / PictureShape / FMath::Sin(FMath::DegreesToRadians(-Pitch));
	const FVector Off = Focus - Here;
	const double X = FMath::Clamp(FVector::DotProduct(Off, Right), -HalfWide, HalfWide);
	const double Y = FMath::Clamp(FVector::DotProduct(Off, Up), -HalfTall, HalfTall);
	Focus = FVector(Here.X, Here.Y, Focus.Z) + Right * X + Up * Y;

	const FRotator Look(Pitch, Yaw, 0.0);
	SetWorldLocationAndRotation(Focus - Look.Vector() * Total, Look);
	OpenTheWay(Step);
}

void UAOEIsometricCamera::OpenTheWay(float DeltaTime)
{
	if (!ViewParameters)
	{
		return;
	}
	// Only scenery answers on this channel: roofs, walls and trunks, by their true shape.
	// Head, chest and either shoulder. A twig across one of them is not worth a hole.
	const FVector Here = GetOwner()->GetActorLocation();
	const FVector Eye = GetComponentLocation();
	const FVector Side = GetRightVector() * 38.0;
	const FVector Points[] = { Here + FVector(0.0, 0.0, 80.0), Here + FVector(0.0, 0.0, 15.0), Here + Side, Here - Side };
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOECameraView), true, GetOwner());
	int32 Hidden = 0;
	for (const FVector& Point : Points)
	{
		FHitResult Hit;
		Hidden += GetWorld()->LineTraceSingleByChannel(Hit, Eye, Point, AOECameraViewChannel, Params) ? 1 : 0;
	}
	const bool bOpen = Hidden >= 2 || (Opening > 0.2f && Hidden >= 1);
	Opening = FMath::FInterpConstantTo(Opening, bOpen ? 1.f : 0.f, DeltaTime, bOpen ? 5.f : 2.2f);
	UKismetMaterialLibrary::SetVectorParameterValue(this, ViewParameters, TEXT("Cutaway"), FLinearColor(static_cast<float>(Here.X), static_cast<float>(Here.Y), static_cast<float>(Here.Z), FMath::SmoothStep(0.f, 1.f, Opening)));
}
