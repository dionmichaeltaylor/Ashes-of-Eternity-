// Original source masks; Node.js CLI, no dependencies.
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
function buildVfxPack(){
  const PI=Math.PI, clamp=x=>Math.max(0,Math.min(1,x)), mix=(a,b,t)=>a+(b-a)*t;
  const smooth=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)};
  const rng=(seed)=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
  const seg=(x,y,a,b)=>{const dx=b[0]-a[0],dy=b[1]-a[1],t=clamp(((x-a[0])*dx+(y-a[1])*dy)/Math.max(dx*dx+dy*dy,1e-9));return Math.hypot(x-a[0]-t*dx,y-a[1]-t*dy)};
  const noise=(x,y,s)=>.50+.22*Math.sin(9*x+7*y+s)+.13*Math.sin(21*x-13*y+2*s)+.08*Math.sin(37*x+29*y-s);
  function paths(kind,frame){
    const r=rng(kind==="earth"?1487:851+Math.floor(frame/2)*97), p=[];
    if(kind==="earth"){
      for(let j=0;j<8;j++){let a=2*PI*j/8+(r()-.5)*.24,prev=[0,0];for(let k=1;k<=5;k++){const rad=k*.17,ang=a+(r()-.5)*.28,next=[Math.cos(ang)*rad,Math.sin(ang)*rad];p.push([prev,next,k/5,.011+(5-k)*.003]);if(k===3||k===4){const aa=ang+(r()<.5?-1:1)*.65,q=[next[0]+Math.cos(aa)*.18,next[1]+Math.sin(aa)*.18];p.push([next,q,(k+.5)/5,.008]);}prev=next;}}
    }else{let prev=[-.86,0];for(let j=1;j<=10;j++){const q=[-.86+j*.172,j===10?0:(r()-.5)*.44];p.push([prev,q,0,.013]);if(j===3||j===5||j===7){const a=[q[0]+.18,q[1]+(j===5?.31:-.27)],z=[a[0]+.09,a[1]+(j===5?.12:-.11)];p.push([q,a,0,.009],[a,z,0,.006]);}prev=q;}}
    return p;
  }
  function raster(kind,frame,n){
    const out=new Uint8Array(n*n), t=frame/15, p=kind==="earth"||kind==="lightning"?paths(kind,frame):null;
    for(let j=0;j<n;j++)for(let i=0;i<n;i++){
      const x=(i+.5)*2/n-1,y=(j+.5)*2/n-1,r=Math.hypot(x,y),a=Math.atan2(y,x),fade=1-smooth(.87,.98,r);let v=0;
      if(kind==="earth"){for(const [u,w,at,width] of p){const appear=smooth(at-.20,at+.04,t);v=Math.max(v,appear*Math.exp(-Math.pow(seg(x,y,u,w)/width,2)));}v*=fade;}
      else if(kind==="lightning"){for(const [u,w,,width] of p)v=Math.max(v,Math.exp(-Math.pow(seg(x,y,u,w)/width,2)));v*=fade*(.65+.35*Math.sin(PI*(frame%4+1)/5));}
      else if(kind==="celestial"){const rad=mix(.27,.78,smooth(0,.8,t)), ring=(rr,w)=>Math.exp(-Math.pow((r-rr)/w,2));const shape=Math.abs(Math.sin(3.5*(a+.28*t)));const rays=Math.exp(-Math.pow(shape*r/.014,2))*smooth(.18,.24,r)*(1-smooth(rad-.04,rad+.025,r));const reveal=smooth(0,.2,t)*(1-smooth(.83,1,t));v=fade*reveal*Math.max(ring(rad,.014),.63*ring(rad*.66,.012),.75*rays,.65*ring(.16,.014));}
      else if(kind==="dust"){const rad=mix(.09,.72,t),wid=mix(.07,.23,t),rough=rad+.055*Math.sin(5*a+1.2*t)+.028*Math.sin(11*a-2*t);const band=Math.exp(-Math.pow((r-rough)/wid,2));v=fade*band*clamp((noise(x*1.4,y*1.4,t*3)-.20)*1.4)*Math.sin(PI*t);}
      else if(kind==="contact"){v=fade*Math.exp(-Math.pow(r/.41,2))*clamp(.45+noise(x*2,y*2,0));}
      else if(kind==="rain"){const d=seg(x,y,[-.24,-.81],[.24,.81]);v=Math.exp(-Math.pow(d/.024,2))*smooth(-.81,-.54,y)*(1-smooth(.57,.81,y));}
      out[j*n+i]=Math.round(clamp(v)*255);
    }return out;
  }
  function atlas(kind,n=512){const tile=n/4,g=2,inner=tile-2*g,out=new Uint8Array(n*n);for(let f=0;f<16;f++){const src=raster(kind,f,inner),col=f%4,row=Math.floor(f/4);for(let j=0;j<tile;j++)for(let i=0;i<tile;i++){const x=Math.min(inner-1,Math.max(0,i-g)),y=Math.min(inner-1,Math.max(0,j-g));out[(row*tile+j)*n+col*tile+i]=src[y*inner+x];}}return out;}
  const u32=x=>[(x>>>24)&255,(x>>>16)&255,(x>>>8)&255,x&255];
  const cat=(...arrays)=>{const a=new Uint8Array(arrays.reduce((s,v)=>s+v.length,0));let at=0;for(const v of arrays){a.set(v,at);at+=v.length}return a;};
  const table=Array.from({length:256},(_,n)=>{for(let i=0;i<8;i++)n=(n&1)?0xedb88320^(n>>>1):n>>>1;return n>>>0;});
  function chunk(name,data){const a=cat(Array.from(name,c=>c.charCodeAt(0)),data);let c=0xffffffff;for(const v of a)c=table[(c^v)&255]^(c>>>8);return cat(u32(data.length),a,u32((c^0xffffffff)>>>0));}
  function png(p,n){const raw=new Uint8Array(n*(n+1));for(let y=0;y<n;y++)raw.set(p.subarray(y*n,(y+1)*n),y*(n+1)+1);let a=1,b=0;for(const v of raw){a=(a+v)%65521;b=(b+a)%65521;}const blocks=[[0x78,0x01]];for(let i=0;i<raw.length;i+=65535){const l=Math.min(65535,raw.length-i),inv=(~l)&65535;blocks.push([i+l===raw.length?1:0,l&255,l>>>8,inv&255,inv>>>8],raw.subarray(i,i+l));}blocks.push(u32((b<<16|a)>>>0));return cat([137,80,78,71,13,10,26,10],chunk("IHDR",cat(u32(n),u32(n),[8,0,0,0,0])),chunk("IDAT",cat(...blocks)),chunk("IEND",[]));}
  const files=[];
  for(const [kind,name] of [["earth","Earth_Fracture"],["lightning","Lightning_Arc"],["celestial","Celestial_Lattice"],["dust","Dust_Impact"]]){const n=512, pixels=atlas(kind,n);files.push({name:"T_AOE_V3_"+name+"_4x4.png",bytes:png(pixels,n),size:n,frames:16,gutter:2,kind,nonzero:pixels.reduce((s,v)=>s+(v>0),0)});}
  for(const [kind,name] of [["contact","Contact_Falloff"],["rain","Rain_Streak"]]){const n=256,pixels=raster(kind,15,n);files.push({name:"T_AOE_V3_"+name+".png",bytes:png(pixels,n),size:n,frames:1,gutter:0,kind,nonzero:pixels.reduce((s,v)=>s+(v>0),0)});}
  return files;
}
const out=process.argv[2];if(!out)throw new Error("Usage: node generate.mjs OUT_FOLDER");mkdirSync(out,{recursive:true});for(const f of buildVfxPack())writeFileSync(join(out,f.name),f.bytes);
