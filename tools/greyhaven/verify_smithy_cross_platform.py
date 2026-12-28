"""Strict source geometry and deterministic cross-platform R9.1 reproduction gate.

Two tiny eave quads with first-edge tangents parallel to UV V had a near-zero
bitangent sign. The smithy-only generator now deterministically preserves the
approved asset's reference W. Committed runtime GLB remains byte-identical.
On NumPy 1.26.4 versus 2.3.5, measured new-slate max normal angle was
0.0002793524 deg, max normal Euclidean delta 4.875664e-6 and position delta
1.907349e-6 m. Require <=0.001 deg and <=5 micrometers (new geometry only);
inherited nonroof source attributes/indices, topology, material/node records,
color, and all tangent handedness remain exact. No rendering or asset changes.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import refine_tavern_roof_r7 as mesh

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def run(root, rebuilt):
    source=root/'smithy.glb'
    committed=root/'cohesion_r91/smithy_roof_r91.glb'
    qa=json.loads((root/'cohesion_r91/smithy_roof_r91.qa.json').read_text())
    assert sha(source)==qa['source_sha256']
    assert sha(committed)==qa['candidate_sha256']=='1296ce4297c79566c699d2cfb662b5146fe9d351c7b373233ee362cc749412ef'
    old,o=mesh.load(source); a,ar=mesh.load(committed); b,br=mesh.load(rebuilt)
    assert a['materials']==b['materials'] and a['nodes']==b['nodes'] and a['scenes']==b['scenes']
    assert len(a['meshes'])==len(b['meshes'])==len(old['meshes'])==1
    oldps=old['meshes'][0]['primitives']; aps=a['meshes'][0]['primitives']; bps=b['meshes'][0]['primitives']
    roof=next(i for i,p in enumerate(oldps) if old['materials'][p['material']]['name']=='GH_Shake')
    assert len(aps)==len(bps)==len(oldps)+1
    inherited=0; max_pos=max_uv=max_normal=max_tangent=max_normal_delta=max_tangent_delta=max_unit_error=0.0
    for i,(p,q) in enumerate(zip(aps,bps)):
        assert p['material']==q['material'] and set(p['attributes'])==set(q['attributes'])
        ix=mesh.accessor(a,ar,p['indices'])
        assert np.array_equal(ix,mesh.accessor(b,br,q['indices']))
        if i<len(oldps) and i!=roof:
            r=oldps[i]
            assert p['material']==r['material'] and set(p['attributes'])==set(r['attributes'])
            assert np.array_equal(ix,mesh.accessor(old,o,r['indices']))
            inherited+=1
        for k in p['attributes']:
            v=mesh.accessor(a,ar,p['attributes'][k]);w=mesh.accessor(b,br,q['attributes'][k])
            assert v.shape==w.shape and np.isfinite(v).all() and np.isfinite(w).all()
            if i<len(oldps) and i!=roof:
                original=mesh.accessor(old,o,oldps[i]['attributes'][k])
                assert np.array_equal(v,original) and np.array_equal(w,original),(i,k)
            if k=='COLOR_0':assert np.array_equal(v,w)
            elif k in ('POSITION','TEXCOORD_0'):
                d=float(np.max(np.abs(v.astype(np.float64)-w.astype(np.float64))))
                if k=='POSITION':max_pos=max(max_pos,d)
                else:max_uv=max(max_uv,d)
                assert d<=5e-6,(i,k,d)
            elif k in ('NORMAL','TANGENT'):
                v3=v[:,:3].astype(np.float64);w3=w[:,:3].astype(np.float64)
                vm=np.linalg.norm(v3,axis=1);wm=np.linalg.norm(w3,axis=1)
                unit=max(float(np.max(np.abs(vm-1))),float(np.max(np.abs(wm-1))))
                assert unit<=2e-4,(i,k,unit)
                max_unit_error=max(max_unit_error,unit)
                c=np.sum(v3*w3,axis=1)/(vm*wm)
                deg=float(np.degrees(np.arccos(np.clip(c,-1,1))).max())
                delta=float(np.max(np.linalg.norm(v3-w3,axis=1)))
                assert deg<=.001,(i,k,deg)
                if k=='NORMAL':max_normal=max(max_normal,deg);max_normal_delta=max(max_normal_delta,delta)
                else:
                    max_tangent=max(max_tangent,deg);max_tangent_delta=max(max_tangent_delta,delta)
                    assert np.all(np.abs(v[:,3])==1) and np.array_equal(v[:,3],w[:,3]),(i,'handedness')
            else:assert np.array_equal(v,w),(i,k)
        if i in (roof,len(aps)-1):
            for j,data in ((a,ar),(b,br)):
                prim=j['meshes'][0]['primitives'][i]
                pos=mesh.accessor(j,data,prim['attributes']['POSITION']).astype(np.float64)
                tri=mesh.accessor(j,data,prim['indices']).reshape(-1,3)
                pts=pos[tri];area=np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)/2
                assert np.min(area)>1e-10
    assert inherited==12
    print(json.dumps({'status':'PASS','committed_glb_sha256':sha(committed),'rebuilt_glb_sha256':sha(rebuilt),'inherited_nonroof_primitives_exact':inherited,'position_max_delta_m':max_pos,'uv_max_delta':max_uv,'normal_max_angle_deg':max_normal,'normal_max_vector_delta':max_normal_delta,'tangent_max_angle_deg':max_tangent,'tangent_max_vector_delta':max_tangent_delta,'normal_tangent_max_unit_error':max_unit_error,'tangent_handedness_exact':True,'all_material_node_index_records_exact':True},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('rebuilt',type=Path);a=p.parse_args();run(a.root,a.rebuilt)
