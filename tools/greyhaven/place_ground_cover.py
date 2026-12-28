"""Environmental R3 cover placement, deterministic and deliberately noncolliding.
The 0.3.1 structure transforms, tree instances, physics, mission centers, service and review
points, occupancy/liberation state, and fire/light positions are byte-for-byte preserved.
Extra low ground cover grows at road shoulders, wall bases, field edges and tree understory;
no new visual foliage in the center of combat groups or at interactable approach points.
"""
import argparse,collections,hashlib,json,math,random,struct
from pathlib import Path
KEYS=("bounds","solid","occupation_solids","liberated_solids","hub_points","review_points","group_centers","centers","fires","landmark_lights")
def stable_signature(j):
 q={k:j.get(k) for k in KEYS}
 q["trees"]=[p for p in j["scatter"] if p[0].startswith("Tree")]
 return hashlib.sha256(json.dumps(q,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def rectdist(x,z,r):return math.hypot(max(abs(x-r["x"])-r["w"]/2,0),max(abs(z-r["z"])-r["d"]/2,0))
def run(d):
 mf=d/"greyhaven.json";j=json.loads(mf.read_text())
 assert "native_polish" in j and "terrain_r3" not in j
 old=stable_signature(j);rng=random.Random(202612283)
 solids=j["solid"]+j["occupation_solids"]+j["liberated_solids"]
 groups=j["group_centers"]
 services=list(j["hub_points"].values())
 occupied_at=[]
 for a in j["scatter"]:
  if a[0] in ("GrassA","GrassB","GrassC","Fern"):occupied_at.append((a[1],a[2],.13))
 new=[];sector_count=collections.Counter();habitat_count=collections.Counter()
 def can_place(x,z,sc,source):
  if not (-40.8<x<40.8 and -48.7<z<42.8):return False
  # Center route and service clearances are visual only; no new collision object.
  if math.hypot(x,z-34)<2.2:return False
  if any(math.hypot(x-a,z-b)<3.7 for a,b in groups):return False
  if any(math.hypot(x-p[0],z-p[2])<1.25 for p in services):return False
  if any(rectdist(x,z,r)<.24+sc*.16 for r in solids):return False
  if any(q[0].startswith("Tree") and math.hypot(x-q[1],z-q[2])<.51 for q in j["scatter"]):return False
  if any(math.hypot(x-qx,z-qz)<.39 for qx,qz,r in occupied_at):return False
  if any(math.hypot(x-q[1],z-q[2])<.42 for q in new):return False
  # Bound per-sector cost; still spatially instanced and distance culled.
  b=(math.floor(x/24),math.floor(z/24))
  if sector_count[b]>=52:return False
  if len(new)>=680:return False
  return True
 def add(name,x,z,scale,source):
  if not can_place(x,z,scale,source):return
  new.append([name,round(x,3),round(z,3),round(scale,3),round(rng.uniform(0,math.tau),3)])
  sector_count[(math.floor(x/24),math.floor(z/24))]+=1;habitat_count[source]+=1
 def cluster(x,z,habitat,count=4,mostly="FieldGrassMat"):
  for k in range(count):
   a=rng.uniform(0,math.tau);r=rng.uniform(.18,.83)
   n=mostly if rng.random()<.72 else ("DryWeedPatch" if rng.random()<.64 else "LeafLitter")
   sc=rng.uniform(.85,1.45) if n!="LeafLitter" else rng.uniform(.75,1.3)
   add(n,x+math.cos(a)*r,z+math.sin(a)*r,sc,habitat)
 # Field clearing acquires irregular low meadow patches; no large plants across the waking player.
 for i in range(82):
  x=rng.uniform(-13,13);z=rng.uniform(27,43)
  if abs(x)<3.7 and z<32:continue
  if rng.random()>.58+.20*math.sin(x*.73)*math.cos(z*.33):continue
  cluster(x,z,"field_edge",rng.randint(3,6))
 # Meandering road shoulder and stone-to-dirt edges, weeds scattered along an authored
 # corridor rather than uniformly filling the fight lanes.
 for k in range(140):
  z=rng.uniform(-41,40);sg=-1 if k%2 else 1
  center=.42*math.sin(z*.17)+.26*math.sin(z*.39+.60)
  x=center+sg*rng.uniform(3.3,5.75)
  if rng.random()>.68+.18*math.sin(z*.62+sg*2):continue
  cluster(x,z,"road_shoulder",rng.randint(2,4),"FieldGrassMat" if z>10 else "DryWeedPatch")
 # Meaningful wall-foot growth. Avoid door/service points and current/dead-state debris.
 for r in j["solid"]:
  if r["label"] not in ("Tavern","Cottage","HomeA","HomeB","HomeC","HomeD","HomeE","GateLeft","GateRight","RoadFenceA","RoadFenceB","OldGraves","Board","Merchant","Smithy","Well"):continue
  x,z,w,h=r["x"],r["z"],r["w"],r["d"]
  n=min(22, max(6,round((w+h)*.95)))
  for k in range(n):
   side=k%4;u=rng.uniform(-.48,.48);offset=rng.uniform(.48,1.0)
   if side<2:xx=x+(-1 if side==0 else 1)*(w*.5+offset);zz=z+u*h
   else:xx=x+u*w;zz=z+(-1 if side==2 else 1)*(h*.5+offset)
   if rng.random()>.88:continue
   cluster(xx,zz,"wall_root",rng.randint(2,3),"DryWeedPatch")
 # Leaf litter below the existing leafless source trees; does not move trees or their colliders.
 for p in j["scatter"]:
  if not p[0].startswith("Tree"):continue
  for k in range(6):
   a=rng.uniform(0,math.tau);r=rng.uniform(.85,2.35)*p[3]
   cluster(p[1]+math.cos(a)*r,p[2]+math.sin(a)*r,"tree_litter",2,"LeafLitter")
 before=len(j["scatter"]);j["scatter"].extend(new);j["scatter_count"]=len(j["scatter"])
 j["foliage_kits"]=["foliage","ground_cover"]
 j["assets"]=sorted({*j["assets"],"ground_cover"})
 j["material"].update({
  "GH_FieldGrass":{"texture":None,"roughness":.94,"metallic":0.0,"normal_strength":0,"emission":None},
  "GH_DryGrass":{"texture":None,"roughness":.97,"metallic":0.0,"normal_strength":0,"emission":None},
  "GH_LeafLitter":{"texture":None,"roughness":.92,"metallic":0.0,"normal_strength":0,"emission":None}
 })
 f=d/"ground_cover.glb";raw=f.read_bytes();n=struct.unpack_from("<I",raw,12)[0];g=json.loads(raw[20:20+n])
 triangles={m["name"]:sum(g["accessors"][p["indices"]]["count"]//3 for p in m["primitives"]) for m in g["meshes"]}
 for n,num in triangles.items():j["triangles"][n]=[num,num]
 j["terrain_r3"]={"status":"optional art-only runtime review proposal; base 7f4c068",
   "cover_instances":len(new),"cover_habitats":dict(habitat_count),"cover_prototypes_triangles":triangles,
   "max_cover_instances_per_sector":max(sector_count.values(),default=0),
   "all_added_cover_triangles_unclipped":sum(triangles[p[0]] for p in new),
   "source_materials":["Mud_Clay_Gravel","Scrub_Moss_Soil","Weathered_Fieldsetts"],
   "source_albedo_and_roughness_packed":True,"physics_signature":old}
 assert stable_signature(j)==old
 assert before+len(new)==j["scatter_count"]
 # Replay check: no added tree or blocking geometry, exact original spatial inputs retained.
 assert all(n in triangles for n,*_ in new)
 mf.write_text(json.dumps(j,indent=2)+"\n")
 print("R3_GROUND_COVER_PASS",len(new),dict(habitat_count),"existing collider/tree/missions signature",old)
 print(j["terrain_r3"])
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("directory",type=Path);a=ap.parse_args();run(a.directory)
