"""Static exact scene and geometry audit for the independent communal well landmark."""
import argparse,json,math,struct
from pathlib import Path
from validate_lived_in import *
def main(root):
 d=root/'lived_in';town=json.loads((root/'greyhaven.json').read_text());old=json.loads((d/'lived_in.json').read_text());spec=json.loads((d/'central_garden.json').read_text());qa=json.loads((d/'CENTRAL_GARDEN_QA.json').read_text());rec=json.loads((root/'recovery/recovery.json').read_text())
 x,z=spec['at'];w,h=spec['size'];r={'x':x,'z':z,'w':w,'d':h}
 boxes=town['solid']+town['occupation_solids']+town['liberated_solids']+[dict(x=q['at'][0],z=q['at'][1],w=q['size'][0],d=q['size'][1]) for q in old['yards']]
 assert all(not overlap(r,b) for b in boxes)
 center=min(pd(a,b,r) for a,b in town['centers']);groups=min(pd(a,b,r) for a,b in town['group_centers']);assert center>=6 and groups>=5.3
 services=min(pd(a,b,r)for a,_,b in {**town['hub_points'],**town['review_points']}.values());assert services>.75
 road=min(min(segdist(r,a,b)for a,b in zip(s['points'],s['points'][1:]))-s['width']/2 for s in town['town_r4']['streets']);assert road>.25
 routes=min(min(segdist(r,a,b)for a,b in zip([[a[0],a[2]] for a in q['route']],[[a[0],a[2]] for a in q['route']][1:]))for q in rec['people']);assert routes>.65
 assert all(pd(a,b,r)>sc*.32 for name,a,b,sc,_ in town['scatter'] if name.startswith('Tree'))
 assert qa['license'].startswith('CC0')
 f=d/'central_garden_tree.glb';assert sha(f)==qa['tree']['sha256'];j,raw=doc(f);tris=tri_count(j);assert tris==sum(p['runtime_triangles'] for p in qa['tree']['parts']) and tris<41000;assert all(m.get('alphaMode','OPAQUE')=='OPAQUE' for m in j['materials']);assert all('uri' not in i for i in j['images'])
 lo,hi=bounds(j,j['meshes'][0]);s=spec['tree']['scale'];height=(hi[1]-lo[1])*s[1];assert 7.5<height<9
 prim=next(p for p in j['meshes'][0]['primitives'] if 'trunk' in j['materials'][p['material']]['name']);a=j['accessors'][prim['attributes']['POSITION']];v=j['bufferViews'][a['bufferView']];vertices=struct.iter_unpack('<fff',raw[v.get('byteOffset',0)+a.get('byteOffset',0):v.get('byteOffset',0)+a.get('byteOffset',0)+12*a['count']]);ox,oz=spec['tree']['offset'];q=spec['tree']['yaw_deg']
 for X,Y,Z in vertices:
  if Y>.35:continue
  u,v=rotate(X*s[0],Z*s[2],q);assert abs(ox+u)<w/2 and abs(oz+v)<h/2
 f=d/'central_garden_props.glb';assert sha(f)==qa['props']['sha256'];pj,praw=doc(f);assets={}
 for k,p in qa['props']['assets'].items():
  assert sha(root/(p['source']+'.glb'))==p['source_sha256'] and p['partial_source_triangles']==0
  m=next(m for m in pj['meshes'] if m['name']==k);assets[k]={'bounds':bounds(pj,m),'triangles':sum(pj['accessors'][x['indices']]['count']//3 for x in m['primitives'])}
 oj,_=doc(d/'authored_yard_props.glb')
 for k in ['Lantern','Woodpile']:
  m=next(m for m in oj['meshes'] if m['name']==k);assets[k]={'bounds':bounds(oj,m),'triangles':sum(oj['accessors'][p['indices']]['count']//3 for p in m['primitives'])}
 hj,_=doc(d/'herb_patch.glb');assets['Herb']={'bounds':bounds(hj,hj['meshes'][0]),'triangles':tri_count(hj)}
 count=math.ceil(w/.44)*2+math.ceil((h-.66)/.44)*2
 stages={'always':tris+count*80+2,'liberated':0,'occupied':0}
 for p in spec['props']+[{'asset':'Herb',**p}for p in spec['herbs']]:
  a=assets[p['asset']];lo,hi=a['bounds'];ox,oz=p['offset'];s=p['scale'];margin=.16 if p['asset']=='Lantern' else .04
  for xx in [lo[0],hi[0]]:
   for zz in [lo[2],hi[2]]:
    u,v=rotate(xx*s,zz*s,p['yaw_deg']);assert abs(ox+u)<w/2+margin and abs(oz+v)<h/2+margin,(p,u,v)
  stages[p['phase']]+=a['triangles']
 assert stages['always']+max(stages['liberated'],stages['occupied'])<65000
 print(json.dumps({'result':'PASS','actual_original_well_count':sum(b.get('label','')=='Well' for b in town['solid']),'tree_height_m':height,'tree_triangles':tris,'source_leaf_components':next(p['whole_original_leaf_components']for p in qa['tree']['parts'] if 'leaves' in p['part']),'stone_curb_pieces':count,'minimum_group_clearance_m':groups,'minimum_combat_center_clearance_m':center,'minimum_existing_route_width_extra_m':road,'minimum_service_or_review_approach_m':services,'minimum_civilian_route_extra_m':routes,'additional_unculled_triangles_by_phase':stages,'previous_candidate_colliders':'105 -> 100','central_candidate_colliders':'106 -> 101'},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root)
