"""Original offline-only R7 analytic ground contact mask and obscured window-glass emission.
Preserves exact original street-mask R/G; previously-unused B carries localized contact shading.
No new runtime terrain texture sample. Not raytraced AO; explicit static footprint approximation.
"""
from pathlib import Path
import argparse,json,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,zoom

def run(root,out,all_town=False):
 out.mkdir(parents=True,exist_ok=True);orig=np.array(Image.open(root/'town_r4/TownStreetMask.png').convert('RGB'));h,w=orig.shape[:2];Y,X=np.mgrid[0:h,0:w];px=(X+.5)/w*86-43;pz=(Y+.5)/h*96-51;j=json.loads((root/'greyhaven.json').read_text());shade=np.ones((h,w),dtype=np.float32)
 labels={'Tavern','homed_tavern_row','Well'}
 if all_town:
  labels={'Tavern','Well','Merchant','Smithy'} | {a['id'] for a in j['town_r4']['homes']} | {a['id'] for a in j['town_r5']['fortifications'] if a.get('collision',False)}
 for r in j['solid']:
  if r['label'] not in labels:continue
  dx=np.abs(px-r['x'])-r['w']/2;dz=np.abs(pz-r['z'])-r['d']/2;dist=np.hypot(np.maximum(dx,0),np.maximum(dz,0))+np.minimum(np.maximum(dx,dz),0)
  # Outside footprint contact gradient, wide low-amplitude falloff; inside hidden geometry darkest.
  s=1-(.49*np.exp(-np.maximum(dist,0)**2/(.50**2))+.13*np.exp(-np.maximum(dist,0)**2/(1.15**2)));shade=np.minimum(shade,s)
 orig[...,2]=np.rint(shade*255).astype(np.uint8);Image.fromarray(orig,'RGB').save(out/('GreyhavenContactMaskTown.png' if all_town else 'GreyhavenContactMask.png'))
 # Authored periodic mottling, dust and glass micro ripples. Single grayscale emission map,
 # subtle rather than fake reflected images. Dark/warm glass remains visibly textured.
 rng=np.random.default_rng(841);N=256;arr=rng.normal(size=(N,N));coarse=gaussian_filter(arr,12,mode='wrap');mid=gaussian_filter(arr,2.8,mode='wrap');coarse/=coarse.std();mid/=mid.std();yy,xx=np.mgrid[:N,:N];rip=np.sin(xx*2*np.pi/32+.7*np.sin(yy*2*np.pi/64));m=np.clip(.60+.11*coarse+.07*mid+.03*rip+.022*arr,.26,.94)
 Image.fromarray(np.rint(m*255).astype(np.uint8),'L').save(out/'ObscuredGlassEmission.png')
 print('Original street R/G preserved; B analytic contact mask plus glass emission generated.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('--town',action='store_true');a=p.parse_args();run(a.root,a.out,a.town)
