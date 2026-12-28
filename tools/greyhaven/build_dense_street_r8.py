"""Author a reversible dense-street review overlay, not a wholesale world rewrite.
All original mission centers/services/roads/fortifications remain; exact existing
house dimensions drive six new placements and selected existing-row moves. The
shared 768² ground mask retains original road channels; contact B is rebaked for
actual candidate footprints. Static 0.5m route flood covers both phase states,
existing yards and reserved central garden. Runtime adds exactly six solids.
"""
from pathlib import Path
import argparse,collections,copy,hashlib,json,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HOUSE_SPECS=[('homeb','east_terrace_south',27.65,-12.7,.87,90),('homee','east_terrace_mid',27.6,-18.05,.85,180),('homec','east_terrace_north',27.8,-23.2,.82,-90),('homed','east_terrace_upper',26.9,-28.15,.86,-90),('homea','east_terrace_corner',23.25,-33.8,.87,-90),('homeb','east_inner_trade_row',12.3,-11.4,.85,0)]
# Keep every combat wave's original space; make central approach feel street-like without closing it.
MOVES={'homeb':[-7.5,-4],'homed':[7.8,-4],'bench':[5.,-8.42],'stakesa':[-10.55,-5.4],'stakesb':[10.85,-5.4]}
OVERRIDES=['homeb','homed','homed_smithy_row','homee_east_lane','homee_north_row']
REVIEW={'east_terrace_lower':[22.1,0,-20.6],'east_terrace_upper':[21.5,0,-27.7],'main_street':[0.,0,-1.5]}

def dist(x,z,r):return math.hypot(max(abs(x-r['x'])-r['w']/2,0),max(abs(z-r['z'])-r['d']/2,0))
def overlap(a,b):return abs(a['x']-b['x'])<(a['w']+b['w'])/2-.001 and abs(a['z']-b['z'])<(a['d']+b['d'])/2-.001

