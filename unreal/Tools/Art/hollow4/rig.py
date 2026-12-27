"""Bones for him where his own joints are, each part tied to them, and the eleven movements of the present Hollow carried over limb by limb: every limb points where it pointed, with his own lengths.
   python3 rig.py [mesh|moves|all]"""
import bpy,json,sys,os,math,glob; import numpy as np; from mathutils import Matrix,Vector,Quaternion
K=2.30/(975-47)*100  # centimetres to a point of the sheet: 2.30 m to the top of the crown, as the present one is built
U=lambda p: np.array([(p[0]-505)*K,(p[1]-508)*K,(975-p[2])*K],'f8')
SA='/home/claude/ashes-of-eternity-/unreal/SourceArt/Characters/'; OUT=SA+'AshenHollow4/'; os.makedirs(OUT+'Anims',exist_ok=True)
J=dict(root=((505,508,975),None),pelvis=((503,508,438),'root'),spine_01=((504,512,398),'pelvis'),spine_02=((505,518,360),'spine_01'),spine_03=((507,526,312),'spine_02'),neck_01=((516,524,215),'spine_03'),head=((528,492,172),'neck_01'),jaw=((545,430,176),'head'),
 clavicle_l=((545,524,232),'spine_03'),upperarm_l=((606,526,252),'clavicle_l'),lowerarm_l=((656,558,378),'upperarm_l'),hand_l=((702,484,506),'lowerarm_l'),clavicle_r=((462,524,232),'spine_03'),upperarm_r=((398,526,252),'clavicle_r'),lowerarm_r=((362,558,378),'upperarm_r'),hand_r=((323,484,506),'lowerarm_r'),
 cape_1=((505,600,262),'spine_03'),cape_2=((505,616,325),'cape_1'),thigh_l=((560,508,442),'pelvis'),calf_l=((630,424,664),'thigh_l'),foot_l=((645,548,922),'calf_l'),thigh_r=((452,508,442),'pelvis'),calf_r=((408,424,664),'thigh_r'),foot_r=((367,548,922),'calf_r'),
 robe_f=((505,430,440),'pelvis'),robe_b=((505,582,440),'pelvis'),robe_l=((606,508,440),'pelvis'),robe_r=((406,508,440),'pelvis'))
REST={n:U(p) for n,(p,_) in J.items()}; PAR={n:q for n,(_,q) in J.items()}; ORDER=list(J)
sm=lambda x: (lambda t:t*t*(3-2*t))(np.clip((x+1)/2,0,1))
def chain(P,js,names,hw):
    "Along a limb: each joint hands over to the next within so many points of it."
    js=[np.array(j,'f8') for j in js]; w=[np.ones(len(P))]
    for i,j in enumerate(js):
        a=js[i-1] if i else None; b=js[i+1] if i+1<len(js) else None; d=np.zeros(3)
        if a is not None: d+=(j-a)/np.linalg.norm(j-a)
        if b is not None: d+=(b-j)/np.linalg.norm(b-j)
        d/=np.linalg.norm(d); t=sm((P-j)@d/hw[i]); w=[q*(1-t) for q in w[:-1]]+[w[-1]*(1-t),w[-1]*t] if 0 else w[:-1]+[w[-1]*(1-t),w[-1]*t]
    return dict(zip(names,w))
