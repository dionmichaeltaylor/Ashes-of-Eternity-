"""Real CC0 source maps and authored Greyhaven context mask; no randomized image noise.
The ground remains one opaque plane. Source maps are unchanged apart from resampling,
normal renormalization, and packing genuine roughness into alpha. The context mask is
placement-derived, not painted gray blobs. R=rounded cultivated bed, G=leaf/moss shelter,
B=localized dampness. Original street mask remains independent for layout iteration.
"""
import argparse,hashlib,json,math,copy
from pathlib import Path
import numpy as np
from PIL import Image
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def signed_rect(X,Z,cx,cz,w,d,r=.20):
 qx=np.abs(X-cx)-w/2+r;qz=np.abs(Z-cz)-d/2+r
 return np.hypot(np.maximum(qx,0),np.maximum(qz,0))+np.minimum(np.maximum(qx,qz),0)-r
def ellipse(X,Z,cx,cz,w,d):
 return np.sqrt(((X-cx)/w)**2+((Z-cz)/d)**2)
def save_pbr(src,out):
 records=json.loads((src/'verified_sources.json').read_text());maps={k:{n:v for kk,n,v in records if kk==k}for k,_,_ in records}
 for k,stem in [('mud_forest','DampEarth'),('forest_leaves_02','MossLitter'),('cobblestone_floor_03','WeatheredCobble')]:
  m=maps[k];files={n:src/v['filename'] for n,v in m.items()}
  for n,p in files.items():assert sha(p)==m[n]['sha256']
  al=Image.open(files['Diffuse']).convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)
  arm=Image.open(files['arm']).convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)
  al.putalpha(arm.getchannel('G'));al.save(out/(stem+'_AR.webp'),lossless=True,method=5)
  n=np.asarray(Image.open(files['nor_gl']).convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS),dtype=np.float32)/127.5-1;n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-6)
  Image.fromarray(np.clip(np.rint((n+1)*127.5),0,255).astype(np.uint8)).save(out/(stem+'_N.webp'),lossless=True,method=5)
 # Original photoscanned height and ambient occlusion, no parallax, no actual terrain displacement.
 h=json.loads((src/'height_source.json').read_text());f=src/h['filename'];assert sha(f)==h['sha256']
 a=np.asarray(Image.open(f),dtype=np.float32)
 if a.ndim==3:a=a[:,:,0]
 lo,hi=np.quantile(a,[.01,.99]);a=np.clip((a-lo)/max(hi-lo,1),0,1)
 height=Image.fromarray(np.uint8(a*255)).resize((512,512),Image.Resampling.LANCZOS)
 # neutral data map: R actual normalized height, G actual scan AO, B unused.
 ao=Image.open(src/maps['cobblestone_floor_03']['arm']['filename']).convert('RGB').getchannel('R').resize((512,512),Image.Resampling.LANCZOS)
 Image.merge('RGB',(height,ao,Image.new('L',(512,512),0))).save(out/'CobbleHeightAO.png',optimize=True)
 report={'license':'CC0 https://polyhaven.com/license','source_pages':{k:'https://polyhaven.com/a/'+k for k in maps},'source_assets':{k:{a:json.loads((src/(k+'-info.json')).read_text()).get(a)for a in ['authors','dimensions']}for k in maps},'maps':maps,'height':h,'normal':'OpenGL +Y, quantized normalized 1024; roughness alpha linear from original ARM green; source RGB unchanged','height_percentiles':[float(lo),float(hi)],'files':{p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in out.glob('*') if p.suffix in ['.webp','.png'] and not p.name.startswith('GroundContext')}}
 (out/'PROVENANCE.json').write_text(json.dumps(report,indent=2)+'\n')
