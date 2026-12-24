#include "Characters/AOEPerspectiveComponent.h"

#include "Camera/CameraComponent.h"
#include "Components/PrimitiveComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"

UAOEPerspectiveComponent::UAOEPerspectiveComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics; // After movement, before the spring arm.
}

void UAOEPerspectiveComponent::Initialise(USpringArmComponent* InBoom, UCameraComponent* InCamera)
{
	Boom = InBoom;
	Camera = InCamera;
	Boom->AddTickPrerequisiteComponent(this);
}

void UAOEPerspectiveComponent::AddBodyPart(UPrimitiveComponent* Part)
{
	if (Part)
	{
		Part->SetCastHiddenShadow(true); // The player keeps a shadow in first person.
		BodyParts.AddUnique(Part);
	}
}

void UAOEPerspectiveComponent::BeginPlay()
{
	Super::BeginPlay();
	LastOwnerLocation = GetOwner()->GetActorLocation();
	WantedDistance = IsometricDistance;
	if (const ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		const UCharacterMovementComponent* Movement = Character->GetCharacterMovement();
		UsualAcceleration = Movement->MaxAcceleration;
		UsualBraking = Movement->BrakingDecelerationWalking;
		UsualTurn = static_cast<float>(Movement->RotationRate.Yaw);
	}
	ViewParameters = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/World/MPC_View.MPC_View"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	SetPerspective(Perspective, true);
}

void UAOEPerspectiveComponent::TogglePerspective()
{
	switch (Perspective)
	{
	case EAOEPerspective::ThirdPerson: SetPerspective(EAOEPerspective::Isometric); break;
	case EAOEPerspective::Isometric: SetPerspective(EAOEPerspective::FirstPerson); break;
	default: SetPerspective(EAOEPerspective::ThirdPerson); break;
	}
}

void UAOEPerspectiveComponent::SetPerspective(EAOEPerspective NewPerspective, bool bInstant)
{
	Perspective = NewPerspective;
	ApplyRotationMode();

	if (bInstant || BlendTime <= 0.f)
	{
		BlendAlpha = Perspective == EAOEPerspective::FirstPerson ? 0.f : 1.f;
		IsoAlpha = Perspective == EAOEPerspective::Isometric ? 1.f : 0.f;
		ApplyBlend();
	}
}

float UAOEPerspectiveComponent::GetMoveYaw() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	return Perspective == EAOEPerspective::Isometric || !Pawn ? IsometricYaw : static_cast<float>(Pawn->GetControlRotation().Yaw);
}

void UAOEPerspectiveComponent::Zoom(float Notches)
{
	WantedDistance = FMath::Clamp(WantedDistance - Notches * 160.f, static_cast<float>(IsometricZoomRange.X), static_cast<float>(IsometricZoomRange.Y));
}

void UAOEPerspectiveComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	const float Target = Perspective == EAOEPerspective::FirstPerson ? 0.f : 1.f;
	BlendAlpha = FMath::FInterpConstantTo(BlendAlpha, Target, DeltaTime, 1.f / FMath::Max(BlendTime, UE_KINDA_SMALL_NUMBER));
	IsoAlpha = FMath::FInterpConstantTo(IsoAlpha, Perspective == EAOEPerspective::Isometric ? 1.f : 0.f, DeltaTime, 1.f / FMath::Max(IsometricBlendTime, UE_KINDA_SMALL_NUMBER));
	IsometricDistance = FMath::FInterpTo(IsometricDistance, WantedDistance, DeltaTime, 9.f);
	UpdateStepSmoothing(DeltaTime);
	ApplyBlend();
	ShareCutaway();
}

