"""Exact review inventory, dense/central compatibility and preserved baseline street routing."""
import argparse, hashlib, json
from pathlib import Path
from validate_glbs import inspect_glb
from PIL import Image
import numpy as np

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main(root):
    manifest=json.loads((root/'greyhaven.json').read_text())
    dense=root/'dense_r8'
    layout=json.loads((dense/'dense_street.json').read_text())
    qa=json.loads((dense/'ROWHOUSE_ART_QA.json').read_text())
    assert len(qa)==5 and len(layout['new_solids'])==6
    assert {p.name for p in dense.glob('*.glb')}=={q['result'] for q in qa.values()}
    records={}
    for k,q in qa.items():
        assert sha(root/q['source'])==q['source_sha256']
        result=inspect_glb(dense/q['result'],manifest['material'])
        assert result['sha256']==q['sha256'] and result['surfaces']==q['result_surfaces']
        old=inspect_glb(root/q['source'],manifest['material'])
        assert result['triangles']==old['triangles']+q['added_triangles']
        records[k]=result
    reserved=layout['reserved_central_garden']
    garden=json.loads((root/'lived_in/central_garden.json').read_text())
    assert [reserved['x'],reserved['z']]==garden['at'] and [reserved['w'],reserved['d']]==garden['size']
    assert sha(root/layout['contact_mask'])==layout['mask_sha256']
    a=np.array(Image.open(root/'town_r4/TownStreetMask.png')); b=np.array(Image.open(root/layout['contact_mask']))
    assert np.array_equal(a[:,:,:2],b[:,:,:2]) and np.any(b[:,:,2]!=0)
    assert layout['expected_occupied']==111 and layout['expected_liberated']==106
    r9=root/'cohesion_r9'
    cohesive=json.loads((r9/'town_cohesion.json').read_text())
    qa9=json.loads((r9/'COHESION_ART_QA.json').read_text())
    assert len(cohesive['new_homes'])==8 and len(cohesive['new_props'])==1 and len(cohesive['new_solids'])==9
    assert cohesive['qa']['occupied']['when_central_garden_merged']==121 and cohesive['qa']['liberated']['when_central_garden_merged']==116
    assert cohesive['qa']['occupied']['preserved_traversable_centerline_cells']==555 and cohesive['qa']['liberated']['preserved_traversable_centerline_cells']==572
    assert sha(root/cohesive['contact_mask'])==cohesive['mask_sha256']
    assert np.array_equal(a[:,:,:2],np.array(Image.open(root/cohesive['contact_mask']))[:,:,:2])
    for k,q in qa9.items():
        assert sha(root/q['source'])==q['source_sha256']
        new=inspect_glb(r9/q['candidate'],manifest['material'])
        assert new['sha256']==q['sha256'] and new['triangles']==q['new_triangles'] and new['surfaces']==q['new_surfaces']
    assert sha(r9/'Greyhaven_Arched_Door_LO.glb')==json.loads((r9/'BAKED_DOOR_QA.json').read_text())['asset']['sha256']
    assert sha(r9/'Greyhaven_Mullioned_Window_1K.glb')==json.loads((r9/'Greyhaven_Mullioned_Window_1K.qa.json').read_text())['result_sha256']
    r91=root/'cohesion_r91'
    smith=json.loads((r91/'smithy_roof_r91.qa.json').read_text())
    old_smith=inspect_glb(root/'smithy.glb',manifest['material'])
    new_smith=inspect_glb(r91/'smithy_roof_r91.glb',manifest['material'])
    assert old_smith['sha256']==smith['source_sha256'] and new_smith['sha256']==smith['candidate_sha256']
    assert old_smith['triangles']==14494 and new_smith['triangles']==14124 and smith['source_triangle_delta']==-370
    assert smith['nonroof_primitives_exact'] and smith['roof_geometry']['slates']==130
    print(json.dumps({'status':'PASS','dense_exact_asset_inventory':records,'dense_added_colliders':6,'cohesion_added_colliders':9,'central_added_colliders':1,'expected_combined_occupied':121,'expected_combined_liberated':116,'r9_exact_art_variants':len(qa9),'r91_smithy_source_triangle_delta':-370,'street_rg_exact':True,'actual_reserved_garden_matches':True},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root)