def run(root,out,qa_dir):
 j=json.loads((root/'greyhaven.json').read_text());yards=json.loads((root/'lived_in/lived_in.json').read_text())['yards'];art=json.loads((out/'ROWHOUSE_ART_QA.json').read_text());town=copy.deepcopy(j['town_r4']);sol=copy.deepcopy(j['solid']);occ=copy.deepcopy(j['occupation_solids']);lib=copy.deepcopy(j['liberated_solids']);houses=[];newsol=[];move_records=[]
 for asset,id,x,z,s,yaw in HOUSE_SPECS:
  orig=next(q for q in j['town_r4']['homes'] if q['asset']==asset and q['id']==asset);old=next(q for q in j['solid'] if q['label']==asset);w=old['w']/orig['scale']*s;d=old['d']/orig['scale']*s
  if yaw%180==90:w,d=d,w
  p={'asset':asset,'source_label':orig['source_label'],'id':id,'from':orig['from'],'at':[x,z],'yaw_deg':yaw,'scale':s};r={'k':'b','label':id,'x':x,'z':z,'w':round(w,4),'d':round(d,4)};houses.append(p);newsol.append(r)
 for id,at in MOVES.items():
  item=next(q for q in town['homes']+town['props']+town['stage_moves'] if q['id']==id);coll=next(q for q in sol+occ if q['label']==id);move_records.append({'id':id,'from':item['at'],'at':at,'phase':'occupied' if id.startswith('stakes') else 'permanent'});item['at']=at;coll['x'],coll['z']=at
 # Existing paired occupation/recovery props and yard solids, used independently by world build.
 yr=[{'k':'b','label':'lived_yard_'+q['id'],'x':q['at'][0],'z':q['at'][1],'w':q['size'][0],'d':q['size'][1]} for q in yards];garden={'k':'b','label':'reserved_central_garden','x':11.3,'z':-25.2,'w':4.6,'d':3.8};trees=[(x,z,.32*sc) for n,x,z,sc,_ in j['scatter'] if n.startswith('Tree')]
 treeguard=yr+[garden];physical=sol+newsol;res={};targets=[tuple(q) for q in j['group_centers']]+[(x,z) for x,_,z in [*j['hub_points'].values(),*j['review_points'].values(),*REVIEW.values()]];new_or_moved={r['label'] for r in newsol}|set(MOVES)
 # Validate no clipping and strict original combat radius, route and approach points.
 for state,extras in [('occupied',occ),('liberated',lib)]:
  all_rects=physical+extras+treeguard
  for i,a in enumerate(all_rects):
   if a['label'] in new_or_moved:
    for b in all_rects:
     if a is b:continue
     assert not overlap(a,b),(state,'overlap',a,b)
    assert all(dist(x,z,a)>=5.999 for x,z in j['centers']),(state,'center',a)
    assert all(dist(x,z,a)>=5.299 for x,z in j['group_centers']),(state,'group',a)
    assert all(dist(x,z,a)>.5 for x,z in targets),(state,'target',a)
  # 0.5m navigation grid with actual player radius; includes garden reservation for future combination.
  xmin,zmin,xmax,zmax=j['bounds'];xx,zz=np.meshgrid(np.arange(xmin+.5,xmax,.5),np.arange(zmin+.5,zmax,.5));blocked=np.zeros(xx.shape,bool)
  for a in all_rects:blocked|=np.hypot(np.maximum(np.abs(xx-a['x'])-a['w']/2,0),np.maximum(np.abs(zz-a['z'])-a['d']/2,0))<.45
  for x,z,r in trees:blocked|=np.hypot(xx-x,zz-z)<r+.45
  cell=lambda x,z:(round((z-zmin-.5)*2),round((x-xmin-.5)*2));start=cell(0,34);assert not blocked[start];seen={start};todo=collections.deque([start])
  while todo:
   y,x=todo.popleft()
   for a,b in [(y+1,x),(y-1,x),(y,x+1),(y,x-1)]:
    if 0<=a<blocked.shape[0] and 0<=b<blocked.shape[1] and not blocked[a,b] and (a,b) not in seen:seen.add((a,b));todo.append((a,b))
  for x,z in targets:assert cell(x,z) in seen,(state,'path',x,z,cell(x,z))
  for a in j['town_r4']['blockers']:
   x,z=a['at'];assert blocked[cell(x,z)]==(state=='occupied'),(state,'burning shortcut',a['id'])
   if state=='liberated':assert cell(x,z) in seen
  res[state]={'reachable_half_m_cells_with_reserved_garden':len(seen),'collision_count_excluding_reserved_garden':len(physical+extras+yr)+len(trees),'targets':len(targets),'all_pass':True}
 # Existing road masks remain exactly; add contact shading for changed footprints by replacing B from all actual structures.
 base=np.array(Image.open(root/'town_r4/TownStreetMask.png').convert('RGB'));h,w=base.shape[:2];Y,X=np.mgrid[0:h,0:w];px=(X+.5)/w*86-43;pz=(Y+.5)/h*96-51;shade=np.ones((h,w),dtype=np.float32);labels={'Tavern','Well','Merchant','Smithy'}|{a['id'] for a in town['homes']+houses}|{a['id'] for a in j['town_r5']['fortifications'] if a.get('collision',False)}
 for r in physical:
  if r['label'] not in labels:continue
  dx=np.abs(px-r['x'])-r['w']/2;dz=np.abs(pz-r['z'])-r['d']/2;d0=np.hypot(np.maximum(dx,0),np.maximum(dz,0))+np.minimum(np.maximum(dx,dz),0);shade=np.minimum(shade,1-(.49*np.exp(-np.maximum(d0,0)**2/.50**2)+.13*np.exp(-np.maximum(d0,0)**2/1.15**2)))
 base[...,2]=np.rint(255*shade).astype(np.uint8);mask=out/'DenseStreetContactMask.png';Image.fromarray(base,'RGB').save(mask);assert np.array_equal(base[...,:2],np.array(Image.open(root/'town_r4/TownStreetMask.png'))[...,:2])
 overrides={a['id']:'dense_r8/'+a['asset']+'_rowhouse_r8' for a in town['homes']+houses if a['id'] in OVERRIDES or a in houses}
 lights=[]
 for q in houses:
  if q['id'] not in ('east_terrace_mid','east_terrace_upper'):continue
  x,y,z=art[q['asset']]['sconce_light_point_centered'];a=math.radians(q['yaw_deg']);scale=q['scale'];p=[round(q['at'][0]+scale*(math.cos(a)*x+math.sin(a)*z),4),round(y*scale,4),round(q['at'][1]+scale*(-math.sin(a)*x+math.cos(a)*z),4)]
  lights.append({'id':q['id']+'_wall_lantern','at':p,'range':3.8,'liberated_energy':.95})
 overlay={'schema':1,'description':'Coherent east cottage/merchant terrace and tightened central street. New actual slate-residential models and window/chimney details. Reversible art review only. Base 0346cda3.','new_homes':houses,'new_solids':newsol,'moves':move_records,'asset_overrides':overrides,'sconce_lights':lights,'contact_mask':'dense_r8/'+mask.name,'mask_sha256':hashlib.sha256(mask.read_bytes()).hexdigest(),'review_points':REVIEW,'added_colliders':len(newsol),'expected_occupied':res['occupied']['collision_count_excluding_reserved_garden'],'expected_liberated':res['liberated']['collision_count_excluding_reserved_garden'],'qa':res,'reserved_central_garden':garden}
 (out/'dense_street.json').write_text(json.dumps(overlay,indent=2)+'\n')
 # Source geometry cost: six clone meshes, eleven total detailed buildings. Source triangles not device measured draw calls.
 import refine_tavern_roof_r7 as rr
 def tris(asset):
  jd,_=rr.load(root/(j['town_r7_architecture']['asset_variants'][asset]+'.glb'));return sum(jd['accessors'][p['indices']]['count']//3 for m in jd['meshes'] for p in m['primitives']),sum(len(m['primitives']) for m in jd['meshes'])
 extra_base=sum(tris(q['asset'])[0] for q in houses);extra_detail=sum(art[q['asset']]['added_triangles'] for q in town['homes']+houses if q['id'] in overrides);extra_surfaces=sum(tris(q['asset'])[1] for q in houses)+sum(art[q['asset']]['new_surface_count'] for q in town['homes']+houses if q['id'] in overrides)
 metrics={'result':'PASS','new_houses':len(houses),'detailed_placements':len(overrides),'new_source_triangles_base_clones':extra_base,'extra_detail_triangles':extra_detail,'total_increment_triangles':extra_base+extra_detail,'increment_primitive_surfaces_before_frustum_culling':extra_surfaces,'new_GLb_source_bytes':sum((out/(a+'_rowhouse_r8.glb')).stat().st_size for a in art),'additional_active_ground_texture_samplers':0,'new_runtime_material_textures':0,'new_unshadowed_phase_only_lights':len(lights),'both_states':res,'notes':'Route flood includes reserved central garden; actual runtime base+dense does not include that garden yet. Actual GPU drawcalls/physical M2 unmeasured.'}
 (out/'DENSE_LAYOUT_QA.json').write_text(json.dumps(metrics,indent=2)+'\n');print(json.dumps(metrics,indent=2))
 # Exact readable top-down authored footprint and road frame, not gameplay image.
 qa_dir.mkdir(parents=True,exist_ok=True);im=Image.new('RGB',(1480,960),'#202522');d=ImageDraw.Draw(im);f='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';big=ImageFont.truetype(f,24);sm=ImageFont.truetype(f,11);med=ImageFont.truetype(f,15)
 for dx,title,rrr in [(20,'RETAINED R7 + DRESSING',j['solid']),(760,'DENSE STREET REVIEW — SIX NEW HOUSES',physical)]:
  d.text((dx,8),title,font=big,fill='#e9e1d4');P=lambda x,z:(dx+(x+36)*9.7,48+(z+42)*12.3);rect=lambda x,z,w,h:[P(x-w/2,z-h/2),P(x+w/2,z+h/2)]
  for s in j['town_r4']['streets']:d.line([P(*p) for p in s['points']],fill='#555857',width=int(s['width']*10))
  for x,z in j['group_centers']:
   if z<=17:d.ellipse(rect(x,z,10.6,10.6),outline='#aa8145',width=2)
  for a in rrr:
   if a['z']>17:continue
   col='#5d8e98' if a['label'] in {q['label'] for q in newsol} else '#937467';d.rectangle(rect(a['x'],a['z'],a['w'],a['d']),fill=col,outline='#c7b49b')
  for a in treeguard:d.rectangle(rect(a['x'],a['z'],a['w'],a['d']),fill='#496e42',outline='#93c66e')
  for name,(x,_,z) in j['hub_points'].items():d.ellipse(rect(x,z,.65,.65),fill='#f4d47c');d.text(P(x+.4,z+.4),name,font=sm,fill='#eed9a4')
  for name,(x,_,z) in REVIEW.items():d.ellipse(rect(x,z,.7,.7),fill='#f4f2dc');d.text(P(x+.4,z-.8),name.replace('east_terrace_',''),font=sm,fill='#eee')
 d.text((20,870),'Ochre rings = preserved 5.3 m encounter clearance. Green = household/central garden.',font=med,fill='#d3c7b7');d.text((760,870),'Blue = new authored rowhouses. Existing road/gate/quest/service coordinates retained.',font=med,fill='#d3c7b7');d.text((20,900),'Actual authored collision map; diagram is not a render. Reserved central garden shown for integration planning.',font=med,fill='#d3c7b7');im.save(qa_dir/'Dense_Street_Actual_Layout.png')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('qa',type=Path);a=p.parse_args();run(a.root,a.out,a.qa)
