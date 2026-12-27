# Greyhaven & Opening Mission Asset Kit 1.0 — Claude installation
This is the GitHub reproducible-source edition of the owner's requested ZIP kit. The original 44 PNG files are not stored here: generate locally from the same material formulas and seeds. Exact byte identity with the ZIP has not been checked. The Blender prop source has a corrected canvas assignment, explicit origin and no-overwrite guards. Prototype geometry only; not finished assets.

## Run from repo root (Windows PowerShell)
    py -m pip install -r unreal/Tools/Art/GreyhavenOpeningKit/requirements.txt
    py unreal/Tools/Art/GreyhavenOpeningKit/generate_surfaces.py --out ../AOE_Greyhaven_Staging/SourceTextures --size 1024
    blender --background --factory-startup --python-exit-code 1 --python unreal/Tools/Art/GreyhavenOpeningKit/generate_props.py -- --out ../AOE_Greyhaven_Staging/Props
    blender --background ../AOE_Greyhaven_Staging/Props/greyhaven_opening_props.blend --python-exit-code 1 --python unreal/Tools/Art/GreyhavenOpeningKit/mesh_audit_export.py -- --out ../AOE_Greyhaven_Staging/Audit

Use actual installed Blender executable path if not on PATH. No automatic Unreal import, no bulk setup rerun. Choose empty output dirs. Inspect maps, especially repeat seams (scorch should be treated as local patch), UVs, silhouettes, pivot and material assignments before import. Generated AO is white, not baked occlusion. Default 1024 produces 11 material sets, 44 maps. Import BaseColor as sRGB, ORM and Height linear, NormalGL verify green flip and compression. PBR textures are procedural foundations and require art review.

Read unreal/Docs/GreyhavenOpeningArtKit.md. Do not replace existing high-quality assets just because a prototype is supplied. The active project is unreal/AshesOfEternity.uproject.
