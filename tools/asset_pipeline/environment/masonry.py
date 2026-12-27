"""Blender modular static kit prototypes, meters. No existing scene edits.
Run with --factory-startup and explicit --out.
"""
import bpy,math,sys,argparse,random
from pathlib import Path

def mat(name,rgb):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*rgb,1);p.inputs["Roughness"].default_value=.82
    return m
def select(o):
    bpy.ops.object.select_all(action="DESELECT");o.select_set(True);bpy.context.view_layer.objects.active=o
def block(name,loc,dim,m,edge=.018):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
    b=o.modifiers.new("Worn edge","BEVEL");b.width=edge;b.segments=2
    w=o.modifiers.new("Weighted normals","WEIGHTED_NORMAL");w.keep_sharp=True
    return o
def arch_piece(name,t0,t1,ri,ro,depth,cx,cz,m):
    v=[]
    for y in [-depth/2,depth/2]:
        for r,t in [(ri,t0),(ro,t0),(ro,t1),(ri,t1)]:
            v.append((cx+r*math.cos(t),y,cz+r*math.sin(t)))
    f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],f);mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);mesh.materials.append(m)
    b=o.modifiers.new("Stone edge","BEVEL");b.width=.008;b.segments=2
    return o
def finish(parts,name,origin,offset):
    for o in parts:
        select(o)
        for mod in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join();o=bpy.context.object;o.name=name
    bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT");bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.02);bpy.ops.object.mode_set(mode="OBJECT")
    # Explicit module pivot at floor center; move only for source-scene display.
    bpy.context.scene.cursor.location=origin;bpy.ops.object.origin_set(type="ORIGIN_CURSOR");o.location.x+=offset
    return o
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    a.out.mkdir(parents=True,exist_ok=True);bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False);bpy.context.scene.unit_settings.system="METRIC"
    rng=random.Random(41);stones=[mat("Ashlar_%d"%i,(.23+i*.025,.22+i*.022,.20+i*.02)) for i in range(4)]
    mortar=mat("Mortar",(.12,.115,.10));parts=[block("Core",(0,0,1.5),(1.98,.28,2.98),mortar,.005)]
    # 2 m x 3 m wall, staggered courses with bounded face protrusion.
    for row in range(10):
        widths=[.5,.5,.5,.5] if row%2==0 else [.25,.5,.5,.5,.25]
        left=-1
        for j,w in enumerate(widths):
            parts.append(block("Course_%02d_%02d"%(row,j),(left+w/2,-.145-rng.uniform(0,.018),.15+row*.3),(w-.015,.13,.285),rng.choice(stones),.012));left+=w
    finish(parts,"SM_AOE_Wall_2x3_Prototype",(0,0,0),0)
    parts=[]
    for side in [-1,1]:
        for row in range(6):
            parts.append(block("Pier_%d_%d"%(side,row),(side*.83,0,.15+row*.3),(.36,.42,.29),rng.choice(stones),.012))
    for i in range(11):
        t0=i*math.pi/11+.012;t1=(i+1)*math.pi/11-.012
        parts.append(arch_piece("Voussoir_%02d"%i,t0,t1,.65,1.01,.42,0,1.8,rng.choice(stones)))
    finish(parts,"SM_AOE_Arch_Prototype",(0,0,0),3)
    parts=[block("Base",(0,0,.10),(.65,.65,.20),stones[0]),block("Plinth",(0,0,.28),(.50,.50,.16),stones[1])]
    for i in range(7):parts.append(block("Shaft_%02d"%i,(0,0,.50+i*.30),(.38,.38,.295),rng.choice(stones),.018))
    parts.extend([block("Capital",(0,0,2.48),(.48,.48,.15),stones[1]),block("Cap",(0,0,2.65),(.65,.65,.18),stones[0])])
    finish(parts,"SM_AOE_Pillar_Prototype",(0,0,0),5)
    bpy.ops.wm.save_as_mainfile(filepath=str((a.out/"masonry.blend").resolve()))
if __name__=="__main__":main()
