"""Apply reversible native camera-framing proposal to the first Greyhaven candidate assets.
All relocations are exact rigid glTF node transforms (no anatomy/model regeneration).
The new gate is authored separately using Packet 017 source mesh functions.
Run on a COPY of b206c38's crypt/art/greyhaven after building gate_flanks.glb.
"""
import argparse,json,math,random,struct,collections
from pathlib import Path
COLLISION_RADIUS=.45
# (new x, new z, delta source-plane yaw from first release). Rotations only for entry-facing homes.
MOVES={
 "Tavern":(-12.8,-22,0),"Cottage":(-25.6,-9.5,0),
 "HomeA":(9.6,22.5,270),"HomeB":(-23.6,3.0,0),"HomeC":(25.7,11.0,0),
 "HomeD":(23.6,3.0,0),"HomeE":(-10.3,11.0,90),
 "Well":(7.3,-26,0),"Merchant":(7.8,-15,0),"Bench":(8.4,-5.3,0),
 "Smithy":(9.6,-20,0),"Board":(-6.4,-7.5,0),"RoadsideCross":(-7.0,32.6,0),
 "BrokenCart":(-7.6,20.5,0),"OldGraves":(-9.0,-35.5,0),
 "RoadFenceA":(-6.9,27.5,0),"RoadFenceB":(6.9,31.5,0),
 "StakesA":(-6.8,-2.5,0),"TableA":(-6.8,-12,0),"TableB":(6.8,-11,0),
 "Burnt":(-6.6,4.1,0),"StakesB":(6.9,-2.6,0)
}
GROUPS=[(0,25),(0,15),(1,5),(-15,0),(-17,-10),(15,0),(17,10),(0,-15),(-1,-24),(0,-30)]
GATES=[{"k":"b","x":-8.5,"z":14.9,"w":4.8,"d":1.6,"label":"GateLeft"},
       {"k":"b","x":8.5,"z":14.9,"w":4.8,"d":1.6,"label":"GateRight"}]
def read_glb(path):
 d=path.read_bytes();magic,v,total=struct.unpack_from("<III",d);assert (magic,v,total)==(0x46546c67,2,len(d))
 n,t=struct.unpack_from("<II",d,12);assert t==0x4e4f534a
 return json.loads(d[20:20+n]),d[20+n:]
def write_glb(path,j,rest):
 d=json.dumps(j,separators=(",",":"),ensure_ascii=False).encode();d+=b" "*((-len(d))%4)
 path.write_bytes(struct.pack("<III",0x46546c67,2,20+len(d)+len(rest))+struct.pack("<II",len(d),0x4e4f534a)+d+rest)
def transform_node(nd,old,new):
 assert "matrix" not in nd,nd["name"]
 ox,oz=old;nx,nz,deg=new;a=math.radians(deg)
 c,s=math.cos(a),math.sin(a)
 x,y,z=nd.get("translation",[0,0,0]);dx,dz=x-ox,z-oz
 nd["translation"]=[nx+c*dx-s*dz,y,nz+s*dx+c*dz]
 if deg:
  # glTF y-up quaternion rotates opposite the source x/z plane's positive angle.
  yy,ww=-math.sin(a/2),math.cos(a/2)
  x,y,z,w=nd.get("rotation",[0,0,0,1])
  nd["rotation"]=[ww*x+yy*z,ww*y+yy*w,ww*z-yy*x,ww*w-yy*y]
def distance_rect(x,z,r):
 return math.hypot(max(abs(x-r["x"])-r["w"]/2,0),max(abs(z-r["z"])-r["d"]/2,0))
def update_rect(r):
 nx,nz,a=MOVES[r["label"]]
 r["x"],r["z"]=nx,nz
 if a%180==90:r["w"],r["d"]=r["d"],r["w"]
 return r
