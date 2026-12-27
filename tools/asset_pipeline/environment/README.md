# Environment production framework 1.0
Ashes of Eternity: premium grounded dark-fantasy environments, isometric gameplay, UE5.9. Greyhaven is the first benchmark, not a license to invent story geography. Use approved layouts and existing traversal/combat rules. The source scripts are prototypes, not finished environments.

## Run
From repository root, with numpy and Pillow installed:
    python tools/asset_pipeline/environment/surfaces.py --out AssetSource/Environment/Surfaces --size 1024
With Blender 4.x (verify installed version):
    blender --background --factory-startup --python-exit-code 1 --python tools/asset_pipeline/environment/masonry.py -- --out AssetSource/Environment/Masonry
The surface generator produces four tileable PBR starter sets: weathered ashlar, irregular cobble, compacted earth and aged wood. The Blender script generates three static architectural kit prototypes at meter scale. Neither is imported or validated in Unreal. Use parent audit_export.py to inspect static meshes; fix flags rather than bypassing them. Prototype surfaces lack scanned microdetail and unique authored wear; refine with artist-authored details and reference photography with documented licensing.

## Integration
Claude must locate the active UE5.9 project (review branch previously lacked .uproject). Build one representative existing Greyhaven street/market section at gameplay camera, using approved layout. Compare before/after in the same lighting and camera. Build reusable modular kit, trim sheets, material instances, decals, foliage and lighting; do not replace navigable layout or gameplay collision without approval. See ART_DIRECTION.md and environment_contract.json. Preserve original/license provenance and measure actual performance.
