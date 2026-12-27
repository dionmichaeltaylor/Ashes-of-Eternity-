import fs from 'node:fs';
import {validate} from './core.mjs';
const rubric=JSON.parse(fs.readFileSync(new URL('./rubric.json',import.meta.url),'utf8'));
function runTests(validate,rubric){
 const h="a".repeat(64),v=()=>true, good=(p)=>({path:p,sha256:h}),approval=(p,reviewer)=>({...good(p),decision:"approved",reviewer,date:"2026-12-27",candidate_sha256:h,target_sha256:h});
 function fixture(cat="creature"){return {version:1,job_id:"fixture",category:cat,revision:"r1",candidate:good("candidate.fbx"),target:{...good("target.png"),id:"ref",revision:"r1",approval:approval("target.txt","owner")},evidence:rubric.evidence[cat].map(k=>({...good(k+".dat"),kind:k,candidate_sha256:h})),tests:[{...good("test.txt"),id:"runtime",result:"pass",notes:"synthetic"}],defects:[],deviations:[],review:{...approval("review.txt","external"),scores:{...rubric.thresholds[cat]}},owner:approval("owner.txt","owner")};}
 const tests=[];function test(name,mutate,stage="promotion",expect=true,verify=v){let m=fixture();mutate(m);const e=validate(m,rubric,stage,verify);if((e.length===0)!==expect)throw Error(name+": "+e.join(";"));tests.push(name);}
 for(const cat of Object.keys(rubric.evidence)){const e=validate(fixture(cat),rubric,"promotion",v);if(e.length)throw Error(cat+": "+e);tests.push("valid "+cat);}
 test("review without final decisions",m=>{delete m.review;delete m.owner;},"review");
 test("missing reference",m=>{delete m.target;},"promotion",false);
 test("target hash mismatch",m=>m.target.approval.target_sha256="b".repeat(64),"promotion",false);
 test("missing evidence",m=>m.evidence.pop(),"promotion",false);
 test("wrong candidate evidence",m=>m.evidence[0].candidate_sha256="b".repeat(64),"promotion",false);
 test("duplicate evidence",m=>m.evidence.push(m.evidence[0]),"promotion",false);
 test("path escape",m=>m.evidence[0].path="../file","promotion",false);
 test("missing file",()=>{},"promotion",false,()=> "missing");
 test("unrun test",m=>m.tests[0].result="not_run","promotion",false);
 test("open defect",m=>m.defects.push({id:"1",severity:"major",status:"open",description:"issue",action:"fix"}),"promotion",false);
 test("pending deviation",m=>m.deviations.push({description:"changed",decision:"pending"}),"promotion",false);
 test("low review score",m=>m.review.scores.fidelity=8,"promotion",false);
 test("approval revision mismatch",m=>m.owner.candidate_sha256="b".repeat(64),"promotion",false);
 test("same reviewer",m=>m.review.reviewer=m.owner.reviewer,"promotion",false);
 test("invalid date",m=>m.owner.date="2026-02-30","promotion",false);
 test("unknown category",m=>m.category="constructor","promotion",false);
 return tests;
}
const tests=runTests(validate,rubric);for(const t of tests)console.log('PASS',t);console.log(tests.length+' structural tests passed (synthetic evidence only).');
