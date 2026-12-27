#include "Residents/AOEResident.h"

#include "Animation/AnimSequence.h"
#include "Animation/AOEAnimInstance.h"
#include "Animation/AOEMotionSet.h"
#include "Audio/AOEAudioSubsystem.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AOEPlayerController.h"
#include "Core/AshesOfEternity.h"
#include "Enemies/AOEEnemy.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/TargetPoint.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/AOEFxSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "World/AOEStory.h"
#include "World/AOEWeatherSubsystem.h"

namespace
{
	/** When the hammer meets the iron, in seconds into A_Res_Hammer, and how hard. From Tools/Art/work_moves.py. */
	struct FBlow { float At; float Force; };
	constexpr FBlow HammerBlows[] = { { 24.f / 30.f, 1.f }, { 58.f / 30.f, 0.9f }, { 72.f / 30.f, 0.4f } };
	/** The middle of each stroke of the besom in A_Res_Sweep, and the mug leaving and meeting the table in A_Res_Drink. From the same file. */
	constexpr float BroomStrokes[] = { 9.f / 30.f, 53.f / 30.f, 97.f / 30.f };
	constexpr float MugPutDown = 219.f / 30.f;
	constexpr float StrollSpeed = 95.f;
}

AAOEResident::AAOEResident()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(30.f, 90.f);
	GetMesh()->SetRelativeLocationAndRotation(FVector(0.0, 0.0, -90.0), FRotator(0.0, -90.0, 0.0));
	GetMesh()->SetAnimInstanceClass(UAOEAnimInstance::StaticClass());
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->SetReceivesDecals(false);
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bRunPhysicsWithNoController = true;
	Movement->bOrientRotationToMovement = false;
	Movement->MaxAcceleration = 420.f;
	Movement->BrakingDecelerationWalking = 420.f;
	bUseControllerRotationYaw = false;
}

UAOEAnimInstance* AAOEResident::GetAnimation() const
{
	return Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance());
}

void AAOEResident::Wear(const TCHAR* Who, const TCHAR* Part)
{
	const FString Asset = FString::Printf(TEXT("SK_%s_%s"), Who, Part);
	USkeletalMesh* Model = LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/Characters/%s/%s.%s"), Who, *Asset, *Asset), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Model)
	{
		UE_LOG(LogAOE, Warning, TEXT("Resident without %s. Run the residents stage of Tools/setup_project.py."), *Asset);
		return;
	}
	USkeletalMeshComponent* Piece = NewObject<USkeletalMeshComponent>(this);
	Piece->SetupAttachment(GetMesh());
	Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Piece->bUseAttachParentBound = true;
	Piece->SetReceivesDecals(false);
	Piece->SetSkeletalMeshAsset(Model);
	Piece->RegisterComponent();
	Piece->SetLeaderPoseComponent(GetMesh());
	// Body, tunic and trousers carry the shadow. Hair and small pieces fall inside it, and cost three milliseconds a frame between the three of them (measured 26 December).
	Piece->SetCastShadow(FCString::Strcmp(Part, TEXT("Tunic")) == 0 || FCString::Strcmp(Part, TEXT("Trousers")) == 0);
	Pieces.Add(Piece);
}

