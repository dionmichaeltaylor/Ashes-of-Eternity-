"""Read-only morning review manifest checker. No engine execution or approval."""
import argparse,json,re,hashlib
from pathlib import Path
STATES={"not_started","in_progress","blocked","source_only","staged","local_verified"}
def main():
    p=argparse.ArgumentParser();p.add_argument("manifest",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    source=a.manifest.resolve(strict=True);root=source.parent
    queue=json.loads((Path(__file__).parent/"queue.json").read_text(encoding="utf-8"))
    data=json.loads(source.read_text(encoding="utf-8"));rows={};issues=[];files=[]
    if not re.fullmatch(r"[0-9a-f]{40}",data.get("commit","")):issues.append("Missing exact build commit")
    if not data.get("hardware") or not data.get("resolution") or data.get("screen_percentage") is None:issues.append("Missing benchmark context")
    for row in data.get("tasks",[]):
        ident=row.get("id")
        if ident in rows:issues.append("Duplicate task "+str(ident));continue
        rows[ident]=row
        if row.get("status") not in STATES:issues.append("Invalid status "+str(ident))
        if row.get("status")=="blocked" and not row.get("blocker"):issues.append("Blocker detail missing "+str(ident))
        if row.get("status")=="local_verified" and (not row.get("evidence") or not row.get("summary")):issues.append("Missing verification evidence "+str(ident))
        for rel in row.get("evidence",[]):
            path=(root/rel).resolve()
            if root not in path.parents or not path.is_file():issues.append("Missing or out-of-scope evidence "+str(rel));continue
            h=hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
            files.append({"task":ident,"path":rel,"bytes":path.stat().st_size,"sha256":h.hexdigest()})
    known={t["id"] for t in queue["tasks"]}
    for ident in sorted(set(rows)-known):issues.append("Unknown task "+ident)
    for t in queue["tasks"]:
        ident=t["id"]
        if ident not in rows:issues.append("Missing task "+ident)
        elif rows[ident].get("status")=="local_verified":
            for dep in t["requires"]:
                if rows.get(dep,{}).get("status")!="local_verified":issues.append(f"{ident}: dependency {dep} not verified; explain exception in review")
    result={"build_commit":data.get("commit"),"statuses":{k:v.get("status") for k,v in rows.items()},"evidence":files,"issues":issues,"warning":"Checks presence and hashes only. Does not inspect visual quality, gameplay, logs, performance, or owner approval."}
    text=json.dumps(result,indent=2);print(text)
    if a.out:
        with a.out.open("x",encoding="utf-8") as f:f.write(text+"\n")
    if issues:raise SystemExit(1)
if __name__=="__main__":main()
