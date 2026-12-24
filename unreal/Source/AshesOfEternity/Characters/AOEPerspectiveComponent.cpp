#include "Characters/AOEPerspectiveComponent.h"

#include "Camera/CameraComponent.h"
#include "Components/PrimitiveComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"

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
	SetPerspective(Perspective, true);
}

void UAOEPerspectiveComponent::TogglePerspective()
{
	SetPerspective(Perspective == EAOEPerspective::FirstPerson ? EAOEPerspective::ThirdPerson : EAOEPerspective::FirstPerson);
}

void UAOEPerspectiveComponent::SetPerspective(EAOEPerspective NewPerspective, bool bInstant)
{
	Perspective = NewPerspective;
	ApplyRotationMode();

	if (bInstant || BlendTime <= 0.f)
	{
		BlendAlpha = Perspective == EAOEPerspective::ThirdPerson ? 1.f : 0.f;
		ApplyBlend();
	}
}

void UAOEPerspectiveComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	const float Target = Perspective == EAOEPerspective::ThirdPerson ? 1.f : 0.f;
	BlendAlpha = FMath::FInterpConstantTo(BlendAlpha, Target, DeltaTime, 1.f / FMath::Max(BlendTime, UE_KINDA_SMALL_NUMBER));
	UpdateStepSmoothing(DeltaTime);
	ApplyBlend();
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
	Boom->SetRelativeLocation(FVector(0.f, 0.f, FMath::Lerp(EyeHeight, PivotHeight, Eased) + StepOffset));
	Boom->TargetArmLength = ThirdPersonDistance * Eased;
	Boom->SocketOffset = ThirdPersonOffset * Eased;
	Camera->SetFieldOfView(FMath::Lerp(FirstPersonFOV, ThirdPersonFOV, Eased));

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
		Character->GetCharacterMovement()->bOrientRotationToMovement = !bFirstPerson;
	}
}
