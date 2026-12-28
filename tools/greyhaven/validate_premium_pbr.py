"""Static R6 source/budget validation; runtime Godot tests verify imported dimensions and routing."""
import argparse,hashlib,json,re
from pathlib import Path

def run(root):
    out=root/'town_r6';j=json.loads((out/'PROVENANCE.json').read_text());m=json.loads((root/'greyhaven.json').read_text());assert j['license']=='CC0 1.0 Universal';assert j['source_resolution']==2048 and j['runtime_resolution']==1024
    assert len(j['maps'])==15 and len(j['materials'])==6
    for name,row in j['maps'].items():
        p=out/name;assert p.stat().st_size==row['bytes'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'];assert row['size']==[1024,1024]
        ini=(out/(name+'.import')).read_text();assert 'compress/mode=2' in ini and 'compress/high_quality=true' in ini and 'mipmaps/generate=true' in ini and 'path.astc=' in ini and 'path.bptc=' in ini
        assert ('compress/normal_map=1' in ini)==name.endswith('_N.webp')
    assert len({v['stem'] for v in m['town_r6']['material_slots'].values()})==3
    assert len(m['town_r4']['homes'])==12 and len(m['town_r5']['fortifications'])==41
    print('PREMIUM PBR STATIC PASS: all 15 runtime map SHA256, 15 mipped dual-format imports, 6 CC0 source records, 3 shared structural families.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args();run(a.root)
