"""Run inside Unreal. Read-only asset inventory + direct referencers for chosen scope.
Set AOE_INVENTORY_OUT to a new JSON file outside Content; optional AOE_INVENTORY_ROOT.
"""
import os,json
from pathlib import Path
import unreal
def main():
    out=Path(os.environ["AOE_INVENTORY_OUT"]).resolve()
    content=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())).resolve()
    if out==content or content in out.parents or out.exists(): raise RuntimeError("New report outside Content required")
    scope=os.environ.get("AOE_INVENTORY_ROOT","/Game")
    if not scope.startswith("/Game"): raise RuntimeError("Use a /Game package root")
    registry=unreal.AssetRegistryHelpers.get_asset_registry()
    registry.wait_for_completion()
    rows=[]
    opts=unreal.AssetRegistryDependencyOptions()
    opts.set_editor_property("include_hard_package_references",True)
    opts.set_editor_property("include_soft_package_references",True)
    for a in registry.get_assets_by_path(scope,recursive=True):
        pkg=str(a.package_name)
        rows.append({"package":pkg,"name":str(a.asset_name),"class":str(a.asset_class_path),"referencers":[str(x) for x in (registry.get_referencers(pkg,opts) or [])]})
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x",encoding="utf-8") as f:json.dump({"scope":scope,"assets":rows,"warning":"Registry only; dynamic loads and local unsaved changes may not be represented."},f,indent=2)
    unreal.log("AOE asset inventory: "+str(len(rows)))
if __name__=="__main__":main()
