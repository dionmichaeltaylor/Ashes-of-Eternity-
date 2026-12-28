"""Localized architecture experiment: hand-placed beveled dressed-stone arch and sills,
wooden door reveal and thin eave strips aligned to measured original tavern panes/roof.
Existing roof variant, authored building/colliders/mapping and unrelated materials preserved.
"""
from pathlib import Path
import argparse,json,math,hashlib,numpy as np
import refine_tavern_roof_r7 as roof

def extrusion(mesh,origin,U,V,N,poly,depth0,depth1,colour,bevel=.014):
    c=np.asarray(poly,dtype=float);mid=c.mean(0);rad=np.linalg.norm(c-mid,axis=1);front=c+(mid-c)*np.minimum(.25,bevel/np.maximum(rad,.002))[:,None]
    def P(q,d):return origin+U*q[0]+V*q[1]+N*d
    def face(q,d,n,col):mesh.face([P(p,d) for p in q],list(q),col,n,U)
    face(front,depth1,N,colour)
    a=colour.copy();a[:3]*=.83
    for i in range(len(c)):
        k=(i+1)%len(c);pa,pb=c[i],c[k];fa,fb=front[i],front[k];
        mesh.face([P(fa,depth1),P(fb,depth1),P(pb,depth1-bevel),P(pa,depth1-bevel)],[(fa[0],fa[1]),(fb[0],fb[1]),(pb[0],pb[1]-.01),(pa[0],pa[1]-.01)],a)
        mesh.face([P(pa,depth1-bevel),P(pb,depth1-bevel),P(pb,depth0),P(pa,depth0)],[(pa[0],0),(pb[0],0),(pb[0],depth1-depth0),(pa[0],depth1-depth0)],a)
    face(c,depth0,-N,a)

def rect(x0,y0,x1,y1):return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]

def run(src,out):
    j,b=roof.load(src);prims=j['meshes'][0]['primitives'];stone=roof.Mesh();trim=roof.Mesh();U=roof.norm(np.array([1.,0,-.044]));V=np.array([0.,1.,0.]);N=roof.norm(np.array([-.044,0,-1.]));o=np.array([8.907,0,4.704]);rng=np.random.default_rng(927)
    # Actual 2.15m arched window at x8.907 / z4.704, spring at y5.01m. Set-back glazing remains.
    inner=1.085;outer=1.225;spring=5.01;bottom=3.745
    for k in range(13):
        a=math.pi*k/13+.004;b0=math.pi*(k+1)/13-.004
        # Convex voussoir with subtle arc midpoint so the outer edge reads curved, not random blocks.
        m=(a+b0)/2;poly=[(inner*math.cos(a),spring+inner*math.sin(a)),(outer*math.cos(a),spring+outer*math.sin(a)),(outer*math.cos(m),spring+outer*math.sin(m)),(outer*math.cos(b0),spring+outer*math.sin(b0)),(inner*math.cos(b0),spring+inner*math.sin(b0))]
        col=np.array([.47,.425,.37,1.]);col[:3]*=rng.uniform(.95,1.06);extrusion(stone,o,U,V,N,poly,.026,.135,col,.012)
    for sign in [-1,1]:
        for k in range(5):
            y0=bottom+(spring-bottom)*k/5+.007;y1=bottom+(spring-bottom)*(k+1)/5-.007;a,b0=sorted((sign*inner,sign*outer));col=np.array([.47,.425,.37,1.]);col[:3]*=rng.uniform(.95,1.05);extrusion(stone,o,U,V,N,rect(a,y0,b0,y1),.026,.135,col,.012)
    extrusion(stone,o,U,V,N,rect(-1.21,bottom-.135,1.21,bottom-.018),.018,.19,np.array([.43,.39,.34,1.]),.018)
    # Ground-floor & upper actual front-facing smaller windows: projecting dressed stone sills only,
    # preserve authored panes and mullions. Sources are their measured pane component centres/widths.
    for x,y,z,w,h in [(3.834,1.48,6.094,.839,.933),(5.492,1.48,6.019,.839,.933),(4.809,3.81,5.96,.979,.953),(7.163,1.51,4.893,.62,.873),(10.66,1.51,4.736,.62,.873),(12.425,1.48,5.707,.839,.933),(13.1,3.81,5.587,.979,.953)]:
        pos=np.array([x,0,z]);half=w*.5+.08;b0=y-h*.5-.013;extrusion(stone,pos,U,V,N,rect(-half,b0-.105,half,b0),.015,.17,np.array([.43,.39,.34,1.]),.014)
    # Central entrance wood reveal: fine recessed inner frame, not a different wall footprint.
    door=np.array([8.907,0,4.70]);col=np.array([.28,.18,.10,1.]);
    for x0,x1 in [(-1.00,-.87),(.87,1.00)]:extrusion(trim,door,U,V,N,rect(x0,.17,x1,2.27),.025,.102,col,.012)
    extrusion(trim,door,U,V,N,rect(-1.00,2.27,1.00,2.40),.025,.102,col,.014)
    # Thin eave weatherboard on the three fitted planes, using original roof envelopes and actual timber.
    qa=json.loads(src.with_suffix('.qa.json').read_text());planes=qa['planes'];co1=np.array(planes[0]['regression_coeff_y_ax_bz_c']);co2=np.array(planes[1]['regression_coeff_y_ax_bz_c']);x=9.2;z=((co2[0]-co1[0])*x+co2[2]-co1[2])/(co1[1]-co2[1]);ridge=np.array([x,co1[0]*x+co1[1]*z+co1[2],z]);co3=np.array(planes[2]['regression_coeff_y_ax_bz_c']);porch=np.array([9.,co3[0]*9.+co3[1]*5.16+co3[2],5.16]);
    for i,row in enumerate(planes):
        co=np.array(row['regression_coeff_y_ax_bz_c']);o0,u,v,n=roof.frame(co,porch if i==2 else ridge);u0,u1,v0,v1=row['plane_bounds_uv_m'];eave=o0+v*v1
        # Reveal board lies under the lip, not above the tile. Small 8x10cm section.
        extrusion(trim,eave,u,n,v,rect(u0,-.13,u1,-.035),-.035,.043,np.array([.24,.15,.09,1.]),.008)
    for geom,name in [(stone,'GH_Stone'),(trim,'GH_Timber')]:
        a,t=geom.arrays();mat=next(i for i,m in enumerate(j['materials']) if m['name']==name);prims.append(roof.primitive(j,b,a,t,mat))
    roof.write(out,j,b);qa={'source_roof_variant_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'architecture_variant_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'stone_trim_triangles':len(stone.idx),'timber_trim_triangles':len(trim.idx),'total_added_triangles':len(stone.idx)+len(trim.idx),'arch_voussoirs':13,'arch_jamb_courses':10,'small_window_sills':7,'eave_reveal_boards':3,'preserved':'All pre-existing roof variant primitives/materials/nodes/bytes unchanged; separate optional art experiment. Original collider unchanged.'};out.with_suffix('.qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.source,a.output)