def tie(P,part):
    x,y,z=P.T; W={n:np.zeros(len(P)) for n in ORDER}
    def put(d,k=1.):
        for n,w in d.items(): W[n]+=w*k
    p=lambda n:J[n][0]
    for part_,s in (('armL','l'),('armR','r'),('legL','l'),('legR','r')):
        m=(part==part_)|(part=='w'+part_)
        if part_[:3]=='arm': d=chain(P,[p('upperarm_'+s),p('lowerarm_'+s),p('hand_'+s)],['clavicle_'+s,'upperarm_'+s,'lowerarm_'+s,'hand_'+s],[24,20,13])
        else: d=chain(P,[p('thigh_'+s),p('calf_'+s),p('foot_'+s)],['pelvis','thigh_'+s,'calf_'+s,'foot_'+s],[30,24,16])
        put(d,m)
    cape=np.char.startswith(part.astype('U12'),'cape'); m=((part=='trunk')|(part=='antler')|(part=='cords')|(part=='strings')|cape)*1.; js=[p(n) for n in ('spine_01','spine_02','spine_03')]; d=chain(P,js,['pelvis','spine_01','spine_02','spine_03'],[20,18,24]); side=np.clip((np.abs(x-512)-68)/50,0,1)*sm((300-z)/45); hd=np.array([.12,-.68,-.72]); near=np.clip((92-np.abs(x-532))/26,0,1); tn=sm(((P-np.array([516,528,214.]))@hd)/26)*near; th=sm(((P-np.array([524,500,184.]))@hd)/17)*near
    top=d.pop('spine_03'); put(d,m); put({'spine_03':top*(1-tn)*(1-.62*side),'neck_01':top*tn*(1-th),'head':top*tn*th},m); L=x>512
    put({'clavicle_l':top*(1-tn)*.62*side*L,'clavicle_r':top*(1-tn)*.62*side*~L},m)
    for n,d in dict(toesR={'foot_r':1.},toesL={'foot_l':1.},handR={'hand_r':1.},handL={'hand_l':1.},crown={'head':1.},helm={'head':1.},face={'head':1.},shoulderL={'clavicle_l':.6,'spine_03':.4},shoulderR={'clavicle_r':.6,'spine_03':.4}).items(): put({k:np.full(len(P),v) for k,v in d.items()},(part==n)*1.)
    # What hangs loose of the cowl at his back sways behind him.
    sw=cape*np.clip((z-265)/70,0,1)*np.clip((y-540)/40,0,1)*.7; tt=np.clip((z-300)/70,0,1)
    for n in ORDER: W[n]*=(1-sw)
    put({'cape_1':1-tt,'cape_2':tt},sw)
    t=np.clip((z-275)/70,0,1); put({'spine_03':(1-t)*.5,'cape_1':(1-t)*.5+t*.4,'cape_2':t*.6},((part=='tatterL')|(part=='tatterR'))*1.)
    # Cloth leaves the hips and hangs from the four robe bones; before a thigh it goes a little with the thigh.
    r=sm((z-488)/44); u=np.clip((x-505)/(100+.26*np.clip(z-440,0,300)),-1.2,1.2); l=sm((u-.62)/.34); rr=sm((-u-.62)/.34); mid=1-l-rr
    for n,b in (('skirtF','robe_f'),('skirtB','robe_b'),('stripsF','robe_f'),('stripsB','robe_b')):
        m=(part==n)*1.; k=(.30 if n[-1]=='F' else .10)*r*np.clip((700-z)/160,0,1)*np.clip(np.abs(u)*2.2,0,1); put({'pelvis':1-r,b:r*mid-k*mid,'robe_l':(r-k)*l,'robe_r':(r-k)*rr,'thigh_l':k*(u>0),'thigh_r':k*(u<=0)},m)
    q=sm((y-566)/30)*.4
    for n,s in (('hipL','l'),('hipR','r')): put({'pelvis':1-r,'robe_'+s:r*(1-q)*.88,'robe_b':r*q,'thigh_'+s:r*(1-q)*.12},(part==n)*1.)
    A=np.stack([np.maximum(W[n],0) for n in ORDER],1); i=np.argsort(-A,1)[:,:4]; w=np.take_along_axis(A,i,1); w/=np.maximum(w.sum(1,keepdims=True),1e-9); return i,w
