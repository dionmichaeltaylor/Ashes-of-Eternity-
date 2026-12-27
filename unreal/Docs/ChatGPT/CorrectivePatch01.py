#!/usr/bin/env python3
"""Review candidate. Default is dry-run; --apply explicitly edits only exact reviewed blobs.
Run from repository root. Do not run while other tools edit these files.
No Unreal build is performed. Review the generated diff before applying."""
import argparse, hashlib, pathlib, difflib, json, sys
FILES = json.loads("[{\"path\":\"unreal/Source/AshesOfEternity/Enemies/AOEEnemy.cpp\",\"blob\":\"baff20df630d61f3b1435aba68c74db835fb8e17\",\"replacements\":[[\"\\tif (!bReached || !bInFront)\\n\",\"\\t// Use the existing world-solid sweep; a target behind solid geometry is not a hit.\\n\\tif (!bReached || !bInFront || !IsLaneClear(Player->GetActorLocation()))\\n\"],[\"\\tBurning -= DeltaTime;\\n\\tBurnTick -= DeltaTime;\",\"\\tconst float ActiveStep = FMath::Clamp(DeltaTime, 0.f, Burning);\\n\\tBurning = FMath::Max(0.f, Burning - ActiveStep);\\n\\tBurnTick -= ActiveStep;\"],[\"\\tif (BurnTick > 0.f)\\n\\t{\\n\\t\\treturn;\\n\\t}\\n\\tBurnTick = 0.25f;\\n\\tif (IsAlive())\\n\\t{\",\"\\t// Carry the remainder; process every due pulse within the active duration.\\n\\twhile (ActiveStep > 0.f && BurnTick <= KINDA_SMALL_NUMBER && IsAlive())\\n\\t{\\n\\t\\tBurnTick += 0.25f;\"],[\"\\tBleeding -= DeltaTime;\\n\\tBleedTick -= DeltaTime;\\n\\tif (BleedTick > 0.f)\\n\\t{\\n\\t\\treturn;\\n\\t}\\n\\t// Few and heavy, as a pulse is, and never more than one wound's worth: a second lance keeps it open longer and does not double it.\\n\\tBleedTick = 0.6f;\\n\\tFAOEHit Drain;\\n\\tDrain.Damage = 3.5f;\\n\\tDrain.Direction = FVector::UpVector;\\n\\tconst float Left = Attributes->GetHealth() - Drain.Damage;\\n\\tAbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Left);\\n\\tSinceHurt = 0.f;\\n\\tif (Left <= 0.f)\\n\\t{\\n\\t\\tDie(Drain);\\n\\t}\",\"\\tconst float ActiveStep = FMath::Clamp(DeltaTime, 0.f, Bleeding);\\n\\tBleeding = FMath::Max(0.f, Bleeding - ActiveStep);\\n\\tBleedTick -= ActiveStep;\\n\\t// Refresh extends the duration without stacking damage or resetting the pulse clock.\\n\\twhile (ActiveStep > 0.f && BleedTick <= KINDA_SMALL_NUMBER && IsAlive())\\n\\t{\\n\\t\\tBleedTick += 0.6f;\\n\\t\\tFAOEHit Drain;\\n\\t\\tDrain.Damage = 3.5f;\\n\\t\\tDrain.Direction = FVector::UpVector;\\n\\t\\tconst float Left = Attributes->GetHealth() - Drain.Damage;\\n\\t\\tAbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Left);\\n\\t\\tSinceHurt = 0.f;\\n\\t\\tif (Left <= 0.f)\\n\\t\\t{\\n\\t\\t\\tDie(Drain);\\n\\t\\t}\\n\\t}\"],[\"\\tBurning = FMath::Max(Burning, Hit.BurnSeconds);\",\"\\tif (Burning <= 0.f && Hit.BurnSeconds > 0.f)\\n\\t{\\n\\t\\tBurnTick = 0.f;\\n\\t}\\n\\tBurning = FMath::Max(Burning, Hit.BurnSeconds);\"]]},{\"path\":\"unreal/Source/AshesOfEternity/Characters/AOECharacter.cpp\",\"blob\":\"a50c70930364a1eb0dd1b20e304ade01160f1a7c\",\"replacements\":[[\"\\t\\t// Saves from before clothes were kept know of none: he is given back his rags.\\n\\t\\tWardrobe->SetRecord(Record.Worn.IsEmpty() ? UAOEWardrobeComponent::StartingRags() : Record.Worn);\",\"\\t\\t// The save subsystem migrates pre-wardrobe records; an empty modern record is intentional.\\n\\t\\tWardrobe->SetRecord(Record.Worn);\"],[\"\\tCamera->Snap();\\n\\tAbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Attributes->GetMaxHealth());\\n\\tAbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetAetherAttribute(), Attributes->GetMaxAether());\",\"\\tCamera->Snap();\\n\\tAbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Attributes->GetMaxHealth());\\n\\tAbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetAetherAttribute(), Attributes->GetMaxAether() * 0.5f);\"]]},{\"path\":\"unreal/Source/AshesOfEternity/SaveSystem/AOESaveSubsystem.cpp\",\"blob\":\"3381529bea72a7f4a6c1d6e0399e150c41ba8274\",\"replacements\":[[\"#include \\\"Engine/GameInstance.h\\\"\",\"#include \\\"Engine/GameInstance.h\\\"\\n#include \\\"Equipment/AOEWardrobeComponent.h\\\"\"],[\"\\tPlayer->ApplySaveRecord(Save->Player);\",\"\\tFAOEPlayerRecord Record = Save->Player;\\n\\tif (Save->Version < 3)\\n\\t{\\n\\t\\tRecord.Worn = UAOEWardrobeComponent::StartingRags();\\n\\t}\\n\\tif (Save->Version < 4)\\n\\t{\\n\\t\\tfor (const FName& Id : Record.Worn)\\n\\t\\t{\\n\\t\\t\\tRecord.Owned.AddUnique(Id);\\n\\t\\t}\\n\\t}\\n\\tPlayer->ApplySaveRecord(Record);\"]]}]")
parser=argparse.ArgumentParser()
parser.add_argument("--apply", action="store_true")
args=parser.parse_args()
pending=[]
for f in FILES:
    p=pathlib.Path(f["path"])
    raw=p.read_bytes()
    digest=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    # Git may check out CRLF on Windows. Match the repository's LF blob.
    normalized=raw.replace(b"\r\n",b"\n")
    normalized_hash=hashlib.sha1(b"blob "+str(len(normalized)).encode()+b"\0"+normalized).hexdigest()
    if f["blob"] not in (digest,normalized_hash):
        sys.exit(f"STOP: {p} differs from reviewed blob. Rebase manually; nothing written.")
    old=normalized.decode("utf-8")
    new=old
    for before,after in f["replacements"]:
        if new.count(before)!=1:
            sys.exit(f"STOP: nonunique anchor in {p}; nothing written.")
        new=new.replace(before,after,1)
    pending.append((p,raw,new.replace("\n","\r\n" if b"\r\n" in raw else "\n").encode("utf-8")))
    print("".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile="a/"+str(p),tofile="b/"+str(p))),end="")
if args.apply:
    # All checks complete before first write. Git working tree remains the recovery mechanism.
    for p,raw,new in pending:
        if p.read_bytes()!=raw:
            sys.exit(f"STOP: concurrent change to {p}; do not run during other editing.")
    written=[]
    try:
        for p,raw,new in pending:
            written.append((p,raw))
            p.write_bytes(new)
    except Exception:
        for p,raw in written:
            p.write_bytes(raw)
        raise
    print("Applied candidate edits. Review git diff, build and test locally.")
else:
    print("Dry run only. No source changed.")
