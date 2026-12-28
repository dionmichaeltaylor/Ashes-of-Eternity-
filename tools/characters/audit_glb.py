#!/usr/bin/env python3
"""Lightweight, dependency-free rig/geometry gate for native iPad GLB assets."""
from __future__ import annotations
import argparse
import json
import math
import struct
from pathlib import Path

BONES={"pelvis","spine_01","spine_02","spine_03","neck_01","head",
       "clavicle_l","clavicle_r","upperarm_l","upperarm_r",
       "lowerarm_l","lowerarm_r","hand_l","hand_r","thigh_l","thigh_r",
       "calf_l","calf_r","foot_l","foot_r"}
COMPONENTS={5120:("b",1),5121:("B",1),5122:("h",2),5123:("H",2),5125:("I",4),5126:("f",4)}
WIDTHS={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4,"MAT4":16}
class Invalid(Exception): pass
def require(x, label):
    if not x: raise Invalid(label)

def load(path: Path):
    with path.open("rb") as f:
        magic, version, length=struct.unpack("<4sII",f.read(12))
        require(magic==b"glTF" and version==2 and length==path.stat().st_size,"invalid GLB v2 header")
        n,t=struct.unpack("<I4s",f.read(8));require(t==b"JSON","missing JSON")
        j=json.loads(f.read(n))
        n,t=struct.unpack("<I4s",f.read(8));require(t==b"BIN\0","missing BIN")
        b=f.read(n);require(len(b)==n,"truncated BIN")
    return j,b

def accessor(j,b,i):
    a=j["accessors"][i]
    require("sparse" not in a,"sparse accessors unsupported by this gate")
    v=j["bufferViews"][a["bufferView"]];require(v["buffer"]==0,"expected embedded GLB buffer")
    c,n=COMPONENTS[a["componentType"]];w=WIDTHS[a["type"]]
    start=v.get("byteOffset",0)+a.get("byteOffset",0);stride=v.get("byteStride",n*w)
    end=start+(a["count"]-1)*stride+n*w
    require(end<=len(b) and end<=v.get("byteOffset",0)+v["byteLength"],"accessor out of range")
    fmt="<"+c*w
    for k in range(a["count"]):
        q=struct.unpack_from(fmt,b,start+k*stride)
        if a.get("normalized") and c!="f":
            divisor={5120:127,5121:255,5122:32767,5123:65535,5125:4294967295}[a["componentType"]]
            q=tuple(max(-1.,x/divisor) for x in q)
        yield q

def audit(path):
    j,b=load(path)
    skins=j.get("skins",[]);require(len(skins)==1,"native Body expects one skin")
    skin=skins[0];names=[j["nodes"][i].get("name","") for i in skin["joints"]]
    require(len(set(names))==len(names),"duplicate bone names")
    require(BONES<=set(names),"missing bones "+str(sorted(BONES-set(names))))
    if path.stem.lower().startswith("knight"):
        require({"robe_l","robe_r","robe_f","robe_b","cape_1","cape_2","cape_3"}<=set(names),"Knight clothing rig missing")
        require({f"shard_{i}" for i in range(10)}<=set(names),"Knight shard rig missing")
    primitives=[p for m in j["meshes"] for p in m["primitives"]]
    require(len(primitives)==1,"Body cache expects one textured mesh surface")
    p=primitives[0];a=p["attributes"]
    require(p.get("mode",4)==4,"not triangles")
    require({"POSITION","NORMAL","TEXCOORD_0","JOINTS_0","WEIGHTS_0"}<=a.keys(),"mesh data incomplete")
    if path.stem.lower().startswith("knight"):
        require({"TEXCOORD_1","COLOR_0"}<=a.keys(),"Knight shader UV2/color contract missing")
    positions=list(accessor(j,b,a["POSITION"]))
    normals=list(accessor(j,b,a["NORMAL"]))
    weights=list(accessor(j,b,a["WEIGHTS_0"]))
    joints=list(accessor(j,b,a["JOINTS_0"]))
    require(len(positions)==len(normals)==len(weights)==len(joints),"attribute length mismatch")
    require(all(all(math.isfinite(x) for x in q) for q in positions+normals+weights),"non-finite data")
    sums=[sum(q) for q in weights]
    require(all(0.98<=s<=1.02 for s in sums),"unnormalized or unskinned vertices")
    require(all(len(q)==4 and all(0<=i<len(names) for i in q) for q in joints),"invalid bone index")
    indices=[q[0] for q in accessor(j,b,p["indices"])]
    require(len(indices)%3==0 and all(0<=i<len(positions) for i in indices),"invalid triangle indices")
    height=max(q[1] for q in positions)-min(q[1] for q in positions)
    require(1.45<=height<=2.65,"character height outside native project units")
    return {"asset":path.name,"bytes":path.stat().st_size,"vertices":len(positions),"triangles":len(indices)//3,
            "bones":len(names),"height_m":round(height,4),"rest_bone_names":names,
            "images":len(j.get("images",[])),"weight_min":round(min(sums),5),"weight_max":round(max(sums),5),
            "mesh_surfaces":len(primitives),"result":"PASS structural audit (not final visual approval)"}

def main():
    p=argparse.ArgumentParser();p.add_argument("assets",type=Path,nargs="+");args=p.parse_args()
    failed=False
    for path in args.assets:
        try: print(json.dumps(audit(path),indent=2))
        except (Invalid,KeyError,ValueError,struct.error) as e:
            failed=True;print(json.dumps({"asset":str(path),"result":"FAIL","reason":str(e)},indent=2))
    return int(failed)
if __name__=="__main__":raise SystemExit(main())
