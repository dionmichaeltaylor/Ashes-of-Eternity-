"""Run INSIDE the UE5.9 editor Python environment.
Set AOE_IMPORT_PLAN to an absolute plan path, AOE_IMPORT_RECEIPT to a new JSON
file outside Content; default dry-run. Set AOE_IMPORT_APPLY=YES for explicit apply.
Imports only to /Game/AOE_Staging/<unique batch>. No production replacement."""
import hashlib,json,os,re,traceback
from pathlib import Path
import unreal

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def main():
    plan=Path(os.environ["AOE_IMPORT_PLAN"]).resolve(strict=True)
    receipt=Path(os.environ["AOE_IMPORT_RECEIPT"]).resolve()
    apply=os.environ.get("AOE_IMPORT_APPLY")=="YES"
    content=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())).resolve()
    if receipt==content or content in receipt.parents or receipt.exists(): raise RuntimeError("Use a new receipt outside Content")
    data=json.loads(plan.read_text(encoding="utf-8"))
    batch=data["batch"]
    if data.get("version")!=2 or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",batch): raise RuntimeError("Invalid plan")
    dest="/Game/AOE_Staging/"+batch
    lib=unreal.EditorAssetLibrary
    entries=data["entries"]; seen=set()
    if not isinstance(entries,list) or not entries: raise RuntimeError("Empty plan")
    kinds={"color":".png","normal":".png","orm":".png","mask":".png","static_fbx":".fbx"}
    for x in entries:
        n=x["name"]; k=x["kind"]; p=Path(x["source"])
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",n) or n.lower() in seen: raise RuntimeError("Invalid or duplicate name")
        seen.add(n.lower())
        if k not in kinds or p.suffix.lower()!=kinds[k] or not p.is_absolute() or not p.is_file() or digest(p)!=x["sha256"]: raise RuntimeError("Invalid or changed source: "+str(p))
    if lib.does_directory_exist(dest) or any(lib.does_asset_exist(dest+"/"+x["name"]) for x in entries): raise RuntimeError("Batch already exists; choose a new staging batch. No overwrites.")
    result={"plan":str(plan),"destination":dest,"apply":apply,"entries":[],"status":"dry_run" if not apply else "in_progress"}
    receipt.parent.mkdir(parents=True,exist_ok=True)
    # Reserve a unique receipt before any import; subsequent writes record partial progress.
    with receipt.open("x",encoding="utf-8") as f: json.dump(result,f,indent=2)
    def save():
        receipt.write_text(json.dumps(result,indent=2),encoding="utf-8")
    if not apply:
        unreal.log("AOE staging dry-run passed: "+dest);return
    try:
        tools=unreal.AssetToolsHelpers.get_asset_tools()
        for x in entries:
            if digest(Path(x["source"]))!=x["sha256"]: raise RuntimeError("Source changed after preflight")
            task=unreal.AssetImportTask()
            task.set_editor_property("filename",x["source"])
            task.set_editor_property("destination_path",dest)
            task.set_editor_property("destination_name",x["name"])
            task.set_editor_property("automated",True)
            task.set_editor_property("replace_existing",False)
            task.set_editor_property("replace_existing_settings",False)
            task.set_editor_property("save",False)
            if x["kind"]=="static_fbx":
                options=unreal.FbxImportUI()
                options.set_editor_property("automated_import_should_detect_type",False)
                options.set_editor_property("mesh_type_to_import",unreal.FBXImportType.FBXIT_STATIC_MESH)
                options.set_editor_property("import_as_skeletal",False)
                options.set_editor_property("import_mesh",True)
                options.set_editor_property("import_materials",False)
                options.set_editor_property("import_textures",False)
                task.set_editor_property("options",options)
            tools.import_asset_tasks([task])
            paths=list(task.get_editor_property("imported_object_paths"))
            expected=dest+"/"+x["name"]+"."+x["name"]
            row={"name":x["name"],"paths":paths,"source_hash":x["sha256"],"validated":False}
            result["entries"].append(row);save()
            if paths!=[expected]: raise RuntimeError("Unexpected importer output; inspect staging manually: "+str(paths))
            asset=lib.load_asset(expected)
            if x["kind"]=="static_fbx":
                if not isinstance(asset,unreal.StaticMesh): raise RuntimeError("Not a static mesh")
            else:
                if not isinstance(asset,unreal.Texture2D): raise RuntimeError("Not a 2D texture")
                kind=x["kind"]
                if kind=="normal":
                    asset.set_editor_property("compression_settings",unreal.TextureCompressionSettings.TC_NORMALMAP)
                    asset.set_editor_property("srgb",False)
                    asset.set_editor_property("flip_green_channel",bool(x.get("flip_green",False)))
                elif kind in ("orm","mask"):
                    asset.set_editor_property("compression_settings",unreal.TextureCompressionSettings.TC_MASKS)
                    asset.set_editor_property("srgb",False)
                else: asset.set_editor_property("srgb",True)
            if not lib.save_loaded_asset(asset,only_if_is_dirty=False): raise RuntimeError("Could not save "+expected)
            row["validated"]=True;save()
        result["status"]="staged_not_approved";save()
    except Exception:
        result["status"]="failed_partial_staging_retained";result["error"]=traceback.format_exc();save();raise
    unreal.log("AOE staged import complete. Review materials, UVs, LODs, scale, visual quality and dependencies before promotion.")
if __name__=="__main__":main()
