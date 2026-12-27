import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {validate} from './core.mjs';
const args=process.argv.slice(2);
if(args.length!==4||args[2]!=='--stage'||!['review','promotion'].includes(args[3])){console.error('Usage: node check.mjs manifest.json private-evidence-root --stage review|promotion');process.exit(2);}
try{
 const root=fs.realpathSync(args[1]);if(!fs.statSync(root).isDirectory())throw Error('Evidence root is not a directory');
 const manifest=JSON.parse(fs.readFileSync(args[0],'utf8'));
 const rubric=JSON.parse(fs.readFileSync(new URL('./rubric.json',import.meta.url),'utf8'));
 function verify(relative,digest){try{const p=fs.realpathSync(path.resolve(root,relative));const rel=path.relative(root,p);if(!rel||rel==='..'||rel.startsWith('..'+path.sep)||path.isAbsolute(rel))return 'file escapes root';const st=fs.statSync(p);if(!st.isFile()||st.size<1)return 'not a nonempty regular file';const hash=crypto.createHash('sha256');const fd=fs.openSync(p,'r');try{const buf=Buffer.alloc(65536);for(let n;(n=fs.readSync(fd,buf,0,buf.length,null))>0;)hash.update(buf.subarray(0,n));}finally{fs.closeSync(fd);}return hash.digest('hex')===digest?true:'SHA256 mismatch';}catch{return 'file unreadable or missing';}}
 const errors=validate(manifest,rubric,args[3],verify);
 console.log(JSON.stringify({status:errors.length?'blocked':'evidence_structure_pass',stage:args[3],job:manifest.job_id,revision:manifest.revision,errors,notice:'Not an art judgment, reviewer identity verification, runtime certification or automatic promotion.'},null,2));process.exitCode=errors.length?1:0;
}catch(e){console.error('Cannot validate:',e.message);process.exitCode=2;}
