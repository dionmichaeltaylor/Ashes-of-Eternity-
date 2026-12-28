"""Detailed original architectural trim driven by measured existing window openings.
No new geometry source, no external project upload. All five house variants preserve
original R7 meshes; physically layered sills, chamfered masonry, sash/mullions and
chimney coping are added in the actual source model coordinate system. Existing
soot openings become dark/recovered-glass windows with normal phase emission.
"""
import argparse,copy,hashlib,json,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import refine_tavern_roof_r7 as r
from refine_tavern_facade_r7 import extrusion,rect
from compact_architecture_glb_r7 import compact

def components(v,t):
 w,inv=np.unique(np.round(v,4),axis=0,return_inverse=True);t=inv[t];G=coo_matrix((np.ones(t.size),(t.flatten(),t[:,[1,2,0]].flatten())),shape=(len(w),len(w))).tocsr();n,lab=connected_components(G,directed=False)
 return [w[lab==k] for k in range(n)]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(root,out):
 out.mkdir(parents=True,exist_ok=True);manifest=json.loads((root/'greyhaven.json').read_text());variants=manifest['town_r7_architecture']['asset_variants'];template,_=r.load(root/(variants['homea']+'.glb'));templates={m['name']:m for m in template['materials']};results={}
 for asset in ['homea','homeb','homec','homed','homee']:
  src=root/(variants[asset]+'.glb');j,b=r.load(src);node=j['nodes'][0];rot=Rotation.from_quat(node['rotation']);tr=np.asarray(node['translation']);ct=np.array([*next(x['from'] for x in manifest['town_r4']['homes'] if x['asset']==asset)]);ct=np.array([ct[0],0,ct[1]])
  local=lambda v:rot.inv().apply(np.asarray(v)+ct-tr);direct=lambda v:rot.inv().apply(v)
  mesh=j['meshes'][0];old=copy.deepcopy(mesh['primitives']);materials={m['name']:i for i,m in enumerate(j['materials'])};rng=np.random.default_rng(81721+ord(asset[-1]));geoms={k:r.Mesh() for k in ['GH_Stone','GH_Timber','GH_Pane','GH_Soot','GH_Iron','GH_Glow']};windows=[];high_stone=[]
  def mat(k):
   if k not in materials:materials[k]=len(j['materials']);j['materials'].append(copy.deepcopy(templates[k]))
   return materials[k]
  def box(k,origin,U,V,N,poly,a,z,color,bevel):
   extrusion(geoms[k],local(origin),direct(U),direct(V),direct(N),poly,a,z,np.asarray(color),bevel)
  for p in old:
   name=j['materials'][p['material']]['name'];
   if name not in ('GH_Pane','GH_Soot','GH_Stone'):continue
   v=rot.apply(r.accessor(j,b,p['attributes']['POSITION']))+tr-ct;t=r.accessor(j,b,p['indices']).reshape(-1,3).astype(np.int64)
   if name=='GH_Stone':
    high_stone.append(v);continue
   for q in components(v,t):
    lo=q.min(0);hi=q.max(0);sz=hi-lo;c=(lo+hi)/2;axis=0 if sz[0]<sz[2] else 2;h=sz[1];w=sz[2 if axis==0 else 0]
    if not(.28<w<.95 and .30<h<1.10 and sz[axis]<.12 and abs(c[axis])>1.5):continue
    N=np.zeros(3);N[axis]=1 if c[axis]>0 else -1;V=np.array([0.,1,0]);U=np.cross(V,N);o=c.copy();o[axis]=hi[axis] if N[axis]>0 else lo[axis];x=w/2;y=h/2
    # A recessed window is a dark reveal, sill, side jambs and lintel, not a random box.
    stone=np.array([.45,.415,.36,1.]);timber=np.array([.205,.145,.10,1.]);iron=np.array([.16,.14,.12,1.]);sill=.085 if h>.6 else .062
    box('GH_Stone',o,U,V,N,rect(-x-.115,-y-sill-.012,x+.115,-y-.012),-.02,.145,stone,.014)
    # Lintel and side stone blocks alternate shallow thickness and tone.
    box('GH_Stone',o,U,V,N,rect(-x-.08,y+.016,x+.08,y+.095),-.015,.095,stone*.95,.012)
    rows=max(2,round(h/.23));
    for sign in (-1,1):
     a0,a1=sorted((sign*(x+.018),sign*(x+.075)))
     for i in range(rows):
      y0=-y+i*h/rows+.006;y1=-y+(i+1)*h/rows-.006;col=stone.copy();col[:3]*=rng.uniform(.87,1.06)
      box('GH_Stone',o,U,V,N,rect(a0,y0,a1,y1),-.012,.075+rng.uniform(-.004,.009),col,.008)
    # Timber sash on front of the original glass; no destructive removal of source windows.
    for a0,a1 in [(-x-.012,-x+.042),(x-.042,x+.012)]:box('GH_Timber',o,U,V,N,rect(a0,-y,a1,y),.005,.055,timber,.006)
    for a0,a1 in [(-y-.012,-y+.036),(y-.036,y+.012)]:box('GH_Timber',o,U,V,N,rect(-x+.035,a0,x-.035,a1),.005,.057,timber,.006)
    if name=='GH_Soot':
     # Actual opaque pane behind the sash and still dark while occupied. Existing Soot stays as backing.
     p0=[local(o+U*a+V*b+N*.006) for a,b in rect(-x+.035,-y+.028,x-.035,y-.028)]
     geoms['GH_Pane'].face(p0,[(0,0),(1,0),(1,1),(0,1)],[.74,.57,.36,1],direct(N),direct(U))
    # Fine raised sash and leaded panes, visible geometry at gameplay camera.
    box('GH_Timber',o,U,V,N,rect(-.022,-y+.035,.022,y-.035),.008,.049,timber,.005)
    box('GH_Timber',o,U,V,N,rect(-x+.035,-.018,x-.035,.018),.008,.049,timber,.005)
    if h>.65:
     # Small original hand-forged hinge plates at both lower corners.
     for hsign in (-1,1):
      xa=hsign*(x-.035);box('GH_Iron',o,U,V,N,rect(xa-.027,-y+.085,xa+.027,-y+.15),.047,.067,iron,.004)
    windows.append({'source':name,'center_native':np.round(c,4).tolist(),'width_m':round(float(w),4),'height_m':round(float(h),4),'normal':N.tolist(),'masonry_courses':rows})
  # Iron wall sconce on an actual street-facing facade, restrained warm practical after liberation.
  # Bracket and lantern body are real beveled structure; translucent-looking amber panels are opaque emissive geometry.
  front={'homea':(2,1,2.14,2.75),'homeb':(2,-1,2.64,1.85),'homec':(2,1,2.84,1.95),'homed':(2,1,2.64,1.85),'homee':(0,1,2.54,1.85)}[asset];axis,sign,wall,half=front
  N=np.zeros(3);N[axis]=sign;V=np.array([0.,1,0]);U=np.cross(V,N);o=np.zeros(3);o[axis]=wall*sign;o+=U*(-half+.38)+V*2.0
  iron=[.16,.135,.11,1.];dark=[.13,.105,.08,1.];amber=[.90,.53,.16,1.]
  # Backplate and projecting bracket, lower and upper caps; 31 cm caged lantern with recessed glow panels.
  box('GH_Iron',o,U,V,N,rect(-.055,.13,.055,.34),-.008,.045,iron,.009)
  box('GH_Iron',o,U,V,N,rect(-.035,.245,.035,.295),.04,.34,iron,.006)
  for y in [-.025,.245]:box('GH_Iron',o,U,N,V,rect(-.132,.128,.132,.365),y-.028,y+.035,dark,.014)
  for u in [-.112,.112]:
   for z in [.148,.345]:box('GH_Iron',o,U,V,N,rect(u-.016,-.008,u+.016,.24),z-.016,z+.016,iron,.004)
  # Warm panes between actual iron bars, with a small cap slope and handle geometry.
  for z in [.151,.342]:box('GH_Glow',o,U,V,N,rect(-.095,.012,.095,.222),z-.008,z+.008,amber,.005)
  for x in [-.109,.109]:box('GH_Glow',o,N,V,U,rect(.166,.012,.328,.222),x-.008,x+.008,amber,.005)
  top0=o+V*.277
  # Sloped iron hood over four sides, visibly unlike a floating cube/particle.
  base=[(-.14,.12),(.14,.12),(.14,.38),(-.14,.38)];peak=o+N*.25+V*.395
  for i in range(4):
   a0,a1=base[i],base[(i+1)%4];pa=top0+U*a0[0]+N*a0[1];pb=top0+U*a1[0]+N*a1[1];geoms['GH_Iron'].face([local(pa),local(pb),local(peak)],[(0,0),(1,0),(.5,1)],dark)
  sconce_point=o+N*.42+V*.11
  # Dressed limestone coping on the actual original stone chimney top. Hole is represented by deep dark aperture and raised four-piece curb.
  vs=np.concatenate(high_stone);top=vs[vs[:,1]>vs[:,1].max()-.13];lo=top.min(0);hi=top.max(0);mid=(lo+hi)/2;o=np.array([mid[0],hi[1]-.025,mid[2]]);U=np.array([1.,0,0]);V=np.array([0.,0,1]);N=np.array([0.,1,0]);a=(hi[0]-lo[0])/2;b0=(hi[2]-lo[2])/2
  for poly in [rect(-a-.07,-b0-.07,a+.07,-b0+.15),rect(-a-.07,b0-.15,a+.07,b0+.07),rect(-a-.07,-b0+.15,-a+.15,b0-.15),rect(a-.15,-b0+.15,a+.07,b0-.15)]:box('GH_Stone',o,U,V,N,poly,0,.115,[.39,.37,.33,1],.016)
  box('GH_Soot',o,U,V,N,rect(-a+.15,-b0+.15,a-.15,b0-.15),.008,.028,[.08,.07,.064,1],.005)
  # Layered upper chimney flashing: shallow projecting course below the cap; retain original stone face.
  for axis in (0,2):
   for sign in (-1,1):
    n=np.zeros(3);n[axis]=sign;u=np.cross(np.array([0.,1,0]),n);pos=o.copy();pos[axis]=hi[axis] if sign>0 else lo[axis];half=b0 if axis==0 else a
    box('GH_Stone',pos,u,np.array([0.,1,0]),n,rect(-half-.035,-.19,half+.035,-.099),-.02,.045,[.37,.345,.31,1],.011)
  # Slate variation for this residential quarter. Keep existing thin physically fitted R7 roof geometry, route only GH_Shake roof color/texture to shared SlateFace.
  slate=mat('GH_Slate');redirect=0
  for p in mesh['primitives']:
   if j['materials'][p['material']]['name']=='GH_Shake':
    # Intentional tint-only roof conversion: preserve exact geometry/UV/tangent and retain chip/edge value variation.
    rgba=r.accessor(j,b,p['attributes']['COLOR_0']);c=rgba[:,:3].astype(np.float64)/65535;lum=c@np.array([.2126,.7152,.0722]);v=np.clip(lum/max(.001,np.median(lum))*.210,.075,.34);rgba[:,:3]=np.rint(np.column_stack([v*.958,v,v*1.052])*65535).astype('<u2');p['attributes']['COLOR_0']=r.add_buffer(j,b,rgba,'VEC4',5123,True);p['material']=slate;redirect+=1
  for k,geo in geoms.items():
   if not geo.idx:continue
   arrays,tri=geo.arrays();area=np.linalg.norm(np.cross(arrays['POSITION'][tri[:,1]]-arrays['POSITION'][tri[:,0]],arrays['POSITION'][tri[:,2]]-arrays['POSITION'][tri[:,0]]),axis=1)
   assert min(area)>1e-9,(asset,k,min(area));mesh['primitives'].append(r.primitive(j,b,arrays,tri,mat(k)))
  assert len(windows)>=4,(asset,windows)
  # Aggregate same named material surfaces into one imported surface; preserve every original attribute exactly.
  grouped={}
  for p in mesh['primitives']:grouped.setdefault(p['material'],[]).append(p)
  merged=[]
  for material,parts in grouped.items():
   if len(parts)==1:merged.append(parts[0]);continue
   seq=[];idx=[];off=0
   for p in parts:
    a={k:r.accessor(j,b,v) for k,v in p['attributes'].items()};tri=r.accessor(j,b,p['indices']).reshape(-1,3).astype(np.int64);seq.append(a);idx.append(tri+off);off+=len(a['POSITION'])
   arrays={k:np.concatenate([a[k] for a in seq]) for k in seq[0]};tri=np.concatenate(idx);q=r.primitive(j,b,arrays,tri,material)
   # Readback verifies exact original and added attribute values, with only index offsets changed.
   for k,v in q['attributes'].items():assert np.array_equal(r.accessor(j,b,v),arrays[k]),(asset,k)
   assert np.array_equal(r.accessor(j,b,q['indices']).reshape(-1,3),tri),(asset,'indices')
   merged.append(q)
  mesh['primitives']=merged
  path=out/(asset+'_rowhouse_r8.glb');temp=out/(asset+'_temp.glb');r.write(temp,j,b);packing=compact(temp,path);temp.unlink();newtri=sum(len(g.idx) for g in geoms.values());results[asset]={'source':src.name,'source_sha256':digest(src),'result':path.name,'sha256':digest(path),'actual_window_openings':windows,'added_triangles':newtri,'source_surfaces':len(old),'result_surfaces':len(merged),'new_surface_count':len(merged)-len(old),'slate_surface_redirects':redirect,'chimney_coping':True,'sconce_light_point_centered':sconce_point.tolist(),'preserved_source_geometry':True,'intentional_source_attribute_change':'GH_Shake roof vertex-color tint only, copied unchanged geometry and UVs','packing':packing}
  print(asset,len(windows),'windows',newtri,'added tris',path.stat().st_size)
 (out/'ROWHOUSE_ART_QA.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.root,a.out)
