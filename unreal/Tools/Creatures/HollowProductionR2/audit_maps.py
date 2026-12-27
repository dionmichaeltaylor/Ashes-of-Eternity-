"""Audit actual baked atlas file shape, ranges and packed-channel conventions.
Not a visual quality or rig validator."""
from pathlib import Path
import numpy as np
from PIL import Image
def audit(root,size):
    root=Path(root)
    result={"atlas_size":size,"maps":{},"warnings":[]}
    for part in ("Skin","Bone","Cloth"):
        for kind in ("BaseColor","Normal","ORM"):
            name=f"T_AshenHollow_{part}_{kind}.png"
            a=np.asarray(Image.open(root/name).convert("RGB"))
            if a.shape!=(size,size,3):raise ValueError(f"{name}: unexpected shape {a.shape}")
            row={"min":a.min((0,1)).tolist(),"max":a.max((0,1)).tolist(),"mean":a.mean((0,1)).round(2).tolist()}
            if kind=="ORM":
                if part=="Skin" and a[:,:,2].max()>0:raise ValueError("Skin B expected zero")
                if part=="Bone" and a[:,:,2].max()==0:raise ValueError("Bone eye mask missing")
                if part=="Cloth" and not (a[:,:,2].min()<128<a[:,:,2].max()):raise ValueError("Cloth opacity coverage invalid")
            if kind=="Normal" and a[:,:,2].mean()<120:result["warnings"].append(name+": inspect normal convention and padding")
            result["maps"][name]=row
    if not (root/"SK_AshenHollow.fbx").is_file():raise ValueError("FBX missing")
    result["warning"]="Includes padding pixels; inspect face, silhouette, UV and rig in engine. Bone ORM B is eyes and Cloth B is opacity, not metalness."
    return result
