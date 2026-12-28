"""Extract real modular garment meshes from generated source .blend. Each keeps the exact shared rig, skin weights and PBR UV.
blender -b vessel_source.blend -t 2 --python tools/hero_r7/extract_slots.py -- slots_source.json OUTPUT_DIR SLOT ...
These are production source assets, not yet auto-equipped by the single-surface runtime Body cache.
"""
import bpy,bmesh,json,sys
from pathlib import Path
manifest,out,*slots=sys.argv[sys.argv.index('--')+1:];m=json.load(open(manifest));out=Path(out);out.mkdir(parents=True,exist_ok=True); scene=bpy.context.scene
original=next(o for o in scene.objects if o.type=='MESH' and o.data.attributes.get('aeg_slot'));rig=next(o for o in scene.objects if o.type=='ARMATURE')
for slot in slots or list(m['slots']):
    x=m['slots'][slot]['id'];ob=original.copy();ob.data=original.data.copy();scene.collection.objects.link(ob);ob.name='Vessel_'+slot
    bm=bmesh.new();bm.from_mesh(ob.data);a=bm.faces.layers.int.get('aeg_slot');bmesh.ops.delete(bm,geom=[f for f in bm.faces if f[a]!=x],context='FACES_ONLY');bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');bm.to_mesh(ob.data);bm.free()
    bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);rig.select_set(True);bpy.context.view_layer.objects.active=ob
    assert len(ob.data.polygons)>0 and all(v.groups for v in ob.data.vertices)
    tri=ob.modifiers.new('Runtime triangulation','TRIANGULATE');ob.modifiers.move(len(ob.modifiers)-1,0);bpy.ops.object.modifier_apply(modifier=tri.name);ob.data.calc_tangents(uvmap='UVMap')
    bpy.ops.export_scene.gltf(filepath=str(out/('Vessel_'+slot+'.glb')),export_format='GLB',use_selection=True,export_animations=False,export_skins=True,export_tangents=True,export_all_influences=False)
    print(slot,len(ob.data.vertices),len(ob.data.polygons));bpy.data.objects.remove(ob,do_unlink=True)
