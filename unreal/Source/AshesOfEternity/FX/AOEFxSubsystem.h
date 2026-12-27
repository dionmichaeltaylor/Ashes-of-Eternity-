#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOEFxSubsystem.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;

/** What a ribbon is made of. */
enum class EAOERibbon : uint8
{
	Blood,
	/** Lightning. */
	Storm,
	/** The light of the heavens. */
	Light
};

UENUM(BlueprintType)
enum class EAOEFxKind : uint8
{
	/** A standing flame. The size is its height, and it stands on the point it is given. Filmed from a simulation of burning gas in three dimensions (Tools/Art/fx/fire4.c), like all fire here. */
	Flame,
	/** A hot point that stretches along its flight. */
	Ember,
	Smoke,
	/**
	 * A ball of fire that rolls open, goes black and drifts off. It is filmed from where the camera stands, whole, from the first moment to the last smoke:
	 * the size is the width of the picture, about twice that of the ball, and it does not grow by itself. Give it the ground under the blast.
	 */
	Blast,
	/** Liquid thrown one way: sheets, strings, beads. Solid and lit by the scene. Filmed from a simulated liquid (Tools/Art/fx/blood4.c). */
	Blood,
	/** One loose drop. */
	Drop,
	/** Broken stone: a solid piece that tumbles, lands and lies where it fell. */
	Chip,
	/** Fire that flies: the head at the point it is given, the tail streaming back along the way it came. */
	Comet,
	/** Hot air. It gives no light: it only bends what is seen through it. */
	Haze,
	/** The push of a blast: a ring in the air that bends what is seen through it, and is gone. */
	Shock,
	/** Blood in flight: one long point with ropes of it wound round, that let go behind and break into drops. Its nose is at the point it is given. The size is the length of the picture. */
	Gout,
	/** A stroke of lightning, whole, from one point to another: it reaches across, lights up, and flickers out branch by branch (Tools/Art/fx/bolts.py). Asked for with Strike. */
	Lightning,
	/** Broken ground thrown up and rolling outwards, filmed like a blast. The size is the width of the picture. Give it the ground. */
	Dust,
	/** Thin shining smoke, drawn out like silk: the head at the point it is given, the rest streaming behind. The colour is its light. */
	Veil,
	/** A shaft of light with the dust of the air turning in it. Asked for with Shaft. */
	Shaft,
	/** The air a blade has just cut: a thin fan behind the edge, lit by whatever stands near. Asked for with Sweep. */
	Sweep,
	/** One tongue of fire thrown the way it is given, that tears loose, breaks up and goes out: its root is at the point it is given. The size is the length of the picture. */
	Tongue,
	/** Fire that lies on the ground and burns there for a while. The size is its width, and it stands on the point it is given. */
	Bed,
	Count UMETA(Hidden)
};

/** One puff of particles. */
USTRUCT(BlueprintType)
struct FAOEFxBurst
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	EAOEFxKind Kind = EAOEFxKind::Ember;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	int32 Count = 8;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	FVector Direction = FVector::UpVector;

	/** Half angle. 180 is every direction. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float ConeDegrees = 180.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Speed = 300.f;

	/** How quickly the air stops it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Drag = 1.5f;

	/** Upwards is positive. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Rise = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float SizeStart = 20.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float SizeEnd = 40.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Life = 0.6f;

	/** Starts anywhere within this distance. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Radius = 5.f;

	/** Turning air. Embers curl instead of flying straight. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Swirl = 0.f;

	/** Flames only: the tip streams out behind instead of leaning the way it is carried. For fire on something that is moving fast. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	bool bTrailing = false;

	/** It goes to Home and nowhere else: off slowly, quick in the middle, and gently home at the end of its life. Speed, Drag, Rise and Swirl do nothing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	bool bHoming = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	FVector Home = FVector::ZeroVector;

	/** How far out of the straight line it swings on the way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Bend = 0.f;

	/** Chips only: the height of the ground they land on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Floor = -1.0e6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	FLinearColor Colour = FLinearColor(1.f, 0.55f, 0.2f);
};

/**
 * All flame, embers and smoke in the world, and blood, one draw call for each kind and with a fixed ceiling.
 * What it shows is filmed from simulations of our own (Tools/Art/fx). Callers only say what they want, so the inside of this class
 * can change without touching the spells.
 */