def scene(fps=30): bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.unit_settings.scale_length=.01; S.render.fps=fps; return S
def bones():
    a=bpy.data.armatures.new('Armature'); o=bpy.data.objects.new('Armature',a); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    for n in ORDER: b=a.edit_bones.new(n); b.head=REST[n]; b.tail=REST[n]+np.array([0,0,10.]); b.roll=0; b.parent=a.edit_bones[PAR[n]] if PAR[n] else None; b.use_connect=False
    bpy.ops.object.mode_set(mode='OBJECT'); return o
def fbx(objs,path,anim=False):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={'ARMATURE','MESH'},use_mesh_modifiers=False,mesh_smooth_type='OFF',use_tspace=True,add_leaf_bones=False,use_armature_deform_only=False,primary_bone_axis='Y',secondary_bone_axis='X',bake_anim=anim,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_force_startend_keying=True,bake_anim_simplify_factor=0.,colors_type='LINEAR',path_mode='STRIP',embed_textures=False,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y')
SLOT=['M_AshenHollow_Skin','M_AshenHollow_Bone','M_AshenHollow_Cloth']
def mesh(src='skin',name='SK_AshenHollow',arm=None):
    M=np.load(src+'_mesh.npz'); V,T,uv,Nm,pid,names=M['V'],M['T'].astype('i4').copy(),M['uv'],M['N']*np.array([1,1,-1],'f4'),M['pid'],[str(n) for n in M['names']]; vp=np.zeros(len(V),'i4'); [vp.__setitem__(T[:,i],pid) for i in range(3)]; part=np.array(names)[vp]; C=np.stack([(V[:,0]-505)*K,(V[:,1]-508)*K,(975-V[:,2])*K],1).astype('f4')
    a,b,c=C[T[:,0]],C[T[:,1]],C[T[:,2]]; s=(np.cross(b-a,c-a)*Nm[T].sum(1)).sum(1)<0; T[s]=T[s][:,::-1]; i,w=tie(V.astype('f8'),part)
    st=np.load(src+'_slots.npy'); me=bpy.data.meshes.new(name); me.vertices.add(len(C)); me.vertices.foreach_set('co',C.ravel()); n=len(T); me.loops.add(3*n); me.polygons.add(n); me.loops.foreach_set('vertex_index',T.ravel()); me.polygons.foreach_set('loop_start',np.arange(n,dtype='i4')*3)
    l=me.uv_layers.new(name='UVMap'); q=uv[T.ravel()].copy(); q[:,1]=1-q[:,1]; l.data.foreach_set('uv',q.ravel().astype('f4')); [me.materials.append(bpy.data.materials.new(m)) for m in SLOT]; me.polygons.foreach_set('material_index',st.astype('i4')); me.polygons.foreach_set('use_smooth',np.ones(n,bool)); me.update(calc_edges=True); me.normals_split_custom_set_from_vertices(Nm); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    g=[o.vertex_groups.new(name=n) for n in ORDER]
    for j in range(4):
        for b in np.unique(i[:,j]):
            m=np.nonzero((i[:,j]==b)&(w[:,j]>.004))[0]; r=np.round(w[m,j],3)
            for v in np.unique(r): g[b].add(m[r==v].tolist(),float(v),'ADD')
    if arm: o.parent=arm; o.modifiers.new('Armature','ARMATURE').object=arm
    return o
