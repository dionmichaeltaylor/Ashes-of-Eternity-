"""R3 terrain materials — original deterministic surfaces derived from the project's CC0 photo scans.
No external AI images. Frequency-separate source mud tracks, natural soil/gravel, patchy scrub,
and hand-laid weathered irregular stone courses with coherent height/normal/roughness.
RGB=A sRGB albedo, alpha=linear roughness, separate tangent-space +Y normal. Repeat-periodic.
Offline authoring dependency NumPy, SciPy, Pillow; runtime needs only 6 texture samplers.
"""
from pathlib import Path
import argparse,json,hashlib,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter, zoom
from scipy.spatial import cKDTree

def smooth(a,b,v):
 t=np.clip((v-a)/(b-a),0,1)
 return t*t*(3-2*t)
def rgb(v): return np.asarray(v,dtype=np.float32).reshape(1,1,3)
def luma(a):return a[...,0]*.2126+a[...,1]*.7152+a[...,2]*.0722
def mix(a,b,t):return a*(1-t[...,None])+b*t[...,None]
def normalized(v):
 return np.clip((v-v.mean())/(v.std()+1e-6),-3.3,3.3).astype(np.float32)
def periodic_noise(rng,n,cells):
 # Wrap-aware interpolation of a coarse lattice; no edges or visible seams.
 g=rng.normal(size=(cells,cells)).astype(np.float32)
 y,x=np.mgrid[0:n,0:n].astype(np.float32)*cells/n
 i,j=np.floor(y).astype(int),np.floor(x).astype(int)
 f=y-i;t=x-j;f=f*f*(3-2*f);t=t*t*(3-2*t)
 v=(1-f)*((1-t)*g[i%cells,j%cells]+t*g[i%cells,(j+1)%cells])+f*((1-t)*g[(i+1)%cells,j%cells]+t*g[(i+1)%cells,(j+1)%cells])
 return normalized(v)
def load(src,name,n):
 p=src/(name+".webp")
 return np.asarray(Image.open(p).convert("RGB").resize((n,n),Image.Resampling.LANCZOS),dtype=np.float32)/255
def hp(a,sigma=12):
 return a-gaussian_filter(a,(sigma,sigma,0),mode="wrap")
def normal_from_height(h,world_m,strength=1):
 # Image Y goes down. Tangent-space texture +Y is up (+V), as Godot hint_normal.
 d=world_m/h.shape[0]
 dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))/(2*d)
 dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))/(2*d)
 n=np.dstack((-dx*strength,dy*strength,np.ones_like(h)))
 n/=np.linalg.norm(n,axis=2,keepdims=True)
 return ((n*.5+.5)*255+.5).clip(0,255).astype(np.uint8)
def save_maps(out,key,color,h,rough,world_m):
 color=np.clip(color,.025,.82)
 rgba=np.dstack((color,np.clip(rough,.32,1.0)))
 img=(rgba*255+.5).clip(0,255).astype(np.uint8)
 normal=normal_from_height(h,world_m,1.0)
 # Lossless alpha preserves authored roughness; image imports are VRAM-compressed+mipped.
 Image.fromarray(img,"RGBA").save(out/(key+"_AR.webp"),lossless=True,quality=100,method=4)
 Image.fromarray(normal,"RGB").save(out/(key+"_N.webp"),lossless=True,quality=100,method=4)
 return img,normal
def seam_stats(a):
 a=a.astype(np.float32)
 interior=np.mean(np.abs(np.diff(a,axis=1)))+np.mean(np.abs(np.diff(a,axis=0)))
 seam=np.mean(np.abs(a[:,0]-a[:,-1]))+np.mean(np.abs(a[0]-a[-1]))
 return round(float(seam/(interior+1e-6)),3)