UCLASS()
class ASHESOFETERNITY_API UAOEFxSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAOEFxSubsystem* Get(const UObject* WorldContext);

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual void Deinitialize() override;

	UFUNCTION(BlueprintCallable, Category = "FX")
	void Burst(const FVector& Location, const FAOEFxBurst& Burst);

	/**
	 * A cord of blood through these points, for this frame only: whoever wants it asks again in the next. Widths are half the cord, in cm,
	 * one for each point. It is one unbroken body, not a row of dots: every piece is rounded at both ends and sinks into the next.
	 */
	void Ribbon(const TArray<FVector>& Points, const TArray<float>& Widths, float Power, float Seed, EAOERibbon Made = EAOERibbon::Blood);

	/**
	 * One picture, for this frame only; whoever wants it asks again in the next. For what lasts: the flame on a staff, a ball of fire on its way.
	 * Way: up for a flame, forwards for a comet. Power: 1 is as filmed.
	 */
	void Show(EAOEFxKind Kind, const FVector& Location, const FVector& Way, float Size, float Seed, float Power = 1.f);

	/** One piece of stone, here, for this frame only. */
	void Stone(const FVector& Location, const FRotator& Turn, float Size, FLinearColor Colour);

	/**
	 * A stroke from one point to another that lives by itself for a moment. Jag is how far it strays, as a share of its length: none for a shaft
	 * of light. Lightning finds a new way many times a second and throws out side branches.
	 */
	/**
	 * For one frame: the fan a blade leaves behind it, round Root, from where the blade is now back through Span (radians). Normal is the axis it turns about.
	 */
	void Sweep(const FVector& Root, const FVector& Blade, const FVector& Normal, float Length, float Span, float Power);

	void Strike(const FVector& From, const FVector& To, float Width, float Jag, float Seconds, EAOERibbon Made, int32 Branches = 0, float Delay = 0.f);

	/** A soft shaft of light that opens from a thread, stands and thins away. Way: from its foot upwards. */
	void Shaft(const FVector& Foot, const FVector& Way, float Height, float Width, FLinearColor Colour, float Seconds, float Delay = 0.f);

	/** The ground breaks: slabs of it are pushed up round this place, stand askew, and sink back. */
	void Heave(const FVector& Ground, const FVector& Normal, float Radius, int32 Count, float Size, FLinearColor Colour, float Seconds);

	/** Light that jumps up and dies away. Four at once; the weakest gives way. */
	UFUNCTION(BlueprintCallable, Category = "FX")
	void Flash(const FVector& Location, FLinearColor Colour, float Candelas, float Radius, float Seconds);

private:
	struct FParticle
	{
		FVector Location;
		FVector Velocity;
		/** The way it was thrown. Splashes keep pointing along it. */
		FVector Way;
		FLinearColor Colour;
		float Age = 0.f;
		float Life = 1.f;
		float SizeStart = 1.f;
		float SizeEnd = 1.f;
		float Drag = 0.f;
		float Rise = 0.f;
		float Swirl = 0.f;
		float Seed = 0.f;
		float Roll = 0.f;
		float Floor = -1.0e6f;
		bool bTrailing = false;
		bool bHoming = false;
		/** For one frame, exactly as asked. */
		bool bShown = false;
		FVector Start = FVector::ZeroVector;
		FVector Home = FVector::ZeroVector;
		FVector Aside = FVector::ZeroVector;
		/** Lightning: the other end. */
		FVector End = FVector::ZeroVector;
	};

	/** A slab of the ground, pushed up. */
	struct FSlab
	{
		FTransform Up;
		FVector Down;
		FLinearColor Colour;
		float Age = 0.f;
		float Seconds = 1.f;
	};

	/** From one point of a ribbon to the next. */
	struct FPiece
	{
		FVector From;
		FVector To;
		float Wide[2];
		float Along = 0.f;
		float Seed = 0.f;
		float Power = 1.f;
		EAOERibbon Made = EAOERibbon::Blood;
	};

	struct FStroke
	{
		FVector From;
		FVector To;
		float Width = 1.f;
		float Jag = 0.f;
		float Age = 0.f;
		float Seconds = 0.1f;
		int32 Branches = 0;
		int32 Seed = 0;
		EAOERibbon Made = EAOERibbon::Storm;
	};

	struct FStone
	{
		FTransform Place;
		FLinearColor Colour;
	};

	struct FFlash
	{
		float Age = 1.f;
		float Seconds = 1.f;
		float Candelas = 0.f;
	};

	bool EnsureStage();
	/** Draws one speck of everything as the game opens, so no effect is still being prepared when it is first needed. */
	void WarmUp(float DeltaTime);
	void Draw(int32 Kind, const FVector& Eye, const FVector& EyeUp);
	void DrawRibbons(const FVector& Eye);
	void DrawCords(UInstancedStaticMeshComponent* Sheet, const FVector& Eye, bool bLit);
	/** One way from here to there, never the same twice. */
	void Bolt(const FStroke& Stroke, const FVector& From, const FVector& To, float Width, float Power, FRandomStream& Dice);
	/** Room for as many as are wanted. Spare ones shrink to nothing instead of being removed, because removing rebuilds the buffers. False when there is nothing at all. */
	bool Fit(UInstancedStaticMeshComponent& Sheet);

	UPROPERTY(Transient)
	TObjectPtr<AActor> Stage;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Sheets;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UPointLightComponent>> Lights;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Cords;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Arcs;

	TArray<FParticle> Particles[static_cast<int32>(EAOEFxKind::Count)];
	/** Asked for with Show, for this frame. */
	TArray<FParticle> Guests[static_cast<int32>(EAOEFxKind::Count)];
	TArray<FPiece> Pieces;
	TArray<FStroke> Strokes;
	TArray<FStone> Stones;
	TArray<FSlab> Slabs;
	TArray<FFlash> Flashes;
	TArray<FTransform> Transforms;
	FRandomStream Random = FRandomStream(7151);
	double Clock = 0.0;
	float WarmWait = 2.f;
	int32 Warmed = 0;
};
