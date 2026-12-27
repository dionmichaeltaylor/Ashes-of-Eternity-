"""Blender source props, based on Kit 1.0. Run in a disposable factory scene."""
import bpy, math, sys, argparse
from pathlib import Path
def mat(name,rgb,rough=.75,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    return m
def bevel(o,w=.008,s=2):
    b=o.modifiers.new('Bevel','BEVEL');b.width=w;b.segments=s;b.limit_method='ANGLE';b.angle_limit=math.radians(28)
    wn=o.modifiers.new('WeightedNormals','WEIGHTED_NORMAL');wn.keep_sharp=True
def select(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def cube(name,loc,dim,m,be=.008):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);bevel(o,be);return o
def cyl(name,loc,r,d,m,axis='Z',v=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=loc);o=bpy.context.object;o.name=name
    if axis=='X':o.rotation_euler.y=math.pi/2
    if axis=='Y':o.rotation_euler.x=math.pi/2
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);o.data.materials.append(m);bevel(o,min(r*.15,.005));return o
def join(parts,name,offset):
    for o in parts:
        select(o)
        for mod in list(o.modifiers):bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join()
    o=bpy.context.object;o.name=name
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.02);bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.scene.cursor.location=(0,0,0);bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    o.location.x+=offset
    return o
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    a.out.mkdir(parents=True,exist_ok=True)
    dst=a.out/'greyhaven_opening_props.blend'
    if dst.exists():raise RuntimeError('Refusing to overwrite '+str(dst))
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.context.scene.unit_settings.system='METRIC'
    wood=mat('Wood',(.23,.14,.09),.76);iron=mat('Iron',(.16,.17,.18),.55,1);canvas=mat('Canvas',(.58,.52,.34),.86)
    parts=[cyl('BarrelBody',(0,0,.48),.32,.86,wood,'Z',24)]
    for z in (.17,.48,.79):parts.append(cyl('Hoop',(0,0,z),.335,.03,iron,'Z',24))
    join(parts,'SM_AOE_Barrel_Prototype',0)
    parts=[cube('CrateCore',(0,0,.26),(.62,.62,.52),wood,.01)]
    for sx in (-.27,.27):
        for sy in (-.27,.27):parts.append(cube('Edge',(sx,sy,.26),(.06,.06,.52),wood,.004))
    join(parts,'SM_AOE_Crate_Prototype',1.1)
    parts=[cube('Seat',(0,0,.46),(1.2,.32,.08),wood,.006),cube('Back',(0,-.13,.76),(1.2,.06,.55),wood,.006)]
    for sx in (-.48,.48):
        for sy in (-.11,.11):parts.append(cube('Leg',(sx,sy,.22),(.08,.08,.44),wood,.004))
    parts.append(cube('Brace',(0,0,.23),(1,.05,.05),iron,.003))
    join(parts,'SM_AOE_Bench_Prototype',2.7)
    parts=[]
    for sx in (-.7,.7):
        for sy in (-.5,.5):parts.append(cube('Post',(sx,sy,1),(.09,.09,2),wood,.005))
    parts.extend([cube('TopFrame',(0,0,2.02),(1.55,1.05,.08),wood,.005),cube('Counter',(0,0,1),(1.45,.95,.08),wood,.005),cube('Canopy',(0,0,2.24),(1.65,1.15,.06),canvas,.003)])
    join(parts,'SM_AOE_MarketStall_Prototype',4.5)
    parts=[cube('Bed',(0,0,.72),(1.55,.95,.12),wood,.006),cube('FrontRail',(0,.42,.98),(1.55,.08,.42),wood,.005),cube('BackRail',(0,-.42,.98),(1.55,.08,.42),wood,.005)]
    for sx in (-.7,.7):
        for sy in (-.58,.58):parts.append(cyl('Wheel',(sx,sy,.42),.34,.08,wood,'Y',22))
    parts.append(cube('Tongue',(1.2,0,.64),(1.2,.08,.08),wood,.004))
    for x in (-.7,.7):parts.append(cyl('Axle',(x,0,.42),.04,1.1,iron,'Y',16))
    join(parts,'SM_AOE_Cart_Prototype',7)
    parts=[cube('Post',(0,0,1.5),(.16,.16,3),wood,.006),cube('Board',(.35,0,2.2),(.85,.08,.42),wood,.006),cyl('Bracket',(0,0,2.2),.03,.22,iron,'X',16)]
    join(parts,'SM_AOE_Signpost_Prototype',9.5)
    parts=[cube('RailA',(0,0,.72),(2,.08,.08),wood,.004),cube('RailB',(0,0,1.1),(2,.08,.08),wood,.004)]
    for x in (-.9,0,.9):parts.append(cube('Picket',(x,0,.65),(.08,.08,1.3),wood,.004))
    join(parts,'SM_AOE_FenceSegment_Prototype',11.6)
    parts=[cube('Door',(0,0,1),(.95,.08,2),wood,.005)]
    for z in (.4,1,1.6):parts.append(cube('Brace',(0,.03,z),(.82,.02,.06),iron,.002))
    parts.append(cyl('Handle',(.34,-.06,1),.03,.10,iron,'Y',14))
    join(parts,'SM_AOE_Door_Prototype',13.8)
    bpy.ops.wm.save_as_mainfile(filepath=str(dst.resolve()))
if __name__=='__main__':main()
