"""Original R9 detail: real covered well, relief gate arch with raised iron gate,
actual tower slit trim, varied market canopy and remaining cottage windows.
Derived from exact R7/0.3.5 GLB geometry; no external mesh sources. All material
slots are shared project PBR; only explicit cottage roof/canvas tint changes.
"""
from pathlib import Path
import argparse,copy,hashlib,json,math
import numpy as np
from scipy.spatial.transform import Rotation
import refine_tavern_roof_r7 as r
from refine_tavern_facade_r7 import extrusion,rect
from compact_architecture_glb_r7 import compact

def run(root,out):
 out.mkdir(parents=True,exist_ok=True);template,_=r.load(root/'homea_roof_r7.glb');templ={q['name']:q for q in template['materials']};results={}
 srcs={'well':'well.glb','gate_arch':'gate_arch.glb','watchtower':'watchtower.glb','cottage':'cottage_roof_r7.glb','market':'merchant.glb'}
 for name,file in srcs.items():
  src=root/file;j,b=r.load(src);node=j['nodes'][0];rot=Rotation.from_quat(node.get('rotation',[0,0,0,1]));tr=np.array(node.get('translation',[0,0,0]));local=lambda v:rot.inv().apply(np.array(v)-tr);direction=lambda v:rot.inv().apply(v);mat={q['name']:i for i,q in enumerate(j['materials'])};mesh=j['meshes'][0];before=len(mesh['primitives']);old_tri=sum(j['accessors'][p['indices']]['count']//3 for p in mesh['primitives']);geo={k:r.Mesh() for k in ('GH_Stone','GH_Timber','GH_Slate','GH_Pane','GH_Soot','GH_Iron')};selected=[]
  def material(k):
   if k not in mat:mat[k]=len(j['materials']);j['materials'].append(copy.deepcopy(templ[k]))
   return mat[k]
  def box(k,o,U,V,N,poly,d0,d1,col,bev=.012):extrusion(geo[k],local(o),direction(U),direction(V),direction(N),poly,d0,d1,np.asarray(col),bev)
  X=np.array([1.,0,0]);Y=np.array([0.,1,0]);Z=np.array([0.,0,1]);wood=[.24,.166,.113,1.];stone=[.44,.41,.36,1.];iron=[.17,.15,.12,1.]
  if name=='well':
   # Exact original well center/rim and winch remain; actual pitched two-slope slate canopy, supports inside original 2.4m well collider.
   o=np.array([7.3,3.54,-26.]);length=math.hypot(1.27,.87)
   for sign in (-1,1):
    v=np.array([0,-.87,sign*1.27])/length;n=r.norm(np.cross(X,v));n*=1 if n[1]>0 else -1
    r.add_surface(geo['GH_Timber'],geo['GH_Slate'],(local(o),direction(X),direction(v),direction(n)),(-1.48,1.48,0.,length),1274+sign,porch=True)
    eave=o+v*length;box('GH_Timber',eave,X,n,v,rect(-1.48,-.12,1.48,-.034),-.035,.035,wood,.008)
   for x,base in [(6.28,2.0),(8.32,.16)]:
    o0=np.array([x,0,-26.]);box('GH_Timber',o0,X,Y,Z,rect(-.095,base,.095,2.74),-.095,.095,wood,.018)
   box('GH_Timber',np.array([7.3,0,-26]),X,Y,Z,rect(-1.18,2.58,1.18,2.79),-.115,.115,wood,.019)
   for s in [-1,1]:
    o0=np.array([7.3,0,-26]);p=[(s*.93,2.12),(s*.81,2.12),(s*.43,2.59),(s*.61,2.66)];box('GH_Timber',o0,X,Y,Z,p,-.093,.093,wood,.014)
   # Raised ridge cap closes center seam, not an overhanging arbitrary block.
   box('GH_Slate',np.array([7.3,3.535,-26]),X,Z,Y,rect(-1.5,-.085,1.5,.085),0,.065,[.24,.25,.265,1],.012)
   selected.append('two fitted thin-slate slopes, continuous sarking, eaves, post, braces and ridge cap; original well geometry and service preserved')
  elif name=='gate_arch':
   # Exact source inner ellipse radii 6.05/3.05, spring 3.10; beveled relief inner ring on both faces, same open aperture.
   for s in (-1,1):
    n=Z*s;u=X if s>0 else -X;o=np.array([0,0,.86*s]);N=24
    for i in range(N):
     a=math.pi*i/N+.006;z=math.pi*(i+1)/N-.006;m=(a+z)*.5;poly=[(6.055*math.cos(a),3.1+3.055*math.sin(a)),(6.265*math.cos(a),3.1+3.27*math.sin(a)),(6.265*math.cos(m),3.1+3.27*math.sin(m)),(6.265*math.cos(z),3.1+3.27*math.sin(z)),(6.055*math.cos(z),3.1+3.055*math.sin(z))];box('GH_Stone',o,u,Y,n,poly,-.017,.112,stone,.012)
   # Real raised portcullis section: iron bars terminate above 4.50m, preserving every walkable route.
   o=np.array([0,0,0.]);
   for x in np.linspace(-3.2,3.2,9):
    top=3.1+3.05*math.sqrt(max(0,1-(x/6.05)**2));bottom=4.55+.06*abs(x);box('GH_Iron',o,X,Y,Z,rect(x-.045,bottom,x+.045,top-.04),-.056,.056,iron,.007)
    box('GH_Iron',o,X,Y,Z,[(x-.055,bottom+.02),(x+.055,bottom+.02),(x,bottom-.15)],-.048,.048,iron,.006)
   for yy in (4.93,5.28):box('GH_Iron',o,X,Y,Z,rect(-3.28,yy-.055,3.28,yy+.055),-.073,.073,iron,.011)
   selected.append('48 actual chamfered dressed voussoir segments and raised ironwork; lowest new bar 4.40m, no obstacle added')
  elif name=='watchtower':
   # Existing tower has true cut slits centered at four faces. Add dressed lintel/jamb/sill, never close actual gap.
   for axis in (0,2):
    for sign in (-1,1):
     N=np.zeros(3);N[axis]=sign;U=np.cross(Y,N);o=N*2.20
     box('GH_Stone',o,U,Y,N,rect(-.37,3.44,.37,3.53),-.04,.105,stone,.015)
     box('GH_Stone',o,U,Y,N,rect(-.40,4.73,.40,4.86),-.04,.105,stone,.015)
     for s in (-1,1):
      a,z=sorted((s*.285,s*.385))
      for k in range(4):box('GH_Stone',o,U,Y,N,rect(a,3.56+k*.29,z,3.56+(k+1)*.29-.012),-.035,.098,stone,.008)
     box('GH_Stone',o,U,Y,N,rect(-2.17,2.99,2.17,3.08),-.035,.06,[.38,.35,.31,1],.013)
   selected.append('measured true arrow-slit relief frames and horizontal dressed protective stone course, all original tower shells kept')
  elif name=='cottage':
   # Cottage did not have source window panes: author small facade windows on actual measured plaster wall planes; opaque art only, not physical openings.
   c=np.array([-25.6,0,-9.5]);
   for axis,sign,off,center_y,w,h in [(2,1,-.65,1.78,.64,.80),(2,1,.7,3.24,.48,.61),(0,-1,-1.05,1.76,.65,.78),(0,1,1.30,1.79,.62,.78)]:
    N=np.zeros(3);N[axis]=sign;U=np.cross(Y,N);plane=3.70 if axis==2 else 2.50;o=c+N*plane+U*off+Y*center_y;a=w/2;z=h/2
    box('GH_Soot',o,U,Y,N,rect(-a-.028,-z-.02,a+.028,z+.02),-.008,.028,[.10,.08,.07,1],.005)
    q=[local(o+U*x+Y*y+N*.032) for x,y in rect(-a+.028,-z+.026,a-.028,z-.026)];geo['GH_Pane'].face(q,[(0,0),(1,0),(1,1),(0,1)],[.74,.57,.36,1],direction(N),direction(U))
    box('GH_Stone',o,U,Y,N,rect(-a-.1,-z-.11,a+.1,-z-.02),-.012,.146,stone,.014)
    for u0,u1 in [(-a-.047,-a+.025),(a-.025,a+.047),(-.022,.022)]:box('GH_Timber',o,U,Y,N,rect(u0,-z,z*0+u1,z),.025,.074,wood,.007)
    for v0,v1 in [(-z-.035,-z+.025),(z-.025,z+.035),(-.019,.019)]:box('GH_Timber',o,U,Y,N,rect(-a+.025,v0,a-.025,v1),.025,.074,wood,.007)
   slate=material('GH_Slate')
   for p in mesh['primitives']:
    if j['materials'][p['material']]['name']=='GH_Shake':
     rgba=r.accessor(j,b,p['attributes']['COLOR_0']);c0=rgba[:,:3]/65535.;lum=c0@np.array([.2126,.7152,.0722]);v=np.clip(lum/max(.001,np.median(lum))*.210,.075,.34);rgba[:,:3]=np.rint(np.column_stack([v*.958,v,v*1.052])*65535).astype('<u2');p['attributes']['COLOR_0']=r.add_buffer(j,b,rgba,'VEC4',5123,True);p['material']=slate
   selected.append('four original designed opaque facade windows on measured wall planes and slate-only tint/material change; original massing retained')
  else:
   # Same authored market kit, one independently color-graded burgundy canvas canopy. Goods remain source geometry and no shop/NPC is added.
   for p in mesh['primitives']:
    if j['materials'][p['material']]['name']=='GH_Canvas':
     rgba=r.accessor(j,b,p['attributes']['COLOR_0']);c0=rgba[:,:3]/65535.;l=c0@np.array([.2126,.7152,.0722]);v=np.clip(l/max(.001,np.median(l))*.30,.14,.48);rgba[:,:3]=np.rint(np.column_stack([v*1.21,v*.78,v*.70])*65535).astype('<u2');p['attributes']['COLOR_0']=r.add_buffer(j,b,rgba,'VEC4',5123,True)
   selected.append('existing actual merchant canopy geometry, distinct muted burgundy fabric tint; independent visual stall only')
  for k,m in geo.items():
   if not m.idx:continue
   a,t=m.arrays();area=np.linalg.norm(np.cross(a['POSITION'][t[:,1]]-a['POSITION'][t[:,0]],a['POSITION'][t[:,2]]-a['POSITION'][t[:,0]]),axis=1);assert min(area)>1e-9,(name,k,min(area));mesh['primitives'].append(r.primitive(j,b,a,t,material(k)))
  # Same existing material surfaces combined losslessly; do not introduce a separate draw for every detail.
  parts={}
  for p in mesh['primitives']:parts.setdefault(p['material'],[]).append(p)
  merged=[]
  for material_id,ps in parts.items():
   if len(ps)==1:merged.append(ps[0]);continue
   xs=[];ts=[];offset=0
   for p in ps:
    a={k:r.accessor(j,b,v) for k,v in p['attributes'].items()};t=r.accessor(j,b,p['indices']).reshape(-1,3).astype(np.int64);xs.append(a);ts.append(t+offset);offset+=len(a['POSITION'])
   a={k:np.concatenate([q[k] for q in xs]) for k in xs[0]};t=np.concatenate(ts);p=r.primitive(j,b,a,t,material_id);assert np.array_equal(r.accessor(j,b,p['indices']).reshape(-1,3),t);merged.append(p)
  mesh['primitives']=merged;target=out/(name+'_cohesion_r9.glb');tmp=out/(name+'_tmp.glb');r.write(tmp,j,b);packing=compact(tmp,target);tmp.unlink();ntri=sum(j['accessors'][p['indices']]['count']//3 for p in merged);results[name]={'source':src.name,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'candidate':target.name,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'old_triangles':old_tri,'new_triangles':ntri,'delta_triangles':ntri-old_tri,'old_surfaces':before,'new_surfaces':len(merged),'description':selected,'packing':packing};print(name,old_tri,ntri,before,len(merged))
 (out/'COHESION_ART_QA.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.root,a.out)
