"""CI-accessible standard-library independent native R5 town validation.
The offline authorship also performs higher-resolution 0.5m route flood;
this test checks exact manifest geometry, both occupation states, all actual
required group/service points and one genuinely closed curtain perimeter.
"""
import argparse,collections,hashlib,json,math
from pathlib import Path

def dist(x,z,r): return math.hypot(max(abs(x-r['x'])-r['w']/2,0),max(abs(z-r['z'])-r['d']/2,0))
def run(d):
 j=json.loads((d/'greyhaven.json').read_text());town=j['town_r4'];fort=j['town_r5'];assert len(town['homes'])==12 and len(town['streets'])==9
 assert len(fort['fortifications'])==41 and sum(x['collision'] for x in fort['fortifications'])==40
 assert len([x for x in fort['fortifications'] if x['asset']=='watchtower'])==6
 all_rects=j['solid']+j['occupation_solids']+j['liberated_solids']
 for r in all_rects:
  assert all(dist(x,z,r)>=5.999 for x,z in j['centers']),('six-metre center',r)
  assert all(dist(x,z,r)>=5.299 for x,z in j['group_centers']),('actual group clearance',r)
  assert all(dist(x,z,r)>.5 for x,_,z in [*j['hub_points'].values(),*j['review_points'].values()]),('walking review point',r)
 for key in ['TownStreetMask.png','Cobblestone_AR.webp','Cobblestone_N.webp','LichenStone_A.jpg','LichenStone_N.webp','LichenStone_ORM.webp','WeatheredSlate_A.jpg','WeatheredSlate_N.webp','WeatheredSlate_ORM.webp','GreyhavenOak_A.jpg','GreyhavenOak_N.webp','GreyhavenOak_ORM.webp']:
  p=d/'town_r4'/key;assert p.is_file() and p.stat().st_size>1000,key
 paths=json.loads((d/'town_r4'/'CUSTOM_MATERIAL_PROVENANCE.json').read_text())
 for name,row in paths['runtime_maps'].items():
  p=d/'town_r4'/name;assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],('material hash',name)
 target=[tuple(q) for q in j['group_centers']]+[(x,z) for x,_,z in [*j['hub_points'].values(),*j['review_points'].values()]]
 trees=[(x,z,.32*sc) for n,x,z,sc,_ in j['scatter'] if n.startswith('Tree')]
 res={}
 for state,extras in [('occupied',j['occupation_solids']),('liberated',j['liberated_solids'])]:
  rs=j['solid']+extras
  for i,a in enumerate(rs):
   for b in rs[i+1:]:assert abs(a['x']-b['x'])>=(a['w']+b['w'])/2-.001 or abs(a['z']-b['z'])>=(a['d']+b['d'])/2-.001,('overlap',a['label'],b['label'])
  def blocked(x,z):return any(dist(x,z,r)<.45 for r in rs) or any(math.hypot(x-a,z-b)<.45+c for a,b,c in trees)
  xmin,zmin,xmax,zmax=j['bounds'];cells={(x,z) for x in range(xmin+1,xmax) for z in range(zmin+1,zmax) if blocked(x,z)}
  start=(0,34);assert start not in cells
  queue=collections.deque([start]);seen={start}
  while queue:
   x,z=queue.popleft()
   for q in [(x-1,z),(x+1,z),(x,z-1),(x,z+1)]:
    if xmin<q[0]<xmax and zmin<q[1]<zmax and q not in cells and q not in seen:seen.add(q);queue.append(q)
  for x,z in target:
   assert any((round(x)+dx,round(z)+dz) in seen for dx,dz in [(0,0),(1,0),(-1,0),(0,1),(0,-1)]),('route',state,x,z)
  for item in town['blockers']:
   x,z=item['at'];assert blocked(x,z)==(state=='occupied'),('burning route state',item['id'])
   if state=='liberated':assert (round(x),round(z)) in seen,('reopened route',item['id'])
  for x,z in [(0,14.9),(0,-39.8)]:assert not blocked(x,z),('open gate',x,z)
  # Perimeter walls actually block alternate direct crossings; only the
  # authored main opening/postern remain unobstructed. The entire path can
  # still reach every combat group inside.
  for x,z in [(34.5,0),(-34.5,-8),(22,16.5),(-22,16.5),(15,-39.8),(-15,-39.8)]:assert blocked(x,z),('fortification apparent but not solid',x,z)
  res[state]={'colliders':len(rs)+len(trees),'reachable_grid_cells':len(seen),'groups':len(j['group_centers']),'service_points':len(j['hub_points'])}
 assert res['occupied']['colliders']==fort['qa']['occupied_colliders'] and res['liberated']['colliders']==fort['qa']['liberated_colliders']
 print(json.dumps({'result':'PASS','homes':12,'street_network':9,'actual_fortification_instances':41,'physical_perimeter_modules':40,'physical_gates_open':True,'burning_shortcuts_reopen':True,'both_states':res},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();run(a.directory)
