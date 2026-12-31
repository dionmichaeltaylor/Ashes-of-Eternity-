import sys;from kit import *;from oak import old_tree;from studio import studio
bpy.ops.wm.read_factory_settings(use_empty=True);setup_mats();batches()
old_tree(0,0,.75,seed=int(sys.argv[4]),leafn=int(sys.argv[1]))
K.core.add(((v:=grid_cube(4))[0]*np.array([4,4,.1])+np.array([0,0,.7]),v[1]))
for b in B.all:
    if sum(len(q) for q in b.v):b.build()
s=float(sys.argv[2]);studio(1000,1000,s,(0,0,float(sys.argv[3])),spp=12,elev=25,out='h_tree.png')
