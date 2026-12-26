#pragma once

#include "CoreMinimal.h"
#include "Weapons/AOEWeaponKind.h"
#include "AOEProgressionTypes.generated.h"

/** The six character attributes. */
UENUM(BlueprintType)
enum class EAOEAttribute : uint8
{
	Strength,
	Agility,
	Intelligence,
	Vitality,
	Endurance,
	Willpower,
	Count UMETA(Hidden)
};

/** Everything that improves through use. Each has its own level and perk tree. */
UENUM(BlueprintType)
enum class EAOESkill : uint8
{
	Swords,
	Bows,
	Staffs,
	Blood,
	Dark,
	Storm,
	Pyromancy,
	Earth,
	Celestial,
	Survival,
	/** Raw destruction. Its perks strengthen every school of magic. */
	Sorcery,
	Count UMETA(Hidden),
	/** Not tied to a skill. Visible, because Unreal rejects a hidden value as a default argument. */
	None
};

/** Numbers that classes, attributes and perks add to. Fractions are shares: 0.1 is 10%. */
UENUM(BlueprintType)
enum class EAOEStat : uint8
{
	MaxHealth,
	MaxAether,
	MaxStamina,
	SprintSpeed,
	Armour,
	WeaponDamage,
	SpellDamage,
	CritChance,
	SpellCost,
	CastSpeed,
	LimbDamage,
	BurstChance,
	Lifesteal,
	Stagger,
	XPGain,
	Duration,
	Radius,
	Count UMETA(Hidden)
};

USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOEStatBonus
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	EAOEStat Stat = EAOEStat::MaxHealth;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	float Value = 0.f;
};

USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOEPerkDefinition
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	FName Id;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	FText Name;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	FText Description;

	/** The tree this perk is shown in. */
	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	EAOESkill Skill = EAOESkill::None;

	/** Combined perks need two skills. None for ordinary perks. */
	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	EAOESkill SecondSkill = EAOESkill::None;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	int32 SkillLevel = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	int32 MaxRank = 1;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	TArray<FName> RequiredPerks;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	TArray<FAOEStatBonus> BonusPerRank;
};

/** A starting point, never a limit: any class can learn every skill and perk. */
USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOEClassDefinition
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	FName Id;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	FText Story;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	EAOESkill MainSkill = EAOESkill::None;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	EAOESkill SecondSkill = EAOESkill::None;

	/** One entry per EAOEAttribute, added to the base value. */
	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	TArray<int32> Attributes;

	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	TArray<FAOEStatBonus> Bonuses;

	/** The weapon that lies waiting for him. */
	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	EAOEWeaponKind Weapon = EAOEWeaponKind::Staff;

	/** A new game offers it. The ten classes from before the three were settled are kept for saves that have them. */
	UPROPERTY(BlueprintReadOnly, Category = "Progression")
	bool bOffered = false;
};

/** Everything the save file needs to rebuild a character's progress. */
USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOEProgressionRecord
{
	GENERATED_BODY()

	/** None until the player chooses. */
	UPROPERTY(SaveGame, BlueprintReadOnly, Category = "Progression")
	FName ClassId;

	UPROPERTY(SaveGame, BlueprintReadOnly, Category = "Progression")
	int32 Level = 1;

	/** Progress towards the next level only. */
	UPROPERTY(SaveGame, BlueprintReadOnly, Category = "Progression")
	float XP = 0.f;

	UPROPERTY(SaveGame, BlueprintReadOnly, Category = "Progression")
	int32 AttributePoints = 0;

	UPROPERTY(SaveGame, BlueprintReadOnly, Category = "Progression")
	int32 PerkPoints = 0;

	/** Points the player has spent. Class attributes are added separately. */
	UPROPERTY(SaveGame, BlueprintReadOnly, Category = "Progression")
	TMap<EAOEAttribute, int32> SpentAttributes;

	UPROPERTY(SaveGame, BlueprintReadOnly, Category = "Progression")
	TMap<EAOESkill, int32> SkillLevels;

	UPROPERTY(SaveGame, BlueprintReadOnly, Category = "Progression")
	TMap<EAOESkill, float> SkillXP;

	UPROPERTY(SaveGame, BlueprintReadOnly, Category = "Progression")
	TMap<FName, int32> PerkRanks;
};
