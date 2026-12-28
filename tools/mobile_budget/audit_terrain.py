#!/usr/bin/env python3
"""Exact R9.1 authored light/terrain topology and conservative geometry audit.
No automatic chunking or performance claim. Static local lights from current
source manifests and documented construction methods; dynamic FX is a separate
potential stress budget, not a measured simultaneous frame."""
import argparse,json,math
from pathlib import Path
def intersects(light,box):
 x,y,z,r=light['p']+[light['range']];a,b,c,d=box
 return x+r>a and x-r<c and z+r>b and z-r<d and y+r>-.095 and y-r<.005
def chunks(bounds,step=16):
 x,z,X,Z=bounds
 return [(a,b,min(X,a+step),min(Z,b+step))for a in range(int(x),int(X),step)for b in range(int(z),int(Z),step)]
def frustum_sphere(light,point):
 # normal 36 degree vertical lens, 18m distance, pitch .96, 1180:820.
 sx,sz=point;pitch=.96
 cx,cy,cz=sx,.9+math.sin(pitch)*18,sz+math.cos(pitch)*18
 x,y,z=[light['p'][i]-[cx,cy,cz][i]for i in range(3)]
 # Inverse of -pitch X rotation.
 v=math.cos(pitch)*y-math.sin(pitch)*z;d=-(math.sin(pitch)*y+math.cos(pitch)*z);r=light['range'];ty=math.tan(math.radians(18));tx=ty*1180/820
 return d+r>=.5 and d-r<=70 and abs(x)<=max(d,0)*tx+r*math.sqrt(1+tx*tx) and abs(v)<=max(d,0)*ty+r*math.sqrt(1+ty*ty)
def audit(root):
 src=root/'art/greyhaven';j=json.loads((src/'greyhaven.json').read_text());r8=json.loads((src/'dense_r8/dense_street.json').read_text());r9=json.loads((src/'cohesion_r9/town_cohesion.json').read_text());garden=json.loads((src/'lived_in/central_garden.json').read_text())
 world=(root/'scripts/greyhaven_world.gd').read_text();dressing=(root/'scripts/greyhaven_lived_in_dressing.gd').read_text();fx=(root/'scripts/fx.gd').read_text();player=(root/'scripts/player.gd').read_text()
 # Refuse to report stale assumptions after source architecture/light changes.
 for token in ['terrain.size = Vector2(86.0, 96.0)','floor_mesh.position = Vector3(0.0, -0.045, -3.0)','fire_light.omni_range = 5.2','fire_light.position = p + Vector3.UP * 0.7','dense_overlay.sconce_lights.append_array(spec.sconce_lights)','lamp.omni_range = 5.2']:
  assert token in world,token
 for token in ['lamp.omni_range=3.0','lamp.position=at+Vector3(-1.96,.78,1.55)']:assert token in dressing,token
 assert 'lamp.omni_range = 7.5'in player and 'for i in 3:'in fx and 'l.omni_range = 10'in fx and 'l.omni_range = 14'in fx
 base=[{'name':x['name'],'p':x['p'],'range':5.2 if x['name']=='TavernPorchLamp'else x['range']}for x in j['landmark_lights']]
 phase={'occupied':base+[{'name':f'occupation_fire_{i}','p':[x[0],x[1]+.7,x[2]],'range':5.2}for i,x in enumerate(j['fires'])],
        'liberated':base+[{'name':x['id'],'p':x['at'],'range':x['range']}for x in r8['sconce_lights']+r9['sconce_lights']]+[{'name':'Restored well garden lantern','p':[garden['at'][0]-1.96,.78,garden['at'][1]+1.55],'range':3.0}]}
 bounds=(-43,-51,43,45);tiles=chunks(bounds);assert abs(sum((c-a)*(d-b)for a,b,c,d in tiles)-86*96)<.01
 points={k:[v[0],v[2]]for k,v in j['review_points'].items()}
 for k,v in j['hub_points'].items():points[k]=[v[0],v[2]]
 for k,v in r8.get('review_points',{}).items():
  if isinstance(v,list) and len(v)==3:points[k]=[v[0],v[2]]
 for k,v in r9.get('review_points',{}).items():
  if isinstance(v,list) and len(v)==3:points[k]=[v[0],v[2]]
 rows={}
 for k,ls in phase.items():
  tc=[sum(intersects(l,t)for l in ls)for t in tiles];cam=[(name,sum(frustum_sphere(l,p)for l in ls))for name,p in points.items()]
  # Potential dynamic stress: player torch + 3 pooled impact lights + one
  # meteor; concurrently visible actual counts require native combat profiling.
  rows[k]={'active_authored_omni':len(ls),'whole_plane_AABB_intersections':sum(intersects(l,bounds)for l in ls),'16m_chunks':len(tiles),'max_chunk_authored_overlap':max(tc),'potential_camera_static_max':max(c for _,c in cam),'camera_candidates':cam,'dynamic_possible_additional_not_measured':5,'potential_camera_max_with_fx_upper_bound':max(c for _,c in cam)+5,'light_records':ls}
 source_scripts='\n'.join(p.read_text()for p in (root/'scripts').glob('*.gd'))
 return {'scope':'Static exact R9.1 source manifest audit. Light overlap and frustum counts conservative estimates, not engine per-frame selection. Native combat benchmark required.','actual_ground':{'pieces':1,'dimensions_m':[86,96],'bounds':bounds,'no_collision_generated_by_ground_mesh':True,'candidate_chunk_count':len(tiles),'candidate_chunk_triangles':2*len(tiles),'source_ground_triangles':2},'mobile_per_mesh_omni_limit':8,'mobile_per_mesh_decal_limit':8,'native_Decal_new_occurrences':source_scripts.count('Decal.new()'),'blood_stains':'MultiMesh planes, not native Decal nodes','phases':rows}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();r=audit(a.root);s=json.dumps(r,indent=2);print(s)
 if a.out:a.out.write_text(s+'\n')