def turn(a,b): return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix(),'f8')
CHILD=dict(spine_01='spine_02',spine_02='spine_03',spine_03='neck_01',neck_01='head',clavicle_l='upperarm_l',upperarm_l='lowerarm_l',lowerarm_l='hand_l',clavicle_r='upperarm_r',upperarm_r='lowerarm_r',lowerarm_r='hand_r',thigh_l='calf_l',calf_l='foot_l',thigh_r='calf_r',calf_r='foot_r')
def moves():
    B=json.load(open('/tmp/dp/bones.json')); old={n:np.array(b['head'],'f8')*100 for n,b in B.items()}; A={n:np.eye(3) for n in ORDER}
    for n,c in CHILD.items(): A[n]=turn(REST[c]-REST[n],old[c]-old[n])
    for s in 'lr': A['hand_'+s]=A['lowerarm_'+s]
    A['spine_03']=turn(REST['neck_01']-REST['spine_03'],(old['neck_01']-old['spine_03'])*np.array([1,.62,1.]))   # he stands a little straighter than the old one, as the sheet has him
    leg=lambda R,s: np.linalg.norm(R['calf_'+s]-R['thigh_'+s])+np.linalg.norm(R['foot_'+s]-R['calf_'+s]); ratio=leg(REST,'l')/leg(old,'l'); print('legs longer by',round(ratio,2)); info={}
    scene(); bpy.ops.import_scene.fbx(filepath=SA+'AshenHollow/SK_AshenHollow.fbx'); a=next(o for o in bpy.data.objects if o.type=='ARMATURE'); R0={b.name:np.array(a.matrix_world.to_3x3().normalized()@b.matrix_local.to_3x3(),'f8') for b in a.data.bones}; H0={b.name:np.array(a.matrix_world@b.head_local) for b in a.data.bones}; u=100/np.linalg.norm(H0['head']-H0['pelvis'])*np.linalg.norm(old['head']-old['pelvis'])/100; old={n:(H0[n]*u if n in H0 else old[n]) for n in old}; [A.__setitem__(n,turn(REST[c]-REST[n],old[c]-old[n])) for n,c in CHILD.items()]; [A.__setitem__('hand_'+s,A['lowerarm_'+s]) for s in 'lr']; A['spine_03']=turn(REST['neck_01']-REST['spine_03'],(old['neck_01']-old['spine_03'])*np.array([1,.62,1.])); print('old file unit',round(u,3),'rest differs by',round(max(np.abs(H0[n]*u-old[n]).max() for n in H0 if n in old),3),'cm')
    for f in sorted(glob.glob(SA+'AshenHollow/Anims/*.fbx')):
        scene(); S=bpy.context.scene; bpy.ops.import_scene.fbx(filepath=f); a=next(o for o in bpy.data.objects if o.type=='ARMATURE'); r=[round(q) for q in a.animation_data.action.frame_range]; F=[]
        for t in range(r[0],r[1]+1):
            S.frame_set(t); mw=a.matrix_world; q={}; 
            for b in a.pose.bones: m=mw@b.matrix; q[b.name]=(np.array(m.to_translation())*u,np.array(m.to_3x3().normalized(),'f8')@R0[b.name].T)
            F.append(q)
        G=[]; pads=dict(foot_l=(8.4,None),foot_r=(8.4,None),calf_l=(8,None),calf_r=(8,None),hand_l=(5,None),hand_r=(5,None),head=(14,None),pelvis=(15,None),spine_03=(17,None),lowerarm_l=(5,None),lowerarm_r=(5,None))
        toe=lambda R,O,p,s: p['foot_'+s]+R['foot_'+s]@np.array([(2 if s=='l' else -2),-20.,-O['foot_'+s][2]+3])
        for q in F:
            R={n:q[n][1]@A[n] for n in ORDER}; tilt=math.degrees(math.acos(np.clip(q['pelvis'][1][2,2],-1,1))); up=1-float(sm(np.array((tilt-48)/14)))
            # Upright, he carries the mask where it can be seen, as the sheet has him; lying, nothing is changed.
            for n,g in dict(spine_01=4,spine_02=9,spine_03=15,neck_01=18,head=16,jaw=16,clavicle_l=15,clavicle_r=15,cape_1=15,cape_2=15).items(): t_=math.radians(-g*up); R[n]=np.array([[1,0,0],[0,math.cos(t_),-math.sin(t_)],[0,math.sin(t_),math.cos(t_)]])@R[n]
            # Cloth hangs down from the hips and does not lean with them.
            for n in ('robe_f','robe_b','robe_l','robe_r'):
                y_=R['pelvis']; a_=math.atan2(y_[1,0],y_[0,0]); hang=Matrix.Rotation(a_,3,'Z').to_quaternion(); own=Matrix(R[n].tolist()).to_quaternion(); R[n]=np.array(own.slerp(hang,.78*up).to_matrix(),'f8')
            P={'root':q['root'][0].copy()}; pv=q['pelvis'][0]; P['pelvis']=np.array([pv[0]*ratio,pv[1]*ratio,pv[2]*ratio])
            for n in ORDER[2:]: P[n]=P[PAR[n]]+R[PAR[n]]@(REST[n]-REST[PAR[n]])
            low=min([q[n][0][2]-p[0] for n,p in pads.items()]+[toe({k:v[1] for k,v in q.items()},old,{k:v[0] for k,v in q.items()},s)[2]-3 for s in 'lr']); ln=min([P[n][2]-(REST[n][2]-1 if n[:4]=='foot' else p[0]) for n,p in pads.items()]+[toe(R,REST,P,s)[2]-3 for s in 'lr']); d=low-ln; P={n:(p+np.array([0,0,d]) if n!='root' else p) for n,p in P.items()}; G.append((P,R))
        # The lift is evened out over time, so that no frame jumps.
        z=np.array([g[0]['pelvis'][2] for g in G]); zs=np.convolve(np.pad(z,2,mode='edge'),[.1,.2,.4,.2,.1],'valid'); [g[0].update({n:p+np.array([0,0,zs[i]-z[i]]) for n,p in g[0].items() if n!='root'}) for i,g in enumerate(G)]
        S=scene(); arm=bones(); arm.animation_data_create(); act=bpy.data.actions.new(os.path.basename(f)[:-4]); arm.animation_data.action=act; S.frame_start,S.frame_end=1,len(G); Rr={b.name:np.array(b.matrix_local.to_3x3(),'f8') for b in arm.data.bones}; last={}
        for t,(P,R) in enumerate(G):
            M={n:Matrix.Translation(Vector(P[n]))@Matrix((R[n]@Rr[n]).tolist()).to_4x4() for n in ORDER}
            for n in ORDER:
                b=arm.pose.bones[n]; b.rotation_mode='QUATERNION'; rest=arm.data.bones[n].matrix_local; pr=PAR[n]; loc=(rest.inverted()@M[n]) if not pr else ((arm.data.bones[pr].matrix_local.inverted()@rest).inverted()@(M[pr].inverted()@M[n])); v,qq,_=loc.decompose()
                if n in last and last[n].dot(qq)<0: qq.negate()
                last[n]=qq.copy(); b.location=v; b.rotation_quaternion=qq; b.keyframe_insert('location',frame=t+1); b.keyframe_insert('rotation_quaternion',frame=t+1)
        nm=os.path.basename(f); fbx([arm],OUT+'Anims/'+nm,True); foot=np.array([[g[0]['foot_l'],g[0]['foot_r']] for g in G]); of=np.array([[q['foot_l'][0],q['foot_r'][0]] for q in F]); info[nm]=dict(frames=len(G),travel_new=float(np.ptp(foot[:,:,1],0).mean()),travel_old=float(np.ptp(of[:,:,1],0).mean()),pelvis=[float(zs.min()),float(zs.max())]); print(nm,info[nm]); np.savez('move_'+nm[9:-4]+'.npz',**{n:np.stack([np.concatenate([g[0][n],g[1][n].ravel()]) for g in G]) for n in ORDER})
    json.dump(info,open('moves.json','w'),indent=1)
if __name__=='__main__':
    what=sys.argv[1] if len(sys.argv)>1 else 'all'
    if what in('mesh','all'): scene(); a=bones(); o=mesh(arm=a); fbx([a,o],OUT+'SK_AshenHollow.fbx'); print('mesh',len(o.data.vertices),'corners',len(o.data.polygons),'triangles')
    if what in('moves','all'): moves()
