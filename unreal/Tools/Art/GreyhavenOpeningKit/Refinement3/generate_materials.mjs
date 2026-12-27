import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
function materials(N=256){
 const T=2*Math.PI,clamp=x=>Math.max(0,Math.min(1,x)),mix=(a,b,t)=>a+(b-a)*t;
 const wave=(u,v,a,b,p)=>Math.sin(T*(a*u+b*v)+p);
 const field=(u,v)=>.48*wave(u,v,3,2,.7)+.24*wave(u,v,7,-5,2.4)+.17*wave(u,v,17,11,1.3)+.11*wave(u,v,41,-23,.4);
 const wrap=(i,n)=>(i%n+n)%n;
 const u32=x=>[(x>>>24)&255,(x>>>16)&255,(x>>>8)&255,x&255],cat=(...a)=>{let b=new Uint8Array(a.reduce((s,v)=>s+v.length,0)),i=0;for(let v of a){b.set(v,i);i+=v.length;}return b;};
 const crc=Array.from({length:256},(_,n)=>{for(let i=0;i<8;i++)n=(n&1)?0xedb88320^(n>>>1):n>>>1;return n>>>0;});
 function chunk(name,d){let a=cat(Array.from(name,c=>c.charCodeAt(0)),d),c=0xffffffff;for(let v of a)c=crc[(c^v)&255]^(c>>>8);return cat(u32(d.length),a,u32((c^0xffffffff)>>>0));}
 function png(p,c){let raw=new Uint8Array(N*(N*c+1));for(let y=0;y<N;y++)raw.set(p.subarray(y*N*c,(y+1)*N*c),y*(N*c+1)+1);let a=1,b=0;for(let v of raw){a=(a+v)%65521;b=(b+a)%65521;}let blocks=[[0x78,0x01]];for(let i=0;i<raw.length;i+=65535){let l=Math.min(65535,raw.length-i),iv=(~l)&65535;blocks.push([i+l===raw.length?1:0,l&255,l>>>8,iv&255,iv>>>8],raw.subarray(i,i+l));}blocks.push(u32((b<<16|a)>>>0));return cat([137,80,78,71,13,10,26,10],chunk("IHDR",cat(u32(N),u32(N),[8,c===3?2:0,0,0,0])),chunk("IDAT",cat(...blocks)),chunk("IEND",[]));}
 let out=[];
 const specs=[["Timber",.5,1,0],["EndGrain",.5,.5,0],["Bark",.5,1,0],["Burlap",.55,.55,0],["ForgedIron",.5,.5,1]];
 for(let [kind,w,h,metal] of specs){
 let heights=new Float32Array(N*N),col=new Uint8Array(N*N*3),orm=new Uint8Array(N*N*3),normal=new Uint8Array(N*N*3);
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){let u=(i+.5)/N,v=(j+.5)/N,k=j*N+i,f=field(u,v),r,base,a,d;
 if(kind==="Timber"){let wv=.012*wave(u,v,2,1,.2)+.007*wave(u,v,5,-2,1);let g=.48*Math.sin(T*(29*(u+wv)))+.30*Math.sin(T*(53*(u+wv)))+.22*Math.sin(T*(103*(u+wv)));let broad=wave(u,v,7,0,.4)*.6+wave(u,v,12,1,1.2)*.4;base=[.40,.285,.185];a=.095*g+.07*broad+.045*f;d=.00014*g+.00008*broad;r=.72+.055*f+.025*g;}
 else if(kind==="EndGrain"){let x=u-.5,y=v-.5,rad=Math.hypot(x*.98,y*1.05),angle=Math.atan2(y,x),g=Math.sin(T*(19*rad+.04*Math.sin(7*angle)+.08*f));let edge=clamp((.49-rad)*20);base=[.48,.35,.23];a=.09*g*edge+.045*f;d=.00011*g*edge+.00005*f;r=.77+.035*f;}
 else if(kind==="Bark"){let g=.52*wave(u,v,21,1,.4)+.30*wave(u,v,39,-2,2)+.18*wave(u,v,63,3,.7);let ridge=Math.tanh(2.5*g);base=[.27,.22,.16];a=.15*ridge+.07*f;d=.00065*ridge+.00013*f;r=.84+.06*f;}
 else if(kind==="Burlap"){let U=64*u,V=64*v,warp=Math.sin(T*U),weft=Math.sin(T*V),alt=Math.cos(Math.PI*(Math.floor(U)+Math.floor(V)));let g=alt>0?warp:weft;base=[.49,.415,.30];a=.06*g+.055*f;d=.000075*g+.000035*f;r=.85+.025*f;}
 else{let g=.45*wave(u,v,37,23,1)+.32*wave(u,v,83,-41,.2)+.23*wave(u,v,103,71,1.1);base=[.34,.345,.35];a=.055*f+.023*g;d=.00008*g+.00009*f;r=.55+.08*f;}
 heights[k]=d;for(let c=0;c<3;c++)col[k*3+c]=Math.round(clamp(base[c]*(1+a))*255);orm[k*3]=255;orm[k*3+1]=Math.round(clamp(r)*255);orm[k*3+2]=Math.round(metal*255);}
 const sample=(x,y)=>heights[wrap(y,N)*N+wrap(x,N)];
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){let dx=(sample(i+1,j)-sample(i-1,j))/(2*w/N),dy=(sample(i,j+1)-sample(i,j-1))/(2*h/N),n=[-dx,dy,1],l=Math.hypot(...n);for(let c=0;c<3;c++)normal[(j*N+i)*3+c]=Math.round(clamp(.5+.5*n[c]/l)*255);}
 for(let [suffix,p] of [["BaseColor",col],["NormalGL",normal],["ORM",orm]])out.push({name:`T_AOE_R3_${kind}_${suffix}.png`,kind,resolution:N,bytes:png(p,3)});
 }return out;
}
const [out,sz='1024']=process.argv.slice(2);const N=Number(sz);if(!out||![256,512,1024,2048].includes(N))throw Error('usage: node generate_materials.mjs OUT [256|512|1024|2048]');mkdirSync(out,{recursive:true});for(const f of materials(N))writeFileSync(join(out,f.name),f.bytes,{flag:'wx'});
