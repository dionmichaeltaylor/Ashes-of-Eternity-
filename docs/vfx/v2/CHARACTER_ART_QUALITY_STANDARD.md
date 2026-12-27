# Character and creature production quality standard
Owner direction: eliminate lumpy, low-detail placeholder appearance across the Vessel, NPCs, enemies and bosses. Target premium realistic dark fantasy at the approved isometric gameplay camera. This is a production acceptance standard, not a claim that new meshes exist.

## Diagnose before replacement
Capture current wireframe, unlit, lit, normal and roughness views, at gameplay and close inspection distances. Determine whether defects originate in geometry, normals, skeletal deformation, skinning, intersecting primitives, texture density, lighting or LOD. Preserve useful animation rigs where compatible; never smooth anatomy indiscriminately. Do not ship primitive assemblies as final characters.

## Geometry and anatomy
Establish reference silhouettes, anatomical landmarks, believable joint placement and mass distribution. Sculpt primary volumes, secondary muscle/armour forms and tertiary details separately. Retopologize with deformation loops at shoulder, elbow, hip, knee, hand and face; validate rest and extreme poses. Armor plates must have thickness and physically plausible overlap; cloth/leather seams, buckles and straps must follow construction. Avoid floating accessories, fused fingers, ball-joint silhouettes, featureless faces and intersecting meshes. For monsters, define species-specific anatomy rather than uniformly distorted human shapes.

## Materials and detail
Use physically based base color, normal, roughness, metallic and optional AO maps. Bake high-to-low normals with consistent tangent basis; inspect seams and gradients. Use material variation based on actual substance: skin, leather, cloth, iron, bone and wood. Reserve metallic for metals; dirt and oxidation should not be uniformly metallic. Avoid painted-in highlights, excessive noise and glossy plastic skin. Hero faces and armor receive appropriate texel density; distant accessories may share atlases. Use 2K texture sets as a provisional hero starting point, 1K–2K for ordinary NPCs and enemies; profile actual memory, streaming and visual quality before selecting final resolutions. These are not mandatory budgets.

## Equipment and animation
The Vessel is the canonical protagonist, not a fixed Void Knight appearance. Preserve modular visible equipment changes for armor, weapons, helmets, cloaks, accessories and cosmetics. Define common skeleton/socket conventions and hide underlying body sections only when needed to avoid clipping. Validate walk, sprint, dodge, attack, casting, hit reactions and death at actual camera. Maintain foot placement, weapon alignment and recognizable silhouettes. No new gameplay rules or class changes.

## Asset pipeline
Use original sculpts or appropriately licensed source models with provenance recorded. Never copy recognizable proprietary characters, armor or assets. Use DCC tools for sculpt/retopo/UV/bake and Unreal 5.9 for skeletal import, materials, LODs and animation validation. Inspect actual active UE project first; review branch previously lacked a .uproject. Do not assume legacy prototype is the production project. If DCC/asset access is unavailable, report blocker rather than representing placeholder primitives as finished models.

## Vertical slice and performance
Start with one Vessel gear set, one civilian NPC, one humanoid enemy, one creature enemy and one boss representative. Establish an approved visual benchmark before scaling. Review matched camera, pose and lighting before/after screenshots plus moving footage. Measure frame time, skeletal mesh cost, draw calls, material slots, texture residency and crowd cost on representative hardware (GTX 1660 Ti 6GB, 16GB RAM, 1080p target 60 FPS). Choose LOD screen sizes and bone/material reductions based on measured quality and cost; retain silhouettes, avoid popping. Do not assume Nanite skeletal support or performance; verify active engine configuration. Avoid changing combat, hitboxes or navigation merely for appearance.

## Acceptance gates
No visible primitive seams, malformed anatomy, implausible joint deformation, distracting clipping, obvious UV/normal seams, plastic material response, or major silhouette loss at gameplay LOD. Distinct model identities and readable equipment. Provide source/license provenance, actual asset paths, before/after images, animation evidence and measured performance. Mark every asset as prototype, implemented, or validated; never claim finished models without evidence.
