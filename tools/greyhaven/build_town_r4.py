"""Deterministic Greyhaven town-density proposal, from the exact R3 manifest.
No new building geometry: preserve the original authored, optimized GLB variants,
reuse material resources, and apply rigid runtime placements + minor uniform scale.
The connected cobbled-street mask is authored from explicit polyline/courtyard
geometry. Collision footprints are generated from the same placement records.
Run once on an unmodified R3 asset directory; source CC0 pack is optional for
layout validation and required to create the new photographic setts PBR maps.
"""
import argparse, collections, hashlib, json, math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GROUPS=[(0,25),(0,15),(1,5),(-20,0),(-20,-10),(20,0),(20,10),(0,-15),(-1,-24),(0,-30)]
CENTERS=[(0,34),GROUPS[0],GROUPS[1],GROUPS[3],GROUPS[5],GROUPS[7],GROUPS[9]]
# 12 homes/cottages; primary entries retain their original asset node names so
# stage dressing and review code continue to bind by original authored identity.
HOMES=[
 ('homea','HomeA','homea',-9,8.5,.95,0),
 ('homee','HomeE','homee',10,8.7,.95,0),
 ('homeb','HomeB','homeb',-8.6,-4,.95,0),
 ('homed','HomeD','homed',8.6,-4,.95,0),
 ('homec','HomeC','homec',-29.5,0,.9,0),
 ('cottage','Cottage','cottage',29.5,5,.9,0),
 ('homeb','HomeB','homeb_west_gate',-18,10,.9,180),
 ('homee','HomeE','homee_east_lane',18,-10,.9,180),
 ('homed','HomeD','homed_tavern_row',-11.5,-11,.9,0),
 ('homeb','HomeB','homeb_tavern_west',-23,-24,.95,180),
 ('homed','HomeD','homed_smithy_row',16,-20,.95,0),
 ('homee','HomeE','homee_north_row',15,-30,.95,180),
]
PROPS=[('bench','Bench','bench',5.0,-8.2,1,0),
       ('board','Board','board',-5.6,-8.7,1,0),
       ('roadfencea','RoadFenceA','yard_fence_west',-27.5,-23,.80,0),
       ('roadfenceb','RoadFenceB','yard_fence_east',23.5,-23,.80,0)]
STAGE_MOVES=[('stakesa','StakesA','stakesa',-5.5,-5.4,1,0),('stakesb','StakesB','stakesb',5.5,-5.4,1,0)]
BLOCKERS=[('brokencart','BrokenCart','burning_west_shortcut',-22,-18,1,0),
          ('brokencart','BrokenCart','burning_east_shortcut',22.3,-15.2,.95,0)]
# Cobblestone widths are full road widths, not free combat radius. Worn aprons
# remain walkable outside the paved surface; mud stays outside the town gate.
STREETS=[
 ('main_street',5.5,[(0,16.0),(0,12),(.6,5),(0,-2),(.3,-14),(-1,-24),(0,-33)]),
 ('west_cross',4.1,[(0,1.5),(-7,1.5),(-14,1.5),(-20,0),(-25.1,-.5)]),
 ('east_cross',4.1,[(0,1.5),(7,1.5),(14,1.5),(20,0),(25.4,1.0)]),
 ('west_gate_lane',3.0,[(0,12.4),(-5.1,12.9),(-13,13.4),(-19.5,13.8),(-21.7,10),(-20,0)]),
 ('east_gate_lane',3.1,[(0,12.4),(5,13.0),(13.7,13.6),(20,10),(20,0)]),
 ('west_cottage_lane',3.9,[(-20,0),(-20,-10),(-21.7,-16),(-22,-22),(-22,-29),(-15,-33),(0,-33)]),
 ('east_cottage_lane',3.5,[(20,10),(20,0),(23.5,-7),(22.3,-15.2),(22.9,-24),(19,-31),(0,-33)]),
 ('tavern_cross',4.7,[(-21.7,-15),(-12.8,-15),(0,-15),(5.8,-15),(11,-16.7),(21.9,-15.2)]),
 ('smithy_well',2.7,[(5.8,-15),(6.4,-20),(5.45,-26),(4.7,-30),(0,-33)]),
]
COURTS=[(0,14.3,4.0,3.0),(1,5,4.5,4.5),(-20,0,4.5,4.0),(-20,-10,4.3,4.4),
        (20,0,4.5,4.0),(20,10,4.3,3.6),(0,-15,6.5,5.4),(-1,-24,4.0,3.8),(0,-30,4.5,4.5)]

