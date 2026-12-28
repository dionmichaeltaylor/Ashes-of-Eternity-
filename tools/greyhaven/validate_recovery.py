"""Independent exact original-source assets, route and tabletop footprint validation."""
import argparse,hashlib,json,math
from pathlib import Path
from validate_glbs import inspect_glb
SHA={'GreyhavenTownswoman':'67eb3482a52d4c90346d7deb53031bee67e9ce4588815990df1bddc87937622d','GreyhavenRecoveryHelper':'5cb3cc6e3118b1986971f106af9bb0cf068e8155caa50e7ae4a8e838605cfa17','GreyhavenRubbleWorker':'84aa1a93dd93c162bc7e7cde42478e86658304819addf768e7b4bb3abd6653d5'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dist(x,z,r):return math.hypot(max(abs(x-r['x'])-r['w']/2,0),max(abs(z-r['z'])-r['d']/2,0))
def main(directory):
 town=json.loads((directory/'greyhaven.json').read_text());rec=directory/'recovery';spec=json.loads((rec/'recovery.json').read_text());source=json.loads((rec/'SOURCE_QA.json').read_text())
 assert spec['schema']==1 and source['schema']==1 and sha(directory/'tavern.glb')==source['source_sha256']
 assert len(spec['people'])==3 and {a['model'] for a in spec['people']}==set(SHA)
 assert all(sha(directory.parent/(m+'.glb'))==s for m,s in SHA.items())
 rectangles=town['solid']+town['liberated_solids'];trees=[(x,z,sc*.32) for n,x,z,sc,_ in town['scatter'] if n.startswith('Tree')]
 for person in spec['people']:
  points=person['route'];assert len(points)==len(person['dwell'])==2 and person['speed']<=1.25
  for a,b in zip(points,points[1:]+points[:1]):
   dx,dz=b[0]-a[0],b[2]-a[2];n=max(1,math.ceil(math.hypot(dx,dz)/.05))
   for i in range(n+1):
    x,z=a[0]+dx*i/n,a[2]+dz*i/n
    assert all(dist(x,z,r)>.44 for r in rectangles) and all(math.hypot(x-u,z-v)>r+.44 for u,v,r in trees),('route collision',person['id'],x,z)
    assert all(math.hypot(x-q[0],z-q[2])>2.5 for q in town['hub_points'].values()),('service interference',person['id'])
 assets={}
 for row in spec['supplies']:
  key=row['asset'];q=source['assets'][key];file=rec/(key+'.glb');audit=inspect_glb(file,town['material'])
  assert audit['sha256']==q['sha256'] and audit['triangles']==q['triangles'] and q['partial_triangles']==0
  assert row['yaw_deg']==0 and .2<=row['scale']<=.4
  sx,sy,sz=(v*row['scale'] for v in q['native_size']);x,y,z=row['at'];lo_x,lo_z,hi_x,hi_z=row['surface_top_bounds']
  assert y==.77 and x-sx/2>=lo_x and x+sx/2<=hi_x and z-sz/2>=lo_z and z+sz/2<=hi_z
  support=next(r for r in town['liberated_solids'] if r['label']==row['support'])
  assert abs(x-support['x'])+sx/2<=support['w']/2 and abs(z-support['z'])+sz/2<=support['d']/2
  assets[key]=audit
 print(json.dumps({'result':'PASS','people':len(spec['people']),'real_supply_clusters':assets,'added_colliders':0,'final_civilian_sha256':SHA},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('directory',type=Path);main(p.parse_args().directory)
