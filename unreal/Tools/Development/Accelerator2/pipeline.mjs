// Node 18+; run from any directory. No shell commands, no destructive cleaning.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {topo,cacheHit} from './core.mjs';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../../..'),store=path.join(root,'Saved','Accelerator2');
const config=JSON.parse(fs.readFileSync(path.join(here,'tasks.json'),'utf8'));
const hash=v=>crypto.createHash('sha256').update(v).digest('hex');
function relative(base,p){const q=path.resolve(base,p),r=path.relative(base,q);if(r.startsWith('..'+path.sep)||r==='..'||path.isAbsolute(r))throw Error('Path outside root: '+p);return q;}
function walk(p){let st=fs.lstatSync(p);if(st.isSymbolicLink())throw Error('Symlink not allowed: '+p);if(st.isFile())return [p];if(!st.isDirectory())throw Error('Unsupported path '+p);return fs.readdirSync(p).sort().flatMap(n=>walk(path.join(p,n)));}
function records(base,paths){return [...new Set(paths.flatMap(p=>walk(relative(base,p))))].sort().map(p=>({path:path.relative(base,p).split(path.sep).join('/'),hash:hash(fs.readFileSync(p))}));}
function allOutputs(dir){return fs.existsSync(dir)?records(dir,fs.readdirSync(dir)):[];}
const stateFile=path.join(store,'receipts.json');
let state=fs.existsSync(stateFile)?JSON.parse(fs.readFileSync(stateFile,'utf8')):{};
const [mode='plan',...ids]=process.argv.slice(2);
if(!['plan','run'].includes(mode))throw Error('Usage: node pipeline.mjs plan|run [task IDs]');
const order=topo(config.tasks,ids.length?ids:config.tasks.map(t=>t.id));
if(mode==='run'){fs.mkdirSync(store,{recursive:true});}
let lock=path.join(store,'run.lock'),fd=null;
if(mode==='run'){fd=fs.openSync(lock,'wx');fs.writeFileSync(fd,String(process.pid));}
try{
 let fingerprints={};
 for(let t of order){
  if(!/^[a-z0-9-]+$/.test(t.id)||!['node','python'].includes(t.tool))throw Error('Invalid task '+t.id);
  const executable=t.tool==='node'?process.execPath:(process.env.AOE_PYTHON||'python');
  const version=spawnSync(executable,['--version'],{encoding:'utf8',windowsHide:true});
  if(version.status!==0)throw Error('Required tool unavailable: '+executable);
  let pythonEnv=null;
  if(t.tool==='python'){
   const versions=spawnSync(executable,['-c','import sys, numpy, PIL; print(sys.executable, numpy.__version__, PIL.__version__)'],{encoding:'utf8',windowsHide:true});
   if(versions.status!==0)throw Error('Install Python generator requirements first');
   pythonEnv=versions.stdout.trim()+' '+(process.env.AOE_PYTHON_ENV_ID||'default');
  }
  const fingerprint=hash(JSON.stringify({task:t,inputs:records(root,t.inputs),dependencyKeys:(t.deps||[]).map(id=>fingerprints[id]),tool:version.stdout+version.stderr,runner:hash(fs.readFileSync(fileURLToPath(import.meta.url))),core:hash(fs.readFileSync(path.join(here,'core.mjs'))),pythonEnv}));
  fingerprints[t.id]=fingerprint;
  const dest=path.join(store,'artifacts',t.id,fingerprint);
  const outputRecords=allOutputs(dest);
  const previous=state[t.id+'@'+fingerprint]||state[t.id];
  const hit=cacheHit(previous,fingerprint,outputRecords);
  console.log(t.id+' '+(hit?'CACHE HIT':'NEEDS WORK')+' '+dest);
  if(mode==='plan'||hit)continue;
  if(fs.existsSync(dest))throw Error('Unverified or modified output exists; preserve it and manually move it aside: '+dest);
  const tmp=dest+'.staging-'+Date.now()+'-'+process.pid;
  fs.mkdirSync(tmp,{recursive:true});
  const args=t.args.map(a=>a.replaceAll('{out}',tmp));
  let start=Date.now(),r=spawnSync(executable,args,{cwd:root,stdio:'inherit',windowsHide:true});
  const seconds=(Date.now()-start)/1000;
  if(r.status!==0)throw Error('Task failed; staging retained: '+tmp);
  for(let p of t.outputs||[])if(!fs.existsSync(relative(tmp,p)))throw Error('Missing expected output '+p);
  let outputs=allOutputs(tmp);
  if(!outputs.length)throw Error('No outputs');
  if(t.expect&&outputs.filter(o=>o.path.endsWith(t.expect.extension)).length!==t.expect.count)throw Error('Unexpected generated file count; staging retained '+tmp);
  fs.renameSync(tmp,dest);
  state[t.id+'@'+fingerprint]={key:fingerprint,outputs,seconds,completed:new Date().toISOString(),path:dest};
  let next=stateFile+'.'+process.pid+'.tmp';fs.writeFileSync(next,JSON.stringify(state,null,2));fs.renameSync(next,stateFile);
  fs.appendFileSync(path.join(store,'task-times.jsonl'),JSON.stringify({task:t.id,key:fingerprint,seconds,date:new Date().toISOString()})+'\n');
 }
}finally{if(fd!==null){fs.closeSync(fd);fs.unlinkSync(lock);}}
