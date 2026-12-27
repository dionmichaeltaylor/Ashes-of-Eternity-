function core(){
 function topo(tasks,targets){let map=new Map();for(const t of tasks){if(map.has(t.id))throw Error("Duplicate task "+t.id);map.set(t.id,t);}let active=new Set(),done=new Set(),order=[];function visit(id){if(active.has(id))throw Error("Dependency cycle "+id);if(done.has(id))return;let t=map.get(id);if(!t)throw Error("Unknown task "+id);active.add(id);for(let d of t.deps||[])visit(d);active.delete(id);done.add(id);order.push(t);}for(let id of targets)visit(id);return order;}
 function cacheHit(previous,key,outputs){return !!previous&&previous.key===key&&outputs.length>0&&outputs.every(x=>typeof x.hash==="string")&&JSON.stringify(previous.outputs)===JSON.stringify(outputs);}
 function median(values){let a=values.filter(Number.isFinite).sort((a,b)=>a-b);if(!a.length)return null;let i=Math.floor(a.length/2);return a.length%2?a[i]:(a[i-1]+a[i])/2;}
 function compare(before,after){let a=median(before),b=median(after);return {before:a,after:b,beforeCount:before.length,afterCount:after.length,savingPercent:a!==null&&b!==null&&a>0?100*(a-b)/a:null,sufficientSamples:before.filter(Number.isFinite).length>=3&&after.filter(Number.isFinite).length>=3};}
 function validAssetName(n){return typeof n==="string"&&/^[A-Za-z][A-Za-z0-9_]*$/.test(n);}
 function validateImport(entries){if(!Array.isArray(entries)||!entries.length)throw Error("No entries");let seen=new Set();for(let e of entries){if(!validAssetName(e.name)||!["color","normal","orm","mask","static_fbx"].includes(e.kind))throw Error("Invalid entry");if(typeof e.source!=="string"||!e.source||typeof e.sha256!=="string"||!/^[a-f0-9]{64}$/.test(e.sha256))throw Error("Invalid source/hash");if(seen.has(e.name.toLowerCase()))throw Error("Duplicate destination "+e.name);seen.add(e.name.toLowerCase());}return true;}
 return {topo,cacheHit,median,compare,validateImport};
}
export const {topo,cacheHit,median,compare,validateImport}=core();
