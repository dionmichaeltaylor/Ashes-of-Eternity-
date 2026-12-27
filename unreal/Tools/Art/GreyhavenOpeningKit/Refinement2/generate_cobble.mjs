import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
function generate(N=512){
 const clamp=v=>Math.max(0,Math.min(1,v)),smooth=(a,b,v)=>{let t=clamp((v-a)/(b-a));return t*t*(3-2*t)},wrap=(x,n)=>(x%n+n)%n,T=2*Math.PI;
 function hash(x,y,s){let h=Math.imul(x+71,374761393)^Math.imul(y+59,668265263)^Math.imul(s+97,1442695041);h=Math.imul(h^(h>>>13),1274126177);return ((h^(h>>>16))>>>0)/4294967296;}
 function noise(x,y){return .44*Math.sin(T*(3*x+2*y)+.7)+.25*Math.sin(T*(11*x-7*y)+2)+.16*Math.sin(T*(31*x+19*y)+1.2)+.1*Math.sin(T*(79*x-53*y)+.3)+.05*Math.sin(T*(113*x+91*y)+1.1);}
 let h=new Float32Array(N*N),color=new Uint8Array(N*N*3),orm=new Uint8Array(N*N*3),normal=new Uint8Array(N*N*3),height=new Uint8Array(N*N);
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){
 let x=(i+.5)/N,y=(j+.5)/N,px=x*17,py=y*18,ix=Math.floor(px),iy=Math.floor(py),best=Infinity,second=Infinity,a,b;
 for(let u=-2;u<=2;u++)for(let v=-2;v<=2;v++){
 let cx=ix+u,cy=iy+v,hx=wrap(cx,17),hy=wrap(cy,18),sx=cx+.5+(hash(hx,hy,1)-.5)*.53,sy=cy+.5+(hash(hx,hy,2)-.5)*.53,d=(px-sx)**2+(py-sy)**2,p=[sx,sy,hx,hy];if(d<best){second=best;b=a;best=d;a=p;}else if(d<second){second=d;b=p;}}
 let edge=(second-best)/(2*Math.hypot(a[0]-b[0],a[1]-b[1])),g=noise(x,y),m=smooth(.036,.115,edge+.015*g),s=.76+.35*hash(a[2],a[3],3),k=j*N+i;
 h[k]=.003*noise(x+.16,y+.31)+m*(.019+.006*hash(a[2],a[3],4)+.0018*g);
 height[k]=Math.round(clamp((h[k]+.008)/.05)*255);
 for(let c=0;c<3;c++)color[k*3+c]=Math.round(clamp([.175,.145,.112][c]*(1-m)+[.40,.385,.35][c]*s*(1+.10*g)*m)*255);
 orm[k*3]=255;orm[k*3+1]=Math.round(clamp(.86*(1-m)+(.70+.12*hash(a[2],a[3],5))*m+.025*g)*255);orm[k*3+2]=0;
 }
 const sample=(x,y)=>h[wrap(y,N)*N+wrap(x,N)];
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){let dx=(sample(i+1,j)-sample(i-1,j))/(8/N),dy=(sample(i,j+1)-sample(i,j-1))/(8/N),n=[-dx,dy,1],l=Math.hypot(...n);for(let c=0;c<3;c++)normal[(j*N+i)*3+c]=Math.round(clamp(.5+.5*n[c]/l)*255);}
 const u32=x=>[(x>>>24)&255,(x>>>16)&255,(x>>>8)&255,x&255],cat=(...a)=>{let b=new Uint8Array(a.reduce((s,v)=>s+v.length,0)),i=0;for(let v of a){b.set(v,i);i+=v.length}return b;};
 const table=Array.from({length:256},(_,n)=>{for(let i=0;i<8;i++)n=(n&1)?0xedb88320^(n>>>1):n>>>1;return n>>>0;});
 function chunk(name,d){let a=cat(Array.from(name,c=>c.charCodeAt(0)),d),c=0xffffffff;for(let v of a)c=table[(c^v)&255]^(c>>>8);return cat(u32(d.length),a,u32((c^0xffffffff)>>>0));}
 function png(p,c){let raw=new Uint8Array(N*(N*c+1));for(let y=0;y<N;y++)raw.set(p.subarray(y*N*c,(y+1)*N*c),y*(N*c+1)+1);let a=1,b=0;for(let v of raw){a=(a+v)%65521;b=(b+a)%65521;}let blocks=[[0x78,0x01]];for(let i=0;i<raw.length;i+=65535){let l=Math.min(65535,raw.length-i),iv=(~l)&65535;blocks.push([i+l===raw.length?1:0,l&255,l>>>8,iv&255,iv>>>8],raw.subarray(i,i+l));}blocks.push(u32((b<<16|a)>>>0));return cat([137,80,78,71,13,10,26,10],chunk("IHDR",cat(u32(N),u32(N),[8,c===3?2:0,0,0,0])),chunk("IDAT",cat(...blocks)),chunk("IEND",[]));}
 return [["BaseColor",color,3],["NormalGL",normal,3],["ORM",orm,3],["Height",height,1]].map(([kind,p,c])=>({name:`T_AOE_FlatCobble_R2_${kind}.png`,bytes:png(p,c),channels:c,resolution:N}));
}
const out=process.argv[2],n=Number(process.argv[3]||512);if(!out||![512,1024,2048].includes(n))throw Error('usage: node generate_cobble.mjs OUT [512|1024|2048]');mkdirSync(out,{recursive:true});for(const f of generate(n))writeFileSync(join(out,f.name),f.bytes,{flag:'wx'});
