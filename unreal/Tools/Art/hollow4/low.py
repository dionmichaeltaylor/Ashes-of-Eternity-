# The game's mesh: each part smoothed off the picture's own grid, then as few corners as keep its shape. Out: low.npz
import bpy,numpy as np,sys
D=np.load('parts.npz'); f=float(sys.argv[1]) if len(sys.argv)>1 else 1.; out=sys.argv[2] if len(sys.argv)>2 else 'low.npz'; bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; R={}
N=dict(armR=3600,armL=3600,legR=5200,legL=5200,skirtF=5200,skirtB=5200,trunk=12500,helm=17500,face=2800,crown=9500,shoulderL=5600,shoulderR=5400,cape0=5200,cape1=4200,cape2=4200,antler=4600,strings=1800,stripsF=3400,stripsB=3000,wlegR=2200,wlegL=2200,warmR=1500,warmL=1500,toesR=1100,handR=3600,handL=3600,cords=2200,toesL=1100,tatterL=500,tatterR=500,hipL=2600,hipR=2600)
for nm in D['names']:
    V,Q=D[nm+'_V'],D[nm+'_Q']; me=bpy.data.meshes.new(nm); me.vertices.add(len(V)); me.vertices.foreach_set('co',V[:,[0,1,2]].ravel()); n=len(Q); c=Q.shape[1]; me.loops.add(c*n); me.polygons.add(n); me.loops.foreach_set('vertex_index',Q.ravel().astype('i4')); me.polygons.foreach_set('loop_start',np.arange(n,dtype='i4')*c); me.update(calc_edges=True); o=bpy.data.objects.new(nm,me); S.collection.objects.link(o)
    s=o.modifiers.new('s','LAPLACIANSMOOTH' if 0 else 'SMOOTH'); s.factor=.5; s.iterations=3 if nm in('skirtF','skirtB') else 1 if nm in D['own'] else 4
    t=o.modifiers.new('t','TRIANGULATE'); d=o.modifiers.new('d','DECIMATE'); d.ratio=min(1,N[nm]*f/((c-2)*n)); d.use_collapse_triangulate=True
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); g=e.to_mesh(); v=np.zeros(len(g.vertices)*3,'f4'); g.vertices.foreach_get('co',v); t_=np.zeros(len(g.loops),'i4'); g.loops.foreach_get('vertex_index',t_); R[nm+'_V']=v.reshape(-1,3); R[nm+'_T']=t_.reshape(-1,3); print(nm,(c-2)*n,'->',len(t_)//3); e.to_mesh_clear(); bpy.data.objects.remove(o)
np.savez_compressed(out,names=D['names'],**R)