def bake(root,central,dense=False,cohesion=False):
 out=root/'ground_art';town=json.loads((root/'greyhaven.json').read_text());yards=json.loads((root/'lived_in/lived_in.json').read_text())['yards']
 if central:yards=yards+[json.loads((root/'lived_in/central_garden.json').read_text())]
 # Reproduce the actual world overlay without mutating the authoritative source manifest.
 # All existing legacy masks remain recoverable as the PreDense branch.
 if dense:
  overlay=json.loads((root/'dense_r8/dense_street.json').read_text())
  town=copy.deepcopy(town)
  for move in overlay['moves']:
   records=town['occupation_solids'] if move['phase']=='occupied' else town['solid']
   matches=[r for r in records if r['label']==move['id']]
   assert len(matches)==1 and [matches[0]['x'],matches[0]['z']]==move['from'],move
   matches[0]['x'],matches[0]['z']=move['at']
  town['solid']+=overlay['new_solids']
  new_ids={r['label'].lower() for r in overlay['new_solids']}
 else:new_ids=set()
 if cohesion:
  assert dense
  overlay=json.loads((root/'cohesion_r9/town_cohesion.json').read_text())
  for move in overlay['moves']:
   records=town['occupation_solids'] if move['phase']=='occupied' else town['solid']
   matches=[r for r in records if r['label']==move['id']]
   assert len(matches)==1 and [matches[0]['x'],matches[0]['z']]==move['from'],move
   matches[0]['x'],matches[0]['z']=move['at']
  town['solid']+=overlay['new_solids']
  new_ids|={r['label'].lower() for r in overlay['new_solids']}
 n=1024;x=np.linspace(-43+43/n,43-43/n,n,dtype=np.float32);z=np.linspace(-51+48/n,45-48/n,n,dtype=np.float32);X,Z=np.meshgrid(x,z)
 # Meter-space shape perturbation only, never invented surface grain.
 Xo=X+.115*np.sin(Z*4.3+X*1.7)+.06*np.sin(Z*10.2-X*4)
 Zo=Z+.11*np.sin(X*4.5-Z*2.1)+.055*np.sin(X*10+Z*3.3)
 bed=np.zeros_like(X);shelter=bed.copy();wet=bed.copy()
 for y in yards:
  cx,cz=y['at'];w,d=y['size'];q=signed_rect(Xo,Zo,cx,cz,w-.04,d-.04,min(.42,.21*min(w,d)))
  # Smooth irregular planted bed under existing fence/curb, subtle spill outside.
  m=1-smooth(-.32,.31,q);bed=np.maximum(bed,m)
  band=np.exp(-((q-.12)/.50)**2)*.40;shelter=np.maximum(shelter,band)
  if y.get('tree'):
   t=y['tree'];ox,oz=t['offset'];sc=t['scale'];sx,sz=(sc[0],sc[2]) if isinstance(sc,list)else (sc,sc)
   # Tree litter follows actual canopy and drift rather than a rectangular fill.
   e=ellipse(Xo,Zo,cx+ox+.27,cz+oz+.34,max(.9,1.45*sx),max(1,1.75*sz))
   crown=(1-smooth(.54,1.25,e))*.85;shelter=np.maximum(shelter,crown);wet=np.maximum(wet,crown*.26)
 # Use actual sheltered structural footprints, not arbitrary scatter.
 for b in town['solid']:
  label=b.get('label','').lower()
  if label not in new_ids and not any(k in label for k in ['home','tavern','merchant','smithy','cottage','well']):continue
  q=signed_rect(Xo,Zo,b['x'],b['z'],b['w'],b['d'],.17)
  band=(1-smooth(.04,.86,q)) * smooth(-.27,.04,q)
  shelter=np.maximum(shelter,band*.66);wet=np.maximum(wet,band*.32)
 # A small damp spill and foot-worn approach beside the one existing well.
 # Keep actual original service route/position intact and avoid one large puddle.
 wpt=town['hub_points']['well'];e=ellipse(Xo,Zo,wpt[0]+.65,wpt[2]+.30,1.45,.85)
 wet=np.maximum(wet,(1-smooth(.22,1.2,e))*.72)
 e=ellipse(Xo,Zo,wpt[0]-.05,wpt[2]+.0,.73,.61)
 shelter*=1-.75*(1-smooth(.25,1.3,e))
 rgb=np.dstack((bed,shelter,wet));name='GroundContext'+('' if cohesion else ('R8' if dense else 'PreDense'))+('' if central else 'NoCentral')+'.png'
 Image.fromarray(np.clip(np.rint(rgb*255),0,255).astype(np.uint8),'RGB').save(out/name,optimize=True)
 return {'file':name,'size':n,'sha256':sha(out/name),'garden_count':len(yards),'world_bounds':[-43,-51,43,45],'channel_mean':[float(x) for x in rgb.mean(axis=(0,1))],'dense':dense,'cohesion':cohesion,'structure_rects':sum(1 for b in town['solid'] if b['label'].lower() in new_ids or any(k in b['label'].lower() for k in ['home','tavern','merchant','smithy','cottage','well']))}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--source',type=Path);a=p.parse_args();out=a.root/'ground_art';out.mkdir(exist_ok=True)
 if a.source:save_pbr(a.source,out)
 r={'masks':[bake(a.root,central,dense,cohesion) for dense,cohesion in ((True,True),(True,False),(False,False)) for central in (True,False)]};(out/'MASK_QA.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
