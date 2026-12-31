import sys;from people import *
bpy.ops.wm.read_factory_settings(use_empty=True);M=mats();B,Q=hero(M);L=posed(Q,stand());mode=sys.argv[1]
if mode=='full':
    for k,a in enumerate((0,75,180)):place(L,X((k-1)*1.15,0,0,math.radians(a)))
    studio(1600,1000,3.3,(0,0,.97),spp=14,out='h_full.png')
elif mode=='face':
    place(L,X(0,0,0,math.radians(-22)));studio(1000,1000,.52,(0,0,1.72),spp=24,elev=2,out='h_face.png')
elif mode=='back':
    place(L,X(0,0,0,math.radians(200)));studio(1000,1200,2.05,(0,0,.98),spp=16,elev=27,out='h_back.png')

elif mode=='folk':
    k=int(sys.argv[2])
bpy.ops.wm.read_factory_settings(use_empty=True);M=mats()
if mode=='folk':
    for i,n in enumerate(('lord','widow','merchant','guard','farmer','monk')):
        B2,Q2=folk(M,n,i);place(posed(Q2,stand(arm=24,fore=10+8*(i%3),lean=1+i%3,curl=25,head=(5,8*(-1)**i))),X((i-2.5)*.95,0,0,math.radians((-15,20,160,-20,15,-10)[i])))
    studio(1700,650,5.7,(0,0,.95),spp=12,out='h_folk.png')
