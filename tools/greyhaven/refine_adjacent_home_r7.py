"""Actual adjacent HomeD roof: retain original 0.3.4 home sculpture and all non-shake geometry;
fit two gable roof slopes, replace coarsely shaped shake islands with thin overlapping timber
courses and closed continuous boarding. Uses only existing R6.1 source/materials."""
from pathlib import Path
import argparse,json,hashlib,numpy as np
import refine_tavern_roof_r7 as roof

def run(src,out):
    j,bb=roof.load(src);prims=j['meshes'][0]['primitives'];ix=next(i for i,p in enumerate(prims) if j['materials'][p['material']]['name']=='GH_Shake');old=prims[ix].copy();attrs={k:roof.accessor(j,bb,v) for k,v in old['attributes'].items()};tri=roof.accessor(j,bb,old['indices']).reshape(-1,3).astype(np.int64);pos=attrs['POSITION'][tri];c=pos.mean(1);raw_n=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]);area=np.linalg.norm(raw_n,axis=1);n=raw_n/np.maximum(area[:,None],1e-8)
    p0=attrs['POSITION'];p_w,inv=np.unique(np.round(p0,5),axis=0,return_inverse=True);t=inv[tri];g=roof.coo_matrix((np.ones(t.size),(t.flatten(),t[:,[1,2,0]].flatten())),shape=(len(p_w),len(p_w))).tocsr();nc,labels=roof.connected_components(g,directed=False);grp=labels[t[:,0]];centers=np.array([p_w[labels==k].mean(0) for k in range(nc)])
    X=np.column_stack([c[:,0],c[:,2],np.ones(len(c))]);Y=c[:,1];fits=[]
    for sign in (1,-1):
        mask=(n[:,2]*sign>.72)&(n[:,1]>.44)&(n[:,1]<.66)&(c[:,1]>1.65)&(c[:,1]<5.20)
        for _ in range(4):
            co=np.linalg.lstsq(X[mask],Y[mask],rcond=None)[0];res=Y-X@co;mask&=abs(res-np.median(res[mask]))<.09
        fits.append((co,mask))
    co1,_=fits[0];co2,_=fits[1];x=19.;z=((co2[0]-co1[0])*x+co2[2]-co1[2])/(co1[1]-co2[1]);ridge=np.array([x,co1[0]*x+co1[1]*z+co1[2],z]);selected=np.zeros(len(tri),bool);sark=roof.Mesh();slates=roof.Mesh();planes=[]
    for i,(co,m) in enumerate(fits):
        gids=np.unique(grp[m]);sel=np.isin(grp,gids);fr=roof.frame(co,ridge);o,u,v,nn=fr;actual=pos[sel].reshape(-1,3)-o;au=actual@u;av=actual@v;u0,u1=np.quantile(au,[.001,.999]);v0=0.;v1=float(np.quantile(av,.999));dc=centers-o;uu=dc@u;vv=dc@v;rr=dc@nn;neighbour=(uu>=u0-.1)&(uu<=u1+.1)&(vv>=v0-.15)&(vv<=v1+.1)&(abs(rr)<.28);gids=np.union1d(gids,np.where(neighbour)[0]);sel=np.isin(grp,gids);selected|=sel
        before=len(slates.col);qa=roof.add_surface(sark,slates,fr,(float(u0),float(u1),v0,v1),820+i,porch=True);# thin overlap dimension, timber texture and tint rather than slate
        for k in range(before,len(slates.col)):
            q=np.array(slates.col[k]);q[:3]*=np.array([1.28,.92,.64]);slates.col[k]=q
        qa.update({'source_islands':len(gids),'replaced_triangles':int(sel.sum()),'plane':i});planes.append(qa)
    kept=tri[~selected];used,rev=np.unique(kept,return_inverse=True);sa,st=slates.arrays();merged={k:np.concatenate((attrs[k][used],sa[k]),axis=0) for k in attrs};mt=np.concatenate((rev.reshape(-1,3),st+len(used)),axis=0);prims[ix]=roof.primitive(j,bb,merged,mt,old['material']);wa,wt=sark.arrays();wood=next(i for i,m in enumerate(j['materials']) if m['name']=='GH_Timber');prims.append(roof.primitive(j,bb,wa,wt,wood));roof.write(out,j,bb)
    qa={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'old_shake_triangles':len(tri),'replaced_triangles':int(selected.sum()),'new_wood_roof_triangles':int(len(mt)+len(wt)),'delta':int(len(mt)+len(wt)-len(tri)),'planes':planes,'note':'Original chimneys, walls, windows, transforms unchanged; art review only.'};print(json.dumps(qa,indent=2));out.with_suffix('.qa.json').write_text(json.dumps(qa,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.source,a.output)