def validate(j):
 solids=j["solid"];stage=[j["occupation_solids"],j["liberated_solids"]]
 for r in solids+stage[0]+stage[1]:
  for x,z in j["centers"]:assert distance_rect(x,z,r)>=5.999,(r["label"],"original",x,z,distance_rect(x,z,r))
  for x,z in GROUPS:assert distance_rect(x,z,r)>=5.299,(r["label"],"group",x,z,distance_rect(x,z,r))
 for group in stage:
  full=solids+group
  for a_i,a in enumerate(full):
   for b in full[a_i+1:]:
    xx=(a["w"]+b["w"])/2-abs(a["x"]-b["x"])
    zz=(a["d"]+b["d"])/2-abs(a["z"]-b["z"])
    assert xx<=.001 or zz<=.001,(a["label"],b["label"],"collision overlap",xx,zz)
  for name,p in {**j["hub_points"],**j["review_points"]}.items():
   x,_,z=p
   for r in full:assert distance_rect(x,z,r)>.5,(name,r["label"],distance_rect(x,z,r))
 # Independent coarse pedestrian-route sanity from field to every combat/hub landmark.
 # Exact engine navigation and pilot still belong to the gameplay team.
 step=.5
 xmin,zmin,xmax,zmax=j["bounds"]
 nx=math.floor((xmax-xmin-1)/step);nz=math.floor((zmax-zmin-1)/step)
 def ij(x,z):return (round((x-xmin-.5)/step),round((z-zmin-.5)/step))
 for stage_i,st in enumerate(stage):
  full=solids+st
  trees=[(x,z,.32*sc) for n,x,z,sc,a in j["scatter"] if n.startswith("Tree")]
  blocked=set()
  for i in range(nx+1):
   x=xmin+.5+i*step
   for k in range(nz+1):
    z=zmin+.5+k*step
    if any(distance_rect(x,z,r)<COLLISION_RADIUS for r in full) or any(math.hypot(x-tx,z-tz)<COLLISION_RADIUS+rr for tx,tz,rr in trees):blocked.add((i,k))
  start=ij(0,34);assert start not in blocked
  q=collections.deque([start]);seen={start}
  while q:
   i,k=q.popleft()
   for a,b in ((i+1,k),(i-1,k),(i,k+1),(i,k-1)):
    if 0<=a<=nx and 0<=b<=nz and (a,b) not in blocked and (a,b) not in seen:seen.add((a,b));q.append((a,b))
  for x,z in GROUPS+[(p[0],p[2]) for p in j["hub_points"].values()]+[(p[0],p[2]) for p in j["review_points"].values()]:
   assert ij(x,z) in seen,("unreachable",stage_i,x,z)
 print("POLISH_LAYOUT_PASS",len(solids),"permanent rects;",len(GROUPS),"actual groups clear;",len(j["scatter"]),"scatter instances; both occupied/liberated coarse pedestrian routes pass")
