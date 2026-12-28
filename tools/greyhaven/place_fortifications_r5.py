"""One cohesive fortified Greyhaven: continuous realistic stone curtain, towers,
open existing main gate/arch, and a damaged northern postern. Exact shared
root-authored GLB shapes; collision rectangles derived from scene placements.
Run on the R4 cohesive town manifest after copying the validated module kit.
"""
import argparse, json, math, struct
from pathlib import Path
from build_town_r4 import validate, drect
DEPTH=1.28;TOWER=4.52;HALF=TOWER/2

def place(d):
 p=d/'greyhaven.json';j=json.loads(p.read_text());assert 'town_r4' in j and 'town_r5' not in j
 modules=[];rects=[]
 def tower(id,x,z):
  modules.append({'id':id,'asset':'watchtower','at':[x,z],'yaw_deg':0,'scale_x':1.0,'collision':True})
  rects.append({'label':id,'k':'b','x':x,'z':z,'w':TOWER,'d':TOWER})
 def curtain(prefix,ax,az,bx,bz,count,damaged=()):
  dx=bx-ax;dz=bz-az;length=math.hypot(dx,dz);step=length/count
  assert 5.1<=step<=6.9,(prefix,step)
  along_x=abs(dx)>abs(dz);yaw=0 if along_x else 90
  for index in range(count):
   t=(index+.5)/count;x=ax+dx*t;z=az+dz*t;id=f'{prefix}_{index+1:02d}'
   modules.append({'id':id,'asset':'curtain_wall_damaged' if index in damaged else 'curtain_wall_intact','at':[round(x,5),round(z,5)],'yaw_deg':yaw+(180 if index%2 else 0),'scale_x':step/6,'collision':True})
   rects.append({'label':id,'k':'b','x':round(x,5),'z':round(z,5),'w':round(step,5) if along_x else DEPTH,'d':DEPTH if along_x else round(step,5)})
 # Existing gate flank outer edge is x=±10.9. Gate towers touch the masonry
 # cheek without overlapping its collider. At x±13.2,z15.1, clearance to
 # the real east-lane group is still >5.3m.
 for name,x,z in [('gate_west_tower',-13.2,15.1),('gate_east_tower',13.2,15.1),('southwest_tower',-34.5,16.5),('southeast_tower',34.5,16.5),('northwest_tower',-34.5,-39.8),('northeast_tower',34.5,-39.8)]:tower(name,x,z)
 curtain('front_west',-34.5+HALF,16.5,-13.2-HALF,16.5,3,(1,))
 curtain('front_east',13.2+HALF,16.5,34.5-HALF,16.5,3,(0,))
 curtain('west_curtain',-34.5,16.5-HALF,-34.5,-39.8+HALF,9,(2,7))
 curtain('east_curtain',34.5,16.5-HALF,34.5,-39.8+HALF,9,(4,))
 # 4.4m genuine northern postern opening; lower wall remains solid even
 # where the battlements are fractured. Neither the main gate nor postern
 # is an invisible barrier or a false decorative wall.
 curtain('north_west',-34.5+HALF,-39.8,-2.2,-39.8,5,(3,4))
 curtain('north_east',2.2,-39.8,34.5-HALF,-39.8,5,(0,2))
 modules.append({'id':'main_gate_arch','asset':'gate_arch','at':[0,14.9],'yaw_deg':0,'scale_x':1.0,'collision':False})
 j['solid']+=rects
 # Tree trunks/root cover never intersect the new actual stone curtain.
 kept=[]
 for n,x,z,scale,yaw in j['scatter']:
  margin=1.65 if n.startswith('Tree') else .18
  if any(drect(x,z,r)<margin for r in rects):continue
  kept.append([n,x,z,scale,yaw])
 j['scatter']=kept;j['scatter_count']=len(kept)
 j['review_points'].update({'gate':[0,0,18.8],'outer_west_wall':[-32.0,0,-10.0],'outer_east_wall':[32.0,0,-6.0],'north_postern':[0,0,-36.5]})
 assets=['curtain_wall_intact','curtain_wall_damaged','watchtower','gate_arch']
 j['assets']=sorted(set(j['assets']+assets))
 tris={}
 for asset in assets:
  raw=(d/(asset+'.glb')).read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);tris[asset]=sum(g['accessors'][q['indices']]['count']//3 for m in g['meshes'] for q in m['primitives'])
  j['triangles'][asset]=[tris[asset],tris[asset]]
 j['town_r5']={'status':'fortified continuous native settlement, exact owner-direction proposal; actual renderer/device QA pending','fortifications':modules,'module_triangles':tris,'module_instances':len(modules),'instanced_triangles_unculled':sum(tris[m['asset']] for m in modules),'occupied_unchanged_blockers':True,'main_gate_open':[0,14.9],'north_postern_open':[0,-39.8]}
 qa=validate(j);j['town_r5']['qa']=qa
 # Explicit open and solid checks independent of nav flood. Gate arch has
 # overhead mesh only; the two actual physical passages remain traversable.
 for x,z in [(0,14.9),(0,-39.8)]:assert not any(drect(x,z,r)<.45 for r in j['solid']),('blocked gate',x,z)
 for item in modules:
  if item['collision']:assert any(r['label']==item['id'] and drect(*item['at'],r)==0 for r in rects),item
 p.write_text(json.dumps(j,indent=2)+'\n')
 print(json.dumps({'fortification_instances':len(modules),'fortification_triangles_unculled':j['town_r5']['instanced_triangles_unculled'],'solid_wall_tower_colliders':len(rects),'open_main_and_north_gates':True,**qa},indent=2))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('directory',type=Path);a=ap.parse_args();place(a.directory)
