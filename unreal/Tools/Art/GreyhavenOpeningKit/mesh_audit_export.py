"""Audit static source meshes and export individually at their origin."""
import bpy,bmesh,json,sys,argparse
from pathlib import Path
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--max-tris',type=int,default=25000)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    a.out.mkdir(parents=True,exist_ok=True)
    if any(a.out.iterdir()):raise RuntimeError('Choose an empty audit directory')
    report=[]
    for o in sorted(bpy.context.scene.objects,key=lambda ob:ob.name):
        if o.type!='MESH':continue
        m=o.data;m.calc_loop_triangles()
        bm=bmesh.new();bm.from_mesh(m)
        nonmanifold=sum(not e.is_manifold for e in bm.edges);degenerates=sum(f.calc_area()<1e-10 for f in bm.faces);bm.free()
        flags=[]
        if not m.uv_layers.active:flags.append('missing UV')
        if nonmanifold:flags.append('nonmanifold edges')
        if degenerates:flags.append('degenerate faces')
        if len(m.loop_triangles)>a.max_tris:flags.append('over provisional triangle budget')
        if o.find_armature() or o.modifiers:flags.append('unsupported rig or unapplied modifiers')
        if any(abs(v-1)>1e-4 for v in o.scale):flags.append('nonunit scale')
        row={'name':o.name,'triangles':len(m.loop_triangles),'vertices':len(m.vertices),'material_slots':len(o.material_slots),'flags':flags,'exported':False}
        if not flags:
            bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
            pos=o.location.copy()
            try:
                o.location=(0,0,0);bpy.context.view_layer.update()
                bpy.ops.export_scene.fbx(filepath=str((a.out/(o.name+'.fbx')).resolve()),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,add_leaf_bones=False)
                row['exported']=True
            finally:o.location=pos
        report.append(row)
    (a.out/'audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if not report or any(r['flags'] for r in report):raise RuntimeError('Audit flags or empty scene; review audit.json')
if __name__=='__main__':main()