void AAOEResident::Dress()
{
	const TCHAR* Own = TEXT("Villager");
	TArray<const TCHAR*> Parts = { TEXT("Tunic"), TEXT("Boots"), TEXT("Hood"), TEXT("Apron") };
	switch (Work)
	{
	case EAOEResidentRole::Smith:
		Own = TEXT("Smith");
		Parts = { TEXT("Hair"), TEXT("Tunic"), TEXT("Trousers"), TEXT("Boots"), TEXT("Wraps"), TEXT("Apron"), TEXT("Tools") };
		break;
	case EAOEResidentRole::Merchant:
		Own = TEXT("Merchant");
		Parts = { TEXT("Hair"), TEXT("Tunic"), TEXT("Trousers"), TEXT("Boots"), TEXT("Hood") };
		break;
	case EAOEResidentRole::Keeper:
		Own = TEXT("Keeper");
		Parts.Add(TEXT("Tools"));
		break;
	case EAOEResidentRole::Labourer:
		Own = TEXT("Labourer");
		Parts = { TEXT("Hair"), TEXT("Tunic"), TEXT("Trousers"), TEXT("Boots"), TEXT("Tools") };
		break;
	default:
		break;
	}
	const FString Body = FString::Printf(TEXT("/Game/Characters/%s/SK_%s_Body.SK_%s_Body"), Own, Own, Own);
	if (USkeletalMesh* Model = LoadObject<USkeletalMesh>(nullptr, *Body, nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		GetMesh()->SetSkeletalMeshAsset(Model);
	}
	else
	{
		UE_LOG(LogAOE, Warning, TEXT("Resident without a body: %s"), *Body);
		SetActorHiddenInGame(true);
		return;
	}
	if (Work == EAOEResidentRole::Villager || Work == EAOEResidentRole::Keeper)
	{
		// Everyone stands on the knight's skeleton, and he is a tall man. They are not.
		GetMesh()->SetRelativeScale3D(FVector(Work == EAOEResidentRole::Villager ? 0.92 : 0.94));
	}
	for (const TCHAR* Part : Parts)
	{
		Wear(Own, Part);
	}
}

void AAOEResident::BeginPlay()
{
	Dress();
	Super::BeginPlay();
	if (UAOEAnimInstance* Animation = GetAnimation())
	{
		UAOEMotionSet* Motions = UAOEMotionSet::LoadFolder(this, TEXT("/Game/Characters/VoidKnight/Anims"), TEXT("A_VK_"), TArray<FName>{ TEXT("Idle"), TEXT("Walk") });
		FName Trade = TEXT("Warm");
		switch (Work)
		{
		case EAOEResidentRole::Smith: Trade = TEXT("Hammer"); break;
		case EAOEResidentRole::Merchant: Trade = TEXT("Tend"); break;
		case EAOEResidentRole::Keeper: Trade = TEXT("Sweep"); break;
		case EAOEResidentRole::Labourer: Trade = TEXT("Drink"); break;
		default: break;
		}
		const UAOEMotionSet* Trades = UAOEMotionSet::LoadFolder(this, TEXT("/Game/Characters/Residents/Anims"), TEXT("A_Res_"), TArray<FName>{ Trade });
		Motions->Motions.Append(Trades->Motions);
		Animation->SetMotions(Motions);
		Animation->SetSkirtGive(Work == EAOEResidentRole::Villager || Work == EAOEResidentRole::Keeper ? 0.58f : 1.f);
		if (Motions->Find(Trade))
		{
			Animation->IdleName = Trade;
		}
	}
	if (Work != EAOEResidentRole::Villager)
	{
		if (Work == EAOEResidentRole::Keeper)
		{
			// She works on the way to the door, and never stands in it.
			GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		}
		// They keep to their places, whatever pushes them.
		GetCharacterMovement()->DisableMovement();
		return;
	}
	// Never in anyone's way: she can be walked through, and walks through nobody's fight.
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	TMap<int32, FVector> Found;
	for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
	{
		for (const FName& Tag : It->Tags)
		{
			const FString Text = Tag.ToString();
			if (Text.StartsWith(TEXT("Spot_stroll")))
			{
				Found.Add(FCString::Atoi(*Text.RightChop(11)), It->GetActorLocation());
			}
			else if (Text == TEXT("Spot_shelter"))
			{
				Shelter = It->GetActorLocation();
				bHasShelter = true;
			}
		}
	}
	Found.KeySort(TLess<int32>());
	Found.GenerateValueArray(Way);
}

void AAOEResident::ComeOut(bool bNowOut)
{
	bOut = bNowOut;
	SetActorHiddenInGame(!bOut);
	SetActorEnableCollision(bOut);
	GetCharacterMovement()->SetComponentTickEnabled(bOut);
}

FText AAOEResident::GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const
{
	return bOut && Work == EAOEResidentRole::Merchant ? NSLOCTEXT("AOE", "Trade", "Trade") : FText::GetEmpty();
}

void AAOEResident::Interact_Implementation(APawn* InstigatorPawn)
{
	AAOEPlayerController* Player = InstigatorPawn ? Cast<AAOEPlayerController>(InstigatorPawn->GetController()) : nullptr;
	if (Player && bOut && Work == EAOEResidentRole::Merchant)
	{
		Player->OpenShop();
	}
}

void AAOEResident::RunFor(const TArray<FVector>& Along)
{
	if (Along.Num() < 2 || bOut || !Run.IsEmpty())
	{
		return;
	}
	Run = Along;
	RunLife = 0.f;
	Post = GetActorTransform();
	SetActorLocationAndRotation(Run[0] + FVector(0.0, 0.0, 96.0), FRotator(0.0, (Run[1] - Run[0]).Rotation().Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
	Run.RemoveAt(0);
	ComeOut(true);
	// Through anybody, and never in the way of a blow.
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
}

void AAOEResident::TickRun(float DeltaTime)
{
	const FVector To = Run[0] - GetActorLocation();
	RunLife += DeltaTime;
	// Whatever holds him up, he is not out here for ever: after half a minute, or when it is over, he has got in.
	const bool bLate = RunLife > 30.f || AOEStory::LooksFree(this);
	if (bLate || To.SizeSquared2D() < FMath::Square(40.0))
	{
		if (bLate)
		{
			UE_LOG(LogAOE, Warning, TEXT("%s did not get to the tavern, %d places to go"), *GetName(), Run.Num());
			Run.Reset();
		}
		else
		{
			Run.RemoveAt(0);
		}
		if (Run.IsEmpty())
		{
			// Inside. He is back at his work when the village is free.
			ComeOut(false);
			// One can bump into him again, and speak to him: both go by this.
			GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, Work == EAOEResidentRole::Villager || Work == EAOEResidentRole::Keeper ? ECR_Ignore : ECR_Block);
			SetActorTransform(Post, false, nullptr, ETeleportType::TeleportPhysics);
			if (Work != EAOEResidentRole::Villager)
			{
				GetCharacterMovement()->DisableMovement();
			}
		}
		return;
	}
	SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), FRotator(0.0, To.Rotation().Yaw, 0.0), DeltaTime, 420.f));
	GetCharacterMovement()->MaxWalkSpeed = 285.f;
	AddMovementInput(To.GetSafeNormal2D(), 1.f, true);
}

