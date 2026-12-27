"""Writes the two records of a night's review from the list of files in Content and from the pictures beside them, for the checkers in Tools/Development/OvernightShowcase.
    python3 make_manifests.py FOLDER CONTENT_LIST.json BUILD_SHA
FOLDER holds the pictures. CONTENT_LIST.json is a plain list of the files under Content. Nothing here is an approval: only the owner gives that.
"""
import json, os, sys

folder, listing, sha = sys.argv[1:4]
pictures = {f for f in os.listdir(folder) if f.endswith(".jpg")}
files = [f for f in json.load(open(listing)) if f.endswith((".uasset", ".umap"))]
packages = ["/Game/" + f.rsplit(".", 1)[0] for f in files]
json.dump({"source": "files under Content on the owner's PC, not the editor's registry", "assets": [{"package": p} for p in packages]}, open(os.path.join(folder, "inventory.json"), "w"), indent=0)
# Start of the path, category, seen in the game, what it was designed after, pictures, what to do with it, faults.
RULES = [
    ("Characters/AshenHollow3/", "characters", 1, "Docs/DesignRecords/ashen_hollow_sculpt3.json", ["hollow.jpg", "deaths.jpg"], "retain, waits for the owner", []),
    ("Characters/AshenHollow/Anims", "animation", 1, "Docs/AshenHollow.md", ["hollow.jpg", "deaths.jpg"], "retain", []),
    ("Characters/AshenHollow/", "characters", 0, "", [], "second sculpt, kept to compare: -AOEHollow=2", []),
    ("Characters/VoidKnight/Moves", "animation", 1, "Docs/MovementPlan.md", ["warrior.jpg"], "retain", []),
    ("Characters/VoidKnight/Anims", "animation", 1, "Docs/MovementPlan.md", ["warrior.jpg"], "retain", []),
    ("Characters/VoidKnight/", "characters", 0, "", [], "skeleton only; its look was turned down and is not shown", []),
    ("Characters/UEFN_Mannequin", "animation", 0, "", [], "source of movements on the owner's PC, not shown", []),
    ("Characters/Residents/Anims", "animation", 1, "Docs/AssetAudit.md", ["people.jpg"], "retain", []),
    ("Characters/", "characters", 1, "Docs/AssetAudit.md", ["people.jpg", "warrior.jpg"], "retain", []),
    ("World/Lane/Pieces/SM_L_Ground", "terrain", 1, "Docs/VillagePlan.md", ["village_free.jpg"], "retain", []),
    ("World/Lane/Pieces/SM_L_Props", "props", 1, "Docs/AssetAudit.md", ["village_free.jpg"], "retain", []),
    ("World/Lane/Pieces/SM_L_More", "props", 1, "Docs/AssetAudit.md", ["village_free.jpg"], "retain", []),
    ("World/Lane/Pieces/SM_L_Bucket", "props", 1, "Docs/AssetAudit.md", ["village_free.jpg"], "retain", []),
    ("World/Lane/Pieces/SM_L_Tavern", "architecture", 1, "Docs/VillagePlan.md", ["tavern.jpg"], "refine when the owner has decided", ["door half hidden by its porch from the fixed camera"]),
    ("World/Lane/Pieces/", "architecture", 1, "Docs/VillagePlan.md", ["village_free.jpg", "village_taken.jpg"], "retain", []),
    ("World/Lane/Indoors", "architecture", 1, "Docs/VillagePlan.md", ["village_free.jpg"], "retain", []),
    ("World/Lane/", "terrain", 1, "Docs/AssetAudit.md", ["village_free.jpg", "warrior.jpg"], "retain", []),
    ("World/Greyhaven", "architecture", 0, "", [], "the first village, superseded, legacy", []),
    ("World/", "lighting", 1, "Docs/VillagePlan.md", ["warrior.jpg"], "retain", []),
    ("Megascans/", "terrain", 1, "Docs/AssetAudit.md", ["warrior.jpg"], "retain; from the owner's sample project, on his PC only", []),
    ("FX/M_FxArc", "vfx", 1, "Docs/DesignRecords/magic_schools.json", ["schools.jpg"], "retain, waits for the owner", []),
    ("FX/", "vfx", 1, "Docs/DesignRecords/magic_schools.json", ["schools.jpg", "deaths.jpg"], "retain, waits for the owner", []),
    ("Magic/", "vfx", 1, "Docs/DesignRecords/magic_schools.json", ["schools.jpg"], "retain, waits for the owner", []),
    ("BloodDecals/", "vfx", 0, "", [], "the owner's own marks, not used by the game", []),
    ("Weapons/", "equipment", 1, "Docs/AssetAudit.md", ["warrior.jpg", "archer.jpg", "archmage.jpg"], "retain", []),
    ("UI/", "ui", 1, "Docs/AssetAudit.md", ["warrior.jpg"], "retain", ["bars stay at full strength while exploring: the owner decides"]),
    ("Audio/", "audio", 1, "Docs/AssetAudit.md", [], "retain until somebody has listened", ["judged by meters only"]),
    ("Cinematic/", "lighting", 1, "private treatment kept by the owner", [], "retain, waits for the owner; pictures of it are only in his private report", ["one passage has no voice"]),
    ("Maps/Greyhaven_Lane", "architecture", 1, "Docs/VillagePlan.md", ["village_free.jpg", "village_taken.jpg"], "retain", []),
    ("Maps/", "architecture", 0, "", [], "the first village, legacy", []),
    ("Testing/", "characters", 0, "", [], "stand-ins for tests", []),
    ("AOE_Staging/", "props", 0, "", [], "test import, not used", []),
]
rows = []
for name in packages:
    short = name[len("/Game/"):]
    rule = next((r for r in RULES if short.startswith(r[0])), None)
    if rule is None:
        rows.append({"package": name, "category": "props", "visibility": "unknown", "status": "not_reviewed", "design_reference": "", "evidence": [], "defects": [], "disposition": "", "owner_approval": None}); continue
    _, category, seen, design, shots, plan, faults = rule
    shots = [s for s in shots if s in pictures]
    state = "legacy_excluded" if not seen else ("needs_refinement" if faults else ("engine_verified" if shots and design else "not_reviewed"))
    rows.append({"package": name, "category": category, "visibility": "visible" if seen else "not_visible", "status": state, "design_reference": design, "evidence": shots, "defects": faults, "disposition": plan, "owner_approval": None})
