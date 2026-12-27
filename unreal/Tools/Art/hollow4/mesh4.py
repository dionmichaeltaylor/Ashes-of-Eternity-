# Shared by the maps, the look and the export: the finished mesh in Blender, upright, in metres.
import bpy,numpy as np
K=2.265e-3
def place(V): return np.stack([(V[:,0]-505)*K,(V[:,1]-508)*K,(975-V[:,2])*K],1).astype('f4')
def make(M,name='SK_AshenHollow'):
    V,T,uv,N,vm=place(M['V']),M['T'].astype('i4').copy(),M['uv'],M['N']*np.array([1,1,-1],'f4'),None
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; f=np.cross(b-a,c-a); s=(f*N[T].sum(1)).sum(1)<0; T[s]=T[s][:,::-1]
    me=bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); n=len(T); me.loops.add(3*n); me.polygons.add(n); me.loops.foreach_set('vertex_index',T.ravel()); me.polygons.foreach_set('loop_start',np.arange(n,dtype='i4')*3); me.polygons.foreach_set('use_smooth',np.ones(n,bool))
    l=me.uv_layers.new(name='UVMap'); q=uv[T.ravel()].copy(); q[:,1]=1-q[:,1]; l.data.foreach_set('uv',q.ravel().astype('f4')); me.update(calc_edges=True); me.normals_split_custom_set_from_vertices(N); return me,T
