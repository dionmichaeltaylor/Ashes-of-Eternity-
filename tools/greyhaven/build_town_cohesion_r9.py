"""Reversible town-wide extension of exact R8. Explicit streets/houses, no random placement.
Preserve base + R8 manifests, group centers, services, 41 fortification instances and two
burning shortcuts. New visual + collider records share measured source dimensions.
"""
import argparse,collections,copy,hashlib,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import refine_tavern_roof_r7 as glb
HOUSES=[('homea','west_terrace_lower',-29.4,-14.9,.83,90),('homee','west_terrace_middle',-30.55,-20.4,.84,0),('homeb','west_terrace_upper',-30.4,-26.2,.79,-90),('homed','northwest_corner_house',-28.3,-32.0,.84,0),('homee','northwest_terrace',-21.6,-34.6,.85,90),('homeb','northwest_terrace_end',-16.6,-36.3,.80,180),('homee','southwest_gate_fringe',-28.8,12.8,.80,0),('homee','southeast_gate_fringe',29.4,12.4,.82,180)]
MOVES={'yard_fence_west':[-26.2,-23.],'yard_fence_east':[19.,-23.]}
VIEWS={'west_lower':[-24.,0,-12.0],'west_upper':[-22.,0,-29.2],'well':[5.45,0,-26.0],'gate_frontage':[-8.15,0,12.1],'gate':[0.,0,18.8],'market':[13.6,0,-16.0],'market_east':[18.5,0,-15.0]}
def dist(x,z,a):return math.hypot(max(abs(x-a['x'])-a['w']/2,0),max(abs(z-a['z'])-a['d']/2,0))
def overlap(a,b):return abs(a['x']-b['x'])<(a['w']+b['w'])/2-.001 and abs(a['z']-b['z'])<(a['d']+b['d'])/2-.001