def run(d):
 mf=d/"greyhaven.json";j=json.loads(mf.read_text())
 assert "native_polish" not in j,"do not apply transform twice"
 old={r["label"]:(r["x"],r["z"]) for r in j["solid"]+j["occupation_solids"]}
 assert set(MOVES)==set(old)
 # All asset node keys are verified against first-release asset names. No geometric topology changes.
 for p in sorted(d.glob("*.glb")):
  if p.stem in ("foliage","gate_flanks"):continue
  glb,rest=read_glb(p);changed=0
  for node in glb["nodes"]:
   n=node.get("name","");key=n.removeprefix("Taken_").removeprefix("Back_")
   if key=="CottageTaken":key="Cottage"
   if key=="Apples":key="Merchant"
   if key not in MOVES:raise ValueError((p.name,n))
   transform_node(node,old[key],MOVES[key]);changed+=1
  assert changed
  write_glb(p,glb,rest)
 for r in j["solid"]:update_rect(r)
 for st in ("occupation_solids","liberated_solids"):
  for r in j[st]:update_rect(r)
 j["solid"].extend(GATES)
 j["hub_points"]={"innkeeper":[-12.8,0,-15.0],"blacksmith":[6.8,0,-20.0],"merchant":[5.8,0,-15.0],"well":[5.45,0,-26]}
 # Native camera review coordinates, safe walking positions, no forced cinematic camera.
 j["review_points"]={"awakening":[0,0,34],"gate":[0,0,18.3],"west":[-19.5,0,3.0],"east":[20.8,0,11.0],"tavern":[-12.8,0,-15.0],"merchant":[5.8,0,-15.0],"smithy":[6.8,0,-20.0],"common":[0,0,-13.0]}
 j["group_centers"]=GROUPS
 j["fires"]=[[-8.6,.8,-16.9],[-6.6,.55,4.1],[8.3,.4,-13.8]]
 j["landmark_lights"]=[
  {"name":"GateLeftLantern","p":[-5.95,2.55,14.47],"range":6.2,"occupied":.95,"liberated":.95},
  {"name":"GateRightLantern","p":[5.95,2.55,14.47],"range":6.2,"occupied":.95,"liberated":.95},
  {"name":"WaysideCrossCandles","p":[-7.0,.78,32.2],"range":4.8,"occupied":.75,"liberated":.75},
  {"name":"TavernPorchLamp","p":[-12.8,2.1,-16.6],"range":6.0,"occupied":.25,"liberated":.95}
 ]
 j["assets"]=sorted({*j["assets"],"gate_flanks"})
 gate,_=read_glb(d/"gate_flanks.glb")
 j["material"]["GH_GateLantern"]={"texture":None,"roughness":.5,"metallic":0.0,"normal_strength":0,"emission":[1.0,.40,.09,2.35]}
 for mesh in gate["meshes"]:
  tri=sum(gate["accessors"][p["indices"]]["count"]//3 for p in mesh["primitives"])
  j["triangles"][mesh["name"]]=[tri,tri]
 # Remove existing scatter that would now clip relocated architecture/props.
 rects=j["solid"]+j["occupation_solids"]+j["liberated_solids"]
 keep=[]
 for n,x,z,sc,yaw in j["scatter"]:
  is_tree=n.startswith("Tree");margin=2.15 if is_tree else .45
  if any(distance_rect(x,z,r)<margin for r in rects):continue
  if is_tree and any(math.hypot(x-a,z-b)<6.1+.32*sc for a,b in GROUPS):continue
  keep.append([n,x,z,sc,yaw])
 rng=random.Random(20261228)
 # Sparse additional real tree meshes at the field edges. No trunks across the opening road.
 for key,x,z,sc in [("TreeA",-9,37,.90),("TreeB",10,35.5,.9),("TreeC",11.3,29,.75),("TreeA",-11,24,.8)]:
  if any(distance_rect(x,z,r)<2.1 for r in rects) or any(math.hypot(x-a,z-b)<6.1+.32*sc for a,b in GROUPS):continue
  if any(n.startswith("Tree") and math.hypot(x-qx,z-qz)<3.1 for n,qx,qz,qs,yaw in keep):continue
  keep.append([key,x,z,sc,rng.uniform(0,math.tau)])
 # Low natural roadside growth and rubble, from existing authored foliage kit, never nav solids.
 for i in range(480):
  z=rng.uniform(-33,42);sg=-1 if i%2 else 1;x=sg*rng.uniform(2.6,9.8)
  if any(distance_rect(x,z,r)<.48 for r in rects):continue
  if any(math.hypot(x-a,z-b)<2.4 for a,b in GROUPS):continue
  n=("GrassC","GrassA","StoneA","StoneB","Twigs","Fern")[i%6]
  if abs(x)<4.1 and n in ("GrassA","Fern"):continue
  if rng.random()<.18:continue
  keep.append([n,x,z,rng.uniform(.42,.95),rng.uniform(0,math.tau)])
 j["scatter"]=keep;j["scatter_count"]=len(keep)
 j["native_polish"]="Camera-framing and road-material review proposal, base b206c38; original source houses retained, lightweight open gate proposal."
 validate(j)
 mf.write_text(json.dumps(j,indent=2)+"\n")
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("directory",type=Path);ap.add_argument("--check-only",action="store_true");a=ap.parse_args()
 if a.check_only:validate(json.loads((a.directory/"greyhaven.json").read_text()))
 else:run(a.directory)