void UAOEPerspectiveComponent::UpdateStepSmoothing(float DeltaTime)
{
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	const FVector Location = GetOwner()->GetActorLocation();
	const FVector Delta = Location - LastOwnerLocation;
	LastOwnerLocation = Location;

	if (!Character || StepSmoothingSpeed <= 0.f)
	{
		StepOffset = 0.f;
		return;
	}

	// A step rises faster than any walkable slope could. Slopes and jumps are already smooth,
	// and anything taller than a step is a teleport.
	const UCharacterMovementComponent* Movement = Character->GetCharacterMovement();
	const double Rise = FMath::Abs(Delta.Z);
	const bool bStepped = Movement->IsMovingOnGround() && Rise > Delta.Size2D() * 1.2 + 1.0 && Rise <= Movement->MaxStepHeight + 1.0;
	if (bStepped)
	{
		const float Limit = Movement->MaxStepHeight;
		StepOffset = FMath::Clamp(StepOffset - static_cast<float>(Delta.Z), -Limit, Limit);
	}
	StepOffset *= FMath::Exp(-StepSmoothingSpeed * DeltaTime); // Same feel at any frame rate.
}

void UAOEPerspectiveComponent::ApplyBlend()
{
	if (!Boom || !Camera)
	{
		return;
	}

	const float Eased = FMath::SmoothStep(0.f, 1.f, BlendAlpha);
	const float High = FMath::SmoothStep(0.f, 1.f, IsoAlpha);
	Boom->SetRelativeLocation(FVector(0.f, 0.f, FMath::Lerp(FMath::Lerp(EyeHeight, PivotHeight, Eased), 0.f, High) + StepOffset));
	Boom->TargetArmLength = FMath::Lerp(ThirdPersonDistance * Eased, IsometricDistance, High);
	Boom->SocketOffset = ThirdPersonOffset * Eased * (1.f - High);
	Camera->SetFieldOfView(FMath::Lerp(FMath::Lerp(FirstPersonFOV, ThirdPersonFOV, Eased), IsometricFOV, High));

	// The close views follow the mouse. The high one has its own direction and passes over walls, which open instead.
	const bool bHigh = High > 0.f;
	Boom->bUsePawnControlRotation = !bHigh;
	Boom->SetUsingAbsoluteRotation(bHigh);
	Boom->bDoCollisionTest = !bHigh;
	Boom->bEnableCameraLag = High >= 1.f;
	Boom->CameraLagSpeed = 11.f;
	if (const APawn* Pawn = Cast<APawn>(GetOwner()); bHigh && Pawn)
	{
		Boom->SetWorldRotation(FQuat::Slerp(Pawn->GetControlRotation().Quaternion(), FRotator(IsometricPitch, IsometricYaw, 0.f).Quaternion(), High));
	}
	else
	{
		Boom->SetRelativeRotation(FRotator::ZeroRotator);
	}

	// Hide the body just before the camera enters it.
	const bool bInsideBody = Boom->TargetArmLength < 60.f;
	for (UPrimitiveComponent* Part : BodyParts)
	{
		Part->SetOwnerNoSee(bInsideBody);
	}
}

void UAOEPerspectiveComponent::ApplyRotationMode() const
{
	if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		// First person: the body faces where you look. Third person: it turns towards movement.
		const bool bFirstPerson = Perspective == EAOEPerspective::FirstPerson;
		Character->bUseControllerRotationYaw = bFirstPerson;
		UCharacterMovementComponent* Movement = Character->GetCharacterMovement();
		Movement->bOrientRotationToMovement = !bFirstPerson;
		if (UsualAcceleration > 0.f)
		{
			const float Quick = Perspective == EAOEPerspective::Isometric ? IsometricQuickness : 1.f;
			Movement->MaxAcceleration = UsualAcceleration * Quick;
			Movement->BrakingDecelerationWalking = UsualBraking * Quick;
			Movement->RotationRate.Yaw = UsualTurn * Quick;
		}
	}
}

void UAOEPerspectiveComponent::ShareCutaway()
{
	if (ViewParameters)
	{
		const FVector At = GetOwner()->GetActorLocation();
		UKismetMaterialLibrary::SetVectorParameterValue(this, ViewParameters, TEXT("Cutaway"), FLinearColor(static_cast<float>(At.X), static_cast<float>(At.Y), static_cast<float>(At.Z), FMath::SmoothStep(0.5f, 1.f, IsoAlpha)));
	}
}
