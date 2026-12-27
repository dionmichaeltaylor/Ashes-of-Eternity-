"""Create a hash-locked staged import plan from an explicitly selected JSON list.
Standard library only. No Unreal changes."""
import argparse, hashlib, json, re
from pathlib import Path
KINDS={"color":".png","normal":".png","orm":".png","mask":".png","static_fbx":".fbx"}
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--list",required=True,type=Path)
    p.add_argument("--source-root",required=True,type=Path)
    p.add_argument("--batch",required=True)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",a.batch): p.error("Invalid batch name")
    root=a.source_root.resolve(strict=True)
    if not root.is_dir(): p.error("Source root must be a directory")
    items=json.loads(a.list.read_text(encoding="utf-8"))
    if not isinstance(items,list) or not items: p.error("Expected nonempty entry list")
    entries=[]; names=set()
    for x in items:
        name=x["name"]; kind=x["kind"]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",name) or name.lower() in names: p.error("Invalid or duplicate name")
        source=(root/x["source"]).resolve(strict=True)
        if not source.is_relative_to(root) or not source.is_file() or kind not in KINDS or source.suffix.lower()!=KINDS[kind]: p.error("Source/kind mismatch")
        names.add(name.lower())
        entries.append({"name":name,"kind":kind,"source":str(source),"sha256":digest(source),"flip_green":bool(x.get("flip_green",False))})
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f: json.dump({"version":2,"batch":a.batch,"entries":entries},f,indent=2)
    print(f"Prepared {len(entries)} entries; no Unreal content changed.")
if __name__=="__main__": main()
