"""Blender headless static equipment prototype generator.
Run with --factory-startup in a disposable scene. Units: meters.
"""
import bpy, math, sys, argparse
from pathlib import Path
from mathutils import Vector

def material(name,color,metal,rough):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    n=m.node_tree.nodes.get("Principled BSDF")
    n.inputs["Base Color"].default_value=(*color,1)
    n.inputs["Metallic"].default_value=metal; n.inputs["Roughness"].default_value=rough
    return m
def mesh(name,v,f,mat):
    m=bpy.data.meshes.new(name); m.from_pydata(v,[],f); m.update()
    o=bpy.data.objects.new(name,m); bpy.context.collection.objects.link(o); o.data.materials.append(mat)
    return o
def bevel(o,width,segments=3):
    b=o.modifiers.new("Manufactured edge","BEVEL"); b.width=width; b.segments=segments
    b.limit_method="ANGLE"; b.angle_limit=math.radians(25)
    w=o.modifiers.new("Weighted normals","WEIGHTED_NORMAL"); w.keep_sharp=True
def select(o):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active=o
def cube(name,loc,scale,mat,edge=.006):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name
    o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat); bevel(o,edge); return o
def cylinder(name,loc,r,depth,mat,axis="Z"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=depth,location=loc)
    o=bpy.context.object; o.name=name
    if axis=="Y": o.rotation_euler.x=math.pi/2
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    o.data.materials.append(mat); bevel(o,min(r*.18,.004)); return o
def blade(mat):
    # Diamond cross-section, tapered shoulder and point. Z along length.
    v=[]; f=[]
    for z,w,d in [(0,.044,.009),(.08,.042,.009),(.63,.025,.006),(.79,.006,.002)]:
        v.extend([(-w,0,z),(0,-d,z),(w,0,z),(0,d,z)])
    f.append((3,2,1,0))
    for k in range(3):
        for j in range(4): f.append((4*k+j,4*k+(j+1)%4,4*(k+1)+(j+1)%4,4*(k+1)+j))
    v.append((0,0,.83))
    for j in range(4): f.append((12+j,12+(j+1)%4,16))
    o=mesh("Sword_Blade",v,f,mat); bevel(o,.0012,2); return o
def shield(mat):
    # Faceted heater profile with a raised center ridge, closed thickness.
    outline=[(-.26,.29),(.26,.29),(.25,.04),(.17,-.18),(0,-.34),(-.17,-.18),(-.25,.04)]
    v=[(x,-.035+.05*abs(x)/.26,z) for x,z in outline]+[(x,.025,z) for x,z in outline]+[(0,-.065,.01),(0,.025,.01)]
    n=len(outline); f=[]
    for j in range(n):
        k=(j+1)%n
        f.extend([(j,k,2*n),(n+k,n+j,2*n+1),(k,j,n+j,n+k)])
    o=mesh("Shield_Plate",v,f,mat); bevel(o,.005); return o,outline
def finalize_group(objects,name,offset):
    # Apply modifiers per object, unwrap after bevels; join with separate materials.
    for o in objects:
        select(o)
        for mod in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects: o.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]; bpy.ops.object.join()
    o=bpy.context.object; o.name=name
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.025)
    bpy.ops.object.mode_set(mode="OBJECT")
    o.location+=Vector(offset)
    return o
def main():
    p=argparse.ArgumentParser(); p.add_argument("--out",required=True,type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    a.out.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    bpy.context.scene.unit_settings.system="METRIC"
    steel=material("ForgedSteel",(.28,.30,.33),1,.46)
    dark=material("DarkenedIron",(.10,.115,.13),1,.57)
    leather=material("WornLeather",(.16,.075,.038),0,.69)
    sword=[blade(steel),cube("Guard",(0,0,-.019),(.24,.035,.036),dark),cylinder("Grip",(0,0,-.095),.018,.13,leather),cylinder("Pommel",(0,0,-.176),.026,.035,dark)]
    for i in range(8): sword.append(cylinder("GripBand_%02d"%i,(0,0,-.15+i*.015),.019,.003,dark))
    finalize_group(sword,"SM_AOE_Forge_Sword_Prototype",(0,0,0))
    plate,outline=shield(dark); parts=[plate]
    for j,(x,z) in enumerate(outline):
        parts.append(cylinder("Rivet_%02d"%j,(x*.9,-.035+.05*abs(x)/.26-.009,z*.9),.010,.019,steel,"Y"))
    parts.append(cylinder("Boss",(0,-.075,.02),.063,.04,steel,"Y"))
    parts.extend([cube("RearGrip",(-.07,.057,0),(.025,.07,.18),leather),cube("RearStrap",(.09,.054,0),(.045,.055,.22),leather)])
    finalize_group(parts,"SM_AOE_Forge_Shield_Prototype",(.65,0,0))
    bpy.ops.wm.save_as_mainfile(filepath=str((a.out/"forge.blend").resolve()))
if __name__=="__main__": main()
