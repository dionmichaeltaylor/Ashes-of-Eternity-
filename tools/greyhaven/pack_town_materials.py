"""Pack owner-reviewed 1K custom variants from verified Poly Haven CC0 maps.
RGB/linear channels are explicit. Only selected material slots are upgraded;
original authored GLB mesh, UVs and vertex colours remain untouched.
"""
from pathlib import Path
import argparse,json,hashlib,shutil
from PIL import Image

def digest(p):return {'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def run(source,out):
 root=source/'runtime_1k';out.mkdir(exist_ok=True,parents=True)
 variant=root/'Rain_Worn_Cobblestone';a=Image.open(variant/'albedo.jpg').convert('RGBA');r=Image.open(variant/'roughness.png').convert('L').resize(a.size);a.putalpha(r);a.save(out/'Cobblestone_AR.webp',lossless=True,method=4,quality=100)
 Image.open(variant/'normal_gl.png').convert('RGB').save(out/'Cobblestone_N.webp',lossless=True,method=4,quality=100)
 selected={'GH_Stone':('Lichen_Grey_Stone','LichenStone',.75,.55),'GH_Slate':('Weathered_Slate','WeatheredSlate',.42,.48),'GH_Board':('Greyhaven_Oak','GreyhavenOak',.9,.5)}
 for _,(name,stem,_,_) in selected.items():
  src=root/name
  shutil.copyfile(src/'albedo.jpg',out/(stem+'_A.jpg'))
  Image.open(src/'normal_gl.png').convert('RGB').save(out/(stem+'_N.webp'),lossless=True,method=4,quality=100)
  Image.open(src/'orm.png').convert('RGB').save(out/(stem+'_ORM.webp'),lossless=True,method=4,quality=100)
 manifest=json.loads((source/'MANIFEST.json').read_text());provenance=json.loads((source/'SOURCE_PROVENANCE.json').read_text())
 base=out/'COBBLESTONE_PROVENANCE.json'
 if base.exists():
  meta=json.loads(base.read_text());meta['base_runtime_maps_before_custom_variant']=meta.pop('runtime_maps',meta.get('base_runtime_maps_before_custom_variant',{}));meta['runtime_transform']='Original verified source, superseded by owner-reviewed custom Rain_Worn_Cobblestone. See CUSTOM_MATERIAL_PROVENANCE.json for actual runtime hashes.';base.write_text(json.dumps(meta,indent=2)+'\n')
 (out/'CUSTOM_MATERIAL_PROVENANCE.json').write_text(json.dumps({'license':'CC0 source scans, user-approved authored variants','source_provenance':provenance,'variant_manifest':manifest,'selected_slots':selected,'runtime_maps':{p.name:digest(p) for p in out.iterdir() if p.suffix in ['.jpg','.webp']}},indent=2)+'\n')
 print('TOWN MATERIAL PACK: 2 paved setts maps + 9 selected structure maps, all 1K; source hashes and runtime hashes recorded')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.source,a.out)