def make(src,out,n=1024):
 rng=np.random.default_rng(31140328);world_m=4.0
 dirt=load(src,"dirt",n);grass=load(src,"grass",n);rock=load(src,"rock",n);moss=load(src,"moss",n);crack=load(src,"crack",n)
 # Remove the directional scan's big diagonal track, retain nondirectional photographed soil grain.
 dhi=hp(dirt,19);dhi=.48*dhi+.29*np.rot90(dhi,1)+.23*np.roll(np.rot90(dhi,3),n//3,axis=0)
 grain=np.clip(luma(dhi),-.18,.18)
 mineral_grain=hp(moss,23)*.52+hp(rock,17)*.25
 dry_cracks=hp(crack,32)
 stone_micro=hp(rock,13)
 macro=periodic_noise(rng,n,7);mid=periodic_noise(rng,n,31);detail=periodic_noise(rng,n,145);crumble=periodic_noise(rng,n,227)
 moisture=smooth(.18,1.7,macro+.35*mid)
 # Dark brown-gray mineral road soil with mottled moisture, non-directional micro grain.
 soil=rgb((.314,.270,.216))+(macro*.022+mid*.018+grain*.54+detail*.011)[...,None]
 # Actual photographed moss-grit and fissured dry-soil microstructure carry local detail.
 soil+=mineral_grain*.65 + dry_cracks*(1-moisture[...,None])*.38
 soil=mix(soil,soil*rgb((.70,.72,.75)),moisture*.58)
 soil_h=(detail*.00135+mid*.0018+grain*.0034+luma(mineral_grain)*.005+luma(dry_cracks)*(1-moisture)*.007).astype(np.float32)
 soil_rough=(.88-.27*moisture+.035*crumble).astype(np.float32)
 # Local gravel: sparse irregular rounded angular pebbles, source rock scan texture,
 # individual shade and physically derived (not painted directional shadow) relief.
 npx=n/world_m
 y,x=np.mgrid[0:n,0:n].astype(np.float32)
 gravel_h=np.zeros((n,n),dtype=np.float32);gravel_mask=np.zeros((n,n),dtype=np.float32)
 gravel_color=np.zeros((n,n,3),dtype=np.float32);gravel_rough=np.ones((n,n),dtype=np.float32)*.8
 gravel_field=periodic_noise(rng,n,19)
 for k in range(1450):
  cx,cy=rng.uniform(0,n,2)
  if rng.random()>0.26+0.61*float(smooth(-.5,1.5,gravel_field[int(cy)%n,int(cx)%n])):continue
  # Median 2.6cm, sparse 7–10cm larger stones; details read at game mip level.
  physical=float(np.clip(rng.lognormal(math.log(.034),.60),.013,.115));rad=physical*npx*.5
  rr=max(3,math.ceil(rad*1.75))
  X=np.arange(-rr,rr+1);Y=X.copy();Y_,X_=np.meshgrid(Y,X,indexing="ij")
  angle=rng.uniform(0,math.tau);c,s=math.cos(angle),math.sin(angle);aspect=rng.uniform(.58,.94)
  ix=(int(cx)+X)%n;iy=(int(cy)+Y)%n
  uu=(c*X_+s*Y_)/max(rad,1);vv=(-s*X_+c*Y_)/max(rad*aspect,1)
  ang=np.arctan2(vv,uu);edge=1+.07*np.sin(ang*5+rng.uniform(0,6))+.09*np.sin(ang*3+rng.uniform(0,6))
  r=np.sqrt(abs(uu)**1.7+abs(vv)**1.7)/edge
  mask=1-smooth(.72,1.06,r)
  hill=mask*(1-.29*np.clip(r,0,1)**2)*rng.uniform(.006,.021)*(physical/.045)**.48
  loc=np.ix_(iy,ix);prev=gravel_h[loc];win=hill>prev
  gravel_h[loc]=np.maximum(prev,hill)
  gravel_mask[loc]=np.where(win,mask,gravel_mask[loc])
  base=np.array(rng.choice([[.365,.345,.30],[.425,.405,.36],[.315,.308,.278],[.445,.415,.35],[.36,.325,.27]]),np.float32)
  base+=rng.normal(0,.02)
  grain_local=stone_micro[loc]*.55
  gravel_color[loc]=np.where(win[...,None],base+grain_local,gravel_color[loc])
  gravel_rough[loc]=np.where(win,rng.uniform(.69,.94),gravel_rough[loc])
 ao=gaussian_filter(gravel_mask,2.2,mode="wrap")*(1-gravel_mask)*.09
 soil*=1-ao[...,None]
 mud=mix(soil,gravel_color,gravel_mask*.92)
 mh=soil_h+gravel_h
 mr=soil_rough*(1-gravel_mask)+gravel_rough*gravel_mask
 mud_maps=save_maps(out,"Mud_Clay_Gravel",mud,mh,mr,world_m)

 # Patchy scrub: original photographed dead grass/moss scans, plus exposed authored mud.
 gm=periodic_noise(rng,n,6);gf=periodic_noise(rng,n,26);gs=periodic_noise(rng,n,96)
 # Scale underlying photo micro stems slightly and blend the moss's real small gravel detail.
 moss_cover=smooth(-.45,1.0,gm+.3*gf)
 grass_body=grass*rgb((.89,.93,.84)) + rgb((.018,.005,-.008))
 moss_body=moss*rgb((.90,.98,.82))
 plants=mix(grass_body,moss_body,moss_cover*.68)
 plants*= (.86+.15*gm+.075*gf)[...,None]
 bare=smooth(.45,1.30,-gm+.52*gf)
 scrub=mix(plants,mud,bare*.72)
 # Ground rumple from irregular root mat at millimetre scale; retain photo micro stems.
 sh=(.0034*gm+.0019*gf+.0010*gs+.0031*hp(grass,6).mean(2))*(1-bare)+mh*bare
 sr=(.92-.10*moss_cover-.14*bare+.022*gs).astype(np.float32)
 scrub_maps=save_maps(out,"Scrub_Moss_Soil",scrub,sh,sr,world_m)

 # Hand-set irregular fieldstone course texture. Seed rows are staggered but jittered,
 # some stones missing; distance-to-border gives material seam depth without fake painted light.
 rows,cols=11,10;sites=[]
 for row in range(rows):
  for col in range(cols):
   sx=(col+(.49 if row%2 else 0)+rng.uniform(-.30,.30))*n/cols
   sy=(row+rng.uniform(-.26,.26))*n/rows
   if rng.random()>.055:sites.append((sx%n,sy%n))
   if rng.random()<.075:sites.append(((sx+rng.uniform(.28,.52)*n/cols)%n,(sy+rng.uniform(-.4,.4)*n/rows)%n))
 sites=np.asarray(sites,dtype=np.float64)
 warp_x=periodic_noise(rng,n,36)*3.1+periodic_noise(rng,n,15)*3.5
 warp_y=periodic_noise(rng,n,35)*3.1+periodic_noise(rng,n,17)*3.6
 coords=np.column_stack(((x+warp_x).ravel()%n,(y+warp_y).ravel()%n))
 kd=cKDTree(sites,boxsize=n)
 ds,idx=kd.query(coords,k=2,workers=2)
 d0,d1=ds[:,0].reshape(n,n),ds[:,1].reshape(n,n)
 labels=idx[:,0].reshape(n,n)
 seam=((d1-d0)*.47).astype(np.float32)
 width=2.3+periodic_noise(rng,n,43)*1.0
 floor_mask=smooth(width*.5,width+4.2,seam)
 omitted=rng.random(len(sites))<.065
 mask=floor_mask*(~omitted[labels])
 palette=np.array([[.37,.355,.33],[.42,.403,.369],[.35,.350,.331],[.445,.427,.39],[.353,.361,.345],[.395,.375,.346]],np.float32)
 stone_colors=palette[rng.integers(0,len(palette),len(sites))]+rng.normal(0,.016,(len(sites),1))
 # Real photographed stone microtexture recentered around individually varied geological shades.
 phototex=stone_micro*.75 + (rock-gaussian_filter(rock,(44,44,0),mode="wrap"))*.44
 stone_rgb=stone_colors[labels]+phototex+(detail*.012+mid*.013)[...,None]
 # Damp deposits near irregular edges and split stones; moss drifts from soil into seams.
 edge_damp=(1-smooth(6,20,seam))*floor_mask
 stone_rgb*=1-.17*edge_damp[...,None]
 seam_moss=smooth(.38,1.65,moss_cover+.42*gf)*(1-smooth(4,14,seam))*(~omitted[labels])
 stone_rgb=mix(stone_rgb,moss_body, seam_moss*.35)
 stone_cols=stone_rgb
 mortar=mud*rgb((.80,.81,.77))
 stone_rgb=mix(mortar,stone_cols,mask)
 # Shallow slightly proud rounded stones: true surface gradient gives bevel and joints.
 heights=(rng.uniform(.018,.038,len(sites)))[labels].astype(np.float32)
 dome=np.clip(d0/(n/cols*.67),0,1).astype(np.float32)
 top=(heights-.008*dome*dome+detail*.0013+luma(stone_micro)*.008)*smooth(2,10,seam)
 seth=mh*(1-mask)+top*mask
 setr=mr*(1-mask)+np.clip(.79+.065*macro+.043*detail-.09*edge_damp,.56,.98)*mask
 set_maps=save_maps(out,"Weathered_Fieldsetts",stone_rgb,seth,setr,world_m)
 # Offline sample board: unlit albedo / normal / physically shaded microdetail proof.
 def shade(a,nm):
  v=nm.astype(np.float32)/127.5-1
  l=np.array([-.45,.38,.81],np.float32);l/=np.linalg.norm(l)
  k=.56+.66*np.maximum(0,v@l)
  return np.clip(a[...,:3].astype(float)*k[...,None],0,255).astype(np.uint8)
 W=1500;H=3*530+80
 board=Image.new("RGB",(W,H),(18,19,22));dr=ImageDraw.Draw(board)
 try:font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",29);small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",20)
 except:font=small=ImageFont.load_default()
 dr.text((22,14),"GREYHAVEN R3 — locally authored terrain surface maps",font=font,fill=(234,227,208))
 dr.text((22,53),"Period 4 m | CC0 scan-derived soil, moss and stone | albedo / normals / offline relief preview",font=small,fill=(177,177,166))
 for i,(label,maps) in enumerate((("Mud / granular gravel",mud_maps),("Scrub / moss / exposed soil",scrub_maps),("Weathered irregular hand-laid setts",set_maps))):
  yy=80+i*530
  a,nm=maps
  for j,(lab,im) in enumerate((("ALBEDO",a[...,:3]),("NORMAL +Y",nm),("RELIEF STUDY",shade(a,nm)))):
   board.paste(Image.fromarray(im).resize((492,492),Image.Resampling.LANCZOS),(j*500+4,yy+38))
   dr.text((j*500+9,yy+8),label+"  /  "+lab if j==0 else lab,font=small,fill=(219,216,206))
 board.save(out/"R3_Surface_Atlas_Review.jpg",quality=91,subsampling=0)
 stats={}
 for key,(a,nm) in zip(("Mud_Clay_Gravel","Scrub_Moss_Soil","Weathered_Fieldsetts"),(mud_maps,scrub_maps,set_maps)):
  stats[key]={"resolution":n,"tile_m":world_m,"albedo_roughness_mean":list(np.round(a.mean(axis=(0,1))/255,4)),
       "albedo_seam_ratio":seam_stats(a),"normal_seam_ratio":seam_stats(nm)}
  for suffix in ("_AR.webp","_N.webp"):
   f=out/(key+suffix);stats[key][suffix]={"bytes":f.stat().st_size,"sha256":hashlib.sha256(f.read_bytes()).hexdigest()}
 (out/"surface_maps_qa.json").write_text(json.dumps({"seed":31140328,"source":"project-local CC0 dirt/grass/moss/rock scans","generated":stats},indent=2))
 print(json.dumps(stats,indent=2))
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--source",required=True,type=Path);ap.add_argument("--out",required=True,type=Path);ap.add_argument("--resolution",type=int,default=1024);a=ap.parse_args()
 assert a.resolution in (512,1024,2048)
 a.out.mkdir(parents=True,exist_ok=True)
 make(a.source,a.out,a.resolution)