void AAOEResident::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Run.IsEmpty())
	{
		TickRun(DeltaTime);
		return;
	}
	if (const bool bSafe = AOEStory::LooksFree(this); bSafe != bOut)
	{
		ComeOut(bSafe);
	}
	if (!bOut)
	{
		return;
	}
	Regard(DeltaTime);
	if (Work == EAOEResidentRole::Smith)
	{
		Strike();
	}
	else if (Work == EAOEResidentRole::Villager)
	{
		Stroll(DeltaTime);
	}
	else
	{
		Murmur();
	}
}

void AAOEResident::Regard(float DeltaTime)
{
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	UAOEAnimInstance* Animation = GetAnimation();
	if (!Player || !Animation)
	{
		return;
	}
	// A glance, not a stare, and nobody turns at the same moment: each has his own distance and his own pace.
	const float Notices = Work == EAOEResidentRole::Smith ? 260.f : (Work == EAOEResidentRole::Merchant ? 420.f : 330.f);
	const FVector To = GetActorTransform().InverseTransformVectorNoScale(Player->GetActorLocation() - GetActorLocation());
	const float Left = -static_cast<float>(FMath::Atan2(To.Y, To.X));
	const bool bSees = To.Size2D() < Notices && FMath::Abs(Left) < 1.5f;
	const float Share = Work == EAOEResidentRole::Smith ? 0.45f : 0.8f;
	Look = FMath::FInterpTo(Look, bSees ? FMath::Clamp(Left, -1.f, 1.f) * Share : 0.f, DeltaTime, Work == EAOEResidentRole::Merchant ? 1.6f : 1.1f);
	Animation->SetLook(Look, bSees ? -0.10f : 0.f);
}

void AAOEResident::Strike()
{
	const UAOEAnimInstance* Animation = GetAnimation();
	if (!Animation || Animation->IdleName != TEXT("Hammer"))
	{
		return;
	}
	const float Now = Animation->GetIdleTime();
	for (const FBlow& Blow : HammerBlows)
	{
		if (LastWork < Blow.At && Now >= Blow.At)
		{
			const FVector Iron = GetActorLocation() + GetActorForwardVector() * 52.5 + FVector(0.0, 0.0, 85.5 - 90.0);
			if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
			{
				static const FName Rings[] = { TEXT("hammer0"), TEXT("hammer1"), TEXT("hammer2") };
				Audio->PlayAt(this, Rings[FMath::RandRange(0, 2)], Iron, 0.75f * Blow.Force, 1.f, 0.03f);
			}
			if (UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this))
			{
				FAOEFxBurst Scale;
				Scale.Kind = EAOEFxKind::Ember;
				Scale.Count = FMath::RoundToInt32(15.f * Blow.Force);
				Scale.Direction = FVector(0.0, 0.0, 0.55);
				Scale.ConeDegrees = 80.f;
				Scale.Speed = 260.f * Blow.Force;
				Scale.Drag = 2.2f;
				Scale.Rise = -420.f;
				Scale.Radius = 3.f;
				Scale.SizeStart = 1.9f;
				Scale.SizeEnd = 0.4f;
				Scale.Life = 0.5f;
				Fx->Burst(Iron, Scale);
			}
		}
	}
	LastWork = Now;
}

