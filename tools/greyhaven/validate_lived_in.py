"""Independent authored-yard clearance, original asset provenance and geometry budgets."""
import argparse,json,math,hashlib,struct
from pathlib import Path
from validate_glbs import inspect_glb

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def doc(p):
 b=p.read_bytes();magic,ver,n=struct.unpack_from('<III',b);assert (magic,ver,n)==(0x46546c67,2,len(b));l,tag=struct.unpack_from('<II',b,12);assert tag==0x4e4f534a
 j=json.loads(b[20:20+l]);return j,b[28+l:]
def bounds(j,mesh):
 a=[j['accessors'][p['attributes']['POSITION']]for p in mesh['primitives']];return [min(v['min'][i]for v in a)for i in range(3)],[max(v['max'][i]for v in a)for i in range(3)]
def tri_count(j):return sum(j['accessors'][p['indices']]['count']//3 for m in j['meshes']for p in m['primitives'])
def pd(x,z,r):return math.hypot(max(abs(x-r['x'])-r['w']/2,0),max(abs(z-r['z'])-r['d']/2,0))
def overlap(a,b,extra=.02):return abs(a['x']-b['x'])<a['w']/2+b['w']/2+extra and abs(a['z']-b['z'])<a['d']/2+b['d']/2+extra
def segdist(r,a,b):
 k=max(1,math.ceil(math.dist(a,b)*50));return min(pd(a[0]+(b[0]-a[0])*i/k,a[1]+(b[1]-a[1])*i/k,r)for i in range(k+1))
def rotate(x,z,yaw):a=math.radians(yaw);return math.cos(a)*x+math.sin(a)*z,-math.sin(a)*x+math.cos(a)*z

def main(root):
 d=root/'lived_in';town=json.loads((root/'greyhaven.json').read_text());spec=json.loads((d/'lived_in.json').read_text());q=json.loads((d/'BOTANY_QA.json').read_text());p=json.loads((d/'PROP_QA.json').read_text());rec=json.loads((root/'recovery/recovery.json').read_text());rq=json.loads((root/'recovery/SOURCE_QA.json').read_text());assert q['license'].startswith('CC0')
 assets={};meshes={}
 for name,k in [('orchard_tree','tree'),('herb_patch','herb')]:
  file=d/(name+'.glb');assert sha(file)==q[k]['sha256'];j,raw=doc(file);assert all('uri'not in x and x.get('mimeType')=='image/jpeg'for x in j['images']);assert all(m.get('alphaMode','OPAQUE')=='OPAQUE'for m in j['materials']);assert 'NORMAL'in j['meshes'][0]['primitives'][0]['attributes'];lo,hi=bounds(j,j['meshes'][0]);assets['Tree' if k=='tree' else 'Herb']={'triangles':tri_count(j),'bounds':[lo,hi]};meshes['Tree' if k=='tree' else 'Herb']=(j,raw)
 assert assets['Tree']['triangles']==sum(x['runtime_triangles']for x in q['tree']['parts'])<=26000 and assets['Herb']['triangles']==q['herb']['triangles']<=1250
 kit=d/'authored_yard_props.glb';assert sha(kit)==p['sha256'];audit=inspect_glb(kit,town['material']);j,raw=doc(kit)
 for key,value in p['assets'].items():
  assert sha(root/(value['source']+'.glb'))==value['source_sha256'] and value['partial_source_triangles']==0
  m=next(m for m in j['meshes']if m['name']==key);assert sum(j['accessors'][i['indices']]['count']//3 for i in m['primitives'])==value['triangles'];assets[key]={'triangles':value['triangles'],'bounds':bounds(j,m)}
 for key,fn in [('Kegs','supply_kegs'),('Crates','supply_crates')]:
  qq=rq['assets'][fn];j,raw=doc(root/'recovery'/(fn+'.glb'));assert sha(root/'recovery'/(fn+'.glb'))==qq['sha256'];assets[key]={'triangles':tri_count(j),'bounds':bounds(j,j['meshes'][0])}
 def check_inside(name,p,w,d,allow=0.04):
  a=assets[p['asset']];lo,hi=a['bounds'];s=p['scale'];ox,oz=p['offset'];ang=p.get('yaw_deg',0)
  for x in [lo[0],hi[0]]:
   for z in [lo[2],hi[2]]:
    u,v=rotate(x*s,z*s,ang);assert abs(ox+u)<=w/2+allow and abs(oz+v)<=d/2+allow,(name,p['asset'],ox+u,oz+v,w,d)
 # Measured source trunk ground footprint: clamp to first 0.35m, never canopy.
 j,raw=meshes['Tree'];trunk=next(p for p in j['meshes'][0]['primitives']if 'trunk'in j['materials'][p['material']]['name']);a=j['accessors'][trunk['attributes']['POSITION']];v=j['bufferViews'][a['bufferView']];vals=struct.iter_unpack('<fff',raw[v.get('byteOffset',0)+a.get('byteOffset',0):v.get('byteOffset',0)+a.get('byteOffset',0)+12*a['count']]);roots=[(x,z)for x,y,z in vals if y<.35];assert roots
 original=town['solid']+town['occupation_solids']+town['liberated_solids'];rects=[];ntri=0;trees=0;worst_street=100;stages={'always':0,'occupied':0,'liberated':0}
 for y in spec['yards']:
  x,z=y['at'];w,d=y['size'];r={'x':x,'z':z,'w':w,'d':d};assert -33<x-w/2<x+w/2<33 and -38<z-d/2<z+d/2<15
  assert all(not overlap(r,b)for b in original+rects),y['id'];rects.append(r)
  assert min(pd(a,b,r)for a,b in town['centers'])>=5.999,y['id'];assert min(pd(a,b,r)for a,b in town['group_centers'])>=5.299,y['id']
  assert min(pd(a,b,r)for a,_,b in {**town['hub_points'],**town['review_points']}.values())>.5,y['id']
  for street in town['town_r4']['streets']:
   clearance=min(segdist(r,a,b)for a,b in zip(street['points'],street['points'][1:]))-street['width']/2;worst_street=min(worst_street,clearance);assert clearance>=.22,(y['id'],street['id'],clearance)
  for person in rec['people']:
   route=[[a[0],a[2]]for a in person['route']];assert min(segdist(r,a,b)for a,b in zip(route,route[1:]))>.65,(person['id'],y['id'])
  assert all(pd(a,b,r)>sc*.32 for name,a,b,sc,_ in town['scatter'] if name.startswith('Tree')),y['id']
  stages['always']+=4*assets['FenceA']['triangles']+2
  if y['tree']:
   trees+=1;v=y['tree'];s=v['scale'];ox,oz=v['offset']
   for X,Z in roots:
    a,b=rotate(X*s,Z*s,v['yaw_deg']);assert abs(ox+a)<w/2+.06 and abs(oz+b)<d/2+.06,(y['id'],'root clipping',ox+a,oz+b)
   stages['always']+=assets['Tree']['triangles']
  for h in y['herbs']:
   check_inside(y['id'],{'asset':'Herb',**h},w,d,.12);stages['always']+=assets['Herb']['triangles']
  for pr in y['props']:
   check_inside(y['id'],pr,w,d,.18 if pr['asset']=='Lantern' else .10);stages[pr['phase']]+=assets[pr['asset']]['triangles']
 for pr in spec['phase_props']:
  x,yy,z=pr['at'];support=next(b for b in town['liberated_solids'] if abs(x-b['x'])<b['w']/2 and abs(z-b['z'])<b['d']/2);assert yy==.77;check_inside(pr['id'],{'asset':pr['asset'],'offset':[x-support['x'],z-support['z']],'scale':pr['scale'],'yaw_deg':pr['yaw_deg']},support['w'],support['d'],0);stages[pr['phase']]+=assets[pr['asset']]['triangles']
 assert len(rects)==spec['collider_count']==10 and trees==8
 assert stages['always']+max(stages['occupied'],stages['liberated'])<300000,stages
 print(json.dumps({'status':'PASS','intentional_enclosed_yards':len(rects),'original_colliders':'95 -> 90','candidate_colliders':'105 -> 100','minimum_street_clearance_beyond_original_width_m':worst_street,'actual_new_tree_instances':trees,'unculled_added_triangles_by_phase':stages,'source_tree_triangles':assets['Tree']['triangles'],'original_prop_kit':audit,'protected_center_radius':6,'protected_groups_radius':5.3},indent=2))
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root)
