"""Independently validate committed Greyhaven glTF binaries and native placement manifest."""
import argparse,json,math,struct,hashlib
from pathlib import Path

def inspect_glb(path, expected_materials):
    d=path.read_bytes()
    magic,version,total=struct.unpack_from("<III",d)
    assert magic==0x46546c67 and version==2 and total==len(d),path
    size,typ=struct.unpack_from("<II",d,12)
    assert typ==0x4e4f534a
    j=json.loads(d[20:20+size].decode())
    bn,bt=struct.unpack_from("<II",d,20+size)
    assert bt==0x004e4942
    raw=memoryview(d)[28+size:28+size+bn]
    assert len(raw)==bn
    for b in j["bufferViews"]:
        assert b.get("buffer",0)==0
        assert b.get("byteOffset",0)+b["byteLength"]<=len(raw)
    mats=j.get("materials",[])
    assert mats, f"{path}: no named materials"
    for m in mats:
        assert m["name"] in expected_materials,(path,m["name"])
    a=j["accessors"]
    tri=vcount=surfaces=0
    widths={5121:1,5123:2,5125:4}
    for mesh in j["meshes"]:
        for prim in mesh["primitives"]:
            surfaces+=1
            assert prim.get("mode",4)==4
            assert 0<=prim["material"]<len(mats)
            att=prim["attributes"]
            assert {"POSITION","NORMAL","TEXCOORD_0","TANGENT","COLOR_0"}<=set(att),(path,att)
            v=a[att["POSITION"]]["count"]
            assert v>0 and all(a[ai]["count"]==v for ai in att.values())
            idx=a[prim["indices"]]
            assert idx["componentType"] in widths and idx["type"]=="SCALAR"
            width=widths[idx["componentType"]]; view=j["bufferViews"][idx["bufferView"]]
            begin=view.get("byteOffset",0)+idx.get("byteOffset",0)
            end=begin+idx["count"]*width
            assert end<=view.get("byteOffset",0)+view["byteLength"]
            f={1:"B",2:"H",4:"I"}[width]
            indexes=struct.iter_unpack("<"+f,raw[begin:end])
            assert all(i<v for i, in indexes),f"{path}: bad primitive index"
            assert idx["count"]%3==0
            tri+=idx["count"]//3
            vcount+=v
    return {"bytes":len(d),"triangles":tri,"vertices_with_surface_splits":vcount,
            "surfaces":surfaces,"materials":len(mats),"sha256":hashlib.sha256(d).hexdigest()}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    args=p.parse_args(); D=args.directory
    manifest=json.loads((D/"greyhaven.json").read_text())
    assert manifest["schema"]==2
    assert manifest["bounds"]==[-42,-50,42,44]
    centers=manifest["centers"]
    def dist(x,z,r):return math.hypot(max(abs(x-r["x"])-r["w"]/2,0),max(abs(z-r["z"])-r["d"]/2,0))
    for r in manifest["solid"]+manifest["occupation_solids"]+manifest["liberated_solids"]:
        assert all(dist(x,z,r)>=5.999 for x,z in centers),r
        assert all(dist(x,z,r)>=5.299 for x,z in manifest.get("group_centers", [])),r
        for k,(x,_,z) in {**manifest["hub_points"],**manifest.get("review_points",{})}.items():
            assert dist(x,z,r)>.5,(k,r)
    actual={f.stem for f in D.glob("*.glb")}
    legacy=set(manifest["assets"])
    architecture=manifest.get("town_r7_architecture",{})
    mapping=architecture.get("asset_variants",{})
    variants=set(mapping.values())
    assert set(mapping)<=legacy and len(variants)==len(mapping) and not variants.intersection(legacy)
    assert actual==legacy|variants,(actual,legacy,variants)
    # Keep the original binary checks for every asset; additionally audit all
    # explicitly declared variants rather than treating them as undocumented.
    all_rows={f.stem:inspect_glb(f,manifest["material"]) for f in sorted(D.glob("*.glb"))}
    rows={name:r for name,r in all_rows.items() if name in legacy}
    variant_rows={name:r for name,r in all_rows.items() if name in variants}
    for original,variant in mapping.items():
        assert rows[original]["sha256"]==architecture["source"][original]["source_sha256"]
        assert variant_rows[variant]["sha256"]==architecture["source"][original]["active_sha256"]
    scatter=manifest["scatter"]
    assert manifest["scatter_count"]==len(scatter)
    for name,x,z,size,yaw in scatter:
        assert -42<=x<=42 and -50<=z<=44 and size>0 and math.isfinite(yaw)
    static=sum(r["triangles"] for name,r in rows.items() if name not in {"occupation","liberated",*manifest.get("foliage_kits",["foliage"])})
    print(json.dumps({"status":"PASS","asset_files":len(rows),"static_triangles":static,
        "glb_total_bytes":sum(r["bytes"] for r in rows.values()),"scatter_instances":len(scatter),
        "all_centers_clear_radius_m":6.0,"assets":rows,
        "declared_variant_files":len(variant_rows),"variant_assets":variant_rows},indent=2))
if __name__=="__main__":main()
