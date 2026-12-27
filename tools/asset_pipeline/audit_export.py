"""Blender static mesh audit/export. Reports raw source meshes; no silent repairs."""
import bpy,bmesh,sys,argparse,json
from pathlib import Path
def main():
    p=argparse.ArgumentParser(); p.add_argument("--out",type=Path,required=True)
    p.add_argument("--max-tris",type=int,default=20000)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    a.out.mkdir(parents=True,exist_ok=True)
    report=[]
    for o in sorted(bpy.context.scene.objects,key=lambda o:o.name):
        if o.type!="MESH": continue
        m=o.data; m.calc_loop_triangles()
        bm=bmesh.new(); bm.from_mesh(m)
        nonmanifold=sum(not e.is_manifold for e in bm.edges)
        degenerates=sum(f.calc_area()<1e-10 for f in bm.faces)
        bm.free()
        uv=bool(m.uv_layers.active)
        skinned=bool(o.find_armature()) or any(x.type=="ARMATURE" for x in o.modifiers)
        flags=[]
        if not uv: flags.append("missing UV")
        if degenerates: flags.append("degenerate faces")
        if nonmanifold: flags.append("nonmanifold edges; inspect intended open surfaces")
        if len(m.loop_triangles)>a.max_tris: flags.append("over provisional static budget")
        if skinned: flags.append("skeletal asset requires separate pipeline")
        if o.modifiers: flags.append("unapplied modifiers; source audit only")
        if any(abs(v-1)>1e-4 for v in o.scale): flags.append("nonunit scale")
        row={"name":o.name,"triangles":len(m.loop_triangles),"vertices":len(m.vertices),"material_slots":len(o.material_slots),"uv":uv,"nonmanifold_edges":nonmanifold,"degenerate_faces":degenerates,"dimensions_m":list(o.dimensions),"flags":flags,"exported":False}
        if not flags:
            bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active=o
            path=a.out/(o.name+".fbx")
            bpy.ops.export_scene.fbx(filepath=str(path.resolve()),use_selection=True,object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,add_leaf_bones=False)
            row["exported"]=True
        report.append(row)
    (a.out/"audit.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    if any(r["flags"] for r in report): raise RuntimeError("Audit flags present; inspect audit.json before import")
if __name__=="__main__": main()
