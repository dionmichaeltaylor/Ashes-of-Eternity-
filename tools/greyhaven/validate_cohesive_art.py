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
    print(json.dumps({'status':'PASS','dense_exact_asset_inventory':records,'dense_added_colliders':6,'central_added_colliders':1,'expected_combined_occupied':112,'expected_combined_liberated':107,'street_rg_exact':True,'actual_reserved_garden_matches':True},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root)