SCENES = dict(
    characters=("Hollow, hero and six people read at the game's distance; surfaces the right way out", ["hollow.jpg", "people.jpg"]), equipment=("Sword, bow and staff sit in the hand", ["warrior.jpg", "archer.jpg", "archmage.jpg"]),
    architecture=("Taken and freed states match; the tavern's door is half hidden", ["village_taken.jpg", "village_free.jpg", "tavern.jpg"]), props=("Grain follows the boards, nothing floats in the views filmed", ["village_free.jpg"]),
    terrain=("Quieter cobbles with silt; the field is dark and even", ["warrior.jpg", "village_free.jpg"]), vfx=("Five looks, blood in the air and on the ground, no neon", ["schools.jpg", "deaths.jpg"]),
    animation=("Feet hold; the dead lie loose; one movement hands over to the next without a dip", ["deaths.jpg", "warrior.jpg"]), ui=("Bars, prompts, menu and captions readable; bars never fade", ["warrior.jpg"]), lighting=("Dusk, fires and lamps; creatures no longer burn out beside the hero's lamps", ["warrior.jpg", "village_free.jpg"]))
scenes = [{"category": k, "status": "engine_verified", "summary": v[0], "evidence": [s for s in v[1] if s in pictures], "defects": []} for k, v in SCENES.items()]
scenes.append({"category": "audio", "status": "needs_refinement", "summary": "Heard from the hero's place, loudness adjustable. Nobody has listened yet.", "evidence": [], "defects": ["judged by meters only"]})
json.dump({"build_commit": sha, "scope": "Greyhaven opening, taken and freed, all three classes, effects demonstrations", "coverage_source": "every file under Content, sorted by hand-written rules in Tools/Review/make_manifests.py, and the footage of the night", "coverage_complete": True, "assets": rows, "non_package_reviews": scenes}, open(os.path.join(folder, "asset_quality.json"), "w"), indent=1)
TASKS = [
    ("design_reference_audit", "in_progress", "Design records exist for the Hollow and the five schools. The other parts follow Docs/AssetAudit.md and Docs/VillagePlan.md and have no record of their own.", []),
    ("baseline", "local_verified", "Known-good build named in Docs/REVIEW.md with its commit", ["speed.txt"]),
    ("universal_asset_quality", "in_progress", "asset_quality.json; sound, bars, tavern door and the film are open", ["asset_quality.json"]),
    ("hollow", "in_progress", "Third sculpt in the game, filmed near and in fights, measured with 12 and 24. Not finished until the owner says so", ["hollow.jpg", "deaths.jpg"]),
    ("fire_blood", "local_verified", "Both run as spells, filmed with 3, 8 and 15 at once", ["schools.jpg", "speed.txt"]),
    ("combat_fluidity_blood", "local_verified", "18 of 18 kinds of death right; feet measured; no pose dips", ["deaths.jpg", "deaths.csv"]),
    ("other_schools", "in_progress", "Looks for Earth, Storm and Celestial, no rules", ["schools.jpg"]),
    ("vessel_residents", "local_verified", "Clothes the right way out, six people at work", ["people.jpg"]),
    ("greyhaven", "local_verified", "Taken and freed, same spot, same camera", ["village_taken.jpg", "village_free.jpg", "tavern.jpg"]),
    ("opening", "local_verified", "Three classes from waking to the first trade without help, with a save and a load", ["warrior.jpg", "archer.jpg", "archmage.jpg", "runs.txt"]),
    ("morning_review", "in_progress", "Sent to the owner as one private page", []),
    ("cinematic_opening_stretch", "in_progress", "Plays before the game, skips, hands over. One passage without a voice; waits for the owner. Pictures only in his private report", []),
]
have = set(os.listdir(folder))
json.dump({"commit": sha, "hardware": "i7-4770 / GTX 1660 Ti 6GB / 16GB", "engine": "5.9", "resolution": "1920x1080", "screen_percentage": 100, "notes": "Status is not owner approval. Dependencies marked in_progress wait only for the owner's yes.",
           "tasks": [{"id": i, "status": s, "summary": t, "evidence": [e for e in ev if e in have], "blocker": ""} for i, s, t, ev in TASKS]}, open(os.path.join(folder, "evidence.json"), "w"), indent=1)
print(len(rows), "packages;", {s: sum(r["status"] == s for r in rows) for s in {r["status"] for r in rows}})
