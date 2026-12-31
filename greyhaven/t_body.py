from studio import *;from body import *
bpy.ops.wm.read_factory_settings(use_empty=True)
B=Body(HERO);print({n:tuple(np.round(B.j(n),2)) for n in BN if 'finger' not in n})
m=mat('sk',(.3,.2,.15),(.42,.28,.2),.5,4,.1,0,edge=0)
P={'upperarm01.L':euler(y=28),'upperarm01.R':euler(y=-28)}
v=skin(B,B.V,B.W,bones(B,P));u,i=np.unique(B.body,return_inverse=True);i=i.reshape(-1,4)
for k,a in enumerate((0,90,180)):obj('b%d'%k,v[u]@euler(z=a).T+np.array([(k-1)*1.1,0,0]),i,m)
studio(1400,900,3.2,spp=12,out='body.png')
