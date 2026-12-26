# Claude Implementation Brief — Ashes of Eternity VFX

You are the Unreal Engine technical implementer. The creative direction and source specs are in this folder. Implement in the existing project rather than creating a disconnected demo.

## Non-negotiable project constraints
- Unreal Engine 5.9, C++, Niagara and Material Editor/HLSL.
- Inspect project files and existing modules before changing anything. Repo documentation may contain stale engine references; verify the real project configuration. UE 5.9 is the approved target.
- Keep the protagonist as the Vessel. Void Knight is not canonical protagonist identity.
- Five schools only: Fire, Blood, Earth, Lightning, Celestial. No Water.
- Preserve current gameplay mechanics. Do not invent spell names/mappings, costs, damage, cooldowns, triggers or reaction/convergence rules.
- All new art and effects must be original or properly licensed. No copying recognizable proprietary game effects, assets, symbols, animations or UI.

## Work order
1. Audit current repo/project, identify active UE project, modules, content layout, existing gameplay event interfaces and build target.
2. Import the source masks in `Content/VFX/SourceTextures/`. Verify texture settings.
3. Create the five master material types described in `01_Material_Architecture_and_Recipes.md`; create school instances and utility instances.
4. Build reusable Niagara systems for the production batch in `02_Niagara_Recipes_and_Production_Checklist.md`.
5. Integrate through existing code and data structures. Avoid parallel systems or breaking changes. If the provided starter scaffold is incompatible with project conventions, adapt it and document why.
6. Compile editor/game targets, resolve errors, run in-engine tests, capture screenshots/video and profile representative combat.
7. Update docs with exact asset paths and status. Report blockers rather than fabricating completion.

## Quality bar
Premium realistic dark-fantasy ARPG. Grounded physical foundation plus controlled supernatural accent. One dominant read and one supporting layer. Strong silhouette, readable timing, material-specific motion, restrained bloom and no cheap/cartoonish appearance. Judge from the actual isometric gameplay camera.

## Completion report
List files created/changed, build result, effects tested, camera distance, quality settings, measured GPU/CPU/frame-time results, known defects, and what remains. Explicitly label untested assets. Do not claim native assets are done until they exist and have been validated in Unreal.
