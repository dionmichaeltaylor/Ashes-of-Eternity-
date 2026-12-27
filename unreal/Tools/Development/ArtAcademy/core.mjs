// Pure structural validation, not creative judgment.
export function validate(m,r,stage,verify){
 const errors=[];const fail=(s)=>errors.push(s);const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);const str=x=>typeof x==="string"&&x.trim().length>0;const hash=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
 if(!obj(m)){fail("manifest must be object");return errors;}
 if(!["review","promotion"].includes(stage))fail("invalid stage");
 if(m.version!==1)fail("version must be 1");
 for(const k of ["job_id","revision"])if(!str(m[k]))fail("missing "+k);
 const cat=m.category, required=r.evidence[cat], thresholds=r.thresholds[cat];
 if(!Array.isArray(required)||!obj(thresholds)){fail("unknown category");return errors;}
 const check=(o,k)=>{if(!obj(o)||!str(o.path)||!hash(o.sha256)){fail(k+": requires path and lowercase SHA256");return;}const p=o.path;if(p.includes("\\")||p.includes(":")||p.startsWith("/")||p.split("/").some(x=>x===""||x==="."||x==="..")){fail(k+": invalid relative path");return;}let result;try{result=verify(p,o.sha256);}catch(e){result=String(e);}if(result!==true)fail(k+": "+result);};
 const approver=(o,k,decision,candidateHash)=>{if(!obj(o)){fail(k+" missing");return;}if(o.decision!==decision)fail(k+" decision must be "+decision);if(!str(o.reviewer)||!str(o.date)||!/^\d{4}-\d{2}-\d{2}$/.test(o.date)||Number.isNaN(Date.parse(o.date))||new Date(o.date).toISOString().slice(0,10)!==o.date)fail(k+" reviewer/date missing or invalid");if(candidateHash!==undefined&&o.candidate_sha256!==candidateHash)fail(k+" candidate hash mismatch");check(o,k);};
 check(m.candidate,"candidate");check(m.target,"target");if(!str(m.target?.id)||!str(m.target?.revision))fail("target id/revision missing");approver(m.target?.approval,"target approval","approved",undefined);if(m.target?.approval?.target_sha256!==m.target?.sha256)fail("target approval hash mismatch");
 const entries=Array.isArray(m.evidence)?m.evidence:[];if(!Array.isArray(m.evidence))fail("evidence must be array");const seen=new Set();const used=new Set();for(const [i,e] of entries.entries()){if(!obj(e)||!str(e.kind)){fail("invalid evidence "+i);continue;}if(!required.includes(e.kind))fail("unknown evidence kind "+e.kind);if(e.candidate_sha256!==m.candidate?.sha256)fail("evidence candidate hash mismatch "+e.kind);check(e,"evidence "+e.kind);if(seen.has(e.kind))fail("duplicate evidence kind "+e.kind);seen.add(e.kind);if(used.has(e.path))fail("reused evidence file "+e.path);used.add(e.path);}for(const k of required)if(!seen.has(k))fail("missing evidence "+k);
 const tests=Array.isArray(m.tests)?m.tests:[];if(!tests.length)fail("no tests");const ids=new Set();for(const t of tests){if(!obj(t)||!str(t.id)||ids.has(t.id)||!["pass","fail","not_run"].includes(t.result)||!str(t.notes)){fail("invalid or duplicate test");continue;}ids.add(t.id);if(t.result==="pass")check(t,"test "+t.id);if(stage==="promotion"&&t.result!=="pass")fail("test not passed "+t.id);}
 if(!Array.isArray(m.defects))fail("defects must be array");else {const ds=new Set();for(const d of m.defects){if(!obj(d)||!str(d.id)||ds.has(d.id)||!["blocker","major","minor"].includes(d.severity)||!["open","resolved"].includes(d.status)||!str(d.description)||!str(d.action)){fail("invalid defect");continue;}ds.add(d.id);if(d.status==="resolved")check(d,"resolved defect "+d.id);if(stage==="promotion"&&d.status==="open")fail("unresolved defect "+d.id);}}
 if(!Array.isArray(m.deviations))fail("deviations must be array");else for(const d of m.deviations){if(!obj(d)||!str(d.description)||!["pending","approved","rejected"].includes(d.decision)){fail("invalid deviation");continue;}if(d.decision==="approved")approver(d,"deviation","approved",m.candidate?.sha256);if(stage==="promotion"&&d.decision!=="approved")fail("unapproved deviation");}
 if(stage==="promotion"){
  approver(m.review,"external review","approved",m.candidate?.sha256);approver(m.owner,"owner","approved",m.candidate?.sha256);
  if(!obj(m.review?.scores))fail("review scores missing");else for(const [k,n] of Object.entries(thresholds)){const v=m.review.scores[k];if(typeof v!=="number"||!Number.isFinite(v)||v<n||v>10)fail("review score "+k+" must be "+n+"–10");}
  if(m.review?.path===m.owner?.path)fail("separate review and owner evidence required");
  if(m.review?.reviewer?.trim().toLowerCase()===m.owner?.reviewer?.trim().toLowerCase())fail("external reviewer and owner must be separate");
 }
 return errors;
}
