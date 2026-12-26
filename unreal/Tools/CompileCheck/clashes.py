"""Names that Visual Studio refuses and the offline compiler lets through.

1. A constant outside any class with a plain name (Length, Point). The engine's own templates use such names
   for their parameters, and Visual Studio reports that ours is hidden (C4459, an error in Unreal).
2. A member function named like one of the engine's free templates (Cast). Inside the class it hides the template (C2275).

    python3 Tools/CompileCheck/clashes.py <engine folder>
"""
import pathlib
import re
import sys

here = pathlib.Path(__file__).resolve().parents[2] / "Source"
engine = pathlib.Path(sys.argv[1]) / "Engine/Source/Runtime"
TEMPLATES = {"Cast", "CastChecked", "ExactCast", "NewObject", "LoadObject", "FindObject", "StaticCastSharedPtr", "MakeShared", "MoveTemp", "Forward", "GetDefault", "IsValid", "Swap"}

ours, wrong = {}, 0
for file in sorted([*here.rglob("*.cpp"), *here.rglob("*.h")]):
    depth_text = file.read_text(encoding="utf-8")
    for block in re.finditer(r"^namespace\s*\w*\s*\n\{\n(.*?)^\}", depth_text, re.S | re.M):
        for name in re.findall(r"^\t(?:static |inline |constexpr |const )+[\w:<>]+[\s*&]+(\w+)(?:\[\w*\])?\s*[={]", block[1], re.M):
            ours.setdefault(name, file.name)
    if file.suffix == ".h":
        for name in re.findall(r"^\t(?:virtual |static )?[\w:<>*&]+\s+(\w+)\(", depth_text, re.M):
            if name in TEMPLATES:
                wrong += 1
                print(f"{file.name}: the member {name}() hides the engine's {name}")

used = {}
if ours:
    find = re.compile(r"[\w>&*]\s+(" + "|".join(map(re.escape, ours)) + r")\s*[,)=;]")
    for folder in ("Core/Public", "CoreUObject/Public", "Engine/Classes", "Engine/Public", "Experimental/Chaos/Public", "PhysicsCore/Public"):
        for file in (engine / folder).rglob("*.h"):
            text = file.read_text(encoding="utf-8", errors="ignore")
            if "template" in text:
                for name in find.findall(text):
                    used.setdefault(name, file.name)
for name, file in sorted(used.items()):
    print(f"{ours[name]}: {name} is also used in the engine's {file}")
print(f"{len(ours)} names looked at, {len(used)} shared with the engine, {wrong} hide a template")