def run(root,out,qa):
 j=json.loads((root/'greyhaven.json').read_text());r8=json.loads((root/'dense_r8/dense_street.json').read_text());r8art=json.loads((root/'dense_r8/ROWHOUSE_ART_QA.json').read_text());art=json.loads((out/'COHESION_ART_QA.json').read_text());town=copy.deepcopy(j['town_r4']);sol=copy.deepcopy(j['solid']);occ=copy.deepcopy(j['occupation_solids']);lib=copy.deepcopy(j['liberated_solids']);yards=json.loads((root/'lived_in/lived_in.json').read_text())['yards'];yr=[{'k':'b','label':'lived_yard_'+q['id'],'x':q['at'][0],'z':q['at'][1],'w':q['size'][0],'d':q['size'][1]} for q in yards];reserve=r8['reserved_central_garden'];trees=[(x,z,.32*sc) for n,x,z,sc,_ in j['scatter'] if n.startswith('Tree')]
 def move(id,at,phase='permanent'):
  q=next(a for a in town['homes']+town['props']+town['stage_moves'] if a['id']==id);old=q['at'];q['at']=at;record=next(a for a in (occ if phase=='occupied' else sol) if a['label']==id);record['x'],record['z']=at;return {'id':id,'from':old,'at':at,'phase':phase}
 for m in r8['moves']:move(m['id'],m['at'],m['phase'])
 town['homes']+=copy.deepcopy(r8['new_homes']);sol+=copy.deepcopy(r8['new_solids']);baseline=copy.deepcopy(sol);basehomes=copy.deepcopy(town['homes']);moves=[move(k,v) for k,v in MOVES.items()];homes=[];props=[];rects=[]
 for asset,id,x,z,s,yaw in HOUSES:
  orig=next(q for q in town['homes'] if q['id']==asset);basis=next(q for q in j['solid'] if q['label']==asset);w=basis['w']/orig['scale']*s;d=basis['d']/orig['scale']*s
  if yaw%180==90:w,d=d,w
  homes.append({'asset':asset,'source_label':orig['source_label'],'id':id,'from':orig['from'],'at':[x,z],'yaw_deg':yaw,'scale':s});rects.append({'k':'b','label':id,'x':x,'z':z,'w':round(w,4),'d':round(d,4)})
 # Independently framed east market awning from the exact authored merchant kit; no new service NPC.
 props.append({'asset':'merchant','source_label':'Merchant','id':'east_market_stall','from':[7.8,-15.],'at':[16.1,-14.4],'yaw_deg':90,'scale':.80});rects.append({'k':'b','label':'east_market_stall','x':16.1,'z':-14.4,'w':2.88,'d':1.92})
 physical=sol+rects;targets=[tuple(q) for q in j['group_centers']]+[(x,z) for x,_,z in [*j['hub_points'].values(),*j['review_points'].values(),*r8['review_points'].values(),*VIEWS.values()]];new_ids={r['label'] for r in rects}|set(MOVES);stats={}
 for state,extras in [('occupied',occ),('liberated',lib)]:
  rs=physical+extras+yr+[reserve]
  for a in rs:
   if a['label'] not in new_ids:continue
   assert all(not overlap(a,b) for b in rs if a is not b),(state,'overlap',a['label'],[b['label'] for b in rs if a is not b and overlap(a,b)])
   assert all(dist(x,z,a)>=5.999 for x,z in j['centers']),(state,'center',a)
   assert all(dist(x,z,a)>=5.299 for x,z in j['group_centers']),(state,'group',a)
   assert all(dist(x,z,a)>.5 for x,z in targets),(state,'view/service',a)
  xmin,zmin,xmax,zmax=j['bounds'];xx,zz=np.meshgrid(np.arange(xmin+.5,xmax,.5),np.arange(zmin+.5,zmax,.5));block=np.zeros(xx.shape,bool)
  for a in rs:block|=np.hypot(np.maximum(np.abs(xx-a['x'])-a['w']/2,0),np.maximum(np.abs(zz-a['z'])-a['d']/2,0))<.45
  for x,z,r in trees:block|=np.hypot(xx-x,zz-z)<r+.45
  cell=lambda x,z:(round((z-zmin-.5)*2),round((x-xmin-.5)*2));start=cell(0,34);seen={start};todo=collections.deque([start]);assert not block[start]
  while todo:
   y,x=todo.popleft()
   for a,b in [(y+1,x),(y-1,x),(y,x+1),(y,x-1)]:
    if 0<=a<block.shape[0] and 0<=b<block.shape[1] and not block[a,b] and (a,b) not in seen:seen.add((a,b));todo.append((a,b))
  for x,z in targets:assert cell(x,z) in seen,(state,'route',x,z)
  # Compare the same real R8 traversable centerline cells, not merely a few points.
  old_block=np.zeros(xx.shape,bool)
  for a in baseline+extras+yr+[reserve]:old_block|=np.hypot(np.maximum(np.abs(xx-a['x'])-a['w']/2,0),np.maximum(np.abs(zz-a['z'])-a['d']/2,0))<.45
  for x,z,r in trees:old_block|=np.hypot(xx-x,zz-z)<r+.45
  old_seen={start};old_queue=collections.deque([start])
  while old_queue:
   y,x=old_queue.popleft()
   for a,b in [(y+1,x),(y-1,x),(y,x+1),(y,x-1)]:
    if 0<=a<old_block.shape[0] and 0<=b<old_block.shape[1] and not old_block[a,b] and (a,b) not in old_seen:old_seen.add((a,b));old_queue.append((a,b))
  road_cells=set()
  for road in town['streets']:
   for a,b in zip(road['points'],road['points'][1:]):
    for t in np.linspace(0,1,max(2,int(math.dist(a,b)*2)+1)):
     x,z=np.array(a)*(1-t)+np.array(b)*t;point=cell(x,z)
     if point in old_seen:road_cells.add(point);assert point in seen,(state,'previously traversable road center cut',road['id'],x,z)
  for q in town['blockers']:
   x,z=q['at'];assert block[cell(x,z)]==(state=='occupied');assert state!='liberated' or cell(x,z) in seen
  stats[state]={'reachable_half_m_cells_reserved_garden':len(seen),'targets':len(targets),'preserved_traversable_centerline_cells':len(road_cells),'actual_without_optional_central_garden':len(rs)+len(trees)-1,'when_central_garden_merged':len(rs)+len(trees),'all_routes_pass':True}
 # All old and newly placed houses use coherent authored variants, including the previously unrefined cottage.
 overrides={q['id']:('cohesion_r9/cottage_cohesion_r9' if q['asset']=='cottage' else 'dense_r8/'+q['asset']+'_rowhouse_r8') for q in town['homes']+homes};overrides['east_market_stall']='cohesion_r9/market_cohesion_r9'
 variants={'well':'cohesion_r9/well_cohesion_r9','gate_arch':'cohesion_r9/gate_arch_cohesion_r9','watchtower':'cohesion_r9/watchtower_cohesion_r9'}
 # One new actual recovery-only practical pool in west terrace and one in gate residential quarter; existing R8 two lights retained.
 lights=[]
 for q in homes:
  if q['id'] not in ('west_terrace_middle','southwest_gate_fringe'):continue
  x,y,z=r8art[q['asset']]['sconce_light_point_centered'];a=math.radians(q['yaw_deg']);sc=q['scale'];p=[round(q['at'][0]+sc*(math.cos(a)*x+math.sin(a)*z),4),round(y*sc,4),round(q['at'][1]+sc*(-math.sin(a)*x+math.cos(a)*z),4)];lights.append({'id':q['id']+'_wall_lantern','at':p,'range':3.8,'liberated_energy':.95})
 # Replace only analytic B; original road/soil R/G exact. No new runtime terrain sampler.
 base=np.array(Image.open(root/'town_r4/TownStreetMask.png').convert('RGB'));h,w=base.shape[:2];Y,X=np.mgrid[0:h,0:w];px=(X+.5)/w*86-43;pz=(Y+.5)/h*96-51;shade=np.ones((h,w),dtype=np.float32);labels={'Tavern','Well','Merchant','Smithy','east_market_stall'}|{q['id'] for q in town['homes']+homes}|{q['id'] for q in j['town_r5']['fortifications'] if q.get('collision',False)}
 for a in physical:
  if a['label'] not in labels:continue
  dx=np.abs(px-a['x'])-a['w']/2;dz=np.abs(pz-a['z'])-a['d']/2;d=np.hypot(np.maximum(dx,0),np.maximum(dz,0))+np.minimum(np.maximum(dx,dz),0);shade=np.minimum(shade,1-(.49*np.exp(-np.maximum(d,0)**2/.50**2)+.13*np.exp(-np.maximum(d,0)**2/1.15**2)))
 base[...,2]=np.rint(shade*255).astype(np.uint8);mask=out/'CohesiveTownContactMask.png';Image.fromarray(base,'RGB').save(mask)
 assert np.array_equal(base[...,:2],np.array(Image.open(root/'town_r4/TownStreetMask.png'))[...,:2]);spec={'schema':1,'base_r8':'a8b9faf94ec577af8d3b486ca543c35c8313e428','new_homes':homes,'new_props':props,'new_solids':rects,'moves':moves,'asset_overrides':overrides,'asset_variants':variants,'sconce_lights':lights,'contact_mask':'cohesion_r9/'+mask.name,'mask_sha256':hashlib.sha256(mask.read_bytes()).hexdigest(),'review_points':VIEWS,'added_colliders':len(rects),'qa':stats,'fitted_door':{'asset':'cohesion_r9/Greyhaven_Arched_Door_LO.glb','building':'homea','native_position':[10.5,0,24.79],'scale':.79,'sha256':'8adab7f81e4972f799562962c3868985dd8c255bf1f083d39d980628b1678a90','description':'measured actual source HomeA original plank leaf x0.45..1.35/y0..1.99/z2.14..2.20 centered at original source [9.6,22.5]; arch center .9/2.29. Entire fitted new arch under original collider.'},'fitted_window':{'asset':'cohesion_r9/Greyhaven_Mullioned_Window_1K.glb','building':'homea','native_position':[11.58,1.31,24.73],'scale':.58,'sha256':'87177f51556f355be4c95d65ff99311a4170b7502681ccc4296103ea055c6f87','description':'Owner-reviewed exact 5564tri sculpt-baked window geometry, one 1K atlas derivative. Measured HomeA existing adjacent pane x1.65..2.31/y1.44..2.22/z2.12..2.14; .58 scale gives .696m width and .995m height, fitted at sill. Original lantern not included.'}}
 (out/'town_cohesion.json').write_text(json.dumps(spec,indent=2)+'\n')
 def count(path):
  g,_=glb.load(path);return sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives']),sum(len(m['primitives']) for m in g['meshes'])
 clone_tris=clone_surfaces=0
 for q in homes:
  n,m=count(root/(overrides[q['id']]+'.glb'));clone_tris+=n;clone_surfaces+=m
 n,m=count(out/'market_cohesion_r9.glb');clone_tris+=n;clone_surfaces+=m
 old_tris=old_surf=0
 for q in basehomes:
  if q['id'] in r8['asset_overrides']:continue
  if q['asset']=='cottage':old_tris+=art['cottage']['delta_triangles'];old_surf+=art['cottage']['new_surfaces']-art['cottage']['old_surfaces']
  else:old_tris+=r8art[q['asset']]['added_triangles'];old_surf+=r8art[q['asset']]['new_surface_count']
 detail_tris=art['well']['delta_triangles']+art['gate_arch']['delta_triangles']+art['watchtower']['delta_triangles']*6+5096+5564;detail_surf=(art['well']['new_surfaces']-art['well']['old_surfaces'])+(art['gate_arch']['new_surfaces']-art['gate_arch']['old_surfaces'])+(art['watchtower']['new_surfaces']-art['watchtower']['old_surfaces'])*6+2
 budget={'result':'PASS','houses_before':len(basehomes),'houses_after':len(town['homes']+homes),'new_houses':len(homes),'new_market_stalls':1,'new_colliders':len(rects),'total_dense_colliders':len(rects)+r8['added_colliders'],'clone_source_triangles':clone_tris,'existing_house_detail_triangle_delta':old_tris,'landmark_fitted_door_detail_delta':detail_tris,'increment_source_triangles':clone_tris+old_tris+detail_tris,'increment_source_surfaces':clone_surfaces+old_surf+detail_surf,'new_1K_plaster_maps':3,'new_1K_door_atlas_maps':3,'new_1K_window_atlas_maps':4,'new_unshadowed_recovery_lights':2,'both_states':stats,'note':'Source-weighted totals before camera culling/LOD; not measured draw calls, VRAM or iPad FPS. Reserved garden is compatible but not actually loaded in this R9-only branch.'};(out/'COHESION_LAYOUT_QA.json').write_text(json.dumps(budget,indent=2)+'\n');print(json.dumps(budget,indent=2))
 # Town coverage diagnostic from actual collision footprint and roads.
 qa.mkdir(parents=True,exist_ok=True);im=Image.new('RGB',(1480,960),'#202522');d=ImageDraw.Draw(im);f='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';big=ImageFont.truetype(f,24);sm=ImageFont.truetype(f,11);med=ImageFont.truetype(f,15)
 for dx,title,rects0 in [(20,'BEFORE — R8 EAST DISTRICT',baseline),(760,'AFTER — R9 WEST, NORTH, MARKET AND GATE',physical)]:
  d.text((dx,10),title,font=big,fill='#e7e0d6');P=lambda x,z:(dx+(x+36)*9.7,48+(z+42)*12.3);rect=lambda x,z,w,h:[P(x-w/2,z-h/2),P(x+w/2,z+h/2)]
  for s in town['streets']:d.line([P(*p) for p in s['points']],fill='#565854',width=int(s['width']*10))
  for x,z in j['group_centers']:
   if z<=17:d.ellipse(rect(x,z,10.6,10.6),outline='#a9824e',width=2)
  for a in rects0:
   if a['z']>17:continue
   col='#5d8e98' if a['label'] in new_ids else ('#748c83' if a['label'] in {q['label'] for q in r8['new_solids']} else '#937467');d.rectangle(rect(a['x'],a['z'],a['w'],a['d']),fill=col,outline='#c7b49b')
  for a in yr+[reserve]:d.rectangle(rect(a['x'],a['z'],a['w'],a['d']),fill='#496e42',outline='#95bd79')
  for k,(x,_,z) in j['hub_points'].items():d.ellipse(rect(x,z,.55,.55),fill='#ebce74');d.text(P(x+.3,z+.3),k,font=sm,fill='#ebce74')
  for k,(x,_,z) in VIEWS.items():d.ellipse(rect(x,z,.65,.65),fill='#efeadd');d.text(P(x+.3,z-.7),k,font=sm,fill='#efeadd')
 d.text((20,870),'Ochre rings = original encounter clearance. Green gardens include reserved central landmark.',font=med,fill='#d3c7b7');d.text((760,870),'Blue = new R9 placements. Teal = previous R8 terrace. No new roads or quest relocation.',font=med,fill='#d3c7b7');d.text((20,900),'Exact authored physical footprint diagram; not a render. Actual normal gameplay camera review required.',font=med,fill='#d3c7b7');im.save(qa/'Town_Cohesion_Actual_Layout.png')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('qa',type=Path);a=p.parse_args();run(a.root,a.out,a.qa)
