"""Read-only coverage/evidence audit. Does NOT judge artistic quality or grant approval.
Compare declared visible-package list with a locally exported Unreal inventory.
"""
import argparse,json,re
from pathlib import Path
STATES={"not_reviewed","needs_refinement","staged","engine_verified","owner_approved","legacy_excluded"}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("manifest",type=Path)
    p.add_argument("--inventory",type=Path,required=True)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    manifest=a.manifest.resolve(strict=True); root=manifest.parent
    data=json.loads(manifest.read_text(encoding="utf-8"))
    inventory=json.loads(a.inventory.read_text(encoding="utf-8"))
    rubric=json.loads((Path(__file__).parent/"asset_quality_rubric.json").read_text(encoding="utf-8"))
    cats={c["id"] for c in rubric["categories"]}
    packages={x["package"] for x in inventory["assets"]}
    issues=[]; pending=[]; reviewed=set(); groups=set()
    if not re.fullmatch(r"[0-9a-f]{40}",data.get("build_commit","")):issues.append("Missing exact build commit")
    if not data.get("coverage_source") or not data.get("coverage_complete"):issues.append("Visible scope coverage not attested; registry alone is insufficient")
    if not data.get("scope"):issues.append("Missing review scope")
    def evidence(row,label):
        for rel in row.get("evidence",[]):
            q=(root/rel).resolve()
            if root not in q.parents or not q.is_file():issues.append(label+": missing/out-of-scope evidence "+str(rel))
    for row in data.get("assets",[]):
        name=row.get("package","");status=row.get("status");visibility=row.get("visibility")
        if name in reviewed:issues.append("Duplicate package "+name)
        reviewed.add(name)
        if name not in packages:issues.append("Package missing in local registry "+name)
        if row.get("category") not in cats or status not in STATES:issues.append("Invalid category/status "+name)
        if visibility not in ("visible","not_visible","unknown"):issues.append("Invalid visibility "+name)
        if status=="legacy_excluded" and (visibility!="not_visible" or not row.get("disposition")):issues.append("Legacy exclusion needs evidence of non-use "+name)
        if status=="owner_approved" and not row.get("owner_approval"):issues.append("Missing explicit owner approval "+name)
        if status in ("engine_verified","owner_approved") and (not row.get("design_reference") or not row.get("evidence")):issues.append("Missing reference/evidence "+name)
        if visibility in ("visible","unknown") and status not in ("engine_verified","owner_approved"):pending.append(name)
        if status=="needs_refinement" and not row.get("defects"):issues.append("Missing defect description "+name)
        evidence(row,name)
    unclassified=sorted(packages-reviewed)
    if unclassified:issues.append(f"{len(unclassified)} registry packages unclassified; review or explicitly record not visible")
    for row in data.get("non_package_reviews",[]):
        cat=row.get("category")
        if cat in groups or cat not in cats:issues.append("Invalid or duplicate scene category "+str(cat))
        groups.add(cat)
        if row.get("status") not in STATES:issues.append("Invalid scene status "+str(cat))
        if row.get("status") not in ("engine_verified","owner_approved"):pending.append("scene:"+str(cat))
        elif not row.get("summary") or not row.get("evidence"):issues.append("Missing scene evidence "+str(cat))
        if row.get("status")=="owner_approved" and not row.get("owner_approval"):issues.append("Missing scene approval "+str(cat))
        evidence(row,"scene:"+str(cat))
    for cat in sorted(cats-groups):issues.append("Missing scene review "+cat)
    if not reviewed:issues.append("Empty asset register")
    result={"build_commit":data.get("build_commit"),"registry_package_count":len(packages),"classified_count":len(packages & reviewed),"unclassified":unclassified,"pending_visual_review":pending,"issues":issues,"warning":"Completeness check only. A passing report does not verify artistic quality, actual runtime visibility, reference fidelity, or owner approval."}
    text=json.dumps(result,indent=2);print(text)
    if a.out:
        with a.out.open("x",encoding="utf-8") as f:f.write(text+"\n")
    if issues or pending:raise SystemExit(1)
if __name__=="__main__":main()
