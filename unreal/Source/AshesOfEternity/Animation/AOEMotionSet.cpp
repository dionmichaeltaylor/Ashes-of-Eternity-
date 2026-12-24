#include "Animation/AOEMotionSet.h"

#include "Animation/AnimSequence.h"
#include "Core/AshesOfEternity.h"

UAOEMotionSet* UAOEMotionSet::LoadFolder(UObject* Outer, const FString& Folder, const FString& Prefix, TConstArrayView<FName> Names)
{
	UAOEMotionSet* Set = NewObject<UAOEMotionSet>(Outer);
	for (const FName Name : Names)
	{
		const FString Asset = Prefix + Name.ToString();
		const FString Path = FString::Printf(TEXT("%s/%s.%s"), *Folder, *Asset, *Asset);
		if (UAnimSequence* Sequence = LoadObject<UAnimSequence>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			Set->Motions.Add(Name, Sequence);
		}
		else
		{
			UE_LOG(LogAOE, Warning, TEXT("Movement missing: %s. Run Tools/setup_project.py in the editor."), *Path);
		}
	}
	return Set;
}

UAnimSequence* UAOEMotionSet::Find(FName Name) const
{
	const TObjectPtr<UAnimSequence>* Found = Motions.Find(Name);
	return Found ? Found->Get() : nullptr;
}
