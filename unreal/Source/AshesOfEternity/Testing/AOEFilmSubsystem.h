#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOEFilmSubsystem.generated.h"

class AAOECharacter;
class AAOEEnemy;
class AAOEPlayerController;
class UInputAction;

/**
 * Plays the game by itself and films it from inside. Start the game with -AOEFilm.
 *
 * It presses the real controls (through Enhanced Input) and steps the clock 1/30 s per frame, so slow
 * saving cannot change what happens. Two films land in Saved/Film as .mjpeg: a walk with zooming and a
 * pass behind a house, then a fight that grows and ends with something large. camera.csv beside them
 * records, frame by frame, what the camera did. Then two shorter films: the same blow over each kind of
 * ground, and the same fight with each blood setting. After that it measures the frame rate with 12 and
 * then 24 enemies, and closes the game.
 *
 * Start it with -AOEMoveFilm instead for a course of plain movement: starts, stops, turns, sprinting, casting on
 * the move and dodging, 60 pictures a second, cut to the middle of the screen. moves.csv beside it says where each
 * foot was in every one, so sliding can be measured and not argued about.
 *
 * Start it with -AOECreatureFilm for one creature by itself: from each side, then everything it does, from noticing him
 * to dying. creature.csv says what it was doing in every picture. Then the frame rate with 1, 12 and 24 of them.
 *
 * Start it with -AOEPlaceFilm for the lane itself, whole pictures: arriving, the stall, the well, the smithy, the board, the clothes he
 * wears, then every kind of weather over the same two views. Then the frame rate in dry air and in heavy rain.
 *
 * Start it with -AOEStoryFilm for the beginning of the game, played for real: waking, choosing, taking the weapon, clearing Greyhaven, its
 * leader, and the first trade. Add -AOEClass=Warrior, Archer or Archmage. Nothing is given to him in it: it is as it is for a player.
 * story.csv says what happened when.
 *
 * Start it with -AOEDeathTest to see every way a creature can die (a blow, a charged blow, fire, bleeding, a lost head, three at once) with each
 * blood setting. deaths.csv says what each left on the ground and paid, and whether that was right.
 *
 * The map marks the way with target points tagged Film0, Film1 and so on, and the fight with Arena.
 */
UCLASS()
class ASHESOFETERNITY_API UAOEFilmSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	/** The class screen and the shop stop the world, but not the film of them. */
	virtual bool IsTickableWhenPaused() const override { return true; }

private:
	enum class EStep : uint8 { WarmUp, Walk, Fight, Surfaces, Settings, Measure, MeasureMore, Moves, Creature, CreatureCount, Place, PlaceDry, PlaceRain, Speed, Town, People, Schools, Deaths, Story, Done };

	void Go(EStep NewStep);
	void OpenFilm(const TCHAR* Name);
	void Keep(const TArray64<uint8>& Packed);
	void PlayWalk(float DeltaTime);
	void PlayFight(float DeltaTime);
	void PlaySurfaces();
	void PlaySettings(float DeltaTime);
	/** False when the course is over. */
	bool PlayMoves(float DeltaTime);
	/** False when it is over. */
	bool PlayCreature(float DeltaTime);
	/** False when it is over. */
	bool PlayPlace(float DeltaTime);
	bool PlayTown(float DeltaTime);
	bool PlayPeople(float DeltaTime);
	bool PlaySchools(float DeltaTime);
	/** Every way a creature can die, with each blood setting, and what each death leaves and pays. */
	bool PlayDeaths(float DeltaTime);
	/** The speed test: many spells at once. */
	void KeepCasting(float DeltaTime);
	/** Takes him out of the picture, though the camera still follows him. */
	void StandAside(bool bAside);
	/** False when it is over. */
	bool PlayStory(float DeltaTime);
	bool IsClear(const FVector& From, const FVector& To) const;
	void FindRoute(const FVector& From, const FVector& To);
	/** With -AOEReloadTest beside -AOEStoryFilm: what a saved game brings back, during the attack and after it. */
	void CheckReload(TFunctionRef<void(const TCHAR*)> Say);
	FVector Marked(const TCHAR* Name, const FVector& Otherwise) const;
	AAOEEnemy* Raise(const FVector& From, float Yaw, bool bAwake);
	void ClearCrowd();
	void Summon(int32 Count, bool bLarge);
	void Press(const UInputAction* Action, bool bDown);
	void Wheel(float Notches);
	void Walk(const FVector& Direction);
	void PointAt(const FVector& Place, float DeltaTime);
	void Record();
	AAOEEnemy* Nearest() const;
	void OnPicture(int32 Width, int32 Height, const TArray<FColor>& Pixels);
	FString Folder() const;

	TWeakObjectPtr<AAOECharacter> Knight;
	TWeakObjectPtr<AAOEPlayerController> Player;
	TArray<TWeakObjectPtr<AAOEEnemy>> Crowd;
	TUniquePtr<FArchive> Film;
	FDelegateHandle PictureHandle;
	TArray<FVector> Stops;
	FVector Arena = FVector::ZeroVector;
	FVector Patch = FVector::ZeroVector;
	FString Notes;
	FString StoryName = TEXT("story");
	EStep Step = EStep::WarmUp;
	int32 NextStop = 0;
	int32 Shown = INDEX_NONE;
	int32 Blows = 0;
	/** The hero is down, in the run through the opening. */
	bool bFell = false;
	int32 Pictures = 0;
	FString FilmName;
	/** Pictures left out so far, see -AOESparse. */
	int32 Passed = 0;
	int32 Reel = 1;
	bool bWhole = false;
	float SinceWarned = 0.f;
	float Rested = 0.f;
	int32 Wave = 0;
	bool bMoves = false;
	bool bCreature = false;
	float Stuck = 0.f;
	/** Where he last stood, and since when: a test that gets nowhere ends by itself. */
	FVector StoodAt = FVector::ZeroVector;
	float StoodSince = 0.f;
	float Around = 1.f;
	FVector LastSeen = FVector::ZeroVector;
	/** The way round what is between him and where he wants to be, corner by corner. */
	TArray<FVector> Route;
	FVector RouteTo = FVector::ZeroVector;
	float RouteAge = 0.f;
	int32 Deeds = 0;
	/** The test of deaths: what he had before, and how many fell. */
	float PaidBefore = 0.f;
	int32 CoinsBefore = 0;
	int32 Fallen = 0;
	int32 Failed = 0;
	int32 Reload = 0;
	int32 Casting = 0;
	float CastWait = 0.f;
	double ReloadAt = 0.0;
	/** Whole enemies to measure with: the Hollow, or the plain stand-ins. */
	bool bHollows = false;
	float StepTime = 0.f;
	double Began = 0.0;

	/** The speed test: what it has switched off, and what it was before. */
	FString Changed;
	float WasSetTo = 0.f;
};
