"""Source-derived landmark: original CC0 curved canopy leaves and intact town stone/seating.
Reuses the exact existing licensed Poly Haven source, no random geometry. All props preserve
source triangle/UV/material data. Only one denser hero canopy is added.
"""
import argparse,json
from pathlib import Path
import extract_lived_in_props as props
from build_lived_in_botany import make_tree
def build(source,root):
 out=root/'lived_in'
 tree=make_tree(source,out,mature=True)
 props.SPECS=[
 ('GardenSeat','liberated','Back_TableA',{'GH_Timber'},([-7.68,-.025,-13.10],[-7.17,.5,-11.30])),
 ('CurbA','foliage','StoneA',None,None),('CurbC','foliage','StoneC',None,None)]
 curb=props.build(root,out/'central_garden_props.glb')
 r={'schema':1,'tree_source':'https://polyhaven.com/a/tree_small_02','license':'CC0 https://polyhaven.com/license','tree':tree,'props':curb}
 (out/'CENTRAL_GARDEN_QA.json').write_text(json.dumps(r,indent=2)+'\n')
 print(json.dumps(r,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('root',type=Path);a=p.parse_args();build(a.source,a.root)