def drect(x,z,r):
 return math.hypot(max(abs(x-r['x'])-r['w']/2,0),max(abs(z-r['z'])-r['d']/2,0))

def footprint(row, old, occupied=False):
 asset,label,name,x,z,scale,yaw=row; src=old[label];w=src['w']*scale;d=src['d']*scale
 if yaw%180==90:w,d=d,w
 p={'asset':asset,'source_label':label,'id':name,'from':[src['x'],src['z']], 'at':[x,z], 'yaw_deg':yaw,'scale':scale}
 rect={'k':'b','label':name,'x':x,'z':z,'w':round(w,4),'d':round(d,4)}
 return p,rect

def segdist(x,z,a,b):
 ax,az=a;bx,bz=b;dx=bx-ax;dz=bz-az
 t=np.clip(((x-ax)*dx+(z-az)*dz)/(dx*dx+dz*dz),0,1)
 return np.sqrt((x-(ax+t*dx))**2+(z-(az+t*dz))**2)

def smoothstep(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

def street_distance(x,z):
 road=np.full(np.broadcast(x,z).shape,1000.0)
 for _,width,pts in STREETS:
  for a,b in zip(pts,pts[1:]):road=np.minimum(road,segdist(x,z,a,b)-width*.5)
 for cx,cz,rx,rz in COURTS:
  # Approximate physical distance to an ellipse boundary for feathering.
  road=np.minimum(road,(np.sqrt(((x-cx)/rx)**2+((z-cz)/rz)**2)-1)*min(rx,rz))
 return road

def validate(j):
 old=j['town_r4']['source']; rects=j['solid']; occ=j['occupation_solids']; liber=j['liberated_solids']
 for r in rects+occ+liber:
  assert all(drect(x,z,r)>=5.999 for x,z in j['centers']),('legacy center clearance',r)
  assert all(drect(x,z,r)>=5.299 for x,z in j['group_centers']),('group clearance',r)
  for name,p in {**j['hub_points'],**j['review_points']}.items():assert drect(p[0],p[2],r)>.5,(name,r)
 for state,extras in [('occupied',occ),('liberated',liber)]:
  full=rects+extras
  for i,a in enumerate(full):
   for b in full[i+1:]:
    assert abs(a['x']-b['x'])>=(a['w']+b['w'])/2-.001 or abs(a['z']-b['z'])>=(a['d']+b['d'])/2-.001,(state,'overlap',a['label'],b['label'])
  # Exact town stages, hub services, review points and reopened shortcuts
  # reachable via independent 0.5m grid with .45m pedestrian margin.
  step=.5;x0,z0,x1,z1=j['bounds'];xs=np.arange(x0+.5,x1,step);zs=np.arange(z0+.5,z1,step);X,Z=np.meshgrid(xs,zs)
  blocked=np.zeros(X.shape,bool)
  for r in full:blocked|=(np.hypot(np.maximum(abs(X-r['x'])-r['w']/2,0),np.maximum(abs(Z-r['z'])-r['d']/2,0))<.45)
  for n,x,z,sc,_ in j['scatter']:
   if n.startswith('Tree'):blocked|=(np.hypot(X-x,Z-z)<.45+.32*sc)
  def cell(x,z):return round((z-zs[0])/step),round((x-xs[0])/step)
  origin=cell(0,34);assert not blocked[origin]
  queue=collections.deque([origin]);seen={origin}
  while queue:
   y,x=queue.popleft()
   for iy,ix in [(y-1,x),(y+1,x),(y,x-1),(y,x+1)]:
    if 0<=iy<len(zs) and 0<=ix<len(xs) and not blocked[iy,ix] and (iy,ix) not in seen:seen.add((iy,ix));queue.append((iy,ix))
  for x,z in GROUPS+[(p[0],p[2]) for p in list(j['hub_points'].values())+list(j['review_points'].values())]:assert cell(x,z) in seen,(state,'unreachable',x,z)
  for b in j['town_r4']['blockers']:
   c=cell(*b['at']);assert (bool(blocked[c]) if state=='occupied' else not bool(blocked[c])),(state,b)
   if state=='liberated':assert c in seen,(state,'shortcut unreachable',b)
 assert len(j['town_r4']['homes'])==12
 return {'occupied_colliders':len(rects)+len(occ)+sum(n.startswith('Tree') for n,*_ in j['scatter']),'liberated_colliders':len(rects)+len(liber)+sum(n.startswith('Tree') for n,*_ in j['scatter']),'homes':12,'groups':len(GROUPS),'both_routes_pass':True,'occupied_blocks':len(j['town_r4']['blockers'])}

def make_mask(out,j,n=768):
 # Match actual plane x[-43,43], z[-51,45]; PNG rows go from z=-51 to45.
 X,Z=np.meshgrid(np.linspace(-43,43,n),np.linspace(-51,45,n));d=street_distance(X,Z)
 # Irregular worn edges, not geometric hard painted lines. The paved core is
 # continuous. Weathered yards around the streets expose dirt and moss.
 edge=.12*np.sin(X*2.1+Z*.9)+.10*np.sin(Z*4.0-X*1.6)+.09*np.cos(X*7.2+Z*5.1)
 stone=(1-smoothstep(-.32,.64,d+edge))*(1-smoothstep(15.7,17.1,Z))
 yard=(1-smoothstep(.4,3.7,d))*(1-smoothstep(16.0,18.0,Z))
 for r in j['solid']:
  if r['label'] in ['RoadsideCross','RoadFenceA','RoadFenceB'] or r['label'].startswith('Gate'):continue
  dd=np.hypot(np.maximum(abs(X-r['x'])-r['w']/2,0),np.maximum(abs(Z-r['z'])-r['d']/2,0))
  yard=np.maximum(yard,.76*(1-smoothstep(.25,1.7,dd)))
  # Keep the road edges hugging actual wall footprints.
  inside=(abs(X-r['x'])<r['w']/2-.15)&(abs(Z-r['z'])<r['d']/2-.15)
  stone=np.where(inside,0,stone)
 img=np.stack((stone,yard,np.zeros_like(stone)),axis=-1)
 Image.fromarray(np.uint8(np.clip(img,0,1)*255+.5),'RGB').save(out/'TownStreetMask.png',optimize=True)

def pack_material(out,src):
 src=Path(src); src=src/'cobblestone_floor_03' if (src/'cobblestone_floor_03').is_dir() else src
 color=Image.open(src/'albedo.jpg').convert('RGB');rough=Image.open(src/'roughness.jpg').convert('L').resize(color.size)
 rgba=color.convert('RGBA');rgba.putalpha(rough);rgba.save(out/'Cobblestone_AR.webp',lossless=True,quality=100,method=4)
 Image.open(src/'normal_gl.png').convert('RGB').save(out/'Cobblestone_N.webp',lossless=True,quality=100,method=4)
 provenance=json.loads((src/'provenance.json').read_text()); provenance['runtime_maps']={p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in [out/'Cobblestone_AR.webp',out/'Cobblestone_N.webp']}
 provenance['runtime_transform']='RGB original CC0 sRGB albedo, alpha verified linear roughness; normal original OpenGL +Y; lossless WebP packaging. No private source uploaded.'
 (out/'COBBLESTONE_PROVENANCE.json').write_text(json.dumps(provenance,indent=2)+'\n')

def run(d,cc0,preview):
 p=d/'greyhaven.json';j=json.loads(p.read_text());assert 'town_r4' not in j and 'terrain_r3' in j
 old={r['label']:r.copy() for r in j['solid']+j['occupation_solids']};homes=[];props=[];blockers=[];stage_moves=[];moved={r[1] for r in HOMES+PROPS if r[0]==r[2]}
 j['solid']=[r for r in j['solid'] if r['label'] not in moved]
 for row in HOMES:
  placement,rect=footprint(row,old);homes.append(placement);j['solid'].append(rect)
 for row in PROPS:
  placement,rect=footprint(row,old);props.append(placement);j['solid'].append(rect)
 for row in STAGE_MOVES:
  placement,rect=footprint(row,old,True);stage_moves.append(placement);j['occupation_solids']=[r for r in j['occupation_solids'] if r['label']!=row[1]];j['occupation_solids'].append(rect)
 for row in BLOCKERS:
  placement,rect=footprint(row,old,True);blockers.append(placement);j['occupation_solids'].append(rect)
 j['centers']=CENTERS;j['group_centers']=GROUPS
 # Updated normal camera walking positions on the new actual streets, not a
 # wider or staged camera. Preserve all established hub interaction points.
 j['review_points'].update({'gate':[0,0,12.9],'west':[-16.5,0,0],'east':[16.5,0,0],
    'main_street':[0,0,-1.5],'north_lane':[0,0,-29],'west_lane':[-20,0,-10],
    'east_lane':[20,0,10],'tavern':[-12.8,0,-15],'common':[0,0,-13],
    'blocked_west':[-22,0,-13.3],'blocked_east':[22.3,0,-10.8]})
 # All existing terrain scatter is reused except where architecture, road
 # paving, actual clear combat centers, or new collision-bearing trunks clash.
 rects=j['solid']+j['occupation_solids']+j['liberated_solids']; kept=[]
 for n,x,z,sc,yaw in j['scatter']:
  is_tree=n.startswith('Tree');margin=2.0 if is_tree else .40
  if any(drect(x,z,r)<margin for r in rects):continue
  if is_tree and any(math.hypot(x-a,z-b)<6.0+.32*sc for a,b in GROUPS+[(0,34)]):continue
  sd=float(street_distance(np.array(x),np.array(z)))
  if z<17 and ((is_tree and sd<2.6) or (sd<.1 and n not in ['LeafLitter','StoneA','StoneB','StoneC','Twigs'])):continue
  if z<17 and sd<-.5 and n in ['StoneA','StoneB','StoneC','Twigs']:continue
  kept.append([n,x,z,sc,yaw])
 # existing fire rows default size1; two visible burning cart route blockers
 # each use one stronger fire group, sharing the existing flame material.
 j['fires'] += [[-22,.75,-18,1.65],[22.3,.75,-15.2,1.55]]
 j['scatter']=kept;j['scatter_count']=len(kept)
 j['town_r4']={'source':'fa8ae617 terrain R3; original optimized Packet 017 GLBs unchanged',
      'homes':homes,'props':props,'stage_moves':stage_moves,'blockers':blockers,'streets':[{'id':n,'width':w,'points':pts} for n,w,pts in STREETS],
      'courtyards':COURTS,'status':'owner direction cohesive town; exact native render and device performance still pending'}
 out=d/'town_r4';out.mkdir(exist_ok=True);make_mask(out,j);pack_material(out,cc0)
 qa=validate(j);j['town_r4']['qa']=qa
 p.write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(qa,indent=2))
 if preview:
  # Developer map only, not a gameplay or concept screenshot.
  im=Image.open(out/'TownStreetMask.png').resize((860,960));a=np.asarray(im).astype(float)/255;rgb=np.zeros_like(a);rgb[:]=[.16,.22,.18];rgb=rgb*(1-a[:,:,0,None])+np.array([.52,.50,.43])*a[:,:,0,None]
  im=Image.fromarray(np.uint8(rgb*255)).transpose(Image.Transpose.FLIP_TOP_BOTTOM);dr=ImageDraw.Draw(im)
  def xy(x,z):return (round((x+43)*10), round((45-z)*10))
  for r in j['solid']:
   p0=xy(r['x']-r['w']/2,r['z']+r['d']/2);p1=xy(r['x']+r['w']/2,r['z']-r['d']/2);dr.rectangle([p0,p1],fill='#49464a',outline='#c6b6a2',width=2);dr.text((p0[0]+3,p0[1]+3),str(r['label'])[:18],fill='#f1e8d8')
  for i,(x,z) in enumerate(GROUPS):
   px,py=xy(x,z);dr.ellipse([px-53,py-53,px+53,py+53],outline='#fa7a65',width=2);dr.text((px-8,py-6),str(i+1),fill='#ffe9d0')
  for b in blockers:
   px,py=xy(*b['at']);dr.rectangle([px-23,py-14,px+23,py+14],fill='#c16637',outline='#f2a77c');dr.text((px-18,py-9),'BLOCK',fill='white')
  for k,(x,_,z) in j['hub_points'].items():
   px,py=xy(x,z);dr.ellipse([px-5,py-5,px+5,py+5],fill='#f2df6a');dr.text((px+7,py-7),k,fill='#f2df6a')
  im.save(preview)

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('directory',type=Path);ap.add_argument('--cc0',type=Path);ap.add_argument('--preview',type=Path);ap.add_argument('--check-only',action='store_true');a=ap.parse_args()
 if a.check_only:print(json.dumps(validate(json.loads((a.directory/'greyhaven.json').read_text())),indent=2))
 else:
  assert a.cc0,'--cc0 path to downloaded verified Poly Haven source';run(a.directory,a.cc0,a.preview)
