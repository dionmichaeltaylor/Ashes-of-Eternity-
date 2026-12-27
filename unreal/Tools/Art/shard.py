"""One splinter of broken stone, a metre across, for the Earth school.   python3 shard.py        writes SourceArt/FX/SM_FxShard.fbx"""
import bpy, bmesh, os, numpy as np
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../SourceArt/FX/'); r = np.random.default_rng(21); bpy.ops.wm.read_factory_settings(use_empty=True)
b = bmesh.new(); P = r.normal(0, 1, (15, 3)); P = P/np.linalg.norm(P, axis=1, keepdims=True)*r.uniform(.34, .50, (15, 1))*[1, .82, .74]; [b.verts.new(p) for p in P]; bmesh.ops.convex_hull(b, input=list(b.verts)); [b.verts.remove(v) for v in [v for v in b.verts if not v.link_faces]]
bmesh.ops.bevel(b, geom=list(b.edges), offset=.022, segments=1, affect='EDGES', profile=.5); bmesh.ops.triangulate(b, faces=list(b.faces)); me = bpy.data.meshes.new('SM_FxShard'); b.to_mesh(me); me.uv_layers.new(name='UVMap'); u = me.uv_layers[0].data
for l in me.loops: v = me.vertices[l.vertex_index].co; u[l.index].uv = (v.x+v.z*.3, v.y+v.z*.6)
o = bpy.data.objects.new('SM_FxShard', me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(bpy.data.materials.new('M_FxChip')); [setattr(p, 'use_smooth', False) for p in me.polygons]
import convert; convert.fbx([o], OUT+'SM_FxShard.fbx'); print(len(me.polygons), 'triangles')