void AAOEResident::Murmur()
{
	const UAOEAnimInstance* Animation = GetAnimation();
	UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this);
	if (!Animation || !Audio)
	{
		return;
	}
	const float Now = Animation->GetIdleTime();
	const FVector Hands = GetActorLocation() + GetActorForwardVector() * 60.0;
	if (Work == EAOEResidentRole::Keeper && Animation->IdleName == TEXT("Sweep"))
	{
		for (const float At : BroomStrokes)
		{
			if (LastWork < At && Now >= At)
			{
				Audio->PlayAt(this, FMath::RandBool() ? TEXT("sweep0") : TEXT("sweep1"), Hands - FVector(0.0, 0.0, 85.0), 0.42f, 1.f, 0.08f);
			}
		}
	}
	else if (Work == EAOEResidentRole::Labourer && Animation->IdleName == TEXT("Drink") && LastWork < MugPutDown && Now >= MugPutDown)
	{
		Audio->PlayAt(this, TEXT("mug"), Hands, 0.5f, 1.f, 0.05f);
	}
	LastWork = Now;
}

bool AAOEResident::IsThereTrouble()
{
	double Nearest = FMath::Square(1600.0);
	bool bAny = false;
	for (TActorIterator<AAOEEnemy> It(GetWorld()); It; ++It)
	{
		const double Away = FVector::DistSquared2D(It->GetActorLocation(), GetActorLocation());
		if (It->IsFighting() && Away < Nearest)
		{
			Nearest = Away;
			TroubleAt = It->GetActorLocation();
			bAny = true;
		}
	}
	return bAny;
}

void AAOEResident::Stroll(float DeltaTime)
{
	TroubleTick -= DeltaTime;
	if (TroubleTick <= 0.f)
	{
		TroubleTick = 0.5f;
		bTrouble = IsThereTrouble();
	}
	const UAOEWeatherSubsystem* Weather = UAOEWeatherSubsystem::Get(this);
	const float Rain = Weather ? Weather->GetState().Rain : 0.f;
	const bool bWantsRoof = bHasShelter && (bTrouble || Rain > (bSheltering ? 0.05f : 0.25f));
	if (bWantsRoof != bSheltering)
	{
		bSheltering = bWantsRoof;
		Pause = bTrouble ? 0.f : FMath::FRandRange(0.4f, 1.6f);
	}
	if (Way.IsEmpty())
	{
		return;
	}
	// Nobody walks to a roof through a fight. If it lies beyond one, she goes back down the lane instead.
	const FVector ToRoof = Shelter - GetActorLocation(), ToTrouble = TroubleAt - GetActorLocation();
	const bool bBack = bTrouble && bSheltering && FVector::DotProduct(ToRoof.GetSafeNormal2D(), ToTrouble.GetSafeNormal2D()) > 0.0 && ToTrouble.Size2D() < ToRoof.Size2D() + 250.0;
	if (bBack && Next > 0 && Next < Way.Num() && FVector::DotProduct((Way[Next] - GetActorLocation()).GetSafeNormal2D(), ToTrouble.GetSafeNormal2D()) > 0.0)
	{
		--Next;
	}
	// The roof stands beside the last stretch of her walk, so she goes there along it and turns in at the end.
	const int32 Last = Way.Num() - 1;
	const bool bIn = bSheltering && Next > Last;
	const FVector Goal = bIn ? Shelter : Way[FMath::Clamp(Next, 0, Last)];
	const FVector To = Goal - GetActorLocation();
	const bool bArrived = To.SizeSquared2D() < FMath::Square(bIn ? 14.0 : 34.0);
	Pause -= DeltaTime;
	if (bArrived)
	{
		if (bIn)
		{
			// Under the roof, facing the lane.
			SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), FRotator(0.0, -90.0, 0.0), DeltaTime, 140.f));
			return;
		}
		if (bSheltering)
		{
			Next = bBack ? FMath::Max(0, Next - 1) : Next + 1;
			return;
		}
		if (Next >= Last)
		{
			Step = -1;
		}
		else if (Next <= 0)
		{
			Step = 1;
		}
		Next = FMath::Clamp(Next + Step, 0, Last);
		// She has time: at the well, at the stall, at the board.
		Pause = FMath::FRand() < 0.55f ? FMath::FRandRange(3.f, 8.f) : 0.f;
		return;
	}
	if (!bSheltering && Next > Last)
	{
		Next = Last;
		return;
	}
	if (Pause > 0.f)
	{
		return;
	}
	const FRotator Wanted(0.0, To.Rotation().Yaw, 0.0);
	SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), Wanted, DeltaTime, 170.f));
	const double Facing = FVector::DotProduct(To.GetSafeNormal2D(), GetActorForwardVector());
	if (Facing > 0.5)
	{
		GetCharacterMovement()->MaxWalkSpeed = StrollSpeed * (bSheltering ? (bTrouble ? 2.3f : 1.45f) : 1.f);
		AddMovementInput(GetActorForwardVector(), static_cast<float>(Facing), true);
	}
}
