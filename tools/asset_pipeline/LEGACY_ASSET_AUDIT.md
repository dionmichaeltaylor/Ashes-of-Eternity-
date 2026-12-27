# Legacy asset audit — 2026-12-26
Reviewed main fd9a6c0, unreal/phase-1 2c1b210, vfx/fire-blood-foundation e8101c3 and review branch. Active local Claude checkout is unverified. UE project exists at unreal/AshesOfEternity.uproject on unreal/phase-1 and vfx/fire-blood-foundation, not on review branch. Do not build the older browser/Godot prototype as UE production. Transfer reviewed toolkit files selectively to active UE branch after verifying current head, not by blindly merging old branches.

## Confirmed source findings on unreal/phase-1
- unreal/Tools/setup_project.py lines 41–42: import tasks set replace_existing and replace_existing_settings True. Risk: reruns overwrite approved assets/settings. Introduce explicit scoped replacement approval, staging paths, versioned source manifest and pre/post asset inventory. Default must be no replacement for approved assets. Do not globally change behavior without testing setup dependencies.
- lines 322–372: VoidKnight mesh/material and rig import; internal skeleton/path identifiers are not protagonist canon. Preserve skeleton references until replacement is migrated. Vessel appearance is modular.
- lines 475–551: resident imports share Knight skeleton; shared skeleton is valid and should not be discarded simply for appearance. Verify body/garment independence and skinning.
- lines 1259–1267: temporary SK_Shade copies Knight mesh for combat testing; never use as approved final enemy.
- line 1557: setup stage list includes knight, hollow, vessel, residents, greyhaven, scans, weather, lane, standins. Explicitly select necessary stages; check run_setup.txt and dependencies before running all.
- tools/knight/folk.py: old NPCs derive from HuskMan/HuskOld/HuskWoman variants. Retire as production source only after actual references verified.
- tools/knight/model.py: old procedural Knight generator smooths all polygons and exports glTF without tangents. Inspect rather than presume defects.
- tools/enemies/anatomy.py: procedural ellipsoid/cone/line forms. Risk of rounded anatomy; inspect current UE creature tools separately, including unreal/Tools/Creatures/vessel_shape.py, humanoid.py, hollow_body.py, sculpt.py, people.py. Do not assume those newer scripts are identical to legacy ones.
- unreal/Source/AshesOfEternity/World/AOEFixture.cpp line 67 uses BasicShapes/Cylinder; inspect visible fixture and replace visual mesh if warranted. setup_project uses cubes for hidden collision and sphere for sky; legitimate nonvisual helpers must not be removed.
- Unreal Content tree in inspected branch only contains .gitkeep; SourceArt only two world JSON files. Actual PC assets cannot be assessed from Git alone. Need local Asset Registry, map references, source files, screenshots and logs.

## Safe migration
1. Freeze a baseline of current UE branch/local project, commit source changes and back up nontracked content; do not delete old files or alter main.
2. Inventory actual loaded assets per map, player, NPC, enemy, VFX, foliage and fixtures using Unreal Asset Registry/referencers plus runtime inspection. Record source hash, license, version, owning importer, map, visual role and status (prototype/staged/approved/retired).
3. Stage replacement under separate approved project paths; inspect mesh, UVs, normals, materials, rig, LOD and matched footage. Generated assets are not approved by default.
4. Swap only verified visual references, preserving skeleton, animation, sockets, collision, gameplay, world state and save identifiers. Fix redirectors only after reference migration and backup.
5. Guard bulk import against overwriting approved content. Verify rerunning setup leaves approved assets/settings intact. Keep rollback map and prior source.
6. Archive unused prototype assets only after zero required references and successful build/cook; never delete collision primitives or testing assets merely by filename.
7. Report exact root causes verified locally, not guesses. Compare baseline and replacement at actual camera and hardware.
